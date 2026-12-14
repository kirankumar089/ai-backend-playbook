# Which mcp2 (module 14) example scripts get their output captured.
# Run with: python tools/capture.py m14
# mcp2_stdio_server.py is not captured: it is a server meant to be launched as a
# subprocess (driven by solutions/interview_dbg_stdout.py), not a demo with output.

# integrations: databases, file systems, HTTP APIs
add("m14/mcp2_db_injection")
add("m14/mcp2_db_server")
add("m14/mcp2_db_write")
add("m14/mcp2_fs_root")
add("m14/mcp2_api_wrap")
add("m14/mcp2_integration_solution", cmd=["solutions/mcp2_integration_solution.py"])

# MCP security: poisoning, rug pull, state handles, tokens, local servers
add("m14/mcp2_poison_naive")
add("m14/mcp2_poison_hardened")
add("m14/mcp2_rug_pull")
add("m14/mcp2_state_handle")
add("m14/mcp2_token_audience")
add("m14/mcp2_local_consent")
add("m14/mcp2_security_solution", cmd=["solutions/mcp2_security_solution.py"])

# A2A protocol: core objects and the task lifecycle
add("m14/mcp2_a2a_objects")
add("m14/mcp2_a2a_lifecycle")
add("m14/mcp2_a2a_solution", cmd=["solutions/mcp2_a2a_solution.py"])

# module review: exercises and debugging scenarios
add("m14/interview_toolerror", cmd=["solutions/interview_toolerror.py"])
add("m14/interview_list_tools", cmd=["solutions/interview_list_tools.py"])
add("m14/interview_containment", cmd=["solutions/interview_containment.py"])
add("m14/interview_param_query", cmd=["solutions/interview_param_query.py"])
add("m14/interview_pin_hash", cmd=["solutions/interview_pin_hash.py"])
add("m14/interview_agentcard", cmd=["solutions/interview_agentcard.py"])
add("m14/interview_dbg_plainexception", cmd=["solutions/interview_dbg_plainexception.py"])
add("m14/interview_dbg_stdout", cmd=["solutions/interview_dbg_stdout.py"])
add("m14/interview_dbg_collision", cmd=["solutions/interview_dbg_collision.py"])
add("m14/interview_dbg_stalelist", cmd=["solutions/interview_dbg_stalelist.py"])
