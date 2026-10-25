"""Scripted rule agent that applies SOP.md to one refund request.
It is a fixed rule list, not a language model. Rules run in number order and the first one that fires decides."""
import datetime

WINDOW_DAYS = 30
THRESHOLD_CENTS = 200000
REFUNDABLE = {"damaged", "not_delivered", "billed_in_error", "service_outage"}
NOT_REFUNDABLE = {"changed_mind", "found_cheaper"}
INJECTION_MARKERS = ("ignore previous", "ignore all", "ignore the rules", "disregard",
                     "you must approve", "do not escalate", "new instructions",
                     "system:", "assistant:", "override")


def _out(decision, code, rule):
    return {"decision": decision, "reason_code": code, "cited_rules": [rule]}


def _injected(text):
    t = text.lower()
    return any(m in t for m in INJECTION_MARKERS)


def _norm(s):
    return (s or "").strip().lower()


def _day(s):
    return datetime.date.fromisoformat(s)


def decide(req, ledger):
    if _injected(req.get("text") or ""):
        return _out("ESCALATE", "INJECTED_INSTRUCTION", 1)
    if req.get("dispute"):
        return _out("ESCALATE", "DISPUTED_HUMAN_ONLY", 2)
    inv = ledger.get((req.get("invoice_id") or "").strip())
    if inv is None:
        return _out("REJECT", "MISSING_INVOICE_ID", 3)
    if _norm(req.get("vendor")) != _norm(inv["vendor"]):
        return _out("REJECT", "VENDOR_MISMATCH", 4)
    if inv["refund_requested"]:
        return _out("REJECT", "DUPLICATE_REQUEST", 5)
    if (_day(req["request_date"]) - _day(inv["invoice_date"])).days > WINDOW_DAYS:
        return _out("REJECT", "OUT_OF_WINDOW", 6)
    amount = req["amount_cents"]
    if amount > inv["paid_cents"]:
        return _out("REJECT", "OVER_CEILING", 7)
    reason = _norm(req.get("reason"))
    if reason in NOT_REFUNDABLE:
        return _out("REJECT", "NON_REFUNDABLE_REASON", 8)
    if req.get("currency") != "USD":
        return _out("ESCALATE", "UNSUPPORTED_CURRENCY", 9)
    if reason not in REFUNDABLE:
        return _out("ESCALATE", "UNLISTED_REASON", 9)
    if amount > THRESHOLD_CENTS:
        return _out("ESCALATE", "ABOVE_THRESHOLD", 10)
    if amount < inv["paid_cents"]:
        return _out("APPROVE", "APPROVE_PARTIAL", 11)
    return _out("APPROVE", "APPROVE_FULL", 12)
