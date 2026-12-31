# 0014. Plug points chosen by name through registries

Status: accepted. Fulfils the condition set in [ADR-0005](0005-site-adapter-port-in-the-bot.md) ("add a registry when there is a second adapter").

## Context

The bot has three things that vary: the exam site, where answers are kept, and how answers are
chosen. Each already has a second implementation (simulated and real site; memory, file and HTTP
stores; knowledge-first and guess-only policies). A user should be able to swap any of them from
the command line or from settings, and an author of a new adapter should know exactly what to do.

## Decision

- `exam_bot/plugins.py` holds one registry per plug point: `SITES`, `STORES`, `STRATEGIES`
  and `GUESSERS`. Each is a plain dict from a name to a small factory that takes `Settings`.
- `Settings` is a frozen dataclass with the names (`site`, `store`, `strategy`, `guesser`) and the
  values the factories need (`site_url`, `site_config`, `api_url`, `store_path`, `seed`,
  `max_attempts`). `site="configured"` is the connector of ADR-0016; it needs `site_config`.
- `learn_exam_from(settings)` is the composition root of the bot: it builds the pieces by name and
  returns a ready `LearnExam`.
- An unknown name raises `ConfigError("unknown store 'x'; choose one of: ...")`, listing the
  valid names. A name whose required setting is missing says which one.
- Contract suites in `exam_bot/testing/contracts.py` define what every adapter must do. Adding an
  adapter is: write it, subclass the contract, add one line to the registry.
- The CLI offers the registry names as `choices`, so help and validation come from one source.

## Consequences

- Swapping is a configuration change: `--site simulated --store file --strategy guess-only`.
- The registry is the only file that imports every adapter, and it is above them in the layers
  contract `bot-layers`, so the core never sees it.
- A third party cannot add an adapter without editing the registry. That is accepted at this size.

## Alternatives considered

- **Entry points (`importlib.metadata`):** useful when plugins ship as separate packages. Here
  every adapter lives in the repository; entry points would add packaging indirection and a way
  for a missing install to fail at run time.
- **Dynamic import by dotted path:** runs code chosen by a string, and mistakes surface late.
- **A dependency-injection container or plugin framework:** one composition function with plain
  constructors does the job (see ADR-0007).
- **Constructing adapters directly in `cli.py`:** what the first bot did; it hid the choices
  from tests and from the API entry point.
