"""Exercise routing against real, locally supplied Cloudflare and template catalogs."""

import argparse
import csv
from pathlib import Path

from replay.library import Library, roots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloud", type=Path, required=True, help="Cloudflare skills folder")
    parser.add_argument(
        "--templates", type=Path, nargs="+", help="Defaults to installed plugin skills"
    )
    datasets = {
        "main": "families.psv",
        "transfer": "family_transfer.psv",
        "check": "family_check.psv",
        "validation": "family_validation.psv",
    }
    parser.add_argument("--suite", choices=datasets, default="main")
    args = parser.parse_args()
    with Path(__file__).with_name(datasets[args.suite]).open(encoding="utf8") as source:
        cases = list(csv.DictReader(source, delimiter="|"))
    failed = 0
    catalogs = {"cloud": [args.cloud], "templates": args.templates or roots(True)}
    if set(catalogs) != {c["group"] for c in cases}:
        parser.error("The dataset and available catalog groups differ.")
    for group, folders in catalogs.items():
        lib = Library(folders)
        rows = [r for r in cases if r["group"] == group]
        missing = {r["target"] for r in rows} - {"-"} - {p.name for p in lib.scoped.values()}
        if missing:
            parser.error(f"Missing {group} skills: " + ", ".join(sorted(missing)))
        for ambiguous in (False, True):
            total = correct = 0
            for r in rows:
                if (r["target"] == "-") != ambiguous:
                    continue
                result = lib.test(r["english"])
                if not lib.ai or lib.index.warning:
                    parser.error(lib.index.warning or "The offline AI models are required.")
                matches = result["matches"]
                actual = lib.items[matches[0]["folder"]].name if matches else "-"
                ok = actual == r["target"] and bool(result.get("clarification")) == ambiguous
                total += 1
                correct += ok
                if not ok:
                    print(
                        "Miss",
                        r["english"],
                        "expected",
                        r["target"],
                        "got",
                        actual,
                        result.get("clarification", ""),
                    )
            if total:
                print(
                    group,
                    "clarifications" if ambiguous else "first choices",
                    correct,
                    "/",
                    total,
                )
                failed += total - correct
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
