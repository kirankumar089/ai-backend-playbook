"""Shapes, conventions, and tiny ticket-count vectors."""
import numpy as np


def main():
    words = ["login", "invoice", "refund", "outage"]
    tickets = np.array([
        [2, 0, 1, 0],  # login login refund
        [0, 3, 0, 0],  # invoice x 3
        [0, 1, 1, 2],  # invoice refund outage outage
    ])
    print("vocabulary order:", words)
    print("ticket count matrix shape:", tickets.shape)
    print("rows are tickets; columns follow vocabulary order")
    print("matrix:", tickets.tolist())
    print("ticket 1 vector:", tickets[0].tolist(), "shape:", tickets[0].shape)
    print("column version shape:", tickets[0:1].T.shape)
    print("one count scalar:", int(tickets[0, 0]), "shape:", np.asarray(tickets[0, 0]).shape)
    print("2-D points:", [[1, 2], [4, 6]], "distance from (1, 2) to (4, 6): 5")
    print("vector length of [3, 4]:", float(np.linalg.norm([3.0, 4.0])))
    print("add vectors:", (np.array([1, 2, 3]) + np.array([4, 5, 6])).tolist())
    print("scale vector by 2:", (2 * np.array([1, 2, 3])).tolist())
    print("matrix as stacked rows shape:", np.stack([tickets[0], tickets[1]]).shape)
    print("three-axis tensor shape:", np.zeros((2, 3, 4)).shape, "(groups, tickets, words)")

    # Same count, different position means the convention was changed.
    order_a = ["login", "invoice", "refund", "outage"]
    order_b = ["refund", "outage", "login", "invoice"]
    a = np.array([1, 0, 0, 0])  # one login
    b = np.array([0, 0, 1, 0])  # one login, but under order_b
    print("same meaning under order A:", dict(zip(order_a, a.tolist())))
    print("same meaning under order B:", dict(zip(order_b, b.tolist())))
    print("misleading dot if orders are ignored:", int(a @ b))
    print("after reordering B into order A:", [int(b[order_b.index(w)]) for w in order_a])
    print("correct dot after aligning conventions:", int(a @ np.array([b[order_b.index(w)] for w in order_a])))


if __name__ == "__main__":
    main()
