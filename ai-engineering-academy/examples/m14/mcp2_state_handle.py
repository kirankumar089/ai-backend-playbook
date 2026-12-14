"""mcp2_state_handle: STATE HANDLE HIJACKING, and the fix: bind the handle to the user.
MCP on this revision is stateless - no sessions - so a server hands out explicit handles
to carry state between calls. The spec says a server MUST NOT treat possession of a
handle as authentication: here is why. A plain dict, no network. Run from examples/m14."""

# version 1 (vulnerable): the handle alone is the key
drafts_v1 = {"draft-9f2c": {"user": "alice", "text": "refund apology, first draft"}}

# version 2 (fixed): the key is (user, handle), and the user comes from AUTHENTICATION
drafts_v2 = {("alice", "draft-9f2c"): {"user": "alice", "text": "refund apology, first draft"}}


def get_draft_v1(handle):
    return drafts_v1.get(handle)          # whoever holds the handle, gets the draft


def get_draft_v2(authenticated_user, handle):
    return drafts_v2.get((authenticated_user, handle))  # handle alone is not a key


alice_handle = "draft-9f2c"
print("alice saves a draft; its handle is", alice_handle)
print("mallory presents the handle alone (v1):", get_draft_v1(alice_handle))
print("mallory presents the handle alone (v2):", get_draft_v2("mallory", alice_handle))
print("alice presents it            (v2):", get_draft_v2("alice", alice_handle))
print("lesson: possession of a handle must not be authentication;")
print("       bind the handle to the verified user, like the tenant filter in the auth lesson")
