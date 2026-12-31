# Context map

Two bounded contexts. Each has its own language ([glossary.md](glossary.md)), its own model and
its own package.

| Context | Package | Responsibility |
| --- | --- | --- |
| **Exam Taking and Learning** | `exam_bot` | Take attempts at an exam, learn from the grading, answer better next time |
| **Answer Catalogue** | `exam_api` | Keep and search answer records; no knowledge of attempts or scores |

```mermaid
flowchart LR
    subgraph up[Answer Catalogue: exam_api]
        pl[Published language<br/>JSON answer records]
    end
    subgraph down[Exam Taking and Learning: exam_bot]
        acl[adapters/http_store.py<br/>anti-corruption layer]
        domain[domain: Fact, ExamKnowledge]
    end
    pl -->|upstream: HTTP| acl
    acl --> domain
```

## The relationship

- **The API is upstream.** It defines a **published language**: one flat JSON record per answer
  option (`id`, `answer_text`, `exam_number`, `question_type`, `is_correct`, `last_modified`).
  The shape is kept stable on purpose ([ADR-0004](../adr/0004-keep-the-wire-contract-and-dynamodb-key-design.md)).
- **The bot is downstream.** It consumes that language and does not shape it.
- **An anti-corruption layer protects the bot's model.** `exam_bot/adapters/http_store.py` is the
  only place where a `Fact` becomes a record and a record becomes a `Fact`. The domain never sees a
  record, a route or an HTTP status.

## They share no code

The bot builds the JSON itself and the API validates it. Neither imports the other. This is a
test, not a promise: the import-linter contract `bot-and-api-are-separate-contexts` in
`.importlinter` forbids `exam_bot` from importing `exam_api`, and
`tests/architecture/test_dependency_rule.py::test_the_repository_obeys_its_contracts` runs it.
The end-to-end store contract (`tests/e2e/test_http_answer_store_contract.py`) is what keeps the
two languages in step.

## What is not a context

- **Terraform and SAM** (`infra/`) provision and deploy. They hold no model and no language.
- **The sample site** is a test double for the outside world, not a context ([ADR-0008](../adr/0008-invented-sample-site-and-data.md)).
- **CI workflows** only check the code ([ADR-0009](../adr/0009-ci-only-with-manual-inert-deploys.md)).
