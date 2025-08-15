import os
import sys

# Test runner: if "--pytest" flag is present, start debugpy and run pytest programmatically
if "--pytest" in sys.argv:

    debugger_port = os.getenv("DEBUGGER_PORT", 5678)

    try:
        import debugpy  # type: ignore
    except ImportError:
        import subprocess as _subp
        import sys as _sys

        _subp.check_call([_sys.executable, "-m", "pip", "install", "debugpy"])
        import debugpy  # type: ignore
    # Start debugger and wait for client
    debugpy.listen(("0.0.0.0", debugger_port))
    print(f"Debugger listening on port {debugger_port}")
    debugpy.wait_for_client()
    # Run pytest in the same process
    import pytest

    idx = sys.argv.index("--pytest")
    script = sys.argv[idx + 1] if len(sys.argv) > idx + 1 else None
    if script:
        import sys as _sys

        _sys.exit(pytest.main(["--log-cli-level=info", script]))
    else:
        print("No script provided for pytest.")
        sys.exit(1)

import debugpy


def debugger():
    # import traceback
    # traceback.print_stack()
    debugpy.listen(("0.0.0.0", 5678))
    print(f"Debugger listening on port {5678}")
    debugpy.wait_for_client()


# Normal Python script runner with debugger

debugger()

if len(sys.argv) < 2:
    import time

    print("Debugger is running, but no script provided. Waiting for attach...")
    while True:
        time.sleep(1)
with open(sys.argv[1]) as f:
    code = compile(f.read(), sys.argv[1], "exec")
    exec(code, {"__name__": "__main__", "__file__": sys.argv[1]})
