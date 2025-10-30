"""
Simple policy evaluator.
- Loads rules from app/db/rules.json (per-org extension is trivial)
- Evaluates conditions (supports ==, !=, >, <, >=, <=, in)
- Produces matched_rules, chooses winning rule by:
    1. specificity (number of conditions)
    2. priority (higher)
    3. order (lower numeric 'order' means earlier)
- Persists an audit entry to app/db/audit.log (newline-delimited JSON)
"""

import json
import os
import time
from typing import Dict, List, Any

BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "db")
RULES_FILE = os.path.join(BASE_DIR, "rules.json")
AUDIT_FILE = os.path.join(BASE_DIR, "audit.log")

def load_rules_for_org(org_id: str) -> List[Dict[str, Any]]:
    """
    For prototype: same rules file for all orgs.
    In production we'd filter by org_id.
    """
    try:
        with open(RULES_FILE, "r", encoding="utf-8") as f:
            rules = json.load(f)
    except FileNotFoundError:
        rules = []
    return rules

def safe_get(expense: Dict[str, Any], field: str):
    """
    Simple field resolver; returns None if missing.
    """
    return expense.get(field)

def eval_condition(expense: Dict[str, Any], cond: Dict[str, Any]) -> (bool, str):
    """
    Evaluate a single condition; returns (matched, reason).
    cond: {field, op, value}
    """
    field = cond.get("field")
    op = cond.get("op")
    value = cond.get("value")
    actual = safe_get(expense, field)
    if actual is None:
        return False, f"field '{field}' missing"
    try:
        if op == "==":
            matched = actual == value
        elif op == "!=":
            matched = actual != value
        elif op == ">":
            matched = float(actual) > float(value)
        elif op == "<":
            matched = float(actual) < float(value)
        elif op == ">=":
            matched = float(actual) >= float(value)
        elif op == "<=":
            matched = float(actual) <= float(value)
        elif op == "in":
            matched = str(value) in str(actual)
        else:
            return False, f"unknown operator '{op}'"
    except Exception as e:
        return False, f"error evaluating: {e}"
    reason = f"{field}{op}{value}"
    return matched, reason

def compute_specificity(rule: Dict[str, Any]) -> int:
    """
    Specificity: number of conditions (more = more specific).
    """
    return len(rule.get("conditions", []))

def choose_winning_rule(matched_rules: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Choose a single winning rule from matched_rules using:
    - highest specificity
    - then highest priority
    - then lowest 'order' (the earlier in admin list)
    Returns the chosen rule dict (or None if empty).
    """
    if not matched_rules:
        return None
    for r in matched_rules:
        r["_specificity"] = compute_specificity(r)
    sorted_rules = sorted(
        matched_rules,
        key=lambda r: (-r.get("_specificity", 0), -r.get("priority", 0), r.get("order", 9999))
    )
    return sorted_rules[0]

def persist_audit(entry: Dict[str, Any]):
    """
    Append a JSON line to audit.log
    """
    os.makedirs(BASE_DIR, exist_ok=True)
    with open(AUDIT_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, default=str) + "\n")

def evaluate_expense(org_id: str, expense: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main evaluator function.
    Returns response shaped like PDF example (matched_rules, winning_rule, actions, trace).
    Also persists audit.
    """
    rules = load_rules_for_org(org_id)
    trace = []
    matched = []
    for rule in rules:
        if not rule.get("active", True):
            trace.append({"rule": rule.get("id"), "matched": False, "reason": "inactive"})
            continue
        conds = rule.get("conditions", [])
        cond_reasons = []
        all_ok = True
        for cond in conds:
            ok, reason = eval_condition(expense, cond)
            cond_reasons.append(reason if ok else f"NOT({reason})")
            if not ok:
                all_ok = False
        if all_ok:
            matched.append(rule)
            trace.append({
                "rule": rule.get("id"),
                "matched": True,
                "reason": " && ".join(cond_reasons)
            })
        else:
            trace.append({
                "rule": rule.get("id"),
                "matched": False,
                "reason": " && ".join(cond_reasons)
            })
    winner = choose_winning_rule(matched)
    if winner:
        winning_rule_id = winner.get("id")
        actions = winner.get("actions", [])
        for t in trace:
            if t["rule"] == winning_rule_id and t["matched"]:
                t["reason"] = t["reason"] + "  (higher specificity / priority)"
    else:
        winning_rule_id = None
        actions = []
    resp = {
        "matched_rules": [r.get("id") for r in matched],
        "winning_rule": winning_rule_id,
        "actions": actions,
        "trace": trace
    }
    audit_entry = {
        "timestamp": time.time(),
        "org_id": org_id,
        "expense_id": expense.get("expense_id"),
        "request": expense,
        "matched_rules": resp["matched_rules"],
        "winning_rule": resp["winning_rule"],
        "actions": resp["actions"],
    }
    try:
        persist_audit(audit_entry)
    except Exception:
        pass
    return resp
