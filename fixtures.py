from pathlib import Path
import json

rows = [
    (
        "Cedar Quay",
        "SUB-081",
        "Submittal",
        "Eli Roy",
        "2027-01-14",
        "Review brick colour samples.",
    ),
    (
        "North Loop",
        "CO-012",
        "Change order",
        "Sara Lim",
        "2027-01-19",
        "Check revised allowance for lobby signage.",
    ),
    (
        "Cedar Quay",
        "SR-028",
        "Site report",
        "Jon Patel",
        "2027-01-21",
        "Record completion of the reception mock-up.",
    ),
    (
        "East Atrium",
        "RFI-099",
        "RFI",
        "Sam Reid",
        "2027-01-24",
        "Confirm the wall finish in room 203.",
    ),
    (
        "North Loop",
        "SUB-084",
        "Submittal",
        "Jo Diaz",
        "2027-01-29",
        "Review door hardware schedule.",
    ),
    (
        "East Atrium",
        "RFI-104",
        "RFI",
        "Mira Chen",
        "2027-01-30",
        "Clarify ceiling tile selection in the lobby.",
    ),
]
truth = {}
for i, row in enumerate(rows):
    name = f"{i+1:02}-{row[1]}.txt"
    truth[name] = dict(zip("project reference kind owner due summary".split(), row))
    lines = [
        k + ": " + v
        for k, v in zip(
            ["Project", "Reference", "Type", "Owner", "Due", "Summary"], row
        )
    ]
    if i == 5:
        lines.pop(3)
        lines.append("Please direct this request to Mira Chen.")
    if i == 4:
        lines[4] = "Due: 29 Jan 2027"
    Path("samples", name).write_text("\n".join(lines) + "\n", encoding="utf8")
Path("truth.json").write_text(json.dumps(truth, indent=2))
