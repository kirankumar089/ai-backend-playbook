from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.auth_tenant_api import SECRET, issue_token, principal_of

token = issue_token('alice', 'acme', 'viewer', secret=SECRET)
p = principal_of(token, secret=SECRET)
assert (p.user_id, p.tenant_id, p.roles) == ('alice', 'acme', ('viewer',))
print('verified claims scope alice to acme as viewer')
