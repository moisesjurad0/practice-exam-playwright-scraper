# Decision log

Every architecture decision record in [`docs/adr`](../adr). Numbers are never reused; a superseded
record stays in place and says by what.

| # | Title | Status | Decision in one line |
| --- | --- | --- | --- |
| [0001](../adr/0001-hexagonal-architecture.md) | Hexagonal architecture in both packages | accepted | Each package has a core with no I/O and adapters that implement ports the core owns. |
| [0002](../adr/0002-uv-workspace-monorepo.md) | One repository, a uv workspace | accepted | One repo, one `uv.lock`, one `pyproject.toml` per package; Terraform under `infra/`. |
| [0003](../adr/0003-light-cqrs-in-the-api.md) | Light CQRS in the API | accepted; extended by 0013 | Separate write and read ports and handlers; one store behind both. |
| [0004](../adr/0004-keep-the-wire-contract-and-dynamodb-key-design.md) | Keep the wire contract and DynamoDB key design | accepted | Routes, response shapes, search quirks and the `id` + `answer_text` key stay as they were. |
| [0005](../adr/0005-site-adapter-port-in-the-bot.md) | A site port is the only thing that knows a site | accepted; its port, use case and registry note are overtaken by 0014 and 0015 | A port isolates everything site-specific; the shipped adapter drives an invented site. |
| [0006](../adr/0006-playwright-over-selenium.md) | Playwright, not Selenium | accepted | Use Playwright (sync API) with a `BrowserOptions` value shared by browser adapters. |
| [0007](../adr/0007-patterns-deliberately-not-used.md) | Patterns deliberately not used | **superseded in part by 0012** | A table of patterns left out; the DDD-aggregates row (and the domain-events half of the event row) no longer holds for the bot. |
| [0008](../adr/0008-invented-sample-site-and-data.md) | An invented sample site and data | accepted | Ship a small invented exam site so tests, demo and Docker work offline. |
| [0009](../adr/0009-ci-only-with-manual-inert-deploys.md) | CI only, with manual and inert deploys | accepted | CI never deploys; deploy workflows are manual and do nothing until configured. |
| [0010](../adr/0010-terraform-host-defaults-closed.md) | Terraform host: defaults closed | accepted | No ingress, no key, no remote backend unless the operator opts in. |
| [0011](../adr/0011-hcp-terraform-optional-remote-backend.md) | HCP Terraform as an optional remote backend | accepted | An example backend file and manual plan and apply workflows, all inert by default. |
| [0012](../adr/0012-tactical-ddd-where-the-learning-domain-holds-invariants.md) | Tactical DDD where the learning domain holds invariants | accepted; supersedes part of 0007 | Two aggregate roots, value objects, one returned event and a policy in the bot's domain; nothing more. |
| [0013](../adr/0013-explicit-command-and-query-sides-in-the-api.md) | Explicit command and query sides in the API | accepted; extends 0003 | `application/write` and `application/read` never import each other, enforced by import-linter. |
| [0014](../adr/0014-plugins-by-name-registry.md) | Plug points chosen by name through registries | accepted | Plain dict registries and `Settings`; no entry points, dynamic import or framework. |
| [0015](../adr/0015-learning-by-attempts-and-feedback.md) | Learning by attempts and feedback | accepted | Attempt loop until perfect; facts from feedback; save only changes; one bulk load per run. |
| [0016](../adr/0016-configurable-site-connector.md) | A configurable site connector | accepted | One Playwright adapter driven by a validated TOML file; the sample site is one configuration; the user is responsible for having permission; no stealth. |
