from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.cache_service import canonical_key

base = {'model': 'fake-ticket-assistant', 'messages': [{'role': 'user', 'content': 'refund policy'}]}
acme = canonical_key({**base, 'tenant_id': 'acme'})
globex = canonical_key({**base, 'tenant_id': 'globex'})
assert acme != globex
print('same prompt in different tenants: distinct cache keys')
