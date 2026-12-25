import json
from typing import List, Dict, Any, Tuple


def allowed_actions(role: str) -> List[str]:
    """Return the list of actions permitted for a given role."""
    mapping = {
        "station_system": ["checkin", "account_read"],
        "inference_key": ["inference"],
    }
    return mapping.get(role, [])


def _expected_shape(role: str) -> str:
    """Return the expected shape for a role, or empty string if unknown."""
    if role == "station_system":
        return "opaque"
    if role == "inference_key":
        return "sk_prefixed"
    return ""


def evaluate(
    credentials: List[Dict[str, Any]],
    planned_calls: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate planned calls against a list of credentials.

    Returns a dict with keys:
        verdict: "ok", "warn", or "blocked"
        issues: list of issue dicts
        summary: statistics
    """
    cred_by_name: Dict[str, Dict[str, Any]] = {c["name"]: c for c in credentials}
    issues: List[Dict[str, Any]] = []
    blocked = 0
    warnings = 0

    for call in planned_calls:
        cred_name = call.get("credential")
        action = call.get("action")
        issue_base = {"credential": cred_name, "action": action}

        # Missing credential
        cred = cred_by_name.get(cred_name)
        if cred is None:
            issue = {
                **issue_base,
                "kind": "blocked",
                "detail": "credential not found",
            }
            issues.append(issue)
            blocked += 1
            continue

        role = cred.get("role", "unknown")
        shape = cred.get("shape", "unknown")

        # Unknown role blocks everything
        if role not in ("station_system", "inference_key"):
            issue = {
                **issue_base,
                "kind": "blocked",
                "detail": f"unknown role '{role}'",
            }
            issues.append(issue)
            blocked += 1
            continue

        # Unknown action
        if action not in ("checkin", "account_read", "inference"):
            issue = {
                **issue_base,
                "kind": "blocked",
                "detail": f"unknown action '{action}'",
            }
            issues.append(issue)
            blocked += 1
            continue

        # Action not allowed for role
        if action not in allowed_actions(role):
            issue = {
                **issue_base,
                "kind": "blocked",
                "detail": f"action '{action}' not allowed for role '{role}'",
            }
            issues.append(issue)
            blocked += 1
            continue

        # Shape mismatch – warning only
        expected = _expected_shape(role)
        if expected and shape != expected:
            issue = {
                **issue_base,
                "kind": "warning",
                "detail": f"shape '{shape}' does not match expected '{expected}' for role '{role}'",
            }
            issues.append(issue)
            warnings += 1

    # Determine overall verdict
    if blocked:
        verdict = "blocked"
    elif warnings:
        verdict = "warn"
    else:
        verdict = "ok"

    summary = {
        "credentials": len(credentials),
        "planned_calls": len(planned_calls),
        "blocked": blocked,
        "warnings": warnings,
    }

    return {"verdict": verdict, "issues": issues, "summary": summary}
