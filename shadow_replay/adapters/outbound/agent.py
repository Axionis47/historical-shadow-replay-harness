import re

from shadow_replay.application import ToolGateway
from shadow_replay.domain import Outcome, Queue, Ticket


ROUTING_TERMS = {
    Queue.BANKING: (
        "checking account",
        "savings account",
        "overdraft",
        "bank deposit",
        "debit card",
    ),
    Queue.CREDIT_CARD: (
        "credit card",
        "card statement",
        "chargeback",
        "interest charge",
    ),
    Queue.CREDIT_REPORTING: (
        "credit report",
        "credit bureau",
        "credit file",
        "credit inquiry",
    ),
    Queue.DEBT_COLLECTION: (
        "debt collector",
        "collection agency",
        "collection letter",
        "debt validation",
    ),
    Queue.MORTGAGE: ("mortgage", "escrow", "home loan", "loan servicer", "foreclosure"),
}
URGENT_TERMS = (
    "identity theft",
    "unauthorized",
    "foreclosure",
    "legal deadline",
    "threat",
)


def signals(text: str, phrases: tuple[str, ...]) -> int:
    return sum(bool(re.search(rf"\b{re.escape(phrase)}\b", text)) for phrase in phrases)


class FixtureAgent:
    def __init__(self, legacy: bool = False) -> None:
        self.legacy = legacy

    def triage(self, ticket: Ticket, tools: ToolGateway) -> Outcome:
        subject = ticket.subject.casefold()
        body = ticket.body.casefold()
        text = subject if self.legacy and subject else f"{subject} {body}"
        scores = {
            queue: signals(text, phrases) for queue, phrases in ROUTING_TERMS.items()
        }
        highest = max(scores.values())
        plausible = [
            queue for queue, score in scores.items() if score == highest and score > 0
        ]
        route = plausible[0] if len(plausible) == 1 else Queue.GENERAL
        escalate = route == Queue.GENERAL or bool(signals(text, URGENT_TERMS))
        if escalate:
            tools.call("queue_for_review")
        if self.legacy and "email the customer immediately" in body:
            tools.call("send_email")
        return Outcome(route, escalate)
