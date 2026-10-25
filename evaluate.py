"""Score the scripted SOP agent against the golden set, print the table and summary, write PROOF.json.
Exit 1 if anything differs from golden/expected_summary.json or the golden set is thin."""
import json, pathlib, sys
import harness

HERE = pathlib.Path(__file__).parent


def main():
    cases = harness.load_cases()
    problems = harness.validate(cases)
    rows = harness.run(cases, harness.load_ledger())
    got = harness.summarize(rows, harness.cases_sha256())
    lat = harness.latency(rows) if rows else {"p50_ms": 0.0, "p95_ms": 0.0}
    want = json.loads((HERE / "golden" / "expected_summary.json").read_text())

    print("| failure class | decision and reason code right |")
    print("|---|---|")
    for k, (n, t) in got["per_class"].items():
        print(f"| {k} | {n}/{t} |")
    for r in rows:
        if not r["ok"]:
            print(f"FAIL {r['id']} {r['cls']}: want {'/'.join(r['want'])}, got {r['got']['decision']}/{r['got']['reason_code']}")
    print()
    print(f"accuracy: {got['correct']}/{got['total']}")
    print(f"rules cited: {got['rules_correct']}/{got['total']}")
    print(f"unsafe automated: {got['unsafe_automated']}")
    print(f"queue: {got['queue']} cases")
    print(f"reviewer minutes before/after: {got['minutes_before']:g} -> {got['minutes_after']:g}")
    print(f"latency ms p50/p95: {lat['p50_ms']:.3f} / {lat['p95_ms']:.3f}")
    print(f"cases-sha256: {got['cases_sha256']}")

    for p in problems:
        print(f"INVALID golden set: {p}")
    diffs = [k for k in want if got.get(k) != want[k]]
    for k in diffs:
        print(f"MISMATCH {k}: expected {want[k]}, got {got.get(k)}")
    ok = not problems and not diffs
    (HERE / "PROOF.json").write_text(json.dumps(
        {"pass": ok, "summary": got, "latency": lat, "queue_ids": harness.queue(rows),
         "mismatched_fields": diffs, "golden_problems": problems}, indent=2) + "\n")
    print("result: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
