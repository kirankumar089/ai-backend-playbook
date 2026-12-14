"""Iterator protocol, generator pipelines, and useful itertools building blocks."""
from itertools import batched, chain, islice


class Countdown:
    def __init__(self, start):
        self.current = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.current == 0:
            raise StopIteration
        value = self.current
        self.current -= 1
        return value


def ticket_lines():
    for ticket_id in range(1, 7):
        print(f"source read T-{ticket_id}")
        yield f"T-{ticket_id},open"


def open_ticket_ids(lines):
    for line in lines:
        ticket_id, status = line.split(",")
        if status == "open":
            yield ticket_id


print("custom iterator:", list(Countdown(3)))
source = ticket_lines()
pipeline = open_ticket_ids(source)
print("first streamed item:", next(pipeline))
print("second streamed item:", next(pipeline))
print("peek without collecting:", list(islice(pipeline, 2)))
print("chain:", list(chain(["a", "b"], ["c"])))
print("batches:", list(batched(range(5), 2)))
print("generator expression total:", sum(number * number for number in range(4)))
