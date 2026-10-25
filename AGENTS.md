Purpose: scores a scripted rule agent against golden answers for a written refund SOP, with a reason code per failure class, a human-review queue and a reviewer-minutes model. No language model is involved.
Verify: `bash run.sh`. Pass condition: exit code 0 and the final line `mutants: caught 16/16`.
Scope: synthetic data, offline, standard library only. It proves the scoring plumbing, not that any model would score the same.
