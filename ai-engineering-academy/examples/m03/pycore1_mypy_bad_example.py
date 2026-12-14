from typing import TypedDict


class Ticket(TypedDict):
    ticket_id: str
    minutes: int


def total(items: list[int]) -> int:
    return sum(items) + "1"


def first_ticket(tickets: list[Ticket]) -> str:
    return tickets[0]["not_a_key"]
