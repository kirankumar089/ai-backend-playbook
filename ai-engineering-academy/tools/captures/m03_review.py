# m03review's captures for the Module 3 REVIEW page (author: m03review).
# Run:  python tools/capture.py m03/m03review_generator_pipeline ...   (one or more)
#       python tools/capture.py m03                                    (refresh all of module 3)
#       python tools/capture.py --check                                (re-run everything)
#
# Notes for whoever re-runs these:
#  * the six exercise solutions and the checkpoint run offline, print no measured
#    seconds, and are byte-stable: no timing flag needed;
#  * m03review_debug_async prints MEASURED seconds, so it is timing=True (its
#    --check compares the line count only; the digits differ per machine and run);
#  * m03review_debug_encoding prints non-ASCII bytes as ascii()/repr() escapes on
#    purpose, so every capture stays pure ASCII;
#  * no script touches the network: the HTTP one is served by httpx.MockTransport,
#    the packaging one by temp folders, the encoding one by a temp file.
add("m03/m03review_generator_pipeline", cmd=["solutions/m03review_generator_pipeline.py"])
add("m03/m03review_retry_clock", cmd=["solutions/m03review_retry_clock.py"])
add("m03/m03review_broadcast_puzzle", cmd=["solutions/m03review_broadcast_puzzle.py"])
add("m03/m03review_pandas_check", cmd=["solutions/m03review_pandas_check.py"])
add("m03/m03review_trap_quiz", cmd=["solutions/m03review_trap_quiz.py"])
add("m03/m03review_async_semaphore", cmd=["solutions/m03review_async_semaphore.py"])
add("m03/m03review_checkpoint", cmd=["solutions/m03review_checkpoint.py"])

add("m03/m03review_debug_shape", cmd=["solutions/m03review_debug_shape.py"])
add("m03/m03review_debug_chained", cmd=["solutions/m03review_debug_chained.py"])
add("m03/m03review_debug_shadow", cmd=["solutions/m03review_debug_shadow.py"])
add("m03/m03review_debug_mutable", cmd=["solutions/m03review_debug_mutable.py"])
add("m03/m03review_debug_async", cmd=["solutions/m03review_debug_async.py"], timing=True)
add("m03/m03review_debug_encoding", cmd=["solutions/m03review_debug_encoding.py"])
add("m03/m03review_debug_nan", cmd=["solutions/m03review_debug_nan.py"])
