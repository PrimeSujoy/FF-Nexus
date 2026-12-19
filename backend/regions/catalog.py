"""Verified regional server metadata derived from Phase 1 research."""

from __future__ import annotations

from typing import Dict, List

REGION_CATALOG: List[Dict] = [
    {
        "code": "IND",
        "name": "India",
        "cluster": "South Asia",
        "status": "active_isolated",
        "supported_editions": ["Free Fire India", "Free Fire MAX"],
        "shared_infra_with": "None (Domestic India Data Hosting)",
        "isolation_policy": "Strict domestic isolation; regional playtime & compliance locks apply",
        "notes": "Free Fire India launched Oct 28, 2026 as standalone localized build; cross-region matchmaking/transfers restricted.",
    },
    {
        "code": "BD",
        "name": "Bangladesh",
        "cluster": "South Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "South Asia Regional Cloud",
        "isolation_policy": "Isolated account & matchmaking database",
        "notes": "Separate from IND and PK server pools.",
    },
    {
        "code": "PK",
        "name": "Pakistan",
        "cluster": "South Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "South Asia Regional Cloud",
        "isolation_policy": "Isolated account & matchmaking database",
        "notes": "Dedicated Pakistan server environment.",
    },
    {
        "code": "SG",
        "name": "Singapore",
        "cluster": "Southeast Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "MY (SEA Backbone Hub)",
        "isolation_policy": "Regional SEA server pool",
        "notes": "Primary Sea Limited / Garena SEA hub; shares regional routing proximity with Malaysia.",
    },
    {
        "code": "MY",
        "name": "Malaysia",
        "cluster": "Southeast Asia",
        "status": "active_shared_hub",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "SG (SEA Backbone Hub)",
        "isolation_policy": "Grouped within SEA/Singapore routing infrastructure",
        "notes": "Shares SEA network backbone pathways with SG.",
    },
    {
        "code": "ID",
        "name": "Indonesia",
        "cluster": "Southeast Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated ID Pool)",
        "isolation_policy": "Isolated ID account & matchmaking pool",
        "notes": "Large standalone SEA environment; primary target in legacy bot config.",
    },
    {
        "code": "TH",
        "name": "Thailand",
        "cluster": "Southeast Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated TH Pool)",
        "isolation_policy": "Isolated TH account & matchmaking pool",
        "notes": "Standalone Thailand server.",
    },
    {
        "code": "VN",
        "name": "Vietnam",
        "cluster": "Southeast Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated VN Pool)",
        "isolation_policy": "Isolated VN account & matchmaking pool",
        "notes": "Standalone Vietnam server.",
    },
    {
        "code": "TW",
        "name": "Taiwan",
        "cluster": "East Asia",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated TW Pool)",
        "isolation_policy": "Isolated TW account & matchmaking pool",
        "notes": "Standalone East Asia server.",
    },
    {
        "code": "BR",
        "name": "Brazil",
        "cluster": "Americas",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated BR Pool)",
        "isolation_policy": "Isolated BR account & matchmaking pool",
        "notes": "Standalone Portuguese-language Americas server.",
    },
    {
        "code": "NA",
        "name": "North America",
        "cluster": "Americas",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "US (North America Nodes)",
        "isolation_policy": "Isolated North America pool",
        "notes": "Covers USA, Canada, and parts of Mexico via US data center nodes.",
    },
    {
        "code": "US",
        "name": "United States",
        "cluster": "Americas",
        "status": "alias_na",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "NA (North America Nodes)",
        "isolation_policy": "Mapped to North America pool",
        "notes": "Commonly used community alias overlapping with NA rather than a separate pool.",
    },
    {
        "code": "LATAM",
        "name": "Latin America",
        "cluster": "Americas",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "Regional LATAM / SAC Nodes",
        "isolation_policy": "Isolated Spanish-speaking Americas pool",
        "notes": "Covers Spanish-speaking Central and South America (distinct from BR).",
    },
    {
        "code": "ME",
        "name": "Middle East",
        "cluster": "EMEA",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated ME/MEA Pool)",
        "isolation_policy": "Isolated ME account & matchmaking pool",
        "notes": "Middle East & North Africa server.",
    },
    {
        "code": "EU",
        "name": "Europe",
        "cluster": "EMEA",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated EU Pool)",
        "isolation_policy": "Isolated EU account & matchmaking pool",
        "notes": "European regional server.",
    },
    {
        "code": "CIS",
        "name": "CIS",
        "cluster": "EMEA",
        "status": "active",
        "supported_editions": ["Free Fire", "Free Fire MAX"],
        "shared_infra_with": "None (Dedicated CIS Pool)",
        "isolation_policy": "Isolated CIS account & matchmaking pool",
        "notes": "Commonwealth of Independent States regional server.",
    },
]

VALID_REGION_CODES = {item["code"] for item in REGION_CATALOG}


def normalize_region_code(region_code: str) -> str:
    """Validate and uppercase a region identifier."""
    code = (region_code or "").strip().upper()
    if code not in VALID_REGION_CODES:
        raise ValueError(
            f"Unsupported region '{region_code}'. Valid codes: {', '.join(sorted(VALID_REGION_CODES))}"
        )
    return code
