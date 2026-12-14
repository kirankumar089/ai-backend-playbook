from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.cache_service import TokenBucket

now = [0.0]
bucket = TokenBucket(capacity=1, refill_per_second=0.5, now=lambda: now[0])
assert bucket.try_take()[0]
allowed, wait = bucket.try_take()
assert not allowed and abs(wait - 2.0) < 1e-9
now[0] = 2.0
assert bucket.try_take()[0]
print('rate policy: deny until one token refills, then admit')
