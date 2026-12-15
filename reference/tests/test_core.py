# project-file
write('tests/test_core.py', r'''from dataclasses import dataclass

from app.domain import HIGH_PRIORITY_THRESHOLD, Ticket, predict


@dataclass
class DummyModel:
    value: float
    version: str = "unit-double"

    def score(self, ticket: Ticket) -> float:
        return self.value


def test_threshold_boundary():
    assert HIGH_PRIORITY_THRESHOLD == 0.5
    ticket = Ticket(1, 0, False)
    assert predict(ticket, DummyModel(0.499)).priority == "normal"
    assert predict(ticket, DummyModel(HIGH_PRIORITY_THRESHOLD)).priority == "high"
''')
