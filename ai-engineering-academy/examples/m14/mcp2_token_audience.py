"""mcp2_token_audience: the AUDIENCE check, as a toy. A token is issued FOR one recipient
(its audience); a server must refuse tokens minted for somebody else - that is the shape
of the spec's token-passthrough warning (a server MUST NOT accept tokens that were not
issued for it). Plain dicts, NOT an OAuth server: no signatures, no flows, no network."""
TOKEN_FOR_WEATHER = {"iss": "example.test", "sub": "alice", "aud": "weather-api", "exp": 1799999999}
TOKEN_FOR_SUPPORT = {"iss": "example.test", "sub": "alice", "aud": "support-api", "exp": 1799999999}


def accept(server_audience, token):
    if token["aud"] != server_audience:
        return "REJECT: this token was issued for %r, not for %r" % (token["aud"], server_audience)
    return "ACCEPT (audience matches: %r)" % token["aud"]


print("support-api given the weather-api's token :", accept("support-api", TOKEN_FOR_WEATHER))
print("support-api given its own token            :", accept("support-api", TOKEN_FOR_SUPPORT))
print("a real server also verifies the signature, issuer and expiry - see the auth lesson;")
print("the audience comparison is the one check this toy demonstrates")
