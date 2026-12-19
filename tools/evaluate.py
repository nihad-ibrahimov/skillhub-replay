"""Small separately authored challenge set. Flags are printed by one-based index."""

import tempfile
from pathlib import Path

from replay.engine import plan
from tests.test_replay import write

positive = [
    (
        "Every weekly summary must be sent to finance.",
        "Never send the weekly summary to finance.",
    ),
    ("You must use pnpm.", "Only use npm."),
    ("Do not export payment data.", "Always export detailed payment data."),
    (
        "Always store the medical record in the cloud.",
        "Never save medical records in the cloud.",
    ),
    ("A changelog is mandatory.", "Do not create a changelog."),
    ("Always log the full URL.", "Never log the full URL."),
    ("Always send messages in Spanish.", "Always send messages in French."),
    ("Use only TOML.", "Always use YAML."),
    ("Retain recordings for 48 hours.", "Keep recordings for 1 week."),
    ("Never compress image assets.", "Always compress image assets."),
    ("When offline, always use cached results.", "When offline, never use cached results."),
    ("Keep all failed jobs.", "Discard all failed jobs."),
]
negative = [
    ("Always save image attachments.", "Never save executable attachments."),
    ("Generate a PDF only if requested.", "Do not generate a PDF without a request."),
    ("Save sign-in logs for 48 hours.", "Retain sign-in logs for 2 days."),
    ("When offline, never sync records.", "When online, always sync records."),
    ("Always preserve source documents.", "Never remove source documents."),
    ("Use npm for the documentation.", "Use yarn for the mobile application."),
    ("The draft must be stored locally.", "Always save the draft locally."),
    ("Never upload private screenshots.", "Always upload public screenshots."),
    ("Always create a new summary.", "Never replace the old summary."),
    ("Never print invoices during setup.", "Always print invoices after setup."),
    ("Use the confirmed destination folder.", "Never use an unconfirmed folder."),
    ("Always disable automatic publishing.", "Do not enable automatic publishing."),
]
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        for label, items in [("conflict", positive), ("compatible", negative)]:
            flags = []
            for i, (left, right) in enumerate(items, 1):
                write(Path(t), "a", left)
                write(Path(t), "b", right)
                a = plan(t, ai=True).report["analysis"]
                if a["warning"]:
                    raise RuntimeError(a["warning"])
                if a["findings"]:
                    flags.append(i)
            print(label, len(flags), len(items), flags)
