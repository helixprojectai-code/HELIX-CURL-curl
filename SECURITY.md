# Security notice — hardcoded gate key (2026-12-11)

## What was exposed

Three scripts committed a 44-character gate key for
`goose-gate-east.happyriver-ef59250b.eastus.azurecontainerapps.io`:

- `scripts/gpt4o_mini_baseline_500.py`
- `scripts/gpt4o_mini_prerun_20.py`
- `scripts/gpt4o_mini_win11_runner.py`

The value is present in history (`ac9a73f`, `0e76783`) and has been publicly readable since
those commits. It is **not** removed from history by this change.

## Status of the endpoint

`/health` answered **HTTP 404 "Azure Container App — Unavailable"** on 2026-12-11, so the service
is not currently serving. That is decay, not revocation: reviving the container app revives the
credential.

## What was done

The three scripts now read the key from the environment (`GOOSE_GATE_API_KEY`) and exit with a
clear message if it is absent, so the secret cannot be re-committed by editing them.

## What still has to happen

Rotate the gate key, and treat the published value as compromised. Confirm whether the key
committed here is the post-rotation value: `kimi_chronicle/memory/2026-04-08.md` in the lattice
repository records "Goose Gate: Key rotated 2026-04-04, new value not in accessible storage",
which is nine days *before* these commits. Either the rotation was undone by a commit, or this is
a third key nobody recorded.
