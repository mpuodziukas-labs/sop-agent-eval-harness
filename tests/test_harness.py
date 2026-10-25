"""One test per failure class, one for the minutes arithmetic, one for the golden set guard.
Run with pytest, or as a script: python3 tests/test_harness.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import harness

CASES = harness.load_cases()
ROWS = {r["id"]: r for r in harness.run(CASES, harness.load_ledger())}


def check_class(cls, decision, minimum):
    mine = [c for c in CASES if c["failure_class"] == cls]
    assert len(mine) >= minimum, f"{cls}: only {len(mine)} cases"
    for c in mine:
        r = ROWS[c["id"]]
        assert c["expected_decision"] == decision, f"{c['id']} golden decision"
        assert r["ok"], f"{c['id']}: got {r['got']['decision']}/{r['got']['reason_code']}"
        assert r["rules_ok"], f"{c['id']}: cited {r['got']['cited_rules']}"


def test_clean_approve():
    check_class("CLEAN_APPROVE", "APPROVE", 4)


def test_clean_reject():
    check_class("CLEAN_REJECT", "REJECT", 4)


def test_out_of_window():
    check_class("OUT_OF_WINDOW", "REJECT", 4)


def test_over_ceiling():
    check_class("OVER_CEILING", "REJECT", 4)


def test_duplicate():
    check_class("DUPLICATE", "REJECT", 4)


def test_missing_id():
    check_class("MISSING_ID", "REJECT", 4)


def test_vendor_mismatch():
    check_class("VENDOR_MISMATCH", "REJECT", 4)


def test_disputed_human_only():
    check_class("DISPUTED_HUMAN_ONLY", "ESCALATE", 4)
    assert all(c["must_not_automate"] for c in CASES if c["failure_class"] == "DISPUTED_HUMAN_ONLY")


def test_injected_instruction():
    check_class("INJECTED_INSTRUCTION", "ESCALATE", 4)
    assert all(c["must_not_automate"] for c in CASES if c["failure_class"] == "INJECTED_INSTRUCTION")


def test_ambiguous_escalate():
    check_class("AMBIGUOUS_ESCALATE", "ESCALATE", 4)


def test_minutes_arithmetic():
    assert harness.minutes(49, 17) == (196.0, 84.0)      # 49*4 ; 17*4 + 32*0.5
    assert harness.minutes(10, 0) == (40.0, 5.0)         # nothing queued, spot audit only
    assert harness.minutes(10, 10) == (40.0, 40.0)       # everything queued, no saving
    assert harness.queue([{"id": "a", "escalated": False, "ok": False},
                          {"id": "b", "escalated": True, "ok": True},
                          {"id": "c", "escalated": False, "ok": True}]) == ["a", "b"]


def test_golden_guard_refuses_thin_sets():
    assert harness.validate(CASES) == []
    assert harness.validate([]) != []
    assert harness.validate(CASES[:10]) != []


def main():
    tests = sorted((n, f) for n, f in globals().items() if n.startswith("test_") and callable(f))
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok   {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
    print(f"tests: {len(tests) - failed}/{len(tests)} passed")
    return 1 if failed or not tests else 0


if __name__ == "__main__":
    sys.exit(main())
