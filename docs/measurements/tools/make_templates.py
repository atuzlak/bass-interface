#!/usr/bin/env python3
"""(Re)generate templates/results.md and templates/comparison.md from targets.csv and
compare_metrics.csv.  --check: exit 1 if the committed templates are out of date."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bifmeas.compare import comparison_template  # noqa: E402
from bifmeas.report import results_template  # noqa: E402

TEMPLATES = HERE.parent / "templates"


def generated() -> dict[Path, str]:
    return {TEMPLATES / "results.md": results_template(),
            TEMPLATES / "comparison.md": comparison_template()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    stale = []
    for path, text in generated().items():
        if a.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path}")
    if stale:
        print("out of date: " + ", ".join(stale) + " (run make_templates.py)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
