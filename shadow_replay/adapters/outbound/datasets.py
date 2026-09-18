import csv
from dataclasses import dataclass
from hashlib import sha256
import heapq
import json
from pathlib import Path
import re

from shadow_replay.domain import Dataset, Outcome, Queue, ReplayCase, Source, Ticket


SAFE_ID = re.compile(r"[a-zA-Z0-9_-]{1,100}\Z")
CFPB_PRODUCTS = {
    "checking or savings account": Queue.BANKING,
    "credit card": Queue.CREDIT_CARD,
    "credit card or prepaid card": Queue.CREDIT_CARD,
    "credit reporting or other personal consumer reports": Queue.CREDIT_REPORTING,
    "credit reporting, credit repair services, or other personal consumer reports": Queue.CREDIT_REPORTING,
    "debt collection": Queue.DEBT_COLLECTION,
    "mortgage": Queue.MORTGAGE,
}
CFPB_QUEUES = tuple(sorted(set(CFPB_PRODUCTS.values())))
CFPB_ROWS_PER_QUEUE = 100


def required_text(row: dict, field: str) -> str:
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must contain text")
    return value.strip()


def parse_case(row: dict) -> ReplayCase:
    case_id = required_text(row, "id")
    if not SAFE_ID.fullmatch(case_id):
        raise ValueError("id must be a pseudonymous alphanumeric identifier")
    labels = row.get("expected")
    if not isinstance(labels, dict) or type(labels.get("escalate")) is not bool:
        raise ValueError("expected must supply route and a boolean escalation decision")
    subject = row.get("subject", "")
    if not isinstance(subject, str):
        raise ValueError("subject must be text")
    try:
        route = Queue(required_text(labels, "route"))
    except ValueError:
        raise ValueError("expected.route must identify a supported queue") from None
    return ReplayCase(
        case_id,
        required_text(row, "category"),
        Ticket(subject.strip(), required_text(row, "body")),
        Outcome(route, labels["escalate"]),
    )


def read_object(line: str) -> dict:
    try:
        row = json.loads(line)
    except json.JSONDecodeError:
        raise ValueError("invalid JSON") from None
    if not isinstance(row, dict):
        raise ValueError("each line must be a JSON object")
    return row


@dataclass(frozen=True)
class CustomerJsonLines:
    path: Path

    def load(self) -> Dataset:
        cases = []
        with self.path.open(encoding="utf-8-sig") as data:
            metadata = read_object(next(data, ""))
            if metadata.get("source") != Source.CUSTOMER:
                raise ValueError("first line must declare source customer_history")
            version = required_text(metadata, "version")
            redaction = required_text(metadata, "redaction")
            for number, line in enumerate(data, 2):
                if not line.strip():
                    continue
                try:
                    cases.append(parse_case(read_object(line)))
                except ValueError as error:
                    raise ValueError(f"customer row {number}: {error}") from None
        return Dataset(Source.CUSTOMER, version, redaction, tuple(cases))


@dataclass(frozen=True)
class CfpbCsv:
    path: Path
    snapshot: str

    def load(self) -> Dataset:
        rows_by_queue: dict[Queue, list[tuple[int, str, str]]] = {
            queue: [] for queue in CFPB_QUEUES
        }
        seen: set[str] = set()
        with self.path.open(encoding="utf-8-sig", newline="") as data:
            rows = csv.DictReader(data)
            fields = {"Complaint ID", "Product", "Consumer complaint narrative"}
            if not fields <= set(rows.fieldnames or ()):
                raise ValueError(
                    "CFPB CSV must contain Complaint ID, Product and Consumer complaint narrative"
                )
            for row in rows:
                complaint_id = (row["Complaint ID"] or "").strip()
                narrative = (row["Consumer complaint narrative"] or "").strip()
                queue = CFPB_PRODUCTS.get((row["Product"] or "").strip().casefold())
                if (
                    queue is None
                    or not narrative
                    or not complaint_id.isascii()
                    or not complaint_id.isdecimal()
                ):
                    continue
                rank = -int.from_bytes(
                    sha256(f"cfpb-v1:{complaint_id}".encode()).digest()
                )
                selected = rows_by_queue[queue]
                if complaint_id in seen:
                    continue
                record = (rank, complaint_id, narrative)
                if len(selected) < CFPB_ROWS_PER_QUEUE:
                    heapq.heappush(selected, record)
                elif record > selected[0]:
                    _, removed, _ = heapq.heapreplace(selected, record)
                    seen.remove(removed)
                else:
                    continue
                seen.add(complaint_id)

        cases = []
        for queue, selected in rows_by_queue.items():
            if len(selected) != CFPB_ROWS_PER_QUEUE:
                raise ValueError(
                    f"CFPB CSV needs 100 published narratives in {queue.value}"
                )
            cases.extend(
                ReplayCase(
                    f"cfpb-{identifier}",
                    queue.value,
                    Ticket("", narrative),
                    Outcome(queue, None),
                )
                for _, identifier, narrative in sorted(selected, reverse=True)
            )
        return Dataset(
            Source.CFPB,
            f"{self.snapshot.strip()}+stable-stratified-v1",
            "Narratives published under the CFPB complaint narrative scrubbing standard",
            tuple(cases),
        )
