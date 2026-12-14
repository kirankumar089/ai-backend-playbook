from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.auth_tenant_api import issue_token, principal_of, SECRET

token = issue_token('alice', 'acme', 'viewer', secret=SECRET)
principal = principal_of(token, secret=SECRET)
assert principal.user_id == 'alice'
assert principal.tenant_id == 'acme'
assert 'viewer' in principal.roles
print('verified principal: alice / acme / viewer')
