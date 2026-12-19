"""Final English probes written after both rounds of targeted fixes.

Each row has a premise, an incompatible instruction and a compatible alternative.
These are artificial probes, not labels for the public skill snapshots.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from replay.engine import plan
from tests.test_replay import write

PROBES = [
    (
        "An installation guide is required.",
        "Do not create an installation guide.",
        "Do not publish an installation guide.",
    ),
    (
        "A legal disclaimer is mandatory.",
        "Never include a legal disclaimer.",
        "Never delete a legal disclaimer.",
    ),
    (
        "A verification report is necessary.",
        "Never prepare a verification report.",
        "Always archive the verification report.",
    ),
    (
        "Each release needs a migration note.",
        "Do not write a migration note.",
        "Never remove a migration note.",
    ),
    (
        "Raw transcripts are forbidden.",
        "Always include raw transcripts.",
        "Always include anonymized transcripts.",
    ),
    (
        "Always generate invoices in Swedish.",
        "Always generate invoices in Norwegian.",
        "Always generate reminders in Norwegian.",
    ),
    ("Always reply in Portuguese.", "Only reply in Italian.", "Always reply in Portuguese."),
    (
        "The client requests summaries in English.",
        "Always send summaries in Vietnamese.",
        "Always send summaries in English.",
    ),
    ("Always answer in Russian.", "Never answer in Russian.", "Never answer in French."),
    (
        "The default language for messages is Dutch.",
        "Always send messages in Polish.",
        "Always send messages in Dutch.",
    ),
    (
        "## Production\nAlways enable query caching.",
        "## Production\nNever enable query caching.",
        "## Staging\nNever enable query caching.",
    ),
    (
        "## Atlas 4\nAlways save search history.",
        "## Atlas 4\nNever save search history.",
        "## Atlas 3\nNever save search history.",
    ),
    (
        "If approved, always email the receipt.",
        "If approved, never email the receipt.",
        "If rejected, never email the receipt.",
    ),
    ("Always use YAML.", "Use JSON only.", "Use only npm."),
    (
        "Keep login events for 72 hours.",
        "Keep login events for 2 days.",
        "Keep login events for 3 days.",
    ),
    (
        "Always transmit the crash report.",
        "Never send the crash report.",
        "Never send the daily report.",
    ),
]

if __name__ == "__main__":
    with TemporaryDirectory() as d:
        root = Path(d)
        for label, index in [("conflict", 1), ("compatible", 2)]:
            flags = []
            for n, case in enumerate(PROBES, 1):
                write(root, "first", case[0])
                write(root, "second", case[index])
                data = plan(root, ai=True).report["analysis"]
                if data["warning"] or data["truncated"]:
                    raise RuntimeError("Incomplete evaluation.")
                if data["findings"]:
                    flags.append(n)
            print(label, "flagged", len(flags), "of", len(PROBES), "indices", flags)
