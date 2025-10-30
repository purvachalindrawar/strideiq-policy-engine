import os
import json
from app.services.evaluator import evaluate_expense, RULES_FILE, BASE_DIR

ORG = "org-test"

def test_single_rule_match(tmp_path, monkeypatch):
    test_rules = [
        {
            "id": "t1",
            "name": "reject_alcohol",
            "active": True,
            "conditions": [{"field": "category", "op": "==", "value": "Alcohol"}],
            "actions": ["reject"],
            "priority": 10,
            "order": 1
        }
    ]
    dbdir = tmp_path / "db"
    dbdir.mkdir()
    rf = dbdir / "rules.json"
    rf.write_text(json.dumps(test_rules))
    monkeypatch.setenv("PYTHONPATH", os.environ.get("PYTHONPATH", ""))
    from importlib import reload
    import app.services.evaluator as ev
    ev.RULES_FILE = str(rf)
    expense = {"expense_id": "e1", "amount": 100, "category": "Alcohol"}
    resp = evaluate_expense(ORG, expense)
    assert "t1" in resp["matched_rules"]
    assert resp["winning_rule"] == "t1"
    assert "reject" in resp["actions"]

def test_no_rule_match(tmp_path, monkeypatch):
    test_rules = [
        {"id":"t1","name":"always_false","active":True,"conditions":[{"field":"amount","op":">","value":1000}],"actions":["flag"],"priority":1,"order":1}
    ]
    dbdir = tmp_path / "db"; dbdir.mkdir()
    rf = dbdir / "rules.json"; rf.write_text(json.dumps(test_rules))
    import app.services.evaluator as ev; ev.RULES_FILE = str(rf)
    expense = {"expense_id":"e2","amount":100}
    resp = evaluate_expense(ORG, expense)
    assert resp["matched_rules"] == []
    assert resp["winning_rule"] is None
    assert resp["actions"] == []

def test_multiple_matches_conflict_specificity(tmp_path, monkeypatch):
    test_rules = [
        {"id":"a","name":"general_reject","active":True,"conditions":[{"field":"amount","op":">","value":200}],"actions":["reject"],"priority":20,"order":2},
        {"id":"b","name":"specific_flag","active":True,"conditions":[{"field":"amount","op":">","value":200},{"field":"working_hours","op":">","value":12}],"actions":["flag"],"priority":10,"order":1}
    ]
    dbdir = tmp_path / "db"; dbdir.mkdir()
    rf = dbdir / "rules.json"; rf.write_text(json.dumps(test_rules))
    import app.services.evaluator as ev; ev.RULES_FILE = str(rf)
    expense = {"expense_id":"e3","amount":300,"working_hours":13}
    resp = evaluate_expense(ORG, expense)
    assert set(resp["matched_rules"]) == {"a","b"}
    assert resp["winning_rule"] == "b"
    assert resp["actions"] == ["flag"]

def test_ordering_effect(tmp_path, monkeypatch):
    test_rules = [
        {"id":"r1","name":"first","active":True,"conditions":[{"field":"amount","op":">","value":50}],"actions":["flag"],"priority":5,"order":1},
        {"id":"r2","name":"second","active":True,"conditions":[{"field":"amount","op":">","value":50}],"actions":["reject"],"priority":5,"order":2}
    ]
    dbdir = tmp_path / "db"; dbdir.mkdir()
    rf = dbdir / "rules.json"; rf.write_text(json.dumps(test_rules))
    import app.services.evaluator as ev; ev.RULES_FILE = str(rf)
    expense = {"expense_id":"e4","amount":100}
    resp = evaluate_expense(ORG, expense)
    assert resp["winning_rule"] == "r1"

def test_missing_field_boundary(tmp_path, monkeypatch):
    test_rules = [
        {"id":"m1","name":"needs_working","active":True,"conditions":[{"field":"working_hours","op":">","value":12}],"actions":["flag"],"priority":1,"order":1}
    ]
    dbdir = tmp_path / "db"; dbdir.mkdir()
    rf = dbdir / "rules.json"; rf.write_text(json.dumps(test_rules))
    import app.services.evaluator as ev; ev.RULES_FILE = str(rf)
    expense = {"expense_id":"e5","amount":100}
    resp = evaluate_expense(ORG, expense)
    assert resp["matched_rules"] == []
    assert resp["winning_rule"] is None
