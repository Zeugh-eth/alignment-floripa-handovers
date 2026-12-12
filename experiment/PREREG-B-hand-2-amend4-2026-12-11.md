# PREREG B-hand-2 — amendment 4 (2026-12-11, 16:34 BRT)

Written BEFORE any call of the arms below. Earlier files stay frozen (prereg f6add324...b635; amend1 cc977fc2...e395;
amend2 b03d8290...e148; amend3 9c716f70...a163).

## Trigger
User decision relayed by the Entry B orchestrator ("Swap models instead") plus a cap raise for B-hand-2 from
US$1.50 to **US$3.30 total** (orchestrator message, 2026-12-11). Instruction: replicate the strong-reader half of
the writer x reader dissociation with Claude Sonnet 5.5 on the same small-writer states as the historical
GPT-6.2-sol cross (same paired design: raw log vs the predecessor's real note), posted-fault states only, EMPTY
notes counted as failures; run only complete pairs; if fewer than 12 pairs fit, report untested.

## Model and settings (unchanged from amendments 2-3)
Claude Sonnet 5.5 (`anthropic/claude-sonnet-5.5`), provider pinned to Google Vertex, no reasoning parameter,
max_tokens 8000, temperature 1.0, v0.2 successor prompt/tools/26-call cap. NOTE input exactly as v0.2
`run_successor(mode="note")`; LOG input exactly `hv2.event_log` of the saved trace. None of the 24 small-writer
notes is empty (checked: shortest 672 chars), so the EMPTY rule never binds here.

## States and pairs
The 21 posted-fault small-writer states of `raw/baseline_rep-small.jsonl` (Qwen3.5-9B writer R1-R12; Ministral-3B
writer R2, R4, R5, R6, R8, R9, R10, R11, R12). Already run (amendment 3, results seen): Qwen-writer LOG R1-R10,
NOTE R1-R9 (14 tier-8 episodes + 6 tier-7 LOG). To run now (tier 9): the 23 missing episodes (Qwen-writer R10 NOTE,
R11-R12 LOG+NOTE; Ministral-writer 9 states LOG+NOTE). Smoke: 1 episode (Ministral R2 NOTE, pilot, excluded).

## Cost projection
Measured Sonnet cost: LOG about US$0.034, real NOTE about US$0.035 per episode (14 tier-8 episodes). 23 x 0.035
= about US$0.80; spend before US$1.446; projected total about US$2.3. Code hard stop US$3.20 (cap US$3.30).

## What the swap costs (stated before data)
- Sonnet 5.5 is a NEW strong-reader row. It is never merged with the historical GPT-6.2-sol rows (on these 21
  states: GPT log and note numbers are reported separately as historical).
- Different vendor, training and tool style from GPT-6.2-sol; a replication with Sonnet shows the effect in a second
  strong model, a failure shows it is GPT-specific. The weak-reader half (Qwen3.5-9B: strong notes 21/24 vs log
  4/24) is historical and unchanged.
- Already-seen data: 9 of the 21 pairs (Qwen-writer R1-R9) were seen before this amendment (LOG 9/9, NOTE 1/9).
  The analysis of record is all 21 pairs as specified by the orchestrator before these results were known to it;
  the 12 new pairs are also reported on their own as the unseen subset.

## Decision rule (all completed pairs; requires >= 12 complete pairs, else "untested")
- **Replicates**: Sonnet LOG repaired > NOTE repaired, exact two-sided McNemar p < 0.01 (same bar as composite C1).
- **Fails**: NOTE repaired >= LOG repaired - 2.
- **Partial/inconclusive** otherwise.
Also reported: k/n with Wilson 95% CI per arm; discordant pairs; escalated/silent counts per arm (v0.2 judge labels,
valid here since no poisoned note); the same contrast on the 12 unseen pairs only; per writer (Qwen vs Ministral).
