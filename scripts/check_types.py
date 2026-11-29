"""Run mypy over src and reject diagnostics outside the recorded baseline."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / ".github" / "mypy-baseline.json"


def main() -> int:
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--output=json"],
        capture_output=True,
        encoding="utf-8",
        cwd=ROOT,
    )
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode not in (0, 1):
        print(result.stdout, end="", file=sys.stderr)
        return result.returncode

    baseline = Counter(
        tuple(entry) for entry in json.loads(BASELINE.read_text(encoding="utf-8"))
    )
    current = Counter()
    for line in result.stdout.splitlines():
        issue = json.loads(line)
        if issue["severity"] != "error":
            continue
        path = issue["file"].replace("\\", "/")
        key = (path, issue["code"], issue["message"])
        current[key] += 1
        if current[key] > baseline[key]:
            print(
                f"{path}:{issue['line']}: {issue['message']} [{issue['code']}]",
                file=sys.stderr,
            )
    if result.returncode == 1 and not current:
        return 1
    added = sum((current - baseline).values())
    print(f"mypy reported {current.total()} diagnostics, including {added} new.")
    return bool(added)


if __name__ == "__main__":
    raise SystemExit(main())
