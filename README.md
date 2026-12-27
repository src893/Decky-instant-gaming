<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo.png" alt="Instant Gaming" width="480">
  </picture>
</p>

<h1 align="center">Decky Instant Gaming</h1>

<p align="center">
  <img src="assets/stores/steam.png" alt="Steam" title="Steam" width="48" height="48">&nbsp;&nbsp;
  <img src="assets/stores/epic-games.png" alt="Epic Games" title="Epic Games" width="48" height="48">&nbsp;&nbsp;
  <img src="assets/stores/ubisoft.png" alt="Ubisoft Connect" title="Ubisoft Connect" width="48" height="48">&nbsp;&nbsp;
  <img src="assets/stores/gog.png" alt="GOG" title="GOG" width="48" height="48">&nbsp;&nbsp;
  <img src="assets/stores/rockstar.png" alt="Rockstar Games" title="Rockstar Games" width="48" height="48">
</p>

<p align="center">
  See the <a href="https://www.instant-gaming.com">Instant Gaming</a> price right next to the Steam price in your Steam wishlist.
</p>

## Description

**Decky Instant Gaming** is a [Decky Loader](https://decky.xyz) plugin for SteamOS (Steam Deck, Steam Machine). It adds the Instant Gaming logo and its price to the right of Steam's own price block on every wishlist entry, so you can spot the cheapest place to buy a game at a glance.

- Instant Gaming price shown with the same look as Steam's price, no account or login required. Prices follow your Steam country: they are converted to the currency of your store (14 currencies), or to US dollars when Instant Gaming does not offer yours.
- Optional: connect your Instant Gaming account from the Quick Access Menu and the plugin reads the currency of your account (read-only, nothing else is kept) so prices match what you will really pay.
- Out-of-stock games get a dimmed "Out of stock" badge instead of a misleading price, and games Instant Gaming does not sell (or sells for another launcher) get a dimmed "Unavailable" badge, so a missing price is never mistaken for a failed scan.
- Supports Steam, Ubisoft Connect, Rockstar, Epic Games and GOG keys (Steam keys win when several exist).
- Tap the Instant Gaming logo on a game to refresh its price (with a confirmation dialog).
- Scan your whole wishlist in one go from the Quick Access Menu, even with hundreds of games.
- Prices are cached in a small local database, with a configurable refresh delay (1 hour to 7 days).
- Polite by design: public sitemap only, `robots.txt` respected (refreshed daily), one request per second, an identified `User-Agent`, a single allowed host and bounded downloads.
- Available in the 29 languages supported by SteamOS: the plugin follows the language configured in SteamOS, nothing to set.

## Installation

Requirements: a Steam Deck or a SteamOS device with [Decky Loader](https://decky.xyz) installed.

1. Download `Decky-instant-gaming.zip` from the [latest release](../../releases/latest).
2. In Decky Loader, open **Settings → General** and enable **Developer mode**.
3. Open **Settings → Developer** and enable **Allow Remote CEF Debugging** (the plugin needs it to read your wishlist page).
4. Still in **Developer**, choose **Install Plugin from ZIP File** and select the downloaded zip.
5. Open your wishlist in the Steam store: the Instant Gaming prices appear within a few seconds.
   For a large wishlist, open the plugin in the Quick Access Menu and press **Scan the whole wishlist**.

<details>
<summary>Manual installation</summary>

```bash
unzip Decky-instant-gaming.zip -d /tmp
sudo cp -r /tmp/Decky-instant-gaming /home/deck/homebrew/plugins/
sudo systemctl restart plugin_loader
```

</details>

<p align="center">
  <img src="assets/screenshot.jpg" alt="Instant Gaming prices in the Steam wishlist" width="720">
</p>

## Quick Access Menu

| Setting | Role |
|---|---|
| Show Instant Gaming prices | Enable or disable the plugin |
| Instant Gaming account | Connect to read the currency of your account, and open its settings page (a dismissible notice explains it after each update) |
| Price refresh delay | 1 hour, 6 hours, 1 day, 3 days or 7 days; games without an offer are kept for at least 24 hours |
| Scan the whole wishlist | Resolve every game, then show all badges at once |
| Clear price cache | Empty the local price database (also done once when a new plugin release is installed, for games without an offer) |
| Reset plugin logs | Empty `decky-instant-gaming.log` |
| Log wishlist layout | Write the structure of a wishlist row to the log (for bug reports) |

## Known limitations

- Matching relies on the game title, then on the English name Steam gives for the app id (useful when SteamOS is not in English). Roman and Arabic numerals (II / 2), a missing "and" and a "VR" suffix are tried; other editions and titles that differ between Steam and Instant Gaming are skipped rather than guessed.
- Only games sold on Steam-compatible launchers by Instant Gaming get a badge (Battle.net, Xbox and EA keys do not).
- The Steam wishlist markup can change with a client update. The whole list is read through Steam's `dynamicstore/userdata` (app ids only); when that request fails, the page is scrolled instead, which is slower.
- Games without an Instant Gaming offer get an "Unavailable" badge and are not searched again for at least 24 hours (until a new plugin release is installed or the cache is cleared from the Quick Access Menu).
- The layout has not been checked on a real Steam Machine yet.
- The currency follows your Steam country (or your Instant Gaming account when connected); the plugin never changes it. Countries priced in a currency the site lacks, such as Japan, fall back to US dollars. Amounts in another currency are converted with the exchange rates Instant Gaming publishes on its pages, so they are indicative.
- Translations are machine-generated (Google Cloud Translation) and were not reviewed by native speakers. Corrections to the English wording go in `py_modules/decky_ig/assets/locales/english.json`; a wrong translation can be reported as an issue. A text missing for a language falls back to the English one.

## Development

```bash
tools/setup_dev.sh                    # tooling, JS deps and git hooks (once)
pre-commit run --all-files            # fast checks, run on every commit
pre-commit run --all-files --hook-stage pre-push   # + tests and build
```

The hooks mirror the CI: ruff, size limits, manifest check, Biome and `tsc` on commit;
`pytest`, the JS tests and the rollup build on push. Every commit is named `type/scope: Subject` (e.g. `fix/scanner: Skip empty rows`; types `feature`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`). Only version bumps (`Bump to X.Y.Z`) and merge commits are exempt. A `commit-msg` hook and the `commits` workflow (pull request title and commits, and every commit pushed to `main`) refuse anything else. `main` is protected by a ruleset: contributors go through a pull request whose checks must pass.

### Check your work before pushing

`tools/verify.py` runs on your machine the gates the CI runs, so a push does not turn it red.

1. **Prerequisites**: Python 3.11 or later, Node 22 or later (the JS tests need the CI's major version; `nvm install 22` if yours is older) and git.
2. **Set up once**: `tools/setup_dev.sh` creates the `.venv`, installs the Python and JS tooling and the git hooks. The tool uses that `.venv` by itself; activate it (`source .venv/bin/activate`) only to run the other tools by hand.
3. **Run it before every push**:

   ```bash
   python tools/verify.py            # everything the CI runs
   python tools/verify.py --fast     # quick pass: lint, types, layers, sizes, commit names
   python tools/verify.py --only tests   # one group: lint, tests, frontend, commits, audit, codeql
   ```

   It prints one `PASS` / `FAIL` / `SKIP` line per gate and exits non-zero when something would turn the CI red. The gates are `ruff`, `mypy --strict`, import-linter, size limits, `pytest` with coverage, Biome, `tsc`, the JS tests, the rollup build and the names of your commits since `main`. Coverage must stay between 90 % and 100 % (the repository ruleset), on top of the 95 % gate of `pytest`. The CI also runs the tests on Python 3.13, which the tool does not.
4. **Optional gates**, skipped with a message when their tool is missing:
   - dependency audit: `pip-audit` comes with the development dependencies, so `python tools/verify.py --audit` works out of the box (it also runs `npm audit`);
   - CodeQL scan, the one GitHub runs on every push to `main`: download `codeql-bundle-linux64.tar.gz` from the [CodeQL releases](https://github.com/github/codeql-action/releases), extract it (`tar xzf`) and add the `codeql` folder to your `PATH`, check with `codeql version`, then `python tools/verify.py --codeql`. A failing scan lists each alert with its rule, file, line and message.
5. **Push**. Every commit must follow the naming rule above; `main` is protected by a ruleset, so contributors open a pull request whose checks must pass.

Python tools are installed from a hashed lock: edit `requirements-dev.in`, then run
`uv pip compile requirements-dev.in --universal --python-version 3.11 --generate-hashes -o requirements-dev.txt`.

Code rules: functions up to 15 lines, methods up to 35, classes up to 50, strict `ruff` configuration. Layering (`domain` / `application` / `infrastructure`) and the ban on I/O libraries in the two inner layers are enforced by import-linter (`PYTHONPATH=py_modules lint-imports`, contracts in `pyproject.toml`). Cross-cutting reactions (cache invalidation, logging) go through an event bus rather than callbacks; caches share one read-through template and the upstream calls sit behind circuit breakers. The SQLite schema evolves through ordered migrations (`infrastructure/sqlite/schema.py`).

```
main.py                     Decky entry point (thin)
py_modules/decky_ig/
  domain/                   models, enums, ports, pure rules
  application/              use cases, cache decorator, watcher, facade
  infrastructure/           SQLite, HTTP, Instant Gaming, CEF bridge
  assets/                   injected JavaScript and logo
src/                        Quick Access Menu (React)
tests/                      pytest and node:test
```

### Translations

`py_modules/decky_ig/assets/locales/english.json` is the source of every text (sections `qam` and `page`) and the only locale committed on `main`. The other languages are generated, not written by hand: the `i18n` workflow runs `python -m tools.translate` with Google Cloud Translation whenever `english.json` changes on `main`, and keeps the result on the orphan `i18n` branch, which is also the cache (only new or changed texts are translated again). Placeholders such as `{total}` and the names Instant Gaming and Steam are protected, and a translation that loses a placeholder is rejected.

The release workflow packages the generated files from the `i18n` branch and fails when a language is missing. To run the plugin or `python -m tools.package` locally with every language, fetch them (`tools/setup_dev.sh` does it too, git ignores them):

```bash
python -m tools.fetch_locales
```

To see what would be translated without any credentials:

```bash
python -m tools.translate --source py_modules/decky_ig/assets/locales/english.json --out /tmp/locales --dry-run
```

Maintainers enable the workflow once: a Google Cloud project with the Cloud Translation API, a service account with the *Cloud Translation API User* role, its JSON key as the repository secret `GCP_TRANSLATE_KEY`, and the project id as the repository variable `GCP_PROJECT`. Without that variable the workflow does nothing.

## License

Released under the [BSD 3-Clause License](LICENSE).

## Disclaimer

This is an unofficial project. It is not affiliated with, or endorsed by, Instant Gaming or Valve. "Instant Gaming", Steam, Epic Games, Ubisoft, GOG, Rockstar Games and their logos are trademarks of their respective owners, used here only to identify the supported stores, and are not covered by the license above.
