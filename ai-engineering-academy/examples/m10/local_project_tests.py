import os
import pytest

if __name__ == "__main__":
    root = os.path.dirname(__file__)
    result = pytest.main([os.path.join(root, "local_chatbot", "tests"), "-p", "no:cacheprovider", "-p", "no:terminal"])
    if result != pytest.ExitCode.OK:
        raise SystemExit(result)
    print("chatbot tests passed")

