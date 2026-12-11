"""Command-line entry point for SwarmFork (`python -m swarmfork ...`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from scripts.doctor import run_doctor
from swarmfork.orchestrator.bundle import run_simulation


def build_parser() -> argparse.ArgumentParser:
    """Build top-level CLI parser for SwarmFork subcommands."""
    parser = argparse.ArgumentParser(prog="swarmfork", description="SwarmFork CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check Python, packages, port 8000, disk, and config")

    run_p = sub.add_parser("run", help="Run a scenario tree simulation")
    run_p.add_argument("--move", required=True, help="Proposed move in plain text")
    run_p.add_argument("--preset", default="tech", help="Crowd preset name")
    run_p.add_argument("--depth", type=int, default=None, help="Tree depth (1..3)")
    run_p.add_argument("--mode", default=None, help="Override LLM mode (off|replay)")
    run_p.add_argument("--seed", type=int, default=None, help="Random seed")
    run_p.add_argument("--out", default=None, help="Optional output bundle JSON path")
    run_p.add_argument("--runs-dir", default=None, help="Optional runs directory")
    run_p.add_argument("--autowin", action="store_true", help="Also run Auto-Win variant")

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

    if args.command == "run":
        bundle = run_simulation(
            move=args.move,
            preset=args.preset,
            depth=args.depth,
            mode=args.mode,
            seed=args.seed,
            bundle_out=Path(args.out) if args.out else None,
            runs_dir=Path(args.runs_dir) if args.runs_dir else None,
        )
        if args.autowin:
            import json

            from swarmfork.decision.autowin import apply_autowin

            bundle = apply_autowin(bundle)
            if args.out:
                Path(args.out).write_text(
                    json.dumps(bundle, separators=(",", ":")),
                    encoding="utf-8",
                )
        pm = bundle["plan_metrics"]
        print(
            f"run_id={bundle['run_id']} mode={bundle['mode']} "
            f"degraded={bundle['degraded']} nodes={len(bundle['nodes'])} "
            f"expected={pm['expected_value']:+.4f} worst={pm['worst_case']:+.4f} "
            f"p_disaster={pm['p_disaster']:.4f}"
        )
        return 0

    if args.command == "backtest":
        from swarmfork.validate.backtest import run_backtest

        summary = run_backtest()
        print(
            f"backtest mode={summary['mode']} hits={summary['full_hits']}/{summary['n_cases']} "
            f"(flat={summary['flat_hits']}/{summary['n_cases']})"
        )
        return 0

    if args.command == "sensitivity":
        from swarmfork.validate.sensitivity import run_sensitivity

        report = run_sensitivity()
        print(
            f"sensitivity mode={report['mode']} n={report['n_runs']} "
            f"dir_stab={report['direction_stability_pct']}% "
            f"plan_stab={report['top_plan_stability_pct']}% "
            f"kendall_tau={report['mean_kendall_tau']}"
        )
        return 0

    if args.command == "results":
        from swarmfork.crowd.layout import export_preset_backups, plot_trait_histograms
        from swarmfork.crowd.personas import generate_personas, load_preset
        from swarmfork.validate.ablation import run_ablation_a1, run_ablation_a2_a3
        from swarmfork.validate.backtest import run_backtest
        from swarmfork.validate.sensitivity import run_sensitivity

        export_preset_backups()
        preset_map = {
            name: generate_personas(load_preset(name), n=500, seed=42)
            for name in ("tech", "campus", "enterprise")
        }
        plot_trait_histograms(preset_map)
        bt = run_backtest()
        sens = run_sensitivity()
        a1 = run_ablation_a1()
        a23 = run_ablation_a2_a3()
        print(
            f"results regenerated: backtest={bt['full_hits']}/{bt['n_cases']} "
            f"sensitivity_dir={sens['direction_stability_pct']}% "
            f"ablation_a1_rows={len(a1['rows'])} a2_a3_rows={len(a23)}"
        )
        return 0

    print(
        f"Subcommand '{args.command}' is not implemented yet (scheduled for P4).",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
