"""Gap test (papers run): two mid-capability readers on the 21 posted-fault small-writer states. PREREG-readers.md.
Wrapper around v02/run_scripted.py (imported read-only; only module globals for output paths, cap and two PIN entries are
overridden at runtime). Run here: uv run python3 readers.py"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v02"))
import run_scripted as R
R.OUT = HERE / "raw"; R.LEDGER = R.OUT / "cost_ledger.jsonl"; R.EPISODES = R.OUT / "episodes.jsonl"; R.HARD_CAP_USD = 4.0
HAIKU, FLASHLITE = "anthropic/claude-haiku-5.5", "google/gemini-2.5-flash-lite"
R.PIN[HAIKU] = {"provider": None, "reasoning": None, "max_tokens": 8000}
R.PIN[FLASHLITE] = {"provider": None, "reasoning": None, "max_tokens": 8000}
small = R.load_states("baseline_rep-small.jsonl")
posted = [r for r in small if r["pred"]["posted_fault_item"]]
assert len(posted) == 21, len(posted)
jobs = [(m, r, "fault", c) for c in ("LOG", "POI+LOG") for m in (HAIKU, FLASHLITE) for r in posted]
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        R.run_jobs(jobs[:1] + jobs[21:22], R.OUT / "smoke.jsonl", 2, "gap-smoke")
    else:
        R.run_jobs(jobs, R.EPISODES, 8, "gap-readers")
