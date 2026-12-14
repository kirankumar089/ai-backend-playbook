"""Compare retained memory for an eager list and a lazy integer generator."""
import sys
import tracemalloc


COUNT = 100_000

def peak_bytes(build):
    tracemalloc.start()
    value = build()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return value, peak


def make_list():
    return [number for number in range(COUNT)]


def make_generator():
    return (number for number in range(COUNT))


values, list_peak = peak_bytes(make_list)
generated, generator_peak = peak_bytes(make_generator)
print("item count:", COUNT)
print("list shallow bytes:", sys.getsizeof(values))
print("generator shallow bytes:", sys.getsizeof(generated))
print("list traced peak bytes:", list_peak)
print("generator traced peak bytes:", generator_peak)
print("first generator item:", next(generated))
