# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `tools/verify.py` runs the repository gates locally before a push (ruff, mypy, import-linter, size limits, tests coverage, JS lint, types and build, commit names, plus optional dependency for audit your code and CodeQL scan), so contributors do not discover a red CI afterwards.
- The whole wishlist is read in one request (`dynamicstore/userdata`) instead of scrolling the page for tens of seconds. Only the app ids leave the page; the games carry no title and are matched through their English name (fetched in batches). When the request fails or returns nothing, the scroll scan is used as before. The log shows `wishlist: N games from userdata`.
- `tools/check_constants.py` rejects any numeric literal other than -1, 0 and 1 that is not named by an UPPERCASE constant; it runs in `tools/verify.py` and as a pre-commit hook and a CI step. Biome's `noMagicNumbers` rule enforces the same on the TypeScript sources and `common.js`.
- `tools/translate.py` and the `i18n` workflow generate the 28 non-English locales with Google Cloud Translation (`python -m tools.translate`). Only new or changed texts are sent; the result is kept on the orphan `i18n` branch, which also serves as the cache. Placeholders and brand names are protected, a translation that loses a placeholder is rejected.

### Changed

- The 28 generated locales are no longer committed: `main` keeps `english.json` only, `python -m tools.package` takes the others from the `i18n` branch (`--locales DIR`) and refuses to build the archive when a language is missing, as the release workflow does. `python -m tools.fetch_locales` brings them into a working tree for local runs; a missing language falls back to English.
- One store for every text: `py_modules/decky_ig/assets/locales/<language>.json` (sections `qam` and `page`) replaces the 29 QAM files bundled in the frontend and the hand-written table of `locales.js`. The backend reads it, fills any missing text from English, serves the QAM texts through a new `get_messages` call and injects the page texts into the scripts; the frontend only bundles the English file as a fallback. Language names are now a complete `SteamLanguage` enumeration with a unique page tag per language.
- `pip-audit` is now a development dependency (hashed lock regenerated, no existing version changed): every contributor can run `python tools/verify.py --audit` after `tools/setup_dev.sh`, and the weekly audit workflow installs it from the same lock.
- Every remaining magic number is now a named constant (Python, injected JavaScript and settings). The cache and retry delays that were duplicated across services live in `application/policies.py`.

### Fixed

- The store page the plugin returns to after connecting an Instant Gaming account is now recognised by its exact host (`store.steampowered.com` over HTTPS) instead of by the start of its address, which a look-alike host such as `store.steampowered.com.example` would also match (CodeQL `js/incomplete-url-substring-sanitization`).
- `certifi` is imported through `importlib` so that its absence is handled without assigning `None` to a module, which `mypy --strict` rejects with typed `certifi` releases.

## [1.3.1] - 2026-12-24

### Added

- An "Unavailable" badge on wishlist games that have no Instant Gaming offer, so now a missing price is never mistaken for a failed scan.
- Enable CodeQL code scanning runs on every push to the default branch.
- New ruleset has been added about code coverage at 90%, all PR under this minimum 'll be automatically rejected.

### Changed

- Currencies, Steam languages and Instant Gaming site languages are now enumerations (`Currency`, `SteamLanguage`, `SiteLanguage`) instead of loose strings. No change of behaviour.
- Countries known by the currency table are an enumeration; a country outside the table no longer appears in the market, its currency is still probed on Steam.
- Commit types: feature replaces feat in the commit message check, and commits pushed to main are checked as well as pull requests.

### Fixed

- Games without an Instant Gaming offer are no longer stuck as "unavailable" after an update: those results are forgotten once when a new plugin release is installed, so improved title matching applies immediately. They are otherwise remembered for at least 24 hours, so a game that isn't on Instant Gaming catalog isn't searched again on every scan.
- Wishlist games whose Steam title uses roman numerals (or the reverse) are matched against Instant Gaming catalog again: after the exact title and its edition-less form, the title is retried with numerals rewritten. A lone I, V or X only counts as a numeral at the end of a title. Titles are also retried without the word "and" (`Heroes of Might and Magic` is `Heroes of Might Magic` on Instant Gaming) and also with a VR suffix (`Half-Life: Alyx` is `Half-Life: Alyx VR`).

## [1.3.0] - 2026-12-20

### Fixed

- The market read (`market: Market(…)`) was only logged when it differed from the French default, so a French player saw nothing. It is now logged on its first successful read, and a failed read is logged (`market: not readable`).
- The market read never completed because the CEF client did not wait for the promise returned by injected scripts (`awaitPromise`).
- The QAM title is aligned like the other plugins (`staticClasses.Title`).
- A currency change (Instant Gaming account or Steam country) now empties the quotes shown on the wishlist, so the next scan prices every game in the new currency instead of keeping the old amounts until their TTL elapsed.

### Added

- English names of wishlist games are fetched in batches of up to 50 through the Steam store browse service, once per scan, instead of one `appdetails` request per unmatched title (1.5 s each). A failing batch is logged (`names: batch failed`) and the per-game lookup remains the fallback; both share one request cadence and one circuit breaker.
- The plugin reads the player's Steam country and interface language (one same-origin `/account/` request from the store page; only those two values are kept) and works out the currency: a table of measured countries first, then a one-off Steam `appdetails` probe for the others, dollars when Instant Gaming does not support the currency. The result is logged once (`market: Market(language=…, country=…, currency=…)`) and refreshed every ten minutes; it changes no displayed price yet.
- Prices are shown in the player's currency. The page's own price and currency (`priceCurrency`) are converted with the exchange rates the page carries (`window.currencies`), and the quote cache is keyed by game and currency (SQLite migration 4 keeps the existing euro quotes). When Instant Gaming does not know the player's currency, the price stays in the currency the page used, labelled as such. Amounts are written `$12.34`, `£12.34`, `12,34€` or `12,34 PLN`.
- Instant Gaming pages are fetched in the player's Steam language (`/fr/`, `/en/`, `/de/`, `/es/`, `/it/`, `/pt/`, `/br/`, `/da/`, `/nl/`, `/pl/`), `/en/` when the language is unsupported or the market is not yet known. Price and stock do not depend on the language (checked on six products in four languages).
- The currency chosen in the player's Instant Gaming account takes priority over the one derived from the Steam country. The plugin only reads it: a QAM button ("Connect Instant Gaming", then "Instant Gaming account settings" once connected) opens the account settings in the Steam browser, where the player signs in or changes the currency. The settings page is read from that tab and only the three-letter currency code is kept (no cookie, no personal data). As soon as the currency is read after signing in or changes, the plugin leaves the page (back to the page the player was on, store pages included; the library when unknown) and reopens the QAM, which shows the up-to-date currency. Without a connected account nothing changes. A blue notice above the button explains that signing in is optional but makes stock, prices and currency detection more accurate; it can be dismissed and comes back only after an update (`notice_version` in the settings). The currency is logged on change (`market: account currency XXX`) and refreshed every ten minutes (every 30 seconds while no account is found).

### Changed

- When the market cannot be read, the plugin falls back to English pages and US dollars (`DEFAULT_LANGUAGE`, `DEFAULT_CURRENCY`). The market is now mandatory in the code: no hidden euro or French default remains in `Money`, `CacheEntry`, `QuoteStore.get`, `QuoteBuilder` and the providers.

### Removed

- Unused npm dependencies `react-icons` and `@types/react-dom`; the `Backend` type is no longer exported.

## [1.2.2] - 2026-12-08

### Fixed

- The wishlist scan found no game, and so no Instant Gaming badge, unless the wishlist was sorted by "Custom order": rows were recognised by the drag-and-drop attributes that Steam only adds in that order. A row is now recognised by its own links (the smallest block holding the title link and another link to the same `/app/<id>`), so every sort order works. Rows that still carry the drag-and-drop attributes keep being read from them.
- The scroll container, the detection of rows that already carry a badge and the price-block dump use the same row detection.

### Added

- The `commits` workflow also checks the pull request title, which a squash merge uses as the commit message.
- Tests run the injected scripts against the real wishlist row without its drag-and-drop attributes (extraction, badge mount, no double count of the image, title and price links).

## [1.2.1] - 2026-12-04

### Added
- Commits must be named `type/scope: Subject` (`commit-msg` hook and `commits` workflow on pull requests); Dependabot commits follow the same format. Version bumps and merge commits are exempt.

### Changed
- Conventional Commits check replaced by the `type/scope: Subject` rule.
- `Money` value object (amount + currency, stored with a migration) replaces raw cents; contract tests run every storage adapter against an in-memory reference; import-linter enforces the layering and the no-I/O rule of the inner layers; `composition` and the slug parser are split into focused modules.

## [1.2.0] - 2026-12-03

### Fixed

- A corrupt or unexpected `settings.json` no longer prevents the plugin from starting; an unreadable SQLite file is set aside (`.corrupt`) and rebuilt, and a failing cache only costs a refetch.
- Chrome DevTools errors and malformed wishlist rows no longer crash a polling cycle; a failure streak is logged once instead of every 1.5 s, and DevTools calls time out after 5 s.
- Prices now expire in memory with the configured refresh delay (they used to be fetched once per session), and a quote that disappears upstream is removed.
- Titles in non-Latin scripts (Cyrillic, CJK, Thai, Arabic, Greek…) are no longer reduced to a meaningless key: the game is matched through its English name instead. Diacritics such as `Ō` are folded correctly.
- `ttl_hours` rejects booleans.

### Security

- Downloads are bounded (25 MB) and sitemaps cannot inflate past 100 MB; requests stay on `www.instant-gaming.com` over HTTPS and every redirect is vetted against the host list and `robots.txt`.
- `robots.txt` follows RFC 9309: it is reloaded every 24 hours, a missing file (4xx) allows everything and a server error (5xx) stops the plugin.
- The `User-Agent` carries the plugin version and the project URL.
- GitHub Actions are pinned to commit SHAs, workflows run with read-only permissions, Python tools install from a hashed lock, and releases ship a SHA-256 file and a build provenance attestation.

### Added

- English-name resolution through the Steam store API (cached 30 days, misses 1 day) as a fallback when a wishlist title is not found.
- Rotating plugin log (512 KB, 2 backups).
- Biome linting for the TypeScript, the tests and the injected scripts; runtime validation of the scan report.
- Internal event bus (`CatalogRefreshed`, `CacheCleared`, `QuotesResolved`, `ScanFinished`): cache invalidation and logging are subscribers instead of callbacks wired by hand.
- `ReadThroughCache` template shared by the quote and name caches; circuit breakers that fail fast for 2 minutes after 5 consecutive upstream failures; the watcher delegates each tick to explicit phases (dormant / showing / resolving).
- Hypothesis property tests; CI runs on Python 3.11 and 3.13, prints a coverage summary and a weekly dependency audit workflow (`security.yml`).
- `tools/changelog.py`: release notes are taken from this file, and the release fails when the version has none.
- Conventional Commits check (`commit-msg` hook) and Dependabot for pre-commit hooks.

### Changed

- Settings are stored in Decky's settings directory; the previous location is still read until the next save.
- The SQLite database uses WAL, a busy timeout, ordered migrations (`PRAGMA user_version`) and explicit columns; prefix search uses a range query.
- The badge is only redrawn when the displayed prices or the badges present on the page changed.
- Price extraction reads JSON-LD structured data first.
- `PluginFacade` exposes use cases instead of its internals; settings and scan results are typed dictionaries; the HTTP fetcher is split into transport, robots gate and redirect handling.
- Release notes, CI and release share one reusable `checks` workflow.

## [1.1.1] - 2026-12-02

### Added

- Interface translated into the 29 languages supported by SteamOS (Quick Access Menu, out-of-stock label and refresh dialog). Tests check that no language misses a key.
- Coverage gate (95 %) with branch coverage, enforced by `pytest`.
- Tests for the HTTP and CEF adapters, the facade, the polling loop, the catalog lookup, logging and the logo loader.
- Dependabot configuration (pip, npm, GitHub Actions) and an `.editorconfig`.

### Changed

- The language now follows the SteamOS setting, so the language selector is gone from the Quick Access Menu. A `language` entry left in an existing `settings.json` is ignored.
- Refresh delays are formatted with `Intl` ("1 day", "3 jours", "7 日間"…).
- Static typing is enforced with `mypy --strict` (CI and pre-commit).
- Collaborators now depend on small `Protocol` ports (`ByteSource`, `TextSource`, `UrlSource`, `ProductCatalog`, `ScriptRunner`, `CefPort`, `ScriptSource`) instead of concrete classes.
- `Settings` validation no longer relies on dynamic enum construction.

## [1.1.0] - 2026-12-01

### Added

- Epic Games and Rockstar key listings are matched (`cle-<launcher>-<name>` and `…-pc-jeu-<launcher>` slugs).
- Store icons in the README.
- Automated GitHub releases on `v*` tags and a reproducible packaging script.
- pre-commit hooks mirroring the CI.

### Changed

- Price and stock extraction rebuilt as chains of responsibility with an injectable observer.

### Fixed

- `plugin.json` is valid JSON again and the CI runs on Node 22.

## [1.0.0]

### Added

- Instant Gaming price and stock badge beside the Steam price in the wishlist.
- Quick Access Menu settings, local SQLite cache, whole-wishlist scan.
- Steam, Ubisoft Connect, Rockstar and GOG listings.
