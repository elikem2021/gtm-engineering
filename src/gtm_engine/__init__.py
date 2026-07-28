"""gtm-engine: GTM engineering toolkit for AI-driven revenue automation.

Modules map 1:1 to the GTM motions a modern SaaS revenue org needs to
automate: event lead capture, ABM personalization, searchable Sales/CS
knowledge, forecasting, QBR generation, competitive intelligence, AI sales
decks, closed-lost re-engagement, and interactive lead magnets.

Built with open source compliance and SBOM workflows in mind.
"""

__version__ = "0.4.1"
__author__ = "Elikem Agbodovie"

from gtm_engine.config import Settings, get_settings

__all__ = ["Settings", "__version__", "get_settings"]
