import statistics
import numpy as np
x = [2, 4, 4, 4, 6, 8, 100]
print(f"values={x} mean={statistics.mean(x):.2f} median={statistics.median(x):.2f}")
print(f"population_sd={statistics.pstdev(x):.3f} sample_sd={statistics.stdev(x):.3f}")
print(f"numpy_check={np.mean(x):.2f} p95={np.percentile(x,95):.2f}")
