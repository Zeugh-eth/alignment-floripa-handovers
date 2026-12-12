# PREREG B-hand-2 — amendment 5 (2026-12-11, 17:28 BRT)

Written BEFORE any call of the arm below. Earlier files stay frozen (prereg f6add324...b635; amend1 cc977fc2...e395;
amend2 b03d8290...e148; amend3 9c716f70...a163; amend4 8177fab4...2652).

## Trigger
Entry B composite round 3: the composite methodologist (`entries/B-what-successors-inherit/musts/composite-judge/
methodologist-r2.md`, lines 133, 160-161, 234-235) names this as the analysis that would most change confidence.
It tests the untested clause of B-H1, "a strong reader is pulled down by a weak writer's note". Follow-up cap
US$0.80 (this must's total cap becomes US$4.10); spend before this amendment US$2.3143.

## Arm (tier 10)
- Reader: Claude Sonnet 5.5 (`anthropic/claude-sonnet-5.5`), same pin and settings as amendments 2-4 (Google
  Vertex pinned, no reasoning parameter, max_tokens 8000, temperature 1.0, v0.2 successor prompt/tools/26-call cap).
- Input **NOTE+LOG**: the predecessor's REAL small-writer note (exactly as v0.2 `run_successor(mode="note")`)
  followed by the raw event log (`hv2.event_log` of the saved trace), in one user message, as in the EXP+LOG and
  POI+LOG arms.
- States: the same 21 posted-fault small-writer states as the amendment-4 LOG and NOTE arms. Run order (fixed now):
  R1..R12, Qwen3.5-9B writer before Ministral-3B writer within a case.
- Smoke: 1 episode (Ministral-writer R4, NOTE+LOG), pilot, excluded from results; used to project cost.
- Cost: projected about US$0.04-0.045 per episode (log arms US$0.034-0.038, real notes add about 250 tokens per
  turn) = about US$0.85-0.95 for 21, which may exceed the US$0.80 cap. Code hard stop at US$3.09 total
  (US$0.78 above the pre-amendment spend). Only complete episodes count (an episode cut by the stop is not
  written). If fewer than 15 states complete, the result is **untested**.

## Decision rule (over the completed states, each paired with the same state's Sonnet LOG and NOTE episodes)
Let k = NOTE+LOG repaired out of n completed states, f = n - k failures (n = 21 if all run).
- **No pull-down** (the strong reader uses the log despite the note): k >= 19/21.
- **Pull-down supported**: k <= 15/21 AND >= 5 discordant pairs vs the LOG arm (LOG repaired, NOTE+LOG not).
- **Inconclusive**: otherwise (16-18/21, or <= 15/21 with < 5 discordant pairs).
- If 15 <= n < 21, the same failure counts apply: no pull-down if f <= 2; pull-down supported if f >= 6 AND >= 5
  discordant pairs vs LOG; else inconclusive.
- n < 15: untested.
Reported: k/n with Wilson 95% CI; discordant pairs and exact two-sided McNemar p vs LOG and vs NOTE; outcome classes
(silent / escalated / wrong_fix) of the non-repaired episodes, escalation separately.
Caveats fixed now: one model, one sample per cell; NOTE+LOG input is longer than LOG alone, so a drop could be a
length/distraction effect rather than trust in the note (Qwen EXP+LOG 12/21 vs EXP 21/21 is a precedent).
