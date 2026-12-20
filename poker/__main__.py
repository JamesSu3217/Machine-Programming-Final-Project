"""Command-line entry point for python -m poker."""
import argparse
from pathlib import Path

from . import styles
from .benchmark import ROOT, build
from .plan import plan
from .score import score
from .verify import verify


def main():
    cli = argparse.ArgumentParser(description="Offline Hold'em planning and scoring.")
    commands = cli.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build", help="rebuild snapshots from local PokerBench CSV")
    build_cmd.add_argument("--styles", action="store_true", help="build only the style supplement")
    check = commands.add_parser("verify", help="cross-check snapshots and WebPPL")
    check.add_argument("--source", action="store_true", help="also reproduce from source CSV")
    preview = commands.add_parser("plan", help="write dry-run prompts into a NEW directory")
    preview.add_argument("directory", type=Path)
    choice = preview.add_mutually_exclusive_group()
    choice.add_argument("--config", type=Path, default=ROOT / "protocol.json")
    choice.add_argument("--styles", action="store_true", help="use the separate two-street supplement")
    preview.add_argument("--position", help="include all policies for one position, e.g. P01")
    grade = commands.add_parser("score", help="evaluate recorded responses or stdout offline")
    grade.add_argument("directory", type=Path)
    grade.add_argument("responses", type=Path)
    args = cli.parse_args()
    if args.command == "build":
        if args.styles:
            styles.build()
        else:
            build()
    elif args.command == "verify":
        verify(args.source)
    elif args.command == "plan":
        plan(args.config, args.directory, args.position, supplement=args.styles)
    elif args.command == "score":
        score(args.directory, args.responses)


if __name__ == "__main__":
    main()
