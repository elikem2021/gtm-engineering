# QBR — Northwind Health — Q2 FY26

Prepared by: J. Park

---

## Slide 1 — Executive summary

Northwind closed Q2 with a 78/100 health score and $240K ARR, scanning 142 times weekly and catching 31 policy violations before merge. The Riverbend acquisition adds new repos to onboard in Q3, and the new OSPO lead is positioned to mature policy enforcement. Two risks need attention: the champion is interviewing externally and 13% of weekly scans are surfacing policy violations — early signs of alert fatigue.

---

## Slide 2 — Account health

- **ARR**: $240,000
- **Renewal**: 2026-09-30
- **Health score**: 78/100
- **Industry**: Healthcare / HealthTech

The 78 reflects strong adoption (64 active engineers) tempered by alert volume and a single-threaded champion. CSAT remains 4.6 and policy adoption is real — the score is held back by retention risk on the AppSec director, not product fit.

---

## Slide 3 — Product adoption

- **weekly_scans**: 142
- **policy_violations_caught**: 31
- **sbom_exports_last_90d**: 18
- **active_engineers**: 64

Adoption is broad. 64 engineers across multiple repos is healthy density. SBOM exports trending up as the FDA premarket workflow gets formalized. Risk: violation-to-fix cycle time is not yet measured.

---

## Slide 4 — Wins this quarter

Riverbend onboarding represents net-new TAM inside the same account — every Riverbend repo brings additional seats and policy coverage. The OSPO hire signals Northwind is investing in OSS maturity, which historically expands wallet share by 1.4-2.1× within four quarters. The FDA SBOM workflow question opens the medical device subsidiary as a separate land.

---

## Slide 5 — Risks & mitigations

- Champion (Director of AppSec) interviewing externally
- 18 of 142 weekly scans returning policy violations — alert fatigue forming
- CFO scrutiny on FY27 software budget

**Mitigation (CSM-owned):** Schedule a relationship-mapping workshop in July to build a second sponsor (recommend OSPO lead). **Mitigation (Product):** Enable batch policy-bypass with audit trail to reduce noise without losing signal. **Mitigation (Revenue):** Produce an ROI memo with violation-prevented-by-CI math, scoped to the renewal.

---

## Slide 6 — Expansion opportunities

- Acquired Riverbend Diagnostics (Apr) — new repos to onboard
- Hired first OSPO lead — policy maturity ramping
- Asked about premarket FDA SBOM workflow for medical device sub

**Next steps:** (1) Riverbend onboarding kickoff scheduled with new OSPO lead by July 15. (2) Co-author an FDA premarket SBOM playbook with the medical device team — positions us as a thought partner, lands the subsidiary. (3) Quote a multi-year with the Riverbend seats baked in to lock economics before renewal.

---

## Slide 7 — Roadmap & commitments for next quarter

(1) Deliver Riverbend onboarding in 30 days with weekly status to the OSPO lead. (2) Ship batch-bypass with audit logging in the next release train and unblock alert-fatigue mitigation. (3) Co-publish a Northwind reference story on the FDA SBOM workflow at the regulated-industries summit in October.
