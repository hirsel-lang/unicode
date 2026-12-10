"""Require the packed Unicode binding to have a pure authority card."""
import json
import sys


with open(sys.argv[1], encoding="utf-8") as source:
    binding, = json.load(source)["result"]["packages"]

if binding["id"] != "hirsel.ai/unicode@1":
    raise SystemExit(f"expected the packed Unicode binding, got {binding['id']}")

if any(row["authority"] for row in binding["bindings"]):
    raise SystemExit("Unicode binding gained authority")

card = binding["card"]
if card["verdict"] != "pure" or card["carried"]:
    raise SystemExit(f"Unicode authority verdict changed: {card['verdict']}")

for export, reach in card["reached"].items():
    if reach["kinds"] or reach["contained"] or reach["provided"] or reach["unresolved"] is not None:
        raise SystemExit(f"unexpected authority in {export}: {reach}")
