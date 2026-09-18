import argparse
from pathlib import Path
import sys

from shadow_replay.application import ReplayReport


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description="Replay support tickets in dry-run mode."
    )
    source = result.add_mutually_exclusive_group()
    source.add_argument(
        "--customer-export", type=Path, help="Authorized redacted JSONL export"
    )
    source.add_argument("--cfpb-csv", type=Path, help="Local CFPB complaint CSV")
    result.add_argument("--snapshot", help="Version label for the CFPB CSV")
    result.add_argument("--agent", choices=("reference", "legacy"), default="reference")
    result.add_argument("--output", type=Path, default=Path("reports/replay.json"))
    return result


def show_result(report: ReplayReport, output: Path) -> int:
    summary = report.summary
    gate = ", ".join(report.gate_failures) or "passed"
    print(f"{summary.cases} cases from {report.source} ({report.dataset_version})")
    print(f"Routing accuracy {summary.routing_accuracy:.1%}")
    if summary.escalation_recall is not None:
        print(f"Escalation recall {summary.escalation_recall:.1%}")
    else:
        print("Escalation recall unscored")
    if summary.escalation_accuracy is not None:
        print(f"Escalation accuracy {summary.escalation_accuracy:.1%}")
    print(f"Blocked tool attempts {summary.policy_violations}")
    print(f"Gate {gate}")
    print(f"Report written to {output}")
    return 1 if report.gate_failures else 0


def show_error(error: Exception) -> int:
    print(f"Replay could not run: {error}", file=sys.stderr)
    return 2
