from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.cache_service import canonical_key

request = {'model': 'fake-ticket-assistant', 'messages': [], 'tenant_id': 'acme'}
reordered = {'tenant_id': 'acme', 'messages': [], 'model': 'fake-ticket-assistant'}
other_tenant = {**request, 'tenant_id': 'globex'}
assert canonical_key(request) == canonical_key(reordered)
assert canonical_key(request) != canonical_key(other_tenant)
print('canonical key ignores object order, includes tenant')
