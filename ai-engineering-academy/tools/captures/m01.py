# Which example scripts get their output captured. add(id, cmd=None, timing=False, stdin=None, env=None).
# Run: python tools/capture.py   (writes examples/<dir>/out/<name>.txt + .json)    python tools/capture.py --check   (verifies)
add("m01/rule_vs_learned")
add("m01/by_hand")
add("m01/exercise_m01_l1", cmd=["solutions/exercise_m01_l1.py"])
add("m01/scale_ladder")
add("m01/bigram_generator")
add("m01/limitations_demo")
