"""One long-lived ``osascript`` process for a fixed driver: a JSON line in, a JSON line out."""

import json
import os
import select
import subprocess
import threading
import time


class Driver:
    """Started on first use and replaced after any failure."""

    def __init__(self, script, timeout=30):
        self.script, self.timeout = script, timeout
        self.process, self.lock = None, threading.Lock()

    def stop(self):
        process, self.process = self.process, None
        if process is not None:
            process.kill()
            process.wait()
            process.stdin.close()
            process.stdout.close()

    def __call__(self, request):
        """The reply line. Raises OSError; a request is never sent twice."""
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                self.stop()
                self.process = subprocess.Popen(
                    ["/usr/bin/osascript", "-l", "JavaScript", str(self.script), "--serve"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                self.process.stdin.write(json.dumps(request).encode() + b"\n")
                self.process.stdin.flush()
                out, deadline = b"", time.monotonic() + self.timeout
                while not out.endswith(b"\n"):
                    left = deadline - time.monotonic()
                    if left <= 0 or not select.select([self.process.stdout], [], [], left)[0]:
                        raise TimeoutError("no reply")
                    piece = os.read(self.process.stdout.fileno(), 65536)
                    if not piece:
                        raise OSError("the script process ended")
                    out += piece
                return out
            except BaseException:
                self.stop()
                raise
