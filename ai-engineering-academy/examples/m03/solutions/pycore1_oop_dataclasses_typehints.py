from dataclasses import dataclass, field


@dataclass
class PredictionBatch:
    name: str
    ticket_ids: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("batch name cannot be blank")


first = PredictionBatch("morning")
second = PredictionBatch("afternoon")
first.ticket_ids.append("T-7")
print("first ids:", first.ticket_ids)
print("second ids:", second.ticket_ids)
print("equal batches:", first == second)
