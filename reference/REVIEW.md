# project-file
write('REVIEW.md', r'''# Pull request review
Reviewer decision: pending

- Contract: `test_invalid_request` rejects `followups="0"` and `followups=0.5` with 422, so the strict whole-number contract holds. Evidence: https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49096643007
- Failure and repair: changing `score >= 0.5` to `score > 0.5` made `test_threshold_boundary` fail (red: https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49483716484). Restoring `>=` passed 13 tests, Ruff and mypy (repaired: https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49484592938).
- Feedback: reham977 noted that the threshold 0.5 was hard-coded. I moved it to a named constant `HIGH_PRIORITY_THRESHOLD` in `app/domain.py`, used it in `test_threshold_boundary`, and added an assertion that it stays 0.5 because the value is part of the project contract.
- Limit: the tests use fixed synthetic tickets, so they prove the contract and the threshold rule, not how well the model ranks real tickets.
''')
