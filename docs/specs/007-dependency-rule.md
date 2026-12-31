# Spec 007: The dependency rule of the API

What the architecture test guarantees about `exam_api`. See
[ADR-0013](../adr/0013-explicit-command-and-query-sides-in-the-api.md). Tests live in
`tests/architecture/test_dependency_rule.py`; the contracts live in `.importlinter`.

| # | Behaviour | Test |
|---|---|---|
| 1 | **Given** the repository as committed **When** import-linter runs the contracts **Then** every contract is kept | `test_the_repository_obeys_its_contracts` |
| 2 | **Given** a clean package **When** `domain` imports an adapter **Then** the run fails and names `api-layers` | `test_a_forbidden_import_breaks_the_build[domain-imports-an-adapter]` |
| 3 | **Given** a clean package **When** the write side imports the read side **Then** the run fails and names `api-write-and-read-are-independent` | `test_a_forbidden_import_breaks_the_build[write-side-imports-read-side]` |
| 4 | **Given** a clean package **When** `domain` imports boto3 **Then** the run fails and names `api-core-has-no-frameworks` | `test_a_forbidden_import_breaks_the_build[domain-imports-boto3]` |
| 5 | **Given** a clean package **When** `application` imports FastAPI **Then** the run fails and names `api-core-has-no-frameworks` | `test_a_forbidden_import_breaks_the_build[application-imports-fastapi]` |
| 6 | **Given** each scratch package above **Then** it passes before the violation is added, so the failure is caused by that import alone | same test, first assertion |

## Not done

The bot package has its own `bot-*` contracts (layers, independent adapters, no frameworks in the core, no import of the API's code), proved to bite by `test_a_forbidden_import_in_the_bot_breaks_the_build`. `exam_api.config` sits outside the layers contract: it
imports nothing from the package.
