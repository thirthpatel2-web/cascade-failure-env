"""The medium level. The grading code is shared and lives in graders.py."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graders import run_medium as run_task  # noqa: E402

if __name__ == "__main__":
    print(f"medium task score: {run_task()}")
