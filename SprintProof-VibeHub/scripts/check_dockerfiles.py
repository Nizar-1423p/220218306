"""Container rules from the course: pinned base image (no latest) and a non-root user.

Used by CI (security job). Exit code 1 means a rule is broken.
"""
import pathlib
import re
import sys

problems = []
for path in sorted(list(pathlib.Path(".").glob("Dockerfile")) + list(pathlib.Path(".").glob("*/Dockerfile"))):
    text = path.read_text()
    for line in text.splitlines():
        m = re.match(r"FROM\s+(\S+)", line.strip(), re.I)
        if m and (":" not in m.group(1) or m.group(1).endswith(":latest")) and m.group(1) != "scratch":
            problems.append(f"{path}: base image '{m.group(1)}' is not pinned to a version")
    if not re.search(r"^USER\s+(?!root\b)\S+", text, re.M):
        problems.append(f"{path}: no non-root USER instruction")
for p in problems:
    print("FAIL", p)
print("Dockerfile rules:", "FAILED" if problems else "OK")
sys.exit(1 if problems else 0)
