---
name: frontend
description: Rules for building or changing UI in this project. Use for any page, component or styling work.
---
1. Reuse the project's existing components, tokens and spacing before adding new ones.
2. For design quality use the Impeccable plugin: `/impeccable shape` before a new screen, `/impeccable audit` and `/impeccable polish` after.
3. Handle empty, loading, error and long-content states.
4. Label inputs, keep keyboard focus visible, check contrast.
5. Open the page with Playwright at 375px and 1280px wide, click through the change, and check the console for errors. Reading the code does not count as testing it.
