"""Generate the locales: `python -m tools.translate --source english.json --out DIR`.

Needs GOOGLE_CLOUD_PROJECT and GOOGLE_ACCESS_TOKEN (for instance from
`gcloud auth print-access-token`). `--dry-run` lists what would be translated.
"""

import argparse
import logging
import os
import sys
from pathlib import Path

from tools.translation.google import GoogleTranslator, UrllibTransport
from tools.translation.sync import LocalePlan, LocaleSync
from tools.translation.targets import select
from tools.translation.translator import ProtectingTranslator, Translator


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="*", default=[], metavar="LANGUAGE")
    parser.add_argument("--dry-run", action="store_true")
    return parser


def _translator() -> Translator:
    project, token = (
        os.environ["GOOGLE_CLOUD_PROJECT"],
        os.environ["GOOGLE_ACCESS_TOKEN"],
    )
    return ProtectingTranslator(GoogleTranslator(UrllibTransport(token), project))


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = _parser().parse_args(argv)
    targets, plan = select(args.only), LocalePlan(args.source, args.out)
    if args.dry_run:
        for target in targets:
            sys.stdout.write(f"{target.steam}: {len(plan.pending(target))} text(s)\n")
        return 0
    LocaleSync(_translator(), plan).run(targets)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
