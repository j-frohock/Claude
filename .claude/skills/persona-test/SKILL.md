---
name: persona-test
description: Test a running app as several different customers at once, each in its own real browser, and report where and why they gave up. Use before showing a product to real people.
argument-hint: <url>
---
1. Get the app running locally or on staging. Never point this at production without the user's explicit yes: personas submit forms.
2. Check `personas/*.md` fits the product. Each file is one customer: who they are, their goal, how they behave. Write 3-6 that differ in knowledge and patience, including one on a phone and one who is sceptical.
3. Run `python3 omega/omega.py personas --url $ARGUMENTS`. Each persona is a separate Haiku process with its own isolated browser.
4. Read `omega/runs/personas-*/report.md`. Reproduce every blocker yourself with Playwright before calling it a bug; personas can be wrong.
5. Fix what is confirmed and re-run the same personas.

These are simulated users. They find broken flows and confusing copy; they do not prove that anyone wants the product.
