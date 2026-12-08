"""Track keyword safety-gate blocks, classify triggers, queue whitelist candidates.

Pure functions are side-effect free. I/O is isolated under the '# --- I/O ---' marker.
This module never modifies any gate rule.
"""

# --- Pure ---

TRIGGERS = ("quoted-history", "real-intent", "unknown")
DECISIONS = ("whitelisted", "confirmed-block", "pending")


def classify_trigger(block):
    """Return 'quoted-history', 'real-intent' or 'unknown' for a block."""
    where = block.get("keyword_found_in")
    intent = block.get("intent_matches")
    if where == "quoted" and intent is False:
        return "quoted-history"
    if where in ("current", "both") and intent is True:
        return "real-intent"
    return "unknown"


def _with_ids(blocks):
    out = []
    for i, b in enumerate(blocks, start=1):
        nb = dict(b)
        nb["id"] = "blk-%03d" % i
        out.append(nb)
    return out


def record_block(blocks, block):
    """Return a NEW list with block appended and id assigned by position."""
    return _with_ids(list(blocks) + [dict(block)])


def decide(blocks, block_id, decision):
    """Return a NEW list with block_id's decision set. Invalid input = unchanged copy."""
    if decision not in DECISIONS:
        return _with_ids(blocks)
    if block_id not in {b.get("id") for b in blocks}:
        return _with_ids(blocks)
    out = []
    for b in blocks:
        nb = dict(b)
        if nb.get("id") == block_id:
            nb["decision"] = decision
        out.append(nb)
    return _with_ids(out)


def pending_whitelist(blocks):
    """Blocks classified 'quoted-history' whose decision is 'pending' or unset."""
    return [
        b for b in blocks
        if classify_trigger(b) == "quoted-history"
        and b.get("decision", "pending") == "pending"
    ]


def false_positive_rate(blocks):
    """Share of decided blocks that are 'whitelisted'; 0.0 when none decided.
    'pending' is not a decision — it means no decision has been made yet."""
    decided = [b for b in blocks if b.get("decision") in ("whitelisted", "confirmed-block")]
    if not decided:
        return 0.0
    whitelisted = sum(1 for b in decided if b.get("decision") == "whitelisted")
    return whitelisted / len(decided)


def summarize(blocks):
    by_trigger = {t: 0 for t in TRIGGERS}
    for b in blocks:
        by_trigger[classify_trigger(b)] = by_trigger.get(classify_trigger(b), 0) + 1
    decided = sum(1 for b in blocks if b.get("decision") in ("whitelisted", "confirmed-block"))
    whitelisted = sum(1 for b in blocks if b.get("decision") == "whitelisted")
    return {
        "total": len(blocks),
        "by_trigger": by_trigger,
        "decided": decided,
        "whitelisted": whitelisted,
        "pending": len(pending_whitelist(blocks)),
    }


# --- I/O ---

import json
import os


def load_blocks(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (ValueError, OSError):
        return []
    return data if isinstance(data, list) else []


def save_blocks(blocks, path):
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(blocks, fh, indent=2)
        fh.write("\n")


def _main():
    import argparse

    parser = argparse.ArgumentParser(description="Gate false-positive tracker")
    parser.add_argument("--blocks", required=True, help="path to blocks JSON file")
    parser.add_argument("--action", required=True,
                        choices=["record", "list", "decide", "summary"])
    parser.add_argument("--json", help="JSON object for record")
    parser.add_argument("--id", help="block id for decide")
    parser.add_argument("--decision", choices=DECISIONS, help="decision for decide")
    args = parser.parse_args()

    blocks = load_blocks(args.blocks)

    if args.action == "record":
        block = json.loads(args.json)
        blocks = record_block(blocks, block)
        save_blocks(blocks, args.blocks)
        saved = blocks[-1]
        print("recorded %s trigger=%s" % (saved["id"], classify_trigger(saved)))
    elif args.action == "list":
        for b in blocks:
            print("%s trigger=%s decision=%s" % (
                b.get("id"), classify_trigger(b), b.get("decision", "pending")))
    elif args.action == "decide":
        blocks = decide(blocks, args.id, args.decision)
        save_blocks(blocks, args.blocks)
    elif args.action == "summary":
        s = summarize(blocks)
        print("total=%d quoted-history=%d real-intent=%d whitelisted=%d pending=%d fp_rate=%s" % (
            s["total"], s["by_trigger"]["quoted-history"],
            s["by_trigger"]["real-intent"], s["whitelisted"],
            s["pending"], ("%.2f" % false_positive_rate(blocks))))


if __name__ == "__main__":
    _main()
