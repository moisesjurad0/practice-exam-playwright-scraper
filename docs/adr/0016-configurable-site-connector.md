# 0016. A configurable site connector: the site is described in a file, not in code

Status: accepted. Builds on [ADR-0005](0005-site-adapter-port-in-the-bot.md) (the `ExamSite` port),
[ADR-0008](0008-invented-sample-site-and-data.md) (an invented sample site) and
[ADR-0014](0014-plugins-by-name-registry.md) (adapters chosen by name).

## Context

Until now a second browser site meant a second Python adapter: its address, selectors and
navigation written as code. That is the right unit for a one-off, but the part that varies between
practice-exam sites is small and regular: where the exam opens, which clicks start it, where the
question and its options are, which button moves on, how the results page marks each option. The
original bot of this project walked a real exam site with all of that hard-coded; the site's
content and terms are not ours to ship, so none of it may enter this repository.

## Decision

- `exam_bot.adapters.configured_site.ConfiguredSiteAdapter` is **the** Playwright adapter. It knows
  how a practice exam is taken and nothing about any site: every address, selector and option comes
  from a `SiteConfig`.
- The configuration is a TOML file read by `exam_bot.adapters.site_config` (`tomllib`, standard
  library; no new dependency). It is validated before any browser starts: a missing key, a key
  that is not known (a typo), a wrong type, a placeholder other than `{base_url}` and `{exam}`, or
  an address that is not `http` or `https` stops the run with the dotted path of the key.
- It is registered by name: `--site configured --site-config PATH` (`Settings.site_config`).
- The invented sample site is **one configuration** of the same connector
  (`sample_site/site.toml`). `--site sample` keeps working exactly as before; the old
  `SampleSiteAdapter` class is gone and `exam_bot.sample.sample_site_adapter` builds the connector
  for it.
- The navigation it covers: open the exam address; optional start steps (a list of clicks);
  per question, read the text, the options and the kind (one answer, several, true or false; from
  an attribute or from the input type); select the chosen options; click next, or a separate
  finish button, or confirm a finish dialog; wait for the results; read the feedback entry by
  entry (a verdict per selected option, and whether the question was right).
- A selector that matches nothing is a `SiteError` that names the configuration key, the selector,
  the timeout and the page; an invalid file is a `SiteConfigError` that names the file and the key.
- **The owner of the configuration is responsible for having permission.** The file must say
  `permission_confirmed = true` under `[site]`, and the documentation says why: this project does
  not decide whether a site allows automation, and the sites that do not are not to be configured.
- **No stealth.** The connector has no user-agent rotation, proxies, fingerprint changes, CAPTCHA
  handling, login handling or request pacing designed to avoid detection. It is a visible,
  ordinary browser. A site that blocks it is a site that does not want it.
- **Only the invented site is configured here.** The repository ships one example configuration,
  for the sample site, and the tests run only against the sample site served on 127.0.0.1. A
  configuration for any real site stays outside the repository (`site-configs/` is git-ignored as a
  guard).

## Consequences

- Supporting a site with this navigation shape is a file, not a class; the same
  `ExamSiteContract` suite proves the connector, under three configurations that exercise start
  screens, a finish confirmation, a separate finish button, the kind read from the input type and
  other option selectors.
- One adapter module less: the independence contract of the adapters now lists
  `configured_site` instead of `sample_site`. `exam_bot.sample` sits outside the adapters, so the
  sample is a use of the connector, not a second adapter that imports it.
- The configuration vocabulary is a contract. It is small on purpose; what it cannot say (a login,
  a site that grades after each question, answers that need typing) needs a hand-written adapter.
- The sample site gained an optional `?flow=guided` mode (two start screens, a finish
  confirmation) so the tests can exercise those steps without any real site.
- The text of a question must be the same on the question page and on the results page, after the
  same clean-up (spaces and non-breaking spaces collapsed, configured prefixes removed), because
  what the bot learns is keyed by that text.

## Alternatives considered

- **One Python adapter per site:** still possible and still the answer for a site this shape
  cannot describe. It makes every new site a code change that also has to carry its own tests.
- **YAML or JSON:** YAML needs a dependency; JSON has no comments, and this file is mostly
  explanation. TOML is in the standard library and reads well.
- **A model validator (pydantic) for the file:** the bot's core avoids it and the rules are a
  dozen keys; a small reader gives messages with the dotted key path without a new dependency.
- **A crawler that finds the selectors by itself, or a model that drives the page:** not
  deterministic, hard to test and impossible to review. A configuration is reviewable text.
- **Ship configurations for real sites as examples:** no. Their names, addresses, selectors and
  content belong to someone else and may be covered by terms against scraping.
