# Module 10 offline captures, each in its required interpreter.
add("m10/local_hf_ollama", py="torch")
add("m10/local_serving")
add("m10/local_multimodal")
add("m10/local_project_tests", cmd=["local_project_tests.py"])
