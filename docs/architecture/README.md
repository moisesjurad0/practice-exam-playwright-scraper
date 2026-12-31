# Architecture

How the system is put together, in views from the outside in. The project is a practice
exercise around an invented exam site: a bot takes attempts at a practice exam, learns from the
grading, and keeps what it learned in a small Questions API.

| Document | What it answers |
| --- | --- |
| [context-map.md](context-map.md) | Which bounded contexts exist and how they relate |
| [glossary.md](glossary.md) | The words the code uses, per context |
| [tactical-ddd.md](tactical-ddd.md) | Which aggregates, value objects and policies exist, and the invariant each protects |
| [plugging.md](plugging.md) | The three plug points, how to add an adapter, how to swap one from the CLI |
| [traceability.md](traceability.md) | Spec, behaviour, test; and the gaps |
| [decision-log.md](decision-log.md) | Every ADR in one table |
| [case-study.md](case-study.md) | Problem, decisions and measured result, in one page |
| [terraform-provisioning-evidence.md](terraform-provisioning-evidence.md) | Evidence for the Terraform example |

## 1. System context

```mermaid
flowchart LR
    dev([Developer]) -->|exam-bot run / serve| bot[exam-bot]
    bot -->|drives a browser| site[Sample exam site<br/>invented, served locally]
    bot -->|HTTP JSON| api[Questions API]
    api -->|stores answer records| db[(Answer storage<br/>memory or DynamoDB)]
```

The sample site is part of this repository (ADR-0008). No real exam site is involved.

## 2. Containers

```mermaid
flowchart TB
    subgraph repo[Repository: uv workspace]
        subgraph botpkg[packages/bot: exam_bot]
            cli[CLI exam-bot]
            botapi[Bot API<br/>GET /ok, POST /run/exam]
            core[Learning core<br/>domain + application]
            adapters[Adapters<br/>sites and stores]
            sample[Sample site<br/>static pages + local server]
        end
        subgraph apipkg[packages/api: exam_api]
            http[HTTP API<br/>FastAPI]
            apicore[Handlers<br/>commands and queries]
            stores[Stores<br/>memory, DynamoDB]
        end
        infra[infra: Terraform and SAM<br/>deployment only]
    end
    cli --> core
    botapi --> core
    core --> adapters
    adapters -->|browser| sample
    adapters -->|HTTP| http
    http --> apicore --> stores
    infra -.provisions.-> apipkg
```

The two packages share no code. They meet over HTTP, and an import-linter contract keeps it so
([context-map.md](context-map.md)). Terraform and SAM only deploy; they are not a context.

## 3. Components of the bot

```mermaid
flowchart TB
    cli[cli.py] --> plugins[plugins.py<br/>registries + Settings]
    plugins --> learn
    subgraph app[application]
        learn[LearnExam] --> play[PlayAttempt]
        ports[[ports: ExamSite, AttemptSession, AnswerStore]]
    end
    subgraph dom[domain]
        attempt[Attempt<br/>aggregate root]
        know[ExamKnowledge<br/>aggregate root]
        policy[AnsweringPolicy<br/>KnowledgeFirst, GuessOnly]
        guesser[Guesser<br/>FirstOption, SeededRandom]
        values[ExamNumber, ExamQuestion,<br/>Selection, Verdict, Fact, Score]
        event[AttemptGraded]
    end
    play --> policy
    policy --> guesser
    play --> attempt
    attempt --> event
    learn --> know
    learn --> ports
    subgraph ad[adapters]
        sim[SimulatedSite]
        sas[ConfiguredSiteAdapter<br/>Playwright + site file]
        mem[InMemoryAnswerStore]
        file[JsonFileAnswerStore]
        httpstore[HttpAnswerStore<br/>anti-corruption layer]
    end
    ad -.implement.-> ports
    testing[testing/contracts.py<br/>contract suites] -.check.-> ad
```

Layers (`bot-layers`): `cli` > `plugins` > `adapters | api | testing` > `application` > `domain`.

## 4. Components of the API

```mermaid
flowchart TB
    entry[entrypoints<br/>local.py, lambda_handler.py] --> comp[composition.py]
    comp --> routes
    subgraph adp[adapters]
        routes[http: routes, schemas, app]
        dyn[dynamodb.py]
        memst[memory.py]
    end
    routes --> cmd
    routes --> qry
    subgraph application
        cmd[write: commands + CommandHandlers<br/>port AnswerWriter]
        qry[read: queries + QueryHandlers<br/>port AnswerReader]
    end
    cmd --> rec
    qry --> rec
    rec[domain: AnswerRecord, AnswerCriteria, matches]
    dyn -.implements.-> cmd
    dyn -.implements.-> qry
    memst -.implements.-> cmd
    memst -.implements.-> qry
```

Layers (`api-layers`): `entrypoints` > `composition` > `adapters` > `application` > `domain`. The
write and read sides never import each other (`api-write-and-read-are-independent`).

## 5. One learning run

Sample exam 1, deterministic first-option guesser, memory store.

```mermaid
sequenceDiagram
    participant L as LearnExam
    participant S as AnswerStore
    participant K as ExamKnowledge
    participant P as PlayAttempt
    participant Site as ExamSite
    participant A as Attempt
    L->>S: load(exam)
    S-->>L: ExamKnowledge (empty on the first run)
    Note over L,A: Attempt 1
    L->>P: play(exam, 1, knowledge)
    loop each question
        P->>Site: next_question()
        Site-->>P: ExamQuestion
        P->>P: policy.choose (guess, nothing known)
        P->>Site: answer(Selection)
    end
    P->>Site: grade()
    Site-->>P: feedback (verdict per selected option)
    P->>A: answer(question, selection) for each
    P->>A: grade(feedback)
    A-->>P: AttemptGraded (score 2/5, facts)
    P-->>L: AttemptGraded
    L->>K: learn(facts)
    K-->>L: only the changes
    L->>S: save(exam, changes)
    Note over L,A: Attempt 2
    L->>P: play(exam, 2, knowledge)
    P->>P: KnowledgeFirst uses known facts, guesses only the rest
    P-->>L: AttemptGraded (score 5/5)
    L->>K: learn(facts)
    K-->>L: only the new changes
    L->>S: save(exam, changes)
    Note over L: score is perfect: stop, report mastered
```

On a later run the store already holds the facts, so attempt 1 is already perfect, `learn` returns
nothing and `save` is not called.
