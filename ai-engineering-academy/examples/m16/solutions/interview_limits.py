from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.cache_service import TokenBucket

clock = [0.0]
bucket = TokenBucket(1, 0.5, now=lambda: clock[0])
assert bucket.try_take()[0]
allowed, delay = bucket.try_take()
assert not allowed and delay == 2.0
clock[0] = 2.0
assert bucket.try_take()[0]
print('empty bucket waits 2 seconds at 0.5 tokens/second')
