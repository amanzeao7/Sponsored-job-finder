"""Filters module for identifying tech/software companies."""

import re
from typing import List, Dict, Any


# Keywords that indicate a tech/software company
TECH_KEYWORDS = [
    # Software & Development
    "software", "tech", "technology", "technologies", "digital",
    "computing", "computer", "IT ", " IT,", "I.T.", "data",
    "cloud", "saas", "paas", "iaas",

    # Development specific
    "developer", "development", "engineering", "devops",
    "programming", "code", "coding", "app ", "apps",
    "application", "platform", "systems",

    # AI & Data
    "artificial intelligence", " ai ", "machine learning", " ml ",
    "analytics", "big data", "data science", "deep learning",
    "neural", "algorithm",

    # Web & Mobile
    "web", "mobile", "internet", "online", "e-commerce", "ecommerce",
    "fintech", "healthtech", "edtech", "proptech", "insurtech",
    "regtech", "legaltech", "martech", "adtech", "biotech",

    # Infrastructure
    "cyber", "security", "infosec", "network", "hosting",
    "infrastructure", "server", "database", "api",

    # Hardware & Electronics
    "semiconductor", "chip", "electronics", "hardware",
    "robotics", "automation", "iot", "embedded",

    # Telecom
    "telecom", "telecommunications",

    # Gaming
    "gaming", "game studio", "game development",

    # Consulting (tech-related)
    "it consulting", "tech consulting", "digital consulting",
    "it services", "technology services", "digital services",

    # Specific company types
    "startup", "labs", "innovations", "solutions",
    "interactive", "creative tech",
]

# Keywords that suggest non-tech companies (to filter out false positives)
NON_TECH_KEYWORDS = [
    "restaurant", "cafe", "catering", "food",
    "hotel", "hospitality", "accommodation",
    "construction", "building", "plumbing", "electrical contractor",
    "cleaning", "maintenance", "janitorial",
    "retail", "shop", "store", "supermarket",
    "salon", "spa", "beauty", "hairdress",
    "farm", "agriculture", "farming",
    "care home", "nursing home", "healthcare assistant",
    "taxi", "minicab", "delivery driver",
    "warehouse", "logistics only",
]

# Skilled Worker visa route identifiers
SKILLED_WORKER_ROUTES = [
    "skilled worker",
    "tier 2",
    "tier2",
    "t2",
]


def is_tech_company(organisation_name: str) -> bool:
    """Check if an organisation name suggests a tech/software company."""
    name_lower = organisation_name.lower()

    # First check for non-tech keywords (exclusions)
    for keyword in NON_TECH_KEYWORDS:
        if keyword in name_lower:
            return False

    # Check for tech keywords
    for keyword in TECH_KEYWORDS:
        if keyword in name_lower:
            return True

    return False


def is_skilled_worker_visa(route: str) -> bool:
    """Check if the route includes Skilled Worker visa."""
    route_lower = route.lower()
    return any(sw in route_lower for sw in SKILLED_WORKER_ROUTES)


def filter_tech_sponsors(
    sponsors: List[Dict[str, Any]],
    skilled_worker_only: bool = True
) -> List[Dict[str, Any]]:
    """
    Filter sponsors to only include tech/software companies.

    Args:
        sponsors: List of sponsor records
        skilled_worker_only: If True, only include sponsors offering Skilled Worker visas

    Returns:
        Filtered list of tech company sponsors
    """
    filtered = []

    for sponsor in sponsors:
        org_name = sponsor.get("organisation_name", "")
        route = sponsor.get("route", "")

        # Check for tech company
        if not is_tech_company(org_name):
            continue

        # Check for Skilled Worker visa if required
        if skilled_worker_only and not is_skilled_worker_visa(route):
            continue

        filtered.append(sponsor)

    return filtered


def get_tech_keywords() -> List[str]:
    """Return the list of tech keywords for reference."""
    return TECH_KEYWORDS.copy()


def add_custom_keywords(keywords: List[str]) -> None:
    """Add custom keywords to the tech keywords list."""
    global TECH_KEYWORDS
    TECH_KEYWORDS.extend(keywords)
