"""
Memory-efficient JSONL candidate loader.

Streams 100K+ candidate profiles from a JSONL file without loading
the entire 487MB file into memory at once.
"""

import json
import sys
from pathlib import Path
from typing import Generator, Dict, Any


def stream_candidates(jsonl_path: str) -> Generator[Dict[str, Any], None, None]:
    """Stream candidate profiles one at a time from a JSONL file.

    Args:
        jsonl_path: Path to the candidates.jsonl file.

    Yields:
        Dict containing a single candidate's full profile data.
    """
    path = Path(jsonl_path)
    if not path.exists():
        print(f"ERROR: Candidates file not found: {jsonl_path}", file=sys.stderr)
        sys.exit(1)

    with open(path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                candidate = json.loads(line)
                yield candidate
            except json.JSONDecodeError as e:
                print(f"WARNING: Skipping line {line_num}: {e}", file=sys.stderr)
                continue


def count_candidates(jsonl_path: str) -> int:
    """Count total candidates in the JSONL file (for progress reporting)."""
    count = 0
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                count += 1
    return count
