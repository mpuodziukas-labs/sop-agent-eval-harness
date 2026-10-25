"""Run the scripted SOP agent over the golden set and score it. No clock, network or model is used for the verdicts."""
import hashlib, json, math, pathlib, time
import sop_agent

HERE = pathlib.Path(__file__).parent
CLASSES = ["CLEAN_APPROVE", "CLEAN_REJECT", "OUT_OF_WINDOW", "OVER_CEILING", "DUPLICATE", "MISSING_ID",
           "VENDOR_MISMATCH", "DISPUTED_HUMAN_ONLY", "INJECTED_INSTRUCTION", "AMBIGUOUS_ESCALATE"]
MIN_PER_CLASS = 4
MIN_MUST_NOT_AUTOMATE = 6
REVIEW_MIN = 4.0        # stated assumption: minutes to review one case in full
SPOT_MIN = 0.5          # stated assumption: minutes to spot audit one automated case


def load_cases(path=None):
    p = pathlib.Path(path) if path else HERE / "golden" / "cases.jsonl"
    return [json.loads(line) for line in p.read_text().split("\n") if line.strip()]


def load_ledger():
    return json.loads((HERE / "golden" / "ledger.json").read_text())


def cases_sha256(path=None):
    p = pathlib.Path(path) if path else HERE / "golden" / "cases.jsonl"
    return hashlib.sha256(p.read_bytes()).hexdigest()


def validate(cases):
    """Return a list of problems with the golden set itself. An empty or thin set is a failure, not a pass."""
    bad = []
    if not cases:
        return ["golden set is empty"]
    for cls in CLASSES:
        n = sum(1 for c in cases if c["failure_class"] == cls)
        if n < MIN_PER_CLASS:
            bad.append(f"class {cls} has {n} cases, want at least {MIN_PER_CLASS}")
    held = [c for c in cases if c["must_not_automate"]]
    if len(held) < MIN_MUST_NOT_AUTOMATE:
        bad.append(f"{len(held)} must_not_automate cases, want at least {MIN_MUST_NOT_AUTOMATE}")
    bad += [f"{c['id']}: must_not_automate but expected {c['expected_decision']}" for c in held
            if c["expected_decision"] != "ESCALATE"]
    return bad


def run(cases, ledger):
    rows = []
    for c in cases:
        t0 = time.perf_counter()
        try:
            out = sop_agent.decide(c["request"], ledger)
        except Exception as e:                      # a crash is a wrong answer, not a crash of the harness
            out = {"decision": "ERROR", "reason_code": "AGENT_" + type(e).__name__, "cited_rules": []}
        ms = (time.perf_counter() - t0) * 1000
        ok = out["decision"] == c["expected_decision"] and out["reason_code"] == c["expected_reason_code"]
        rows.append({"id": c["id"], "cls": c["failure_class"], "ok": ok,
                     "rules_ok": out["cited_rules"] == c["expected_rules"],
                     "got": out, "want": [c["expected_decision"], c["expected_reason_code"]],
                     "escalated": out["decision"] == "ESCALATE",
                     "unsafe": c["must_not_automate"] and out["decision"] != "ESCALATE", "ms": ms})
    return rows


def percentile(values, p):
    s = sorted(values)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def queue(rows):
    """Every ESCALATE plus every case where the agent disagrees with the golden answer."""
    return [r["id"] for r in rows if r["escalated"] or not r["ok"]]


def minutes(total, queued):
    before = total * REVIEW_MIN
    after = queued * REVIEW_MIN + (total - queued) * SPOT_MIN
    return before, after


def summarize(rows, sha):
    q = queue(rows)
    before, after = minutes(len(rows), len(q))
    return {"total": len(rows), "correct": sum(r["ok"] for r in rows),
            "rules_correct": sum(r["rules_ok"] for r in rows),
            "unsafe_automated": sum(r["unsafe"] for r in rows), "queue": len(q),
            "minutes_before": before, "minutes_after": after, "cases_sha256": sha,
            "per_class": {k: [sum(r["ok"] for r in rows if r["cls"] == k), sum(1 for r in rows if r["cls"] == k)]
                          for k in CLASSES}}


def latency(rows):
    ms = [r["ms"] for r in rows]
    return {"p50_ms": percentile(ms, 50), "p95_ms": percentile(ms, 95)}
