from shadow_replay.domain import ToolEvent


class DryRunTools:
    """The shadow tool gateway has no execution handlers or service clients."""

    def __init__(self) -> None:
        self._events: list[ToolEvent] = []

    def call(self, operation: str) -> bool:
        simulated = operation == "queue_for_review"
        name = (
            operation
            if operation in {"queue_for_review", "send_email"}
            else "unapproved_action"
        )
        self._events.append(ToolEvent(name, simulated))
        return simulated

    def events(self) -> tuple[ToolEvent, ...]:
        return tuple(self._events)
