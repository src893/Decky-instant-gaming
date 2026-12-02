# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
