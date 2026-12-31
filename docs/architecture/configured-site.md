# The configured site

`--site configured --site-config site.toml` drives a practice-exam site in a real browser from a
file. The connector (`exam_bot/adapters/configured_site.py`) knows how an exam is taken; the file
says where everything is. Decision: [ADR-0016](../adr/0016-configurable-site-connector.md).
Behaviour: [spec 009](../specs/009-configurable-site-connector.md).

> **You are responsible for having permission.** This project cannot tell whether a site allows
> automated access, and it ships no configuration for any real site. Many sites forbid it in their
> terms. Configure only a site whose owner or terms allow it, keep the file outside the repository
> (`site-configs/` is git-ignored), and do not run it faster or more often than a person could.
> The file must say `permission_confirmed = true` so that this is a decision you made, not a
> default. There is nothing here that hides the bot, rotates addresses or works around a block,
> and there will not be.

## The walk

```mermaid
flowchart TD
    A["open site.exam_url"] --> B{"site.not_found visible?"}
    B -- yes --> X["ExamNotFoundError"]
    B -- no --> C["click start.steps, in order"]
    C --> D{"results.ready visible?"}
    D -- yes --> J["read feedback.*"]
    D -- no --> E["read questions.text, options, kind"]
    E --> F["select the chosen options"]
    F --> G{"navigation.finish visible?"}
    G -- yes --> H["click finish"]
    G -- no --> I["click navigation.next"]
    H --> K["wait: next question, confirmation or results"]
    I --> K
    K -- "confirmation visible" --> L["click navigation.finish_confirm"] --> D
    K -- "next question" --> D
```

## Try it on the sample site

```bash
EXAM_BOT_BROWSER_CHANNEL=chrome uv run exam-bot run --exam 1 --serve-sample \
  --site configured --site-config packages/bot/src/exam_bot/sample_site/site.toml
```

The example file is [`site.toml`](../../packages/bot/src/exam_bot/sample_site/site.toml). It describes
the invented sample site; `--site sample` uses the same file.

## Keys

Every selector is a Playwright selector (CSS, or Playwright's text and role selectors). A key that
is not in this table is refused, so a typo cannot be silently ignored. `*` marks a required key.

| Key | Meaning |
| --- | --- |
| `site.permission_confirmed` `*` | Must be `true`. See the note above. |
| `site.exam_url` `*` | Address template. `{exam}` is required (the exam number); `{base_url}` is replaced by `--site-url` / `--serve-sample` or `site.base_url`. Only `http` and `https` addresses are opened. |
| `site.base_url` | Used when `--site-url` is not given. |
| `site.name` | A label for messages. |
| `site.timeout_ms` | How long to wait for anything (default 10000). |
| `site.not_found` | Selector that is visible when the site has no such exam. |
| `site.viewport` | `[width, height]`; default is the browser's. |
| `start.steps` | Selectors clicked in order before the first question (a start button, then a confirmation, and so on). |
| `text.strip_prefixes` | Fixed prefixes removed from question texts, on the question page and on the results page alike. |
| `questions.text` `*` | The question text. |
| `questions.option` `*` | One match per option. |
| `questions.option_text` | Inside an option, where its text is. Default: the option element. |
| `questions.option_control` | Inside an option, what to tick (`check()`). Default: click the option element. |
| `questions.kind.source` | `attribute` (default) or `input`. |
| `questions.kind.selector`, `.attribute` | With `attribute`: where to read the kind from. Both required. |
| `questions.kind.values` | With `attribute`: a table mapping the site's value to `RADIO`, `CHECK` or `RADIO_BOOL`. A value without a mapping is used as it is. |
| `questions.kind.boolean_options` | With `input`: the two option texts that make a radio question true or false. |
| `navigation.next` `*` | The button that moves to the next question. |
| `navigation.finish` | A separate button for the last question. When it is visible it is clicked instead of `next`. |
| `navigation.finish_confirm` | A confirmation clicked when it appears after finishing. |
| `results.ready` `*` | Visible when the results page is shown. |
| `feedback.entry` `*` | One match per question on the results page. |
| `feedback.question` `*` | Inside an entry: the question text. |
| `feedback.option` `*` | Inside an entry: one match per option line. |
| `feedback.option_text` `*` | Inside an option line: its text. |
| `feedback.option_correct` `*`, `feedback.option_wrong` `*` | CSS selectors that match the option line itself or something inside it when the site marks that option right or wrong. A line with neither is an option that was not selected and is ignored. |
| `feedback.entry_correct` `*` | The same, for the whole question. |

## When something is wrong

| What | What you see |
| --- | --- |
| The file cannot be read, is not TOML, lacks a key, has a key it does not know, or a value of the wrong type | `error: <file>: <dotted.key>: <what is wrong>` and exit code 2 |
| `--site configured` without `--site-config` | `the configured site needs --site-config` and exit code 2 |
| A selector matches nothing within `site.timeout_ms` | `error: questions.text: '#x' matched nothing usable within 10000 ms (page: ...)` and exit code 1 |
| The site has no such exam (`site.not_found` is visible) | `ExamNotFoundError: the site has no exam N` |
| The page does not change after `navigation.next` | `error: navigation.next: the page did not change within ...` and exit code 1 |

## What it does not do

It does not log in, solve CAPTCHAs, type free-text answers, handle exams that grade after every
question, or open more than one page at a time. A site that needs any of that needs a hand-written
`ExamSite` adapter ([plugging](plugging.md)), and the same warning about permission applies to it.
The question text is what the bot learns by, so the question page and the results page must show
the same text after the clean-up the connector applies (spaces collapsed, prefixes removed).
