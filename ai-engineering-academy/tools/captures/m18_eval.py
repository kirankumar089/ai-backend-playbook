add("m18/ev_model_metrics", expect_exit=1)
add("m18/ev_model_exercise", cmd=["solutions/ev_model_metrics_check.py"])
add("m18/ev_rag_agents")
add("m18/ev_judge_probe")
add("m18/ev_judge_exercise", cmd=["solutions/ev_judge_check.py"])

add("m18/ev_tool_harness", expect_exit=1)
add("m18/ev_tool_exercise", cmd=["solutions/ev_tool_gate_check.py"])

add("m18/ev_rag_exercise", cmd=["solutions/ev_rag_check.py"])
