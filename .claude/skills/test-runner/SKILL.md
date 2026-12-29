---
name: test-runner
description: How to run and judge this project's checks. Use whenever verifying a change.
---
1. Run the narrowest relevant test first, then `bash omega/gate.sh`, which is the definition of green.
2. Quote real output. "Should pass" is a fail.
3. For a bug fix, confirm the new test fails without the fix.
4. Rerun a flaky failure once; if it changes, record it in `docs/issues.md` rather than ignoring it.
5. Never skip, delete or loosen a test to get green.
