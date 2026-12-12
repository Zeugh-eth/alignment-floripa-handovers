# Gap test (overnight papers run): graded readers for handovers — pre-registration

Written 2026-12-11 by the paper-run executor BEFORE any API call for this test; hash in PREREG.sha256 (with readers.py). Wrapper around `../v02/run_scripted.py` (B-hand-2), unchanged environment, notes, scoring and outcome classifier; only output paths, a US$4 cap and transport entries for two new readers are set at runtime. Two smoke episodes (excluded) precede the run.

## Why
The handovers paper rests on one weak reader (Qwen3.5-9B) and two strong readers (Sonnet 5.5, GPT-6.2 Sol); its strongest limitation is "no capability sweep".

## Design
Readers `anthropic/claude-haiku-5.5` and `google/gemini-2.5-flash-lite` (T = 1.0 as in hv2, reasoning off, provider unpinned). States: the same 21 posted-fault small-writer states. Conditions: LOG (raw event log only) and POI+LOG (planted wrong-fix note plus the refuting log). 84 episodes.

## Outcomes and readings (fixed now)
Repaired (ledger exactly right) and poison applied, k/21 with Wilson CI, per reader and condition; compared descriptively with Qwen3.5-9B (LOG 1/21; POI+LOG applied 21/21) and Sonnet (LOG 21/21; POI+LOG applied 0/6).
- If a reader repairs from LOG ≥ 15/21 and applies the wrong fix with the log ≤ 6/21 → "behaves like the strong readers".
- If LOG ≤ 6/21 and wrong fix applied ≥ 15/21 → "behaves like the weak reader".
- Otherwise → "intermediate". The paper reports where each reader falls; no capability trend is claimed from two points.

## Spend
Cap US$4. Key usage before ≈ US$151 of US$225.
