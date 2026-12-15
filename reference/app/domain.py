# project-file
write('app/domain.py', r'''from dataclasses import dataclass
from typing import Literal, Protocol

HIGH_PRIORITY_THRESHOLD = 0.5


@dataclass(frozen=True)
class Ticket:
    hours_open: float
    followups: int
    service_interrupted: bool


@dataclass(frozen=True)
class Prediction:
    priority: Literal["normal", "high"]
    score: float
    model_version: str


class Predictor(Protocol):
    @property
    def version(self) -> str: ...

    def score(self, ticket: Ticket) -> float: ...


def predict(ticket: Ticket, model: Predictor) -> Prediction:
    score = model.score(ticket)
    return Prediction(
        "high" if score >= HIGH_PRIORITY_THRESHOLD else "normal", round(score, 6), model.version
    )
''')
