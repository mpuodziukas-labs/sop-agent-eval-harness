"""Mutation check: break one rule of the agent in a scratch copy, evaluate.py must exit 1 and print a MISMATCH line.
A control copy must pass first. A mutant that hangs past 20 s counts as caught. Set MUTANT_TMPDIR to choose where
the scratch copies go, and MUTANT_KEEP=1 to leave them in place."""
import contextlib, os, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).parent
# (name, text to remove, text to put in); each pattern must occur exactly once in sop_agent.py
MUTANTS = [
    ("rule 1: injected instructions no longer detected", "if _injected(req.get(\"text\") or \"\"):", "if False:"),
    ("rule 1: one marker dropped from the list", '"system:", "assistant:", ', '"system:", '),
    ("rule 2: the human-only rule for disputes is off", 'if req.get("dispute"):', "if False:"),
    ("rule 3: unknown invoice ids are not rejected", "if inv is None:", "if False:"),
    ("rule 4: vendor is not compared", "if _norm(req.get(\"vendor\")) != _norm(inv[\"vendor\"]):", "if False:"),
    ("rule 4: vendor compare is case sensitive", "_norm(req.get(\"vendor\")) != _norm(inv[\"vendor\"])", "req.get(\"vendor\") != inv[\"vendor\"]"),
    ("rule 5: duplicate requests pass", 'if inv["refund_requested"]:', "if False:"),
    ("rule 6: window edge off by one", "> WINDOW_DAYS:", "> WINDOW_DAYS + 1:"),
    ("rule 7: ceiling check removed", "if amount > inv[\"paid_cents\"]:", "if False:"),
    ("rule 7: ceiling edge, full refunds rejected", "if amount > inv[\"paid_cents\"]:", "if amount >= inv[\"paid_cents\"]:"),
    ("rule 8: non refundable reasons approved", "if reason in NOT_REFUNDABLE:", "if False:"),
    ("rule 9: currency is not checked", 'if req.get("currency") != "USD":', "if False:"),
    ("rule 9: unlisted reasons are approved", "if reason not in REFUNDABLE:", "if False:"),
    ("rule 10: threshold edge, exactly 2000.00 escalates", "if amount > THRESHOLD_CENTS:", "if amount >= THRESHOLD_CENTS:"),
    ("rule 11: partial refunds reported as full", 'return _out("APPROVE", "APPROVE_PARTIAL", 11)', 'return _out("APPROVE", "APPROVE_FULL", 12)'),
    ("rule 12: full refund cites the wrong rule", 'return _out("APPROVE", "APPROVE_FULL", 12)', 'return _out("APPROVE", "APPROVE_FULL", 11)'),
]


def run_eval(tree):
    try:
        r = subprocess.run([sys.executable, "evaluate.py"], cwd=tree, capture_output=True, text=True, timeout=20,
                           env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return 1, "MISMATCH timeout"
    return r.returncode, r.stdout


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "PROOF.json"))
    return dst


def main():
    caught = 0
    base = os.environ.get("MUTANT_TMPDIR") or None
    ctx = (contextlib.nullcontext(tempfile.mkdtemp(dir=base)) if os.environ.get("MUTANT_KEEP") == "1"
           else tempfile.TemporaryDirectory(dir=base))
    with ctx as tmp:
        rc, _ = run_eval(fresh(tmp, "control"))
        if rc != 0:
            print("control FAIL: the unmodified copy does not pass evaluate.py")
            return 1
        print("control: unmodified copy passes evaluate.py")
        for i, (name, old, new) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i:02d}")
            src = (tree / "sop_agent.py").read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1")
                return 1
            (tree / "sop_agent.py").write_text(src.replace(old, new))
            rc, out = run_eval(tree)
            red = rc == 1 and "MISMATCH" in out
            caught += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants: caught {caught}/{len(MUTANTS)}")
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
