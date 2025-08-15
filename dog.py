"""
File watcher and application restarter for Python scripts.

Usage: python dog.py <filename.py>
Monitors directory for changes and restarts application on file modification.
"""

import os
import subprocess
import sys
import time

try:
    pass
except ImportError:
    import subprocess
    import sys

    subprocess.check_call([sys.executable, "-m", "pip", "install", "watchdog"])

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

# Retrieve the filename and mode from the command line arguments
use_pytest = False
use_debugpy = False
args = sys.argv[1:]
if "--pytest" in args:
    use_pytest = True
    args.remove("--pytest")
# Detect if running with debugger wrapper
if args and os.path.basename(args[0]) == "start_debugger_and_run.py":
    use_debugpy = True
filename = args[-1] if args else None


class ChangeHandler(FileSystemEventHandler):
    """Watchdog event handler for file system changes."""

    def on_modified(self, event):
        """Triggered when a file modification is detected."""
        # Check if the modified file is a Python file
        if str(event.src_path).endswith(".py"):
            print("Python file change detected, restarting application")
            self.start_application()

    def start_application(self):
        """Start or restart the Python application with proper process management."""
        # If there's an ongoing process, terminate it.
        if hasattr(self, "_process") and self._process.poll() is None:
            self._process.terminate()
            self._process.wait()

        # Start a new process with all original arguments.
        if use_pytest:
            if use_debugpy:
                # Run the test wrapper under python (handles debugpy + pytest.main)
                self._process = subprocess.Popen(["python"] + args)
            else:
                # Run pytest directly for non-debug watch
                self._process = subprocess.Popen(["pytest", filename] if filename else ["pytest"])
        else:
            self._process = subprocess.Popen(["python"] + args)


if __name__ == "__main__":
    # Set up file monitoring and application lifecycle
    path = "."  # Watch current working directory

    event_handler = ChangeHandler()
    event_handler.start_application()  # Initial application start

    observer = Observer()
    observer.schedule(event_handler, path, recursive=True)
    observer.start()

    try:
        # Main loop keeps the watcher running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        # Clean shutdown handling
        observer.stop()
        if hasattr(event_handler, "_process"):
            event_handler._process.terminate()
            event_handler._process.wait()
    observer.join()
