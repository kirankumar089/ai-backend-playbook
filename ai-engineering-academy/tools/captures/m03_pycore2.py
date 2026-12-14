# pycore2's captures for module m03 (lessons: decorators-exceptions-files-json,
# packaging-project-layout, async-and-apis). One file per author: nobody else edits this.
#
# Run:  python tools/capture.py m03          (all module-3 captures)
#       python tools/capture.py m03/pycore2_decorators_retry   (one)
#       python tools/capture.py --check     (re-run everything, fail on any change)
#
# Notes for whoever re-runs these:
#  * every script here runs with the course interpreter (Python 3.13) from examples/m03
#    and needs nothing but the standard library plus (for pytest) the course venv;
#  * pycore2_pkg_tests.py runs pytest twice: once WITHOUT the package installed (it must
#    fail) and once with PYTHONPATH pointing at the package's src/ folder (it must pass).
#    It never installs anything and never touches the network.
#  * timing=True means only the number of output lines is checked: the numbers printed
#    are seconds or bytes that legitimately vary between machines and runs.
add("m03/pycore2_decorators_retry", timing=True)
add("m03/pycore2_files_json")
add("m03/pycore2_exercise_decorators", cmd=["solutions/pycore2_decorators.py"], timing=True)

# Lesson 5: dependencies, packaging and project layout.
#  * pycore2_packaging_env is started with MERIDIAN_MODE=dev in the environment, standing in
#    for a variable the reader exported in their shell before running the script.
#  * pycore2_pkg_tests runs pytest twice (fail without the import, pass with PYTHONPATH=src);
#    pytest's own timing line is stripped by the script, so no timing flag is needed.
#  * No script here installs anything or touches any venv: the editable-install outputs
#    quoted in the lesson were produced by the author in a private venv and pasted with
#    provenance notes.
add("m03/pycore2_packaging_paths")
add("m03/pycore2_packaging_shadow")
add("m03/pycore2_packaging_env", env={"MERIDIAN_MODE": "dev"})
add("m03/pycore2_packaging_logging")
add("m03/pycore2_pkg_tests")
add("m03/pycore2_exercise_packaging", cmd=["solutions/pycore2_packaging.py"])

# Lesson 6: async programming and calling HTTP APIs.
#  * the async scripts need httpx, so they run in the course venv (the interpreter that
#    runs this tool; see pkg_versions for the provenance recorded in each .json);
#  * pycore2_async_basics and pycore2_async_meridian print MEASURED timings, hence
#    timing=True (line count only): the numbers differ per machine and run;
#  * pycore2_async_httpx prints seeded jitter and fixed faults only -> byte-stable;
#  * every request is served by httpx.MockTransport inside the process: no network,
#    no keys. The 429 demo really sleeps the Retry-After second, so allow ~3 s.
add("m03/pycore2_async_basics", timing=True)
add("m03/pycore2_async_httpx")
add("m03/pycore2_async_meridian", timing=True)
add("m03/pycore2_exercise_async", cmd=["solutions/pycore2_async.py"])
