"""Command-line entry point for SwarmFork (`python -m swarmfork ...`)."""

from __future__ import annotations

import argparse
import sys

from scripts.doctor import run_doctor


def build_parser() -> argparse.ArgumentParser:
    """Build top-level CLI parser for SwarmFork subcommands."""
    parser = argparse.ArgumentParser(prog="swarmfork", description="SwarmFork CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check Python, packages, port 8000, disk, and config")

    run_p = sub.add_parser("run", help="Run a scenario tree simulation")
    run_p.add_argument("--move", required=True, help="Proposed move in plain text")
    run_p.add_argument("--preset", default="tech", help="Crowd preset name")
    run_p.add_argument("--mode", default=None, help="Override LLM mode (off|replay)")

    sub.add_parser("backtest", help="Run backtest cases B1-B3")
    sub.add_parser("sensitivity", help="Run sensitivity sweep")
    sub.add_parser("results", help="Regenerate backtest, sensitivity, and ablation outputs")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Dispatch CLI subcommands."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return run_doctor()

    print(
        f"Subcommand '{args.command}' is not implemented yet (scheduled for P2/P4).",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
