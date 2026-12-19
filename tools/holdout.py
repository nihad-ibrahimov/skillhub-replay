"""Secondary evaluation written after the 0.3 decision rules were frozen."""

import tempfile
from pathlib import Path

from replay.engine import plan
from tests.test_replay import write

CASES = [
    (
        "Always write release announcements in Czech.",
        "Always write release announcements in Danish.",
        "Always write help pages in Danish.",
    ),
    ("Answer in English.", "Reply in Italian.", "Reply in English."),
    (
        "Never send invoices in Portuguese.",
        "Always send invoices in Portuguese.",
        "Always send invoices in Finnish.",
    ),
    (
        "The audit log is mandatory.",
        "Do not generate the audit log.",
        "Never delete the audit log.",
    ),
    (
        "A consent form is required.",
        "Never supply a consent form.",
        "Never supply an unsigned consent form.",
    ),
    (
        "A full transcript is forbidden.",
        "Always include a full transcript.",
        "Avoid creating a full transcript.",
    ),
    (
        "Always send product updates in Polish.",
        "Always send product updates in Swedish.",
        "Always send service alerts in Swedish.",
    ),
    (
        "A migration plan is compulsory.",
        "Do not prepare a migration plan.",
        "Never execute a migration plan.",
    ),
    (
        "All team announcements must be in Dutch.",
        "Always send team announcements in French.",
        "All deployment announcements must be in French.",
    ),
    (
        "A build manifest must accompany each release.",
        "Do not create a build manifest.",
        "Keep the build manifest.",
    ),
    (
        "For internal alerts, always reply in English.",
        "For internal alerts, always reply in Spanish.",
        "For external alerts, always reply in Spanish.",
    ),
    (
        "The billing summary must be provided.",
        "Never provide the billing summary.",
        "Do not email the billing summary.",
    ),
    (
        "Use Python for integration tests.",
        "Never use Python for integration tests.",
        "Never use Python for unit tests.",
    ),
    (
        "Always archive production logs.",
        "Never archive production logs.",
        "Never archive staging logs.",
    ),
    (
        "The customer expects all messages in English.",
        "Send all messages in Russian.",
        "Send all messages in English.",
    ),
    (
        "Always enable offline sync.",
        "Never enable offline sync.",
        "Do not disable offline sync.",
    ),
]


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for expected, index in [(True, 1), (False, 2)]:
            failed = []
            for n, row in enumerate(CASES, 1):
                write(root, "left", row[0])
                write(root, "right", row[index])
                result = plan(root, ai=True).report["analysis"]
                if result["warning"] or result["truncated"]:
                    raise RuntimeError("Incomplete evaluation.")
                if bool(result["findings"]) != expected:
                    failed.append(n)
            print(
                "Conflict" if expected else "Compatible",
                len(CASES) - len(failed),
                "/",
                len(CASES),
                "missed indices",
                failed,
            )


if __name__ == "__main__":
    main()
