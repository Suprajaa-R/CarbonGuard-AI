"""
Canonical Evidence Categories for CarbonGuard AI (Locked Decision 4)
"""

PROJECT_BOUNDARY = "project_boundary"
PROJECT_DOCUMENTATION = "project_documentation"
BASELINE_EVIDENCE = "baseline_evidence"
MONITORING_EVIDENCE = "monitoring_evidence"
SATELLITE_OBSERVATION = "satellite_observation"
LAND_DOCUMENTATION = "land_documentation"

UNKNOWN_CATEGORY = "unknown_category"

CANONICAL_CATEGORIES = {
    PROJECT_BOUNDARY,
    PROJECT_DOCUMENTATION,
    BASELINE_EVIDENCE,
    MONITORING_EVIDENCE,
    SATELLITE_OBSERVATION,
    LAND_DOCUMENTATION,
}

def validate_category(category: str) -> str:
    """Returns the category if canonical, else UNKNOWN_CATEGORY."""
    if category in CANONICAL_CATEGORIES:
        return category
    return UNKNOWN_CATEGORY
