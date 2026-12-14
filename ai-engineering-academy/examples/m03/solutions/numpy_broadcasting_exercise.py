"""Reference exercise: compute pairwise ticket distances with broadcasting."""
import numpy as np


def main():
    tickets = np.array([
        [10.0, 20.0, 30.0], [12.0, 18.0, 33.0], [50.0, 12.0, 80.0],
        [8.0, 25.0, 29.0], [45.0, 15.0, 75.0],
    ])
    loop_result = np.zeros((len(tickets), len(tickets)))
    for i in range(len(tickets)):
        for j in range(len(tickets)):
            loop_result[i, j] = sum((tickets[i, k] - tickets[j, k]) ** 2 for k in range(tickets.shape[1])) ** 0.5
    difference = tickets[:, None, :] - tickets[None, :, :]
    broadcast_result = np.sqrt(np.sum(difference ** 2, axis=2))
    print("loop and broadcast agree:", bool(np.allclose(loop_result, broadcast_result)))
    print("distance matrix:", broadcast_result.round(3).tolist())
    print("each distance is the square root of the sum of squared feature differences")


if __name__ == "__main__":
    main()
