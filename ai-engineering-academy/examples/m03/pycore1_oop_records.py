"""Dataclasses, field factories, validation, and hints in a tiny AI-style config."""
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class RunConfig:
    model_name: str
    max_items: int = 32


@dataclass
class Prediction:
    ticket_id: str
    score: float
    explanation: str | None = None
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("score must be between 0 and 1")


class HasTicketId(Protocol):
    ticket_id: str


def display_id(item: HasTicketId) -> str:
    return item.ticket_id


@dataclass
class DictConfig:
    values: dict[str, str]


def build_index(config: DictConfig) -> dict[str, str]:
    return config.values


config = RunConfig("triage-demo")
first = Prediction("T-7", 0.91, "contains outage terms")
second = Prediction("T-8", 0.25)
print("equal before mutation:", Prediction("T-7", 0.91, "contains outage terms") == first)
first.tags.append("review")
print("config:", config)
print("first:", first)
print("second tags are separate:", second.tags)
print("protocol-shaped value:", display_id(first))
odd_config = RunConfig("triage-demo", "many")
print("hint does not coerce at runtime:", odd_config.max_items, type(odd_config.max_items).__name__)
print("dict config:", build_index(DictConfig({"mode": "fast"})))
try:
    config.max_items = 64
except AttributeError as error:
    print("frozen assignment:", type(error).__name__)
try:
    Prediction("T-9", 1.2)
except ValueError as error:
    print("validation:", type(error).__name__, str(error))
