import csv, statistics
from pathlib import Path
import numpy as np
x = [2, 4, 4, 4, 6]
mean = statistics.mean(x)
popvar = statistics.pvariance(x)
samvar = statistics.variance(x)
print(f"five={x} mean={mean:.1f} median={statistics.median(x)} mode={statistics.mode(x)}")
print(f"population_variance={popvar:.1f} population_sd={popvar**0.5:.3f}")
print(f"sample_variance={samvar:.1f} sample_sd={samvar**0.5:.3f}")
y = [1, 1, 2, 2, 4]
z = y + [100]
print(f"tail_before mean={statistics.mean(y):.2f} median={statistics.median(y):.2f}")
print(f"tail_after mean={statistics.mean(z):.2f} median={statistics.median(z):.2f}")
rows = csv.DictReader(open(Path(__file__).resolve().parents[2] / 'datasets/tickets_clean.csv'))
hours = [float(r['resolution_hours']) for r in rows if r['resolution_hours']]
a = np.array(hours)
print(f"tickets_n={len(a)} resolution_mean={a.mean():.2f} median={np.median(a):.2f}")
print(f"resolution_p50={np.percentile(a,50):.2f} p95={np.percentile(a,95):.2f} p99={np.percentile(a,99):.2f}")
print(f"verified_mean={statistics.mean(hours):.2f} numpy_mean={a.mean():.2f}")
