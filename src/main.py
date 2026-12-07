"""Command-line entry point for the Card Settlement challenge."""

import json
import sys
from pathlib import Path

from report import render_report
from settlement import settle


def main(feed_path: Path, output_dir: Path) -> None:
    feed = json.loads(feed_path.read_text(encoding="utf-8-sig"))
    result = settle(feed)
    (output_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (output_dir / "index.html").write_text(render_report(result), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
