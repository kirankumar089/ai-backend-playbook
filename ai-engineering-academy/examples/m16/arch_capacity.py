"""Little's law applied to an AI endpoint: latency, not code speed, sets your capacity.

Lesson m16/architecture. These numbers are ARITHMETIC from the stated assumptions in the table,
not measurements of any real system; the stand-in server is never called. Little's law: for a
system in steady state, workers = arrival_rate x service_time. Rearranged, throughput =
workers / service_time. This is the arithmetic a design review does BEFORE writing the service.
"""
from __future__ import annotations


def throughput_per_second(workers: int, service_seconds: float) -> float:
    return workers / service_seconds


def workers_needed(arrival_per_second: float, service_seconds: float) -> float:
    return arrival_per_second * service_seconds


def main() -> None:
    print("service_time   workers   throughput   (assumption, not a measurement)")
    for service_seconds, label in [(0.003, "a cached row lookup"), (0.05, "a simple REST call to another service"),
                                   (0.5, "a fast model answer"), (3.0, "a long model answer")]:
        print(f"{service_seconds:>10.3f}s     {8:>4}   {throughput_per_second(8, service_seconds):>10.1f}/s   {label}")

    print()
    print("target arrival   service_time   workers needed for that rate")
    for arrival in (1, 10, 50):
        print(f"{arrival:>13}/s        3.0s          {workers_needed(arrival, 3.0):>6.0f} concurrent model calls")

    print()
    print("what changes when the dependency is a model:")
    print("- the slowest layer is one network call you do not control and cannot speed up by profiling your code")
    print("- each in-flight request HOLDS a connection, memory and (in a real system) money while it waits")
    print("- so an AI endpoint is usually written async (or queued), not because the code is fancy,")
    print("  but because the only resource being spent while waiting is a worker")


if __name__ == "__main__":
    main()
