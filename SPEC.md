# Spec

Goal: a harness that scores an agent applying a written procedure against golden answers, with a reason code per failure class and a review queue.

## Commands

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | the golden run matches the expected summary; `make test` runs it in a scratch copy because it rewrites PROOF.json |
| tests | `make test` | the steps in the Makefile test target pass; it prints `need: pip install pytest` and exits 1 when pytest is missing |
| mutants | `make mutants` | exit 1 if any mutant survives or if fewer than 3 are defined |
| regen | `make regen` | nothing is generated, a cold clone stays clean |
| check | `make check` | every tracked python file compiles and SPEC.md exists |

Limits: see the README.
