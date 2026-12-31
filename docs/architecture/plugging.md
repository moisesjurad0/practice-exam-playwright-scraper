# Plugging

Three things vary in the bot: the exam site, the place answers are kept, and how answers are
chosen. Each is a **plug point**, chosen **by name** at run time. Decision:
[ADR-0014](../adr/0014-plugins-by-name-registry.md). Behaviour: [spec 008](../specs/008-plug-points.md).

| Plug point | Port or protocol | Adapters (registry name) | Registry |
| --- | --- | --- | --- |
| Site | `ExamSite` | `SimulatedSite` (`simulated`), `ConfiguredSiteAdapter` (`sample`: the shipped sample file; `configured`: your file) | `SITES` |
| Store | `AnswerStore` | `InMemoryAnswerStore` (`memory`), `JsonFileAnswerStore` (`file`), `HttpAnswerStore` (`http`) | `STORES` |
| Policy | `AnsweringPolicy` | `KnowledgeFirst` (`learning`), `GuessOnly` (`guess-only`) | `STRATEGIES` |
| Guesser (of a policy) | `Guesser` | `FirstOptionGuesser` (`first`), `SeededRandomGuesser` (`random`) | `GUESSERS` |

The registries are plain dicts in `exam_bot/plugins.py`. Each maps a name to a small factory that
receives `Settings`. `learn_exam_from(settings)` builds the pieces and returns a `LearnExam`.

## Two adapters for each point

A plug point with one adapter is only a promise. Each has a second one, trivial on purpose:

| Point | Heavy adapter | Trivial adapter |
| --- | --- | --- |
| Site | `ConfiguredSiteAdapter`: Playwright drives a site described by a TOML file | `SimulatedSite`: plain Python, no browser, no network |
| Store | `HttpAnswerStore`: talks to the Questions API | `InMemoryAnswerStore`, `JsonFileAnswerStore` |
| Policy | `KnowledgeFirst`: learns | `GuessOnly`: never learns |

## Contract suites

`exam_bot/testing/contracts.py` has one suite per plug point: `ExamSiteContract`,
`AnswerStoreContract`, `AnsweringPolicyContract`. They use plain asserts and import no pytest.

## A site without code: the configured connector

For a practice-exam site of the usual shape you do not write an adapter: you write a TOML file and
run `--site configured --site-config site.toml`. The connector validates the file before any
browser starts and names the key of any mistake. The keys, the walk it performs and what it cannot
do are in [configured-site.md](configured-site.md) ([ADR-0016](../adr/0016-configurable-site-connector.md),
[spec 009](../specs/009-configurable-site-connector.md)). The invented sample site is the shipped
example (`sample_site/site.toml`). **You are responsible for having permission to automate any
site you configure.** Keep such files out of the repository (`site-configs/` is git-ignored).

A site that does not fit that shape still needs an adapter:

## How to add an adapter

1. Write the adapter against the port, for example an `AnswerStore` with `load` and `save`.
2. Subclass the contract in a test file and override the hook:

   ```python
   from exam_bot.testing.contracts import AnswerStoreContract


   class TestMyStore(AnswerStoreContract):
       def make_store(self):
           return MyStore(...)
   ```

   The hooks are `make_site` (returns a site and the number of an exam with at least two
   questions), `make_store` and `make_policy`.
3. Add one line to the registry in `exam_bot/plugins.py`, for example `"mine": _my_store` in `STORES`.
   If the factory needs a new setting, add it to `Settings` and raise `ConfigError` when it is missing.

The CLI takes its `choices` from the registries, so the new name is available at once. A contract
that cannot fail proves nothing, so one test feeds the store contract a broken store and expects
it to fail (`test_contracts_bite.py`).

## Swapping from the CLI

```bash
uv run exam-bot run --exam 1 --site simulated --store file --store-path answers.json --strategy guess-only
```

This runs against the in-process site, keeps answers in a JSON file and does not learn. Change
`--strategy` to `learning` and the same command learns; run it twice and the second run is perfect
at once. An unknown name is refused and the valid ones are listed.

Other options: `--guesser random --seed 3`, `--attempts 3`, `--store http --api-url <url>` (the API
key comes from `QUESTIONS_API_KEY`), `--site sample --serve-sample` for the browser,
`--site configured --site-config site.toml` for a site described by a file.

## Why not entry points

Every adapter lives in this repository, so a dict is enough. Entry points, dynamic import and a
plugin framework would let third parties add adapters without editing `plugins.py`, at the price
of packaging indirection and failures that appear at run time.
