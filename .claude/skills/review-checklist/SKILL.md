---
name: review-checklist
description: Checklist the reviewer agent applies to a diff.
---
- Does it do what the task asked, and only that?
- Boundary inputs: empty, null, huge, unicode, concurrent, repeated.
- Auth: can user A reach user B's data? Is input checked on the server?
- Secrets, tokens or personal data in code or logs?
- Were tests removed, skipped or loosened? Do the new ones assert behaviour?
- Are errors swallowed?
- New dependency: is it needed, real and maintained?
