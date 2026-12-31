# 0005. A `SiteAdapter` port is the only thing that knows a site

Status: accepted

## Context

A bot that walks an exam site has a part that changes per site (page structure, navigation) and a
part that does not (what a question is, how records are saved, how a run is started and guarded).

## Decision

`exam_bot.application.ports.ExamSite` (originally `SiteAdapter.collect`; since the learning use case
it opens an attempt session, see ADR-0015) is the only thing that knows a site. The use case
`LearnExam`, the stores and the bot's HTTP API depend on that protocol and on nothing site-specific.
The adapter shipped in this repository, `ConfiguredSiteAdapter` (originally `SampleSiteAdapter`;
see ADR-0016), drives a site in a real browser from a configuration file; the one configured here
is an **invented** sample site.

The adapter owns its browser. The port yields questions one at a time, so a long exam can be
saved or interrupted without loading everything.

## Consequences

- Testing the use case needs no browser: a fake adapter is a ten-line class.
- Supporting another site means one new class, or, for a site of the usual shape, one
  configuration file for the configured connector (ADR-0016). Choosing between adapters is a
  registry by name (ADR-0014).
- Only sites whose terms allow automated access should get an adapter. This repository ships none
  for any real site and no real exam content.

## Alternatives considered

- **Plugin registry / entry points:** more machinery than one adapter justifies. Add it when there
  is a second adapter.
- **One big scraper class with site conditionals:** the thing this replaces.
- **A port per page (login, list, question):** too fine; the unit that varies is "walk the exam".
