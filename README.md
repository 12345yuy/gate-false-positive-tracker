# gate-false-positive-tracker

A small shell for recording keyword-gate blocks, splitting quoted-history triggers from real-intent triggers, and queueing likely false positives for human review.

## Where the idea comes from

On the night of 2026-12-06 into 2026-12-07, a nightly batch lost three summaries. A keyword safety gate had fired on words that appeared only inside quoted history logs — text the pipeline carried along for context, not text the summaries themselves intended. Nothing in the summaries' own intent matched the gate. The items were dropped anyway, and the loss was only noticed the next morning.

The lesson was not "the gate is bad." It was that the gate produced one undifferentiated verdict, so nobody could tell a genuine block from a block triggered by quoted material. The fix that came out of that night: record every block as a row, mark whether the trigger came from quoted history or from the item's current intent, and only route the likely false positives (quoted-history triggers) into a queue where a person can decide. Keep the gate rules untouched; change what gets recorded about each block.

## How it differs from adjacent tools

Antivirus false-positive centers collect reports about vendor malware signatures across many users. This tracker is narrower: it is about keyword-gate blocks inside one's own pipeline, where the operator owns both the gate and the data. Its distinguishing pieces are the quoted-history vs real-intent classification at record time and the whitelist pending queue that holds likely false positives until a human says yes or no.

## Design notes

- Shell only. It records, classifies, and queues; it never edits or relaxes gate rules.
- One JSON ledger file (`blocks.json`, a list of block records). Append-only by habit.
- Every value in this repo is an example value. No real gate output is committed.
- Classification is a label, not a truth claim: a human confirms before anything reaches the whitelist.

## Usage

```sh
python src/gate_false_positive_tracker.py --blocks blocks.json --action record --json '{"keyword_found_in": "quoted", "intent_matches": false}'
python src/gate_false_positive_tracker.py --blocks blocks.json --action list
python src/gate_false_positive_tracker.py --blocks blocks.json --action decide --id blk-001 --decision whitelisted
python src/gate_false_positive_tracker.py --blocks blocks.json --action summary
```

`decide` takes `--decision whitelisted | confirmed-block | pending`. `summary` prints one line with totals, per-trigger counts, whitelisted count, pending count and the false-positive rate (whitelisted share of decided blocks; `pending` does not count as decided).

## Tests

```sh
python -m unittest discover -s test -v
```

## License

MIT. See LICENSE.
