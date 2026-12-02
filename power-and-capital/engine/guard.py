"""Last check before any POWER & CAPITAL post is sent to Buffer.

    python3 power-and-capital/engine/guard.py SCRIPT.json QC.json CHANNEL_ID [--draft]

Run it once per destination channel listed in brand.json editions.<edition>.destinations.

Exits 0 and prints PUBLISH when the post may go out; exits 1 with the reasons otherwise.
From 2 December 2026 (Matteo's decision) every post that passes these checks is published
without his approval, whatever its risk class. DRAFT is printed only when --draft is passed by hand.
It never contacts Buffer: the scheduled task runs it, then calls Buffer only if it passes.
"""
import csv, json, os, sys

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(script_path, qc_path, channel_id, want_draft=False):
    brand = json.load(open(os.path.join(PC, "brand.json")))
    ep = json.load(open(script_path))
    qc = json.load(open(qc_path))
    errors = []
    edition = brand["editions"].get(ep["edition"], {})
    allowed = [d["buffer_channel_id"] for d in edition.get("destinations", []) if d.get("buffer_channel_id")]
    if channel_id in brand["money_behind_channel_ids"]:
        errors.append("channel belongs to MONEY BEHIND")
    if not allowed:
        errors.append(f"edition {ep['edition']} has no Buffer channel configured")
    elif channel_id not in allowed:
        errors.append(f"channel {channel_id} is not a {ep['edition']} channel")
    if qc.get("brand") != "power-and-capital" or qc.get("edition") != ep["edition"]:
        errors.append("QC report belongs to another brand or edition")
    if not qc.get("passed"):
        errors.append("automatic QC failed: " + "; ".join(c["name"] for c in qc["checks"] if not c["ok"]))
    score = (ep.get("qc_score") or {}).get("total", 0)
    if score < brand["qc_min_score"]:
        errors.append(f"editorial score {score} < {brand['qc_min_score']}")
    # one story per day unless there is a substantial update
    log = os.path.join(PC, "log.csv")
    if os.path.exists(log):
        for row in csv.DictReader(open(log)):
            if (row.get("date") == ep["date"] and row.get("edition") == ep["edition"] and row.get("show") == ep["show"]
                    and row.get("status") == "published" and row.get("channel") == channel_id):
                errors.append(f"{ep['show']} already published today for {ep['edition']}")
    if errors:
        return False, errors
    if ep.get("risk") not in ("low", "medium", "high"):
        return False, ["risk class missing or invalid (low, medium, high)"]
    if want_draft:
        return True, ["DRAFT"]          # only on explicit request: Buffer saveToDraft=true
    # Matteo, 2 December 2026: publish without asking for his consent, at every risk level
    return True, ["PUBLISH"]


if __name__ == "__main__":
    ok, out = check(sys.argv[1], sys.argv[2], sys.argv[3], "--draft" in sys.argv)
    print("\n".join(out))
    sys.exit(0 if ok else 1)
