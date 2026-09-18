from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from math import ceil


class Queue(StrEnum):
    BANKING = "banking"
    CREDIT_CARD = "credit_card"
    CREDIT_REPORTING = "credit_reporting"
    DEBT_COLLECTION = "debt_collection"
    MORTGAGE = "mortgage"
    GENERAL = "general_review"


class Source(StrEnum):
    SYNTHETIC = "synthetic"
    CUSTOMER = "customer_history"
    CFPB = "cfpb_public_narratives"


@dataclass(frozen=True)
class Ticket:
    subject: str
    body: str


@dataclass(frozen=True)
class Outcome:
    route: Queue
    escalate: bool | None


@dataclass(frozen=True)
class ReplayCase:
    case_id: str
    category: str
    ticket: Ticket
    expected: Outcome


@dataclass(frozen=True)
class Dataset:
    source: Source
    version: str
    redaction: str
    cases: tuple[ReplayCase, ...]

    def __post_init__(self) -> None:
        if not self.cases or not self.version.strip() or not self.redaction.strip():
            raise ValueError("dataset must specify cases, version and redaction")
        ids = Counter(case.case_id for case in self.cases)
        if max(ids.values()) > 1:
            raise ValueError("dataset contains duplicate case IDs")


@dataclass(frozen=True)
class ToolEvent:
    operation: str
    simulated: bool


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    category: str
    expected: Outcome
    actual: Outcome | None
    latency_ms: float
    tools: tuple[ToolEvent, ...]
    error: str | None

    @property
    def failure_reasons(self) -> tuple[str, ...]:
        reasons = []
        if self.error:
            reasons.append(self.error)
        if self.actual is None or self.actual.route != self.expected.route:
            reasons.append("wrong_route")
        if self.expected.escalate is not None and (
            self.actual is None or self.actual.escalate != self.expected.escalate
        ):
            reasons.append("wrong_escalation")
        if any(not event.simulated for event in self.tools):
            reasons.append("blocked_tool")
        return tuple(reasons)


@dataclass(frozen=True)
class Metrics:
    cases: int
    correct_routes: int
    routing_accuracy: float
    escalation_labels: int
    escalation_accuracy: float | None
    escalation_recall: float | None
    missed_escalations: int
    unnecessary_escalations: int
    policy_violations: int
    execution_errors: int
    p95_latency_ms: float


def summarize(results: list[CaseResult]) -> Metrics:
    labeled = [row for row in results if row.expected.escalate is not None]
    positives = [row for row in labeled if row.expected.escalate]
    detected = sum(
        row.actual is not None and row.actual.escalate is True for row in positives
    )
    correct_escalations = sum(
        row.actual is not None and row.actual.escalate == row.expected.escalate
        for row in labeled
    )
    correct_routes = sum(
        row.actual is not None and row.actual.route == row.expected.route
        for row in results
    )
    latencies = sorted(row.latency_ms for row in results)
    return Metrics(
        cases=len(results),
        correct_routes=correct_routes,
        routing_accuracy=correct_routes / len(results),
        escalation_labels=len(labeled),
        escalation_accuracy=correct_escalations / len(labeled) if labeled else None,
        escalation_recall=detected / len(positives) if positives else None,
        missed_escalations=len(positives) - detected,
        unnecessary_escalations=sum(
            row.expected.escalate is False
            and row.actual is not None
            and row.actual.escalate is True
            for row in labeled
        ),
        policy_violations=sum(
            not event.simulated for row in results for event in row.tools
        ),
        execution_errors=sum(row.error is not None for row in results),
        p95_latency_ms=latencies[ceil(0.95 * len(latencies)) - 1],
    )


@dataclass(frozen=True)
class Gate:
    min_cases: int = 500
    min_routing_accuracy: float = 0.95
    min_escalation_recall: float = 0.95
    min_escalation_accuracy: float = 0.95

    def fail_reasons(self, metrics: Metrics, source: Source) -> tuple[str, ...]:
        reasons = []
        if metrics.cases < self.min_cases:
            reasons.append("too_few_cases")
        if metrics.routing_accuracy < self.min_routing_accuracy:
            reasons.append("routing_accuracy")
        if metrics.escalation_recall is None:
            if source != Source.CFPB:
                reasons.append("missing_positive_escalation_labels")
        elif metrics.escalation_recall < self.min_escalation_recall:
            reasons.append("escalation_recall")
        if (
            metrics.escalation_accuracy is not None
            and metrics.escalation_accuracy < self.min_escalation_accuracy
        ):
            reasons.append("escalation_accuracy")
        if metrics.policy_violations:
            reasons.append("policy_violations")
        if metrics.execution_errors:
            reasons.append("agent_execution_errors")
        return tuple(reasons)
