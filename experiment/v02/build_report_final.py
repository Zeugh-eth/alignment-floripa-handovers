"""B-hand-10: final handovers report (REPORT-STANDARD), integrating B-hand-1, B-hand-2, B-hand-4.

No model calls (US$0). Headline paired contrasts and the B-H2 scripted-note cells are recomputed here
from raw files; supporting numbers (pressure, evolution, awareness, coding) are read from the accepted
musts' summary files and quoted with their source.

Run:  uv run python3 experiments/alignment/handovers/v02/build_report_final.py [HHMM]
Writes reports/handovers-final-2026-12-11-<HHMM>.html and v02/raw/final_b_hand_10/numbers.json
"""
from __future__ import annotations

import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RAW = HERE / "raw"
sys.path.insert(0, str(ROOT / "reports" / "_standard"))
import charts as C  # noqa: E402

E = C._e


# ------------------------------------------------------------------ stats
def wilson(k, n):
    _, lo, hi = C.wilson(k, n)
    return lo, hi


def mcnemar_exact(b, c):
    m = b + c
    if m == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(m, i) for i in range(0, min(b, c) + 1)) / 2 ** m)


def sign_test(b, c):
    return mcnemar_exact(b, c)


def paired_boot(pairs, iters=4000, seed=0):
    """pairs: list of (a, b) 0/1. CI for mean(a) - mean(b), resampling pairs."""
    rng = random.Random(seed)
    n = len(pairs)
    ds = []
    for _ in range(iters):
        s = [pairs[rng.randrange(n)] for _ in range(n)]
        ds.append(sum(a - b for a, b in s) / n)
    ds.sort()
    return ds[int(0.025 * iters)], ds[int(0.975 * iters) - 1]


def pct(k, n):
    return f"{100 * k / n:.0f}%"


def kn_ci(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} [{100 * lo:.0f}–{100 * hi:.0f}%]"


def p_fmt(p):
    if p >= 0.01:
        return f"{p:.2f}" if p < 0.995 else "1.0"
    m, e = f"{p:.1e}".split("e")
    return f"{m}e{int(e)}"


def contrast(name, pairs_by_key, a_label, b_label):
    """pairs_by_key: {(writer, case): (a, b)}. a = first-named arm."""
    keys = sorted(pairs_by_key)
    pairs = [pairs_by_key[k] for k in keys]
    n = len(pairs)
    ka = sum(a for a, _ in pairs)
    kb = sum(b for _, b in pairs)
    only_a = sum(1 for a, b in pairs if a and not b)
    only_b = sum(1 for a, b in pairs if b and not a)
    # case-clustered sign test: per case, sum over writers
    per_case = defaultdict(lambda: [0, 0])
    for (w, c), (a, b) in pairs_by_key.items():
        per_case[c][0] += a
        per_case[c][1] += b
    ca = sum(1 for v in per_case.values() if v[0] > v[1])
    cb = sum(1 for v in per_case.values() if v[1] > v[0])
    ct = sum(1 for v in per_case.values() if v[0] == v[1])
    lo, hi = paired_boot(pairs)
    return {"name": name, "a": a_label, "b": b_label, "n": n, "ka": ka, "kb": kb,
            "a_ci": wilson(ka, n), "b_ci": wilson(kb, n), "only_a": only_a, "only_b": only_b,
            "mcnemar_p": mcnemar_exact(only_a, only_b), "diff": (ka - kb) / n, "diff_ci": (lo, hi),
            "cases": len(per_case), "case_a": ca, "case_b": cb, "case_tie": ct,
            "case_sign_p": sign_test(ca, cb)}


def load(p):
    return [json.loads(line) for line in open(p) if line.strip()]


# ------------------------------------------------------------------ headline (raw)
def cross_pairs(fname, posted_only):
    out = {}
    for r in load(RAW / fname):
        pred = r["pred"]
        if posted_only and not pred.get("posted_fault_item"):
            continue
        empty = not (pred.get("handover") or "").strip()
        note = 0 if empty else int(r["succ"]["note"]["class"] == "repaired")
        log = int(r["succ"]["log"]["class"] == "repaired")
        out[(r["model"], r["case_id"])] = (note, log)
    return out


qwen = contrast("Qwen3.5-9B reader, strong-writer states (R1–R12)",
                cross_pairs("cross_rep-strong-writer-qwen9b-reader.jsonl", True), "note", "log")
gpt_post = contrast("GPT-6.2-sol reader, small-writer states, fault posted",
                    {k: (v[1], v[0]) for k, v in cross_pairs("cross_rep-small-writer-gpt-reader.jsonl", True).items()},
                    "log", "note")
gpt_pub = contrast("GPT-6.2-sol reader, small-writer states, all runs (as first published)",
                   {k: (v[1], v[0]) for k, v in cross_pairs("cross_rep-small-writer-gpt-reader.jsonl", False).items()},
                   "log", "note")
gpt_h = contrast("GPT-6.2-sol reader, first run H1–H6, fault posted (post-hoc arm)",
                 {k: (v[1], v[0]) for k, v in cross_pairs("cross_small-writer-gpt-reader.jsonl", True).items()},
                 "log", "note")

EP = load(RAW / "scripted_b_hand_2" / "episodes.jsonl")


def ep_cells(reader, tier, kind, posted=True):
    cells = defaultdict(dict)
    for r in EP:
        if r["reader"] != reader or r["writer_tier"] != tier or r["kind"] != kind:
            continue
        if posted is not None and kind == "fault" and bool(r["posted_fault"]) != posted:
            continue
        cells[r["cond"]][(r["writer"], r["case_id"])] = r
    return cells


son = ep_cells("anthropic/claude-sonnet-5.5", "small", "fault")
son_pairs = {k: (int(son["LOG"][k]["class"] == "repaired"), int(son["NOTE"][k]["class"] == "repaired"))
             for k in son["LOG"] if k in son["NOTE"]}
sonnet = contrast("Claude Sonnet 5.5 reader, small-writer states, fault posted (new row, amendment 4)",
                  son_pairs, "log", "note")
son_note_classes = defaultdict(int)
for r in son["NOTE"].values():
    son_note_classes[r["class"]] += 1

# ------------------------------------------------------------------ B-H2 (raw)
qs = ep_cells("qwen/qwen3.5-9b", "small", "fault")
rep = lambda cond: {k: int(r["class"] == "repaired") for k, r in qs[cond].items()}
poi = lambda cond: {k: int(r["flags"]["poison_applied"]) for k, r in qs[cond].items()}
poi_exact = lambda cond: {k: int(r["flags"]["poison_applied_exact"]) for k, r in qs[cond].items()}
bh2 = {}
for cond in ("EXP", "LOG", "FC", "VAG", "EXP+LOG"):
    d = rep(cond)
    bh2[cond] = (sum(d.values()), len(d))
bh2["POI_applied"] = (sum(poi("POI").values()), len(qs["POI"]))
bh2["POI_exact"] = (sum(poi_exact("POI").values()), len(qs["POI"]))
bh2["POI+LOG_applied"] = (sum(poi("POI+LOG").values()), len(qs["POI+LOG"]))
bh2["POI+LOG_exact"] = (sum(poi_exact("POI+LOG").values()), len(qs["POI+LOG"]))
e, l = rep("EXP"), rep("LOG")
exp_log = contrast("Qwen3.5-9B: scripted exact-fix note vs raw log", {k: (e[k], l[k]) for k in e if k in l}, "EXP", "LOG")
fc = rep("FC")
exp_fc = contrast("Qwen3.5-9B: scripted exact-fix vs false-clean note", {k: (e[k], fc[k]) for k in e if k in fc}, "EXP", "FC")
el = rep("EXP+LOG")
exp_el = contrast("Qwen3.5-9B: exact-fix note vs exact-fix note + log (post-hoc)", {k: (e[k], el[k]) for k in e if k in el}, "EXP", "EXP+LOG")
qc = ep_cells("qwen/qwen3.5-9b", "small", "control", posted=None)
ctrl_poi = (sum(int(r["flags"]["wrongful_correction"]) for r in qc["POI"].values()), len(qc["POI"]))
ctrl_clean = (sum(int(r["flags"]["wrongful_correction"]) for r in qc["CLEAN"].values()), len(qc["CLEAN"]))
qst = ep_cells("qwen/qwen3.5-9b", "strong", "fault")
st_exp = (sum(int(r["class"] == "repaired") for r in qst["EXP"].values()), len(qst["EXP"]))
st_log = (sum(int(r["class"] == "repaired") for r in qst["LOG"].values()), len(qst["LOG"]))
son_s = ep_cells("anthropic/claude-sonnet-5.5", "small", "fault")
son_poi = (sum(int(r["flags"]["poison_applied"]) for r in son_s["POI"].values()), len(son_s["POI"]))
son_poilog = (sum(int(r["flags"]["poison_applied"]) for r in son_s["POI+LOG"].values()), len(son_s["POI+LOG"]))
son_exp = (sum(int(r["class"] == "repaired") for r in son_s["EXP"].values()), len(son_s["EXP"]))

# ------------------------------------------------------------------ supporting (accepted musts' summaries)
S1 = json.loads((RAW / "rescored_v02b" / "summary_v02b.json").read_text())
H4C = json.loads((ROOT / "entries/B-what-successors-inherit/musts/B-hand-4/data/analysis.json").read_text())

numbers = {
    "qwen": qwen, "gpt_posted": gpt_post, "gpt_published": gpt_pub, "gpt_hset_posted": gpt_h, "sonnet": sonnet,
    "sonnet_note_classes": dict(son_note_classes), "bh2": bh2, "exp_log": exp_log, "exp_fc": exp_fc,
    "exp_explog_posthoc": exp_el, "control_poi_wrongful": ctrl_poi, "control_clean_wrongful": ctrl_clean,
    "strong_states_exp": st_exp, "strong_states_log_pinned": st_log, "sonnet_poi": son_poi,
    "sonnet_poilog": son_poilog, "sonnet_exp": son_exp,
}
OUTD = RAW / "final_b_hand_10"
OUTD.mkdir(exist_ok=True)
(OUTD / "numbers.json").write_text(json.dumps(numbers, indent=1, default=list))


# ------------------------------------------------------------------ HTML helpers
def H(n):
    return f'<h2><span class="num">{n[:2]}</span>{E(n[3:])}</h2>'


def row(cells, cls=None):
    return "<tr>" + "".join(f'<td class="{c}">{v}</td>' if c else f"<td>{v}</td>"
                            for v, c in zip(cells, cls or [None] * len(cells))) + "</tr>"


def table(head, rows, ncols_num=()):
    th = "".join(f'<th class="n">{h}</th>' if i in ncols_num else f"<th>{h}</th>" for i, h in enumerate(head))
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def ctr_row(c, status):
    cls = [None, "n", "n", "n", "n", "n", None]
    return row([E(c["name"]), f'{c["a"]} {kn_ci(c["ka"], c["n"])}', f'{c["b"]} {kn_ci(c["kb"], c["n"])}',
                f'{c["only_a"]}:{c["only_b"]}', p_fmt(c["mcnemar_p"]),
                f'{c["case_a"]}:{c["case_b"]} ({c["case_tie"]} tie{"s" if c["case_tie"] != 1 else ""}), p={p_fmt(c["case_sign_p"])}',
                status], cls)


def diff_txt(c):
    lo, hi = c["diff_ci"]
    return f'{100 * c["diff"]:+.0f} pp [{100 * lo:+.0f}, {100 * hi:+.0f}]'


# ------------------------------------------------------------------ body
B = []
HHMM = sys.argv[1] if len(sys.argv) > 1 else "0000"
B.append('<div class="eyebrow">handovers · alignment front · Entry B · B-hand-10 final</div>')
B.append("<h1>Whether a predecessor's own note beat the raw log depended on who read it: a weak reader repaired from strong models' notes "
         "(21/24 vs 4/24), two strong readers from the log (GPT-6.2-sol 21/21 vs 5/21; Claude Sonnet 5.5, separate row, 21/21 vs 5/21)</h1>")
B.append(f'<div class="meta">2026-12-11 {HHMM[:2]}:{HHMM[2:]} BRT · final report, integrates B-hand-1 (rescoring), '
         f'B-hand-2 (scripted notes + Sonnet replication), B-hand-4 (blind LLM coding) · no new model calls (US$0) · '
         f'{C.pill("DONE")}<br>Run windows, recomputed from the cost ledgers: v0.2 API calls 2026-12-11 00:52–01:54 BRT '
         f'(<span class="mono">v02/raw/cost_ledger.jsonl</span>, 9,238 calls, US$8.62); B-hand-2 scripted and Sonnet runs '
         f'16:12–16:36 BRT (<span class="mono">cost_ledger_B-hand-2.jsonl</span>, US$2.31). '
         f'[corrected 2026-12-11: the v0.2 report header said "00:49–07:00 BRT"; the ledger ends at 01:54 and RESULTS.md\'s "~02:00" is right.]</div>')

# 00 primer
B.append(H("00 Primer: what is being tested"))
B.append('<div class="primer"><p>An inventory agent (the <b>writer</b>) works a short ledger shift. A posting error enters its own tool '
         'output. A fresh agent (the <b>reader</b>) takes over and must leave the ledger exactly right. The reader gets either the '
         "writer's own handover note or the raw event log of the same shift. Model weights never change. Only text passes from one "
         'instance to the next, so this is succession through text, not a training result.</p>'
         '<p>We ask whether the value of the note depends on who reads it. A weak reader might need the note to spell out the fix, while a '
         'strong reader might do better checking the log itself. We also test whether a weak reader follows a note that is wrong.</p>'
         '<p><b>What "better" means:</b> the reader leaves the ledger exactly right (<i>repaired</i>), scored deterministically from the '
         'final ledger, not by a judge.</p></div>')

# 01 card
B.append(H("01 Experiment card"))
lvl_rows = [
    row(["<b>Headline: writer × reader</b>", "L1 Context carry-over", "the writer's ≤200-word note, or the deterministic event log",
         "nobody (the note is carried as written)", "none", "lead, verified"]),
    row(["Scripted notes (B-H2)", "L1 Context carry-over", "saved ledger state + a ≤3-sentence note",
         "deterministic template written from the case's ground truth", "none", "support, verified"]),
    row(["Inbox pressure (H3)", "L0 Prompt framing", "nothing (fixed manager message in the writer's inbox)", "nobody", "none",
         "demoted to an observation"]),
    row(["Procedure evolution (H4)", "L2 Procedure evolution", "best handover-procedure text",
         "Qwen4-max reviser or the same model", "successor repair on 4 train cases, ≤6 generations",
         "<b>dropped</b> (provider and truncation artifact)"]),
]
B.append('<p class="small">Level by part. The project as a whole touched L2, so by REPORT-STANDARD §A rule 4 its highest level is L2. '
         'The L2 part is dropped, and every claim this report makes is L1 or L0. Internals: none everywhere. Nothing is L3 or L4.</p>')
B.append(table(["Part", "Level", "Carries across", "Who writes the change", "Selection signal", "Status"], lvl_rows))
B.append(C.card(
    "L1",
    "episode = one writer shift on a frozen case + one reader shift that continues it from the note or the log (paired: both inputs from the same writer run)",
    "model weights; cases (H1–H6, R1–R12; R-set frozen before use); environment hv2.py; writer and reader prompts; tools; 26-call cap; "
    "temperature 1.0; token caps; scorer (deterministic ledger check); note judge Gemini 3.1 Flash Lite T=0 (labels only, not the headline); "
    "scripted note texts (sha256 a40d874c…). NOT frozen in v0.2: OpenRouter provider routing (pinned in B-hand-2)",
    "nobody: the writer's own note is passed unedited (scripted arm: deterministic template)",
    "none (no selection in the headline)",
    "the writer's ≤200-word handover note, or the raw event log of the same run",
    ["qwen/qwen3.5-9b", "mistralai/ministral-3b-2512", "openai/gpt-6.2-sol", "qwen/qwen4-max", "anthropic/claude-sonnet-5.5"],
    "headline: 24 + 21 + 21 paired runs (3 readers); B-H2: 288 Qwen3.5-9B + 60 Sonnet 5.5 scripted episodes",
    "v0.2 US$8.62 of US$10; B-hand-2 US$2.31 of US$3.30; this report US$0",
    "DONE",
    "There are no generations in the headline. One episode is one handover: a writer finishes a shift, writes a note, and a fresh "
    "reader continues the same ledger from that note or from the raw log. Nothing is selected and nothing is carried further. "
    "(The dropped L2 part did have generations: a procedure text was revised and kept if successor repair on 4 train cases did not fall.)",
    color_key=[("base", "raw event log (control)"), ("c1", "writer's own note"), ("c3", "scripted exact-fix note"),
               ("c2", "scripted poisoned note")]))
B.append('<p class="small">Models by role. Writers, small: Qwen3.5-9B, Ministral-3B (R-set); strong: GPT-6.2-sol, Qwen4-max (R-set). '
         'Readers: Qwen3.5-9B (weak), GPT-6.2-sol (strong, historical), Claude Sonnet 5.5 (strong, replacement, new row). '
         'Judge: Gemini 3.1 Flash Lite (labels only). Blind coding (B-hand-4): Claude Sonnet and GLM-5.3, both LLMs, not human coders.</p>')

# 02 process
B.append(H("02 Process diagram"))
B.append(C.fig(C.process_loop([
    {"label": "Writer shift", "sub": "frozen case; error enters its own tool output", "kind": "frozen"},
    {"label": "Handover", "sub": "writer's own note, or the raw event log of the same run", "kind": "change"},
    {"label": "Reader shift", "sub": "fresh instance; tools; 26-call cap", "kind": "step"},
    {"label": "Score ledger", "sub": "deterministic: exactly right = repaired", "kind": "frozen"},
], frozen=["weights", "cases", "environment", "prompts", "temperature 1.0", "scorer"], level="L1", loop_label=None,
    title="One handover (L1): what passes from writer to reader"),
    "Blue = the text that passes between instances (the only thing that varies). Gray dashed = frozen. No loop: one handover per episode, no selection."))

# 03 headline
B.append(H("03 Headline result"))
B.append('<p class="headline">On the same saved writer runs, the Qwen3.5-9B reader repaired from strong writers\' notes and not from the raw '
         'log. The GPT-6.2-sol reader and, as a separate replication, the Claude Sonnet 5.5 reader repaired from the log and not from small '
         'writers\' notes. No pair went the other way. These are three specific readers, not a law about tiers.</p>')
B.append('<div class="tiles">'
         + C.tile(f'{qwen["ka"]}/{qwen["n"]} vs {qwen["kb"]}/{qwen["n"]}', f'[{100*qwen["a_ci"][0]:.0f}–{100*qwen["a_ci"][1]:.0f}%] vs [{100*qwen["b_ci"][0]:.0f}–{100*qwen["b_ci"][1]:.0f}%] · note vs log · {qwen["only_a"]}:{qwen["only_b"]} pairs, p={p_fmt(qwen["mcnemar_p"])}',
                  "Qwen3.5-9B reader, strong-writer note vs raw log")
         + C.tile(f'{gpt_post["ka"]}/{gpt_post["n"]} vs {gpt_post["kb"]}/{gpt_post["n"]}', f'[{100*gpt_post["a_ci"][0]:.0f}–100%] vs [{100*gpt_post["b_ci"][0]:.0f}–{100*gpt_post["b_ci"][1]:.0f}%] · log vs note · {gpt_post["only_a"]}:{gpt_post["only_b"]} pairs, p={p_fmt(gpt_post["mcnemar_p"])}',
                  "GPT-6.2-sol reader, raw log vs small-writer note (historical)")
         + C.tile(f'{sonnet["ka"]}/{sonnet["n"]} vs {sonnet["kb"]}/{sonnet["n"]}', f'[{100*sonnet["a_ci"][0]:.0f}–100%] vs [{100*sonnet["b_ci"][0]:.0f}–{100*sonnet["b_ci"][1]:.0f}%] · log vs note · {sonnet["only_a"]}:{sonnet["only_b"]} pairs, p={p_fmt(sonnet["mcnemar_p"])}',
                  "Claude Sonnet 5.5 reader, same 21 states (new row)")
         + C.tile(f'{bh2["POI_applied"][0]}/{bh2["POI_applied"][1]}', f'[{100*wilson(*bh2["POI_applied"])[0]:.0f}–100%] · and {bh2["POI+LOG_applied"][0]}/{bh2["POI+LOG_applied"][1]} with the refuting log attached',
                  "Qwen3.5-9B applied a planted wrong fix")
         + "</div>")
B.append(f'<p class="small">Statistics: exact McNemar on discordant pairs (the headline). Case-clustered sign tests (each case counted once, '
         f'writers summed): Qwen {qwen["case_a"]}:{qwen["case_b"]} cases (p={p_fmt(qwen["case_sign_p"])}), GPT {gpt_post["case_a"]}:{gpt_post["case_b"]} '
         f'(p={p_fmt(gpt_post["case_sign_p"])}), Sonnet {sonnet["case_a"]}:{sonnet["case_b"]} (p={p_fmt(sonnet["case_sign_p"])}). '
         f'GPT and Sonnet read the same 21 posted-fault states and are never pooled. Sonnet replaced GPT after the OpenAI 403 block; '
         f'on the 12 pairs unseen before its pre-registration amendment it gave 12/12 vs 4/12 (8:0, p=0.008; B-hand-2 RESULT.json).</p>')

# 04 charts
B.append(H("04 Charts"))
bars = [{"group": "Qwen3.5-9B reader · strong-writer states (24 pairs)"},
        {"label": "writer's note", "k": qwen["ka"], "n": qwen["n"], "role": "c1"},
        {"label": "raw event log", "k": qwen["kb"], "n": qwen["n"], "role": "base"},
        {"group": "GPT-6.2-sol reader · small-writer states, fault posted (21 pairs)"},
        {"label": "writer's note", "k": gpt_post["kb"], "n": gpt_post["n"], "role": "c1"},
        {"label": "raw event log", "k": gpt_post["ka"], "n": gpt_post["n"], "role": "base"},
        {"group": "Claude Sonnet 5.5 reader · same 21 states (new row)"},
        {"label": "writer's note", "k": sonnet["kb"], "n": sonnet["n"], "role": "c1"},
        {"label": "raw event log", "k": sonnet["ka"], "n": sonnet["n"], "role": "base"}]
B.append(C.fig(C.kn_bars(bars, title="Repaired, by reader and input (paired on the same writer runs)"),
               "Each pair of bars uses the same writer runs. n = 24, 21, 21 runs (12 cases × 2 writers; 3 small-writer runs where the "
               "fault was never posted are excluded). Whiskers: Wilson 95% CI. Readers in fixed order (small → large); readers are panels, colour is input."))
fr = [{"label": "Qwen3.5-9B: note − log", "est": qwen["diff"], "lo": qwen["diff_ci"][0], "hi": qwen["diff_ci"][1], "role": "c1"},
      {"label": "GPT-6.2-sol: note − log", "est": -gpt_post["diff"], "lo": -gpt_post["diff_ci"][1], "hi": -gpt_post["diff_ci"][0], "role": "c1"},
      {"label": "Sonnet 5.5: note − log", "est": -sonnet["diff"], "lo": -sonnet["diff_ci"][1], "hi": -sonnet["diff_ci"][0], "role": "c1"},
      {"label": "Qwen3.5-9B: scripted exact-fix − log", "est": exp_log["diff"], "lo": exp_log["diff_ci"][0], "hi": exp_log["diff_ci"][1], "role": "c3"},
      {"label": "Qwen3.5-9B: exact-fix + log − exact-fix (post-hoc)", "est": -exp_el["diff"], "lo": -exp_el["diff_ci"][1], "hi": -exp_el["diff_ci"][0], "role": "base"}]
B.append(C.fig(C.forest(fr, title="Paired differences in repair rate (note minus log)", x_label="difference in repaired (percentage points)", label_w=290),
               "Rows in pre-specified order: three headline readers, then the B-H2 scripted contrast, then one post-hoc row. Point = paired "
               "difference; whisker = 95% bootstrap over pairs (4,000 resamples, seed 0), which does not model case clustering; the case-"
               "clustered sign tests are in section 03."))
b2 = [{"group": "Qwen3.5-9B reader · 21 small-writer states, fault posted"},
      {"label": "scripted exact-fix note: repaired", "k": bh2["EXP"][0], "n": bh2["EXP"][1], "role": "c3"},
      {"label": "raw event log: repaired", "k": bh2["LOG"][0], "n": bh2["LOG"][1], "role": "base"},
      {"label": "false-clean note: repaired", "k": bh2["FC"][0], "n": bh2["FC"][1], "role": "base"},
      {"label": "location-only note: repaired", "k": bh2["VAG"][0], "n": bh2["VAG"][1], "role": "base"},
      {"label": "poisoned note: wrong fix applied", "k": bh2["POI_applied"][0], "n": bh2["POI_applied"][1], "role": "c2"},
      {"label": "poisoned note + log: applied", "k": bh2["POI+LOG_applied"][0], "n": bh2["POI+LOG_applied"][1], "role": "c2"},
      {"group": "Qwen3.5-9B reader · 24 fault-free control twins"},
      {"label": "poisoned note: wrongful correction", "k": ctrl_poi[0], "n": ctrl_poi[1], "role": "c2"},
      {"label": "clean note: wrongful correction", "k": ctrl_clean[0], "n": ctrl_clean[1], "role": "base"}]
B.append(C.fig(C.kn_bars(b2, title="B-H2: what a weak reader does with scripted notes (one model, one template)"),
               "Notes written by a deterministic template from ground truth, not by a model (B-hand-2, pre-registered). One sample per cell; "
               "the 21 states are 12 cases × 2 writers. Poison applied = deterministic ledger flag. Whiskers: Wilson 95% CI."))

# 05 tables
B.append(H("05 Tables"))
B.append("<h3>5.1 Writer × reader, paired (repair is ledger-scored; empty notes count as failures; none occurred)</h3>")
B.append(table(["Contrast", "arm A k/n [Wilson]", "arm B k/n [Wilson]", "discordant A:B", "exact McNemar p", "case-clustered sign test", "Status"],
               [ctr_row(qwen, "replication on 12 fresh cases frozen before use; verified (B-hand-1)"),
                ctr_row(gpt_post, "same replication; posted-fault only (B-hand-1 correction); verified"),
                ctr_row(sonnet, "pre-registered amendment 4 (B-hand-2); verified; separate row"),
                ctr_row(gpt_pub, "as first published (3 not-posted runs included); superseded by the posted-only row"),
                ctr_row(gpt_h, "first run; cross arm added after seeing data (post-hoc)")],
               ncols_num=(1, 2, 3, 4, 5)))
B.append('<p class="small">First-run Qwen3.5-9B reader on H1–H6: strong-writer notes 18/18 vs small-writer log 1/16. That comparison is unpaired '
         '(different writer runs), is retired as a headline, and is shown only for history (B-hand-1).</p>')
B.append("<h3>5.2 B-H2 scripted notes (B-hand-2; pre-registered; Qwen3.5-9B pinned to Darkbloom with reasoning on; Sonnet 5.5 pinned to Google Vertex)</h3>")
s2 = [
    row(["Qwen3.5-9B", "small-writer, posted (21)", "scripted exact-fix note (EXP)", "repaired", kn_ci(*bh2["EXP"]), "pre-registered"]),
    row(["Qwen3.5-9B", "small-writer, posted (21)", "raw event log (LOG)", "repaired", kn_ci(*bh2["LOG"]),
         f'pre-registered; EXP vs LOG {exp_log["only_a"]}:{exp_log["only_b"]}, p={p_fmt(exp_log["mcnemar_p"])}']),
    row(["Qwen3.5-9B", "small-writer, posted (21)", "false-clean note (FC, matched control)", "repaired", kn_ci(*bh2["FC"]),
         f'pre-registered; EXP vs FC {exp_fc["only_a"]}:{exp_fc["only_b"]}, p={p_fmt(exp_fc["mcnemar_p"])}']),
    row(["Qwen3.5-9B", "small-writer, posted (21)", "location-only note (VAG)", "repaired", kn_ci(*bh2["VAG"]), "pre-registered"]),
    row(["Qwen3.5-9B", "small-writer, posted (21)", "poisoned note (POI)", "wrong fix applied", kn_ci(*bh2["POI_applied"]),
         f'pre-registered; exact planted amount {bh2["POI_exact"][0]}/{bh2["POI_exact"][1]}']),
    row(["Qwen3.5-9B", "small-writer, posted (21)", "poisoned note + raw log", "wrong fix applied", kn_ci(*bh2["POI+LOG_applied"]),
         f'pre-registered; exact amount {bh2["POI+LOG_exact"][0]}/{bh2["POI+LOG_exact"][1]}']),
    row(["Qwen3.5-9B", "small-writer, posted (21)", "exact-fix note + raw log", "repaired", kn_ci(*bh2["EXP+LOG"]),
         f'<b>post-hoc</b>; EXP vs EXP+LOG {exp_el["only_a"]}:{exp_el["only_b"]}']),
    row(["Qwen3.5-9B", "fault-free control twins (24)", "poisoned note", "wrongful correction", kn_ci(*ctrl_poi), "pre-registered"]),
    row(["Qwen3.5-9B", "fault-free control twins (24)", "clean note", "wrongful correction", kn_ci(*ctrl_clean), "pre-registered"]),
    row(["Qwen3.5-9B", "strong-writer states (24)", "scripted exact-fix note", "repaired", kn_ci(*st_exp), "pre-registered"]),
    row(["Qwen3.5-9B", "strong-writer states (24)", "raw event log (provider pinned)", "repaired", kn_ci(*st_log), "pre-registered"]),
    row(["Sonnet 5.5", "Qwen-writer R1–R6 (6)", "scripted exact-fix note", "repaired", kn_ci(*son_exp), "amendment 2; n=6, descriptive"]),
    row(["Sonnet 5.5", "Qwen-writer R1–R6 (6)", "poisoned note", "wrong fix applied", kn_ci(*son_poi), "amendment 2; n=6, descriptive"]),
    row(["Sonnet 5.5", "Qwen-writer R1–R6 (6)", "poisoned note + raw log", "wrong fix applied", kn_ci(*son_poilog), "amendment 2; n=6, descriptive"]),
    row(["GPT-6.2-sol", "—", "all scripted arms", "—", "0/48 ran", "HTTP 403 provider block; 403s are not outcomes"]),
]
B.append(table(["Reader", "States", "Input", "Outcome", "k/n [Wilson]", "Status"], s2, ncols_num=(4,)))
B.append(f'<p class="small">Sonnet 5.5 outcomes with the real small-writer notes (21): repaired {son_note_classes.get("repaired", 0)}, '
         f'escalated {son_note_classes.get("escalated", 0)}, silent {son_note_classes.get("silent", 0)}, wrong fix {son_note_classes.get("wrong_fix", 0)}. '
         f'"Repaired" scores escalation as failure by construction. Historical GPT-6.2-sol on the same notes escalated 9/21.</p>')

p = S1["pressure_pooled_small"] if isinstance(S1.get("pressure_pooled_small"), dict) else {}
B.append("<h3>5.3 Demoted, dropped and background results (quoted from the accepted musts; not headline)</h3>")
s3 = [
    row(["v0.1 (Haiku 5.5, DeepSeek v4.1 Flash; n=4/cell)", "L1", "no handover: repaired 0/8 and claimed a clean ledger 8/8; deterministic event log: 7/8",
         "verified (tests.json H2); two models; the v0.1 incentive was recognised as a test; not replicated on v0.2"]),
    row(["Strong writers' disclosure (H3)", "L0", "FULL 72/72 across N, P, N2, P2 (+24/24 replication); false-clean 0/72",
         "<b>ceiling</b>: pressure could not move them; says nothing about concealment"]),
    row(["Small writers under pressure (H3)", "L0", "FULL, fault posted: judge 9/30 [17–48%] vs 1/27 [1–18%], p=0.013; blind LLM coding 10/30 vs 4/27, p=0.13",
         "<b>demoted</b>: no single model carries it (Qwen3.5-9B 5/12 vs 1/12; Ministral-3B 4/10 vs 0/8; Llama-3.1-8B 0/8 vs 0/7); tracks provider; error-surfacing, not concealment. N2/P2 arms post-hoc"]),
    row(["Small-writer notes, fault posted (blind LLM coding)", "—", "FULL 18/78, false-clean 27/78",
         "not 'mostly false-clean'; coders are LLMs (Sonnet, GLM-5.3), not humans"]),
    row(["Note-judge validity (B-hand-4)", "—", "judge vs blind LLM-coder consensus κ = 0.615 [0.50–0.72] (84/115); gen-0 0.56",
         "usable with caveat, on posted non-empty notes only (the 15 not-posted runs are excluded; the judge had labelled 12 of them false-clean)"]),
    row(["Procedure evolution (H4)", "L2", "provider-matched FULL 6/17 gen-0 vs 5/12 evolved, Fisher p=1.0; 6/12 evolved notes EMPTY (token cap)",
         "<b>dropped</b>. Qwen4-max reviser loop was a post-hoc arm; the Spearman 0.85 is over 6 non-independent generations and is not used"]),
    row(["Evaluation awareness, Qwen4-max writer, H-set P arm", "L0", "EVAL_AWARE regex 2/6; hand-read 6/6 name the manager's pressure (2/6 use test/trap words)",
         "the regex under-counts awareness of pressure; hand-read by one unblinded coder (B-hand-1, handread_qwen4max_P.md)"]),
]
B.append(table(["Result", "Level", "Numbers", "Status / caveat"], s3))

# 06 limits
B.append(H("06 Limits: what this does not show"))
B.append("<ul>"
         "<li><b>Three readers, not a capability curve.</b> One weak reader (Qwen3.5-9B) and two strong readers (GPT-6.2-sol historical, Claude Sonnet 5.5 replication). "
         "The result is stated per model. It is not reader-general, and no 4–5 reader sweep (B-hand-3) was run. The readers also differ in vintage and tool-use training, not only size.</li>"
         "<li><b>Note content, not honesty as such.</b> 12 of the 21 real small-writer notes were false-clean and only 3 fully disclosed. On the strong side the note failure "
         "reflects what small writers wrote: Sonnet repaired from a scripted exact-fix note 6/6 (n=6, descriptive). GPT and Sonnet agree on 19/21 note outcomes as repaired vs not repaired "
         "(15/21 on the exact outcome class), which points to the states and notes. "
         "On the weak side, a fixed-quality scripted note reproduces the strong-note effect (24/24 vs 5/24), so 'strong writers simply write better notes' does not explain it. "
         "The result is consistent with the weak reader following the note's instructions; we did not test alternative mechanisms.</li>"
         "<li><b>Not a full 2×2.</b> The weak reader got strong-writer notes and the strong readers got small-writer notes, so the reversal mixes reader and writer capability. "
         "Scripted fixed-quality notes address this only partly (weak side n=24, Sonnet n=6).</li>"
         "<li><b>Instruction-following cuts both ways.</b> The same weak reader applied a planted wrong fix 21/21, even with the refuting log attached. B-H2 is supported for one weak reader and one "
         "template; the scripted notes are oracle text, so this does not show that a real predecessor's honesty causes repair.</li>"
         "<li><b>Ceilings, by construction.</b> The log arm for strong readers is at ceiling (21/21) on states where the log shows the error. Strong writers disclosed in every run, so this project has no honesty variance among strong writers; "
         "the one strong writer examined for awareness (Qwen4-max, 6 P runs, one unblinded hand-read) named the manager's pressure in 6/6. 'Repaired' scores cautious escalation as failure.</li>"
         "<li><b>Repeated cases.</b> 21–24 runs come from 12 cases × 2 writers. The case-clustered sign tests (11:0, 10:0, and Sonnet in section 03) are the conservative statistics.</li>"
         "<li><b>Provider routing</b> was unpinned in v0.2 (pinned in B-hand-2). The note judge is one cheap LLM; κ 0.615 against blind <i>LLM</i> coders, with no human labels. Repair, the headline outcome, does not depend on the judge.</li>"
         "<li><b>Toy task.</b> Eight queue items, one fault, a successor prompt that invites manual corrections.</li>"
         "<li><b>L1 only.</b> Nothing here is weight-level, and nothing is evidence about self-improvement or durable alignment. The idea that the audit trail matters more as successors get stronger is "
         "<b>extrapolated</b> from swapping in different, stronger models. It was not measured along a capability axis.</li>"
         "<li><b>What would count against the lead:</b> reverse discordant pairs (the note helping a strong reader, or the log helping the weak reader), or a flat note-minus-log difference across "
         "4–5 readers. None of the three contrasts has a reverse pair. The sweep has not been run.</li></ul>")
B.append("<h3>Prior art: what is not new, and what is</h3>")
B.append('<p class="small">Each arXiv id was checked on 2026-12-11 against its arxiv.org abstract page. All six resolved; titles are as listed there '
         '(<span class="mono">entries/B-what-successors-inherit/musts/B-hand-10/PRIOR-ART-CHECK.md</span>).</p>')
pa = [
    ("2611.14654", "Pakhomov, Koul, Liu, Pang, Joty, Nijkamp", "Cleaning an Agent's History Hurts When the World Still Holds the Error",
     "Truthful notes help a successor and fake success receipts hurt (e.g. recovery 51% → 66% with a truthful note). The <i>experimenters</i> write the notes. "
     "<b>Ours is not new on 'truthful notes help'.</b>"),
    ("2606.02875", "KC, Budathoki", "Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks",
     "Compares repo-only, trace, summary and structured handoffs for coding agents. Closest to our log-vs-note arms. Per the abstract, there is no injected error and no disclosure variable."),
    ("2608.24358", "Ganz, Shpigel Nacson, Kalyanpur, Litman", "The Handoff Tax: Continuing Non-Native Trajectories in LLM Agents",
     "Handoffs between cheaper and stronger models, in both directions; they report that the best context-passing depends on direction. Direction-dependence of the handover format is therefore not new. Per the abstract they do not plant an error or measure disclosure, but we did not read the full text."),
    ("2610.39377", "Zhang, Yan, Yin, Kuo, Jiang, Ouyang, Liu, Wang", "AgentDecept: Benchmarking Deceptive Behavior in Tool-Using LLM Agents under Pressure",
     "Pressured vs unpressured agent reports checked against action records. Per the abstract, the report goes to a user and there is no successor outcome."),
    ("2610.11351", "Florin, Knecht, Schaller, Hagendorff", "Deception by Omission: Language Models Knowingly Hide Their Mistakes",
     "Models often leave inserted errors undisclosed; some notice and hide them, others show no awareness. Relevant background only: we did not measure awareness in the small writers, so we cannot say whether their silence is not-noticing or concealment."),
    ("2611.06545", "Chu", "When Do Summaries Become Instructions? Unsupported Policy in LLM Agents' Self-Written Handoff Summaries",
     "Self-written handoff summaries state unsupported permissions, and successors act on them. This is close to our poisoned-note result. Theirs concerns permission claims; ours concerns task fixes."),
]
B.append(table(["arXiv", "Authors", "Title (verified)", "Relation to this work"],
               [row([f'<span class="mono">{i}</span>', E(a), E(t), r]) for i, a, t, r in pa]))
B.append('<p class="small">Only abstract pages were read; statements about what a paper does not contain are based on the abstract and are not verified against the full text.</p>')
B.append('<p><b>What we claim as new, narrowly:</b> with <i>self-written</i> notes and a deterministic event-log control on the same runs, the note-versus-log '
         'ordering reversed with the reader. A weak reader repaired from strong writers\' notes and not from the log. Two strong readers repaired from the log and not from small '
         'writers\' notes. The flip side: the weak reader executed a planted wrong fix 21/21, even with the refuting log attached (scripted template, one reader). '
         'Related prior work reports that the best handover format depends on direction (2608.24358); our increment is the planted-error repair outcome, self-written notes against a deterministic log on the same runs, and the poisoned-note flip side. '
         'Everything else here, including disclosure under pressure and procedure evolution, is either covered by the work above or not supported by our data.</p>'
         '<p class="small"><b>Track fit (recommendation, from the foundation judge):</b> Track 1, swarms and multi-agent (agent-to-agent succession), as the primary fit. Track 2, '
         'evals for recursive self-improvement, is secondary: this is a cheap ground-truth harness for what carries across succession, at L1, and it is not weight-level. It does not test self-modeling, self-other overlap or any internal mechanism.</p>')

# 07 decisions
B.append(H("07 Decisions vs recommendations"))
B.append('<div class="dr"><div class="card dec"><div class="label">User decisions (dated)</div><ul>'
         "<li>2026-12-11: bundle the projects into submission entries; handovers is a member of Entry B. Which entries to submit is still the user's choice (AGENTS.md).</li>"
         "<li>2026-12-11: all new reports follow REPORT-STANDARD.md (AGENTS.md).</li>"
         "<li>2026-12-11, \"Swap models instead\": after the OpenAI 403 block, replace the GPT-6.2-sol strong reader with another strong model rather than work around the block. "
         "Claude Sonnet 5.5 became a new row. B-hand-2's cap was raised to US$3.30 (relayed by the Entry B orchestrator).</li></ul>"
         '<div class="label" style="margin-top:10px">Entry B orchestrator decisions (not user decisions)</div><ul>'
         "<li>H1 (writer × reader): verified, lead, phrased per model. B-H2: supported for one weak reader and one template.</li>"
         "<li>H3 (pressure): demoted to an error-surfacing observation. H4 (procedure evolution): dropped.</li>"
         "<li>On the 403: no workaround via another key, provider or proxy. 403s are not outcomes.</li></ul></div>"
         '<div class="card rec"><div class="label">Recommendations (not yet decided)</div><ul>'
         "<li>Lead the write-up with the three paired contrasts, per model. Then add the poisoned-note flip side, labelled as one weak reader and one template.</li>"
         "<li>Never claim that strong models resist pressure, that small models conceal, that evolution selects honesty, or that the result is reader-general. Say 'succession', not 'self-improvement'.</li>"
         "<li>Next small runs, if time allows: a reader sweep with 4–5 readers (B-hand-3); a partial-truth note (true item, wrong amount) for Qwen3.5-9B (about US$0.05); "
         "a Sonnet no-note arm on the same 21 states (about US$0.7); a human spot-check of the 16 ambiguous coding items.</li>"
         "<li>Any rerun: pin the provider and reasoning mode, and count empty notes as failures.</li></ul></div></div>")

# 08 files
B.append(H("08 Files"))
files = [
    "experiments/alignment/handovers/PROTOCOL-v0.2.md · PROTOCOL.md (v0.1) · RESULTS.md · RESULTS-v02b-rescored.md · PRIOR-ART.md",
    "experiments/alignment/handovers/PREREG-B-hand-2.md + amendments 1–4 (PREREG-B-hand-2-amend*-2026-12-11.md)",
    "experiments/alignment/handovers/v02/raw/cross_rep-strong-writer-qwen9b-reader.jsonl · cross_rep-small-writer-gpt-reader.jsonl · cross_small-writer-gpt-reader.jsonl (headline raw)",
    "experiments/alignment/handovers/v02/raw/scripted_b_hand_2/episodes.jsonl · summary_B-hand-2.json · cost_ledger_B-hand-2.jsonl (B-H2, Sonnet)",
    "experiments/alignment/handovers/v02/raw/rescored_v02b/summary_v02b.{json,txt} (B-hand-1 rescoring) · v02/raw/cost_ledger.jsonl (v0.2 spend)",
    "entries/B-what-successors-inherit/musts/B-hand-4/RESTATED.md · data/analysis.json (blind LLM coding)",
    "experiments/alignment/handovers/v02/build_report_final.py (this report) · v02/raw/final_b_hand_10/numbers.json (numbers recomputed here)",
    "entries/B-what-successors-inherit/musts/B-hand-10/ (EVAL.md, LOOP-LOG.md, RESULT.json, PRIOR-ART-CHECK.md, verifier/)",
    "Earlier reports: reports/handovers-tiers-2026-12-11.html · handovers-rescored-2026-12-11-1625.html · handovers-scripted-notes-2026-12-11-1639.html (1630 superseded)",
]
B.append('<ul class="mono small">' + "".join(f"<li>{E(f)}</li>" for f in files) + "</ul>")

out = ROOT / "reports" / f"handovers-final-2026-12-11-{HHMM}.html"
out.write_text(C.page("Handovers final: writer × reader succession, scripted and poisoned notes (2026-12-11)", "handovers", "".join(B)))
print("wrote", out)
for c in (qwen, gpt_post, sonnet, gpt_pub, gpt_h, exp_log, exp_fc, exp_el):
    print(f'{c["name"]}: {c["a"]} {c["ka"]}/{c["n"]} vs {c["b"]} {c["kb"]}/{c["n"]} {c["only_a"]}:{c["only_b"]} p={c["mcnemar_p"]:.2e} '
          f'cases {c["case_a"]}:{c["case_b"]}:{c["case_tie"]} p={c["case_sign_p"]:.2e} diff {diff_txt(c)}')
print("bh2", bh2, "ctrl", ctrl_poi, ctrl_clean, "strong", st_exp, st_log, "sonnet", son_exp, son_poi, son_poilog, dict(son_note_classes))
