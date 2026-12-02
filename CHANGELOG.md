# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- Static typing is enforced with `mypy --strict` (CI and pre-commit).
- Collaborators now depend on small `Protocol` ports (`ByteSource`, `TextSource`, `UrlSource`, `ProductCatalog`, `ScriptRunner`, `CefPort`, `ScriptSource`) instead of concrete classes.
- `Settings` validation no longer relies on dynamic enum construction.

### Added
- Coverage gate (95 %) with branch coverage, enforced by `pytest`.
- Tests for the HTTP and CEF adapters, the facade, the polling loop, the catalog lookup, logging and the logo loader.
- Dependabot configuration (pip, npm, GitHub Actions) and an `.editorconfig`.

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
