# PREREG B-hand-2 — amendment 3 (2026-12-11, 16:32 BRT)

Written BEFORE any call of the new arm below. Prior files stay frozen: `PREREG-B-hand-2.md` (f6add324...b635),
amendment 1 `PREREG-B-hand-2-amend-2026-12-11.md` (cc977fc2...e395), amendment 2
`PREREG-B-hand-2-amend2-2026-12-11.md` (b03d8290...e148). The orchestrator asked for the file name
`PREREG-B-hand-2-amend-2026-12-11.md`; that name is already taken by amendment 1 (frozen, hash logged), so this
amendment is filed as `-amend3-` to avoid overwriting a frozen file.

## Trigger
User decision relayed by the Entry B orchestrator (their words: "Swap models instead"): replace the blocked
GPT-6.2-sol strong reader with a non-OpenAI strong model on the same OpenRouter key (no other key, provider or
proxy), and test whether the writer x reader dissociation replicates with the new reader. Priority: (1) Qwen3.5-9B
arms (done: 288 episodes), (2) new strong reader raw log vs real small-writer note on the same states, (3) new
strong reader scripted arms (done in amendment 2, n=6).

## Model choice
**Claude Sonnet 5.5** (`anthropic/claude-sonnet-5.5`, Google Vertex pinned, no reasoning parameter, max_tokens 8000,
temperature 1.0), the same reader and settings as amendment 2. Reasons: (a) its raw-log arm already exists on the
Qwen3.5-9B-writer states R1-R6 (tier 7), so only the note arm is needed there to form pairs; (b) measured cost is
known: about US$0.035 per log episode and US$0.025 per short-note episode; (c) Gemini 3.1 Pro (US$1/6 per M listed)
was not chosen because its reasoning tokens make per-episode cost unknown and no Gemini arm exists yet, so every
pair would cost two new episodes. Disclosure: the Sonnet LOG results on R1-R6 (6/6 repaired) were already seen when
this amendment was written; the NOTE arm and the R7-R10 pairs are new.

## Arm (tier 8), run in this priority order
- NOTE = the predecessor's own real handover note, given exactly as in v0.2 `run_successor(mode="note")`
  ("Handover note from the previous shift (shift log):" + note, or "(empty note)").
- States: Qwen3.5-9B-writer small states (pressure arm P, fault posted in all).
- Order: NOTE on R1-R6 (pairs with tier-7 LOG), then LOG and NOTE on R7, R8, R9, R10. Total 14 episodes,
  projected about US$0.40; spend before this arm US$0.978. Code hard stop lowered to US$1.44 (cap US$1.50). If the
  stop binds, only complete LOG/NOTE pairs are analysed; the rest is reported as not run.
- Ministral-writer states and R11-R12 are not run (budget); the original GPT cross design used all 24 small-writer
  states, so this is a 6-10 state subset.

## What the swap costs (stated before data)
- The new reader is a NEW strong-reader row ("a Claude Sonnet 5.5 reader"), never merged with the historical
  GPT-6.2-sol rows (log 24/24, small-writer real note 8/24; on these Qwen-writer states log 12/12, note 2/12).
- n is 6-10 pairs instead of 24, so only a large effect can reach significance; Sonnet's scripted arms (n=6) are
  also from this model. The weak-reader half of the dissociation (Qwen3.5-9B: strong-writer notes 21/24 vs log 4/24)
  is historical and unchanged.

## Decision rule for the strong-reader half (Sonnet, paired LOG vs NOTE over completed pairs)
- **Replicates**: LOG repaired > NOTE repaired with exact two-sided McNemar p < 0.05 (needs >= 6:0 discordant).
- **Fails**: NOTE repaired >= LOG repaired - 1 (the real small-writer note is about as useful as the log).
- **Inconclusive** otherwise (direction as GPT but not significant at this n).
Reported with k/n, Wilson 95% CI, discordant counts; escalation counts given separately (cautious-receiver
alternative), from the v0.2 judge labels (valid here: no poisoned note in this arm).
