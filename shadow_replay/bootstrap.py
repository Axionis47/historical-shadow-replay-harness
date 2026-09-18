import csv
import time

from shadow_replay.adapters.inbound.cli import parser, show_error, show_result
from shadow_replay.adapters.outbound.agent import FixtureAgent
from shadow_replay.adapters.outbound.datasets import CfpbCsv, CustomerJsonLines
from shadow_replay.adapters.outbound.reports import JsonReport
from shadow_replay.adapters.outbound.synthetic import SyntheticCases
from shadow_replay.adapters.outbound.tools import DryRunTools
from shadow_replay.application import run_replay
from shadow_replay.domain import Gate


def main(argv: list[str] | None = None) -> int:
    command = parser()
    options = command.parse_args(argv)
    if bool(options.cfpb_csv) != bool(options.snapshot and options.snapshot.strip()):
        command.error(
            "--snapshot is required with --cfpb-csv and applies only to that source"
        )
    if options.customer_export:
        source = CustomerJsonLines(options.customer_export)
    elif options.cfpb_csv:
        source = CfpbCsv(options.cfpb_csv, options.snapshot)
    else:
        source = SyntheticCases()
    input_path = options.customer_export or options.cfpb_csv
    if input_path is not None and input_path.resolve() == options.output.resolve():
        command.error("--output must have a different path from the input dataset")
    try:
        report = run_replay(
            source,
            FixtureAgent(legacy=options.agent == "legacy"),
            options.agent,
            DryRunTools,
            time.perf_counter,
            JsonReport(options.output),
            Gate(),
        )
    except (OSError, ValueError, csv.Error) as error:
        return show_error(error)
    return show_result(report, options.output)
