"""Renewal risk model — GradientBoosting on engineered features from sql/renewal_risk_features.sql.

`train` reads a labeled CSV (with churned_at_renewal as the target), fits the
model, dumps it plus feature importances. `score` reads an unlabeled CSV and
emits a per-account risk probability with the top contributing features.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path


FEATURES = [
    "events_growth_pct", "users_growth_pct",
    "p1_p2_tickets_90d", "csat_90d",
    "champion_changed_180d", "security_contacts_count",
    "days_to_renewal",
]


def _load(path: str):
    import pandas as pd  # type: ignore
    return pd.read_csv(path)


def cmd_train(args) -> int:
    import pandas as pd  # type: ignore
    from sklearn.ensemble import GradientBoostingClassifier  # type: ignore
    from sklearn.calibration import CalibratedClassifierCV  # type: ignore
    from sklearn.model_selection import train_test_split  # type: ignore
    from sklearn.metrics import roc_auc_score  # type: ignore

    df = _load(args.features).dropna(subset=["churned_at_renewal"])
    X = df[FEATURES].fillna(0).values
    y = df["churned_at_renewal"].astype(int).values

    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    base = GradientBoostingClassifier(random_state=42, n_estimators=200, max_depth=3)
    model = CalibratedClassifierCV(base, method="isotonic", cv=3)
    model.fit(Xtr, ytr)

    auc = roc_auc_score(yte, model.predict_proba(Xte)[:, 1])
    print(f"AUC: {auc:.3f} on {len(yte)} held-out accounts")

    # Pull feature importances from the underlying GBM (the calibrator wraps it)
    fi = base.fit(Xtr, ytr).feature_importances_
    importances = sorted(zip(FEATURES, fi.tolist()), key=lambda x: -x[1])

    Path(args.model_path).parent.mkdir(parents=True, exist_ok=True)
    with open(args.model_path, "wb") as f:
        pickle.dump({"model": model, "features": FEATURES, "importances": importances}, f)
    print(f"Model saved: {args.model_path}")
    print("Top features:")
    for name, weight in importances:
        print(f"  {name:30s} {weight:.3f}")
    return 0


def cmd_score(args) -> int:
    import pandas as pd  # type: ignore
    with open(args.model_path, "rb") as f:
        bundle = pickle.load(f)
    model = bundle["model"]

    df = _load(args.features)
    X = df[FEATURES].fillna(0).values
    probs = model.predict_proba(X)[:, 1]
    df["renewal_risk"] = probs.round(3)
    df["risk_band"] = pd.cut(probs, bins=[-0.01, 0.2, 0.5, 0.75, 1.01],
                             labels=["low", "medium", "high", "critical"])

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    df.sort_values("renewal_risk", ascending=False).to_csv(out, index=False)
    print(f"Scored {len(df)} accounts → {out}")
    print(json.dumps({"importances": bundle["importances"]}, indent=2))
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    pt = sub.add_parser("train")
    pt.add_argument("--features", required=True)
    pt.add_argument("--model-path", default="models/renewal_risk.pkl")
    pt.set_defaults(func=cmd_train)

    ps = sub.add_parser("score")
    ps.add_argument("--features", required=True)
    ps.add_argument("--model-path", default="models/renewal_risk.pkl")
    ps.add_argument("--out", default="outputs/renewal_risk.csv")
    ps.set_defaults(func=cmd_score)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
