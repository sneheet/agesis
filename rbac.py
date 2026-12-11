"""
AEGIS Auth — RBAC permission matrix.

Defines which roles can access which action categories.
Every FastAPI route is tagged with one of these action constants,
and require_role(action) enforces the check server-side.
"""
from __future__ import annotations

# ------------------------------------------------------------------ role constants

ROLE_ADMIN        = "admin"
ROLE_INVESTIGATOR = "investigator"
ROLE_ANALYST      = "analyst"
ROLE_VIEWER       = "viewer"

ALL_ROLES = [ROLE_ADMIN, ROLE_INVESTIGATOR, ROLE_ANALYST, ROLE_VIEWER]

# Ordered by privilege level (higher index = more privileged)
ROLE_HIERARCHY = {
    ROLE_VIEWER:       0,
    ROLE_ANALYST:      1,
    ROLE_INVESTIGATOR: 2,
    ROLE_ADMIN:        3,
}


def role_level(role: str) -> int:
    return ROLE_HIERARCHY.get(role, -1)


# ------------------------------------------------------------------ action constants

# Investigative actions
ACT_QUERY           = "QUERY"           # POST /api/query
ACT_VIEW_GRAPH      = "VIEW_GRAPH"      # GET  /api/{key}/graph
ACT_VIEW_TIMELINE   = "VIEW_TIMELINE"   # GET  /api/{key}/timeline
ACT_VIEW_FINANCIAL  = "VIEW_FINANCIAL"  # GET  /api/{key}/financial
ACT_VIEW_GEO        = "VIEW_GEO"        # GET  /api/{key}/geo
ACT_VIEW_EVIDENCE   = "VIEW_EVIDENCE"   # GET  /api/{key}/evidence/{pid}
ACT_VIEW_EVIDENCE_DOCS = "VIEW_EVIDENCE_DOCS"  # GET /api/{key}/evidence/{pid}/documents
ACT_DEEP_ANALYSIS   = "DEEP_ANALYSIS"   # POST /api/{key}/deep-analysis
ACT_VIEW_INTEGRITY  = "VIEW_INTEGRITY"  # GET  /api/{key}/integrity
ACT_VIEW_ER         = "VIEW_ER"         # GET  /api/{key}/er
ACT_SEARCH          = "SEARCH"          # GET  /api/{key}/search
ACT_VIEW_NEO4J      = "VIEW_NEO4J"      # GET/POST /api/neo4j/*
ACT_VIEW_OVERVIEW   = "VIEW_OVERVIEW"   # GET /api/corpora, /api/health
ACT_VIEW_NEIGHBORHOOD = "VIEW_NEIGHBORHOOD"  # GET /api/{key}/neighborhood

# Admin actions
ACT_ADMIN_USERS     = "ADMIN_USERS"
ACT_ADMIN_AUDIT     = "ADMIN_AUDIT"
ACT_ADMIN_BLOCKCHAIN = "ADMIN_BLOCKCHAIN"
ACT_ADMIN_SIGNALS   = "ADMIN_SIGNALS"


# ------------------------------------------------------------------ permission matrix
# Maps action → minimum role required

_PERMISSIONS: dict[str, str] = {
    # Public / low-privilege
    ACT_VIEW_OVERVIEW:       ROLE_VIEWER,
    ACT_VIEW_GRAPH:          ROLE_VIEWER,
    ACT_VIEW_TIMELINE:       ROLE_VIEWER,
    ACT_VIEW_INTEGRITY:      ROLE_VIEWER,
    ACT_VIEW_ER:             ROLE_VIEWER,

    # Analyst+
    ACT_QUERY:               ROLE_ANALYST,
    ACT_SEARCH:              ROLE_ANALYST,
    ACT_VIEW_FINANCIAL:      ROLE_ANALYST,
    ACT_VIEW_GEO:            ROLE_ANALYST,
    ACT_VIEW_EVIDENCE:       ROLE_ANALYST,
    ACT_VIEW_NEO4J:          ROLE_ANALYST,
    ACT_VIEW_NEIGHBORHOOD:   ROLE_ANALYST,

    # Investigator+
    ACT_VIEW_EVIDENCE_DOCS:  ROLE_INVESTIGATOR,
    ACT_DEEP_ANALYSIS:       ROLE_INVESTIGATOR,

    # Admin only
    ACT_ADMIN_USERS:         ROLE_ADMIN,
    ACT_ADMIN_AUDIT:         ROLE_ADMIN,
    ACT_ADMIN_BLOCKCHAIN:    ROLE_ADMIN,
    ACT_ADMIN_SIGNALS:       ROLE_ADMIN,
}


def check_permission(role: str, action: str) -> bool:
    """Return True if the given role is allowed to perform the action."""
    required = _PERMISSIONS.get(action)
    if required is None:
        return False   # unknown action → deny by default
    return role_level(role) >= role_level(required)


def required_role_for(action: str) -> str | None:
    return _PERMISSIONS.get(action)
