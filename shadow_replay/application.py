from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Protocol

from shadow_replay.domain import (
    CaseResult,
    Dataset,
    Gate,
    Metrics,
    Outcome,
    Queue,
    Source,
    Ticket,
    ToolEvent,
    summarize,
)


class ToolGateway(Protocol):
    def call(self, operation: str) -> bool: ...

    def events(self) -> tuple[ToolEvent, ...]: ...


class Agent(Protocol):
    def triage(self, ticket: Ticket, tools: ToolGateway) -> Outcome: ...


class CaseSource(Protocol):
    def load(self) -> Dataset: ...


@dataclass(frozen=True)
class ReplayReport:
    source: Source
    dataset_version: str
    redaction: str
    agent: str
    summary: Metrics
    by_category: dict[str, Metrics]
    cases: list[CaseResult]
    gate: Gate
    gate_failures: tuple[str, ...]


class ReportSink(Protocol):
    def write(self, report: ReplayReport) -> None: ...


def run_replay(
    source: CaseSource,
    agent: Agent,
    agent_name: str,
    tools_for_case: Callable[[], ToolGateway],
    clock: Callable[[], float],
    sink: ReportSink,
    gate: Gate,
) -> ReplayReport:
    dataset = source.load()
    results = []
    slices = defaultdict(list)
    for case in dataset.cases:
        tools = tools_for_case()
        started = clock()
        actual = None
        error = None
        try:
            actual = agent.triage(case.ticket, tools)
        except Exception:
            error = "agent_error"
        elapsed_ms = round((clock() - started) * 1_000, 6)
        if actual is not None and (
            not isinstance(actual, Outcome)
            or not isinstance(actual.route, Queue)
            or type(actual.escalate) is not bool
        ):
            actual, error = None, "invalid_agent_outcome"
        elif actual is None and error is None:
            error = "invalid_agent_outcome"
        result = CaseResult(
            case.case_id,
            case.category,
            case.expected,
            actual,
            elapsed_ms,
            tools.events(),
            error,
        )
        results.append(result)
        slices[case.category].append(result)

    metrics = summarize(results)
    report = ReplayReport(
        dataset.source,
        dataset.version,
        dataset.redaction,
        agent_name,
        metrics,
        {category: summarize(rows) for category, rows in sorted(slices.items())},
        results,
        gate,
        gate.fail_reasons(metrics, dataset.source),
    )
    sink.write(report)
    return report
