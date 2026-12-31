# 0006. Playwright, not Selenium, for the browser adapter

Status: accepted

## Context

The first bot used Selenium with a driver binary checked into the repository, then Playwright. The
driver binary tied the repository to one operating system and one browser version.

## Decision

Use Playwright (sync API). It installs and pins its browser (`playwright install chromium`), waits
for elements by default, and can use an installed Chrome (`EXAM_BOT_BROWSER_CHANNEL=chrome`).
The browser settings sit in one small `BrowserOptions` value shared by every browser adapter.

## Consequences

- No driver binary in the repository.
- Tests marked `browser` need Chromium or Chrome; they are the only slow tests and run in their
  own CI job. The rest of the suite (`-m "not browser"`) needs no browser.
- The Docker image has to install Chromium and its system libraries; that image has not been
  built on the author's machine.

## Alternatives considered

- **Selenium:** works, and its Grid is useful at scale; not needed here.
- **Parsing static HTML with an HTML parser:** simpler and faster, but the sample site is an
  interactive exam (it reveals the answers after a click), so a browser is the honest tool.
- **Pyppeteer / raw CDP:** less maintained or lower level.
