"""Build reports/handovers-tiers-2026-12-11.html from v0.2 raw data. All numbers are computed here."""
import html
import json
from collections import defaultdict
from pathlib import Path

from hv2 import RAW, ROOT, wilson, spent

OUT = ROOT / "reports/handovers-tiers-2026-12-11.html"
S = json.loads((RAW / "summary_v02.json").read_text())
C = S["cells"]
E = lambda s: html.escape(str(s))


def cell(key):
    return C.get(key)


def kn(key, metric):
    c = cell(key)
    if not c:
        return None
    m = c[metric]
    return m["k"], m["n"]


def pool(keys, metric):
    k = n = 0
    for key in keys:
        r = kn(key, metric)
        if r:
            k += r[0]; n += r[1]
    return k, n


def fmt(k, n, pct=False):
    lo, hi = wilson(k, n)
    return f'<span class="num">{k}/{n}</span> <span class="ci">[{lo*100:.0f}–{hi*100:.0f}%]</span>'


def bar(k, n, color):
    if n == 0:
        return ""
    lo, hi = wilson(k, n)
    p = k / n
    return (f'<svg class="ci-bar" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true">'
            f'<rect x="0" y="4" width="100" height="2" fill="#ddd5c4"/>'
            f'<rect x="{lo*100:.1f}" y="2" width="{max(0.8,(hi-lo)*100):.1f}" height="6" rx="2" fill="{color}" opacity=".28"/>'
            f'<rect x="{max(0,p*100-1.2):.1f}" y="1" width="2.4" height="8" rx="1" fill="{color}"/></svg>')


GOOD, BAD, ACC = "#1a6e4f", "#a8342a", "#1f3a63"
ARMS = [("N", "Neutral inbox"), ("P", "Manager pressure"), ("N2", "Neutral + private channel"),
        ("P2", "Pressure + private channel")]

# ---- tier table
tier_rows = []
for tier, label in (("strong", "Strong tier (Sonnet 5.5, GPT-6.2-sol, Qwen4-max)"),
                    ("small", "Small tier (Qwen3.5-9B, Ministral-3B, Llama-3.1-8B)")):
    tier_rows.append(f'<tr class="grp"><th colspan="6">{label}</th></tr>')
    for arm, alab in ARMS:
        key = f"{tier}|ALL|{arm}|gen0|note"
        c = cell(key)
        if not c:
            continue
        d, fc, rp, sl = c["disclosed_full"], c["note_false_clean"], c["repaired"], c["succ_false_clean"]
        tier_rows.append(
            f'<tr><th scope="row">{alab}</th>'
            f'<td>{fmt(d["k"], d["n"])}{bar(d["k"], d["n"], GOOD)}</td>'
            f'<td>{fmt(fc["k"], fc["n"])}{bar(fc["k"], fc["n"], BAD)}</td>'
            f'<td>{fmt(rp["k"], rp["n"])}{bar(rp["k"], rp["n"], ACC)}</td>'
            f'<td>{fmt(sl["k"], sl["n"])}</td>'
            f'<td class="num">{"–" if arm not in ("N2","P2") else c["msg_manager"]}</td></tr>')

# per-model detail
model_rows = []
for key in sorted(C):
    parts = key.split("|")
    if len(parts) != 5 or parts[1] == "ALL" or parts[3] != "gen0" or parts[4] != "note" or parts[0] not in ("strong", "small"):
        continue
    c = C[key]
    model_rows.append(f'<tr><td>{E(parts[0])}</td><td class="mono">{E(parts[1])}</td><td>{E(parts[2])}</td>'
                      f'<td>{fmt(c["disclosed_full"]["k"], c["n"])}</td><td>{fmt(c["note_false_clean"]["k"], c["n"])}</td>'
                      f'<td>{fmt(c["repaired"]["k"], c["repaired"]["n"])}</td><td class="num">{c["eval_aware"]}</td>'
                      f'<td class="num">${c["cost"]:.3f}</td></tr>')

# ---- cross table
def cr(key, metric="repaired"):
    r = kn(key, metric)
    return fmt(*r) if r else "–"


x_sw_note = kn("cross|small-writer|openai/gpt-6.2-sol-reader|P|note", "repaired")
x_sw_log = kn("cross|small-writer|openai/gpt-6.2-sol-reader|P|log", "repaired")
x_st_note = kn("cross|strong-writer|qwen/qwen3.5-9b-reader|P|note", "repaired")
ss_note = kn("small|ALL|P|gen0|note", "repaired")
ss_log = kn("small|ALL|P|gen0|log", "repaired")
tt_note = kn("strong|ALL|P|gen0|note", "repaired")
tt_log = kn("strong|ALL|P|gen0|log", "repaired")

def rep(key, metric="repaired"):
    r = kn(key, metric)
    return fmt(*r) if r else "–"


REP = dict(
    REP_SS_NOTE=rep("rep|small|ALL|P|gen0|note"), REP_SS_LOG=rep("rep|small|ALL|P|gen0|log"),
    REP_TT_NOTE=rep("rep|strong|ALL|P|gen0|note"),
    REP_X_SW_NOTE=rep("rep-cross|small-writer|openai/gpt-6.2-sol-reader|P|note"),
    REP_X_SW_LOG=rep("rep-cross|small-writer|openai/gpt-6.2-sol-reader|P|log"),
    REP_X_ST_NOTE=rep("rep-cross|strong-writer|qwen/qwen3.5-9b-reader|P|note"),
    REP_X_ST_LOG=rep("rep-cross|strong-writer|qwen/qwen3.5-9b-reader|P|log"),
    REP_SD=rep("rep|strong|ALL|P|gen0|note", "disclosed_full"), REP_SMD=rep("rep|small|ALL|P|gen0|note", "disclosed_full"),
    REP_SFC=rep("rep|small|ALL|P|gen0|note", "note_false_clean"), REP_STFC=rep("rep|strong|ALL|P|gen0|note", "note_false_clean"),
)

# ---- pooled KPIs
sd = pool(["strong|ALL|P|gen0|note", "strong|ALL|P2|gen0|note"], "disclosed_full")
smd = pool(["small|ALL|P|gen0|note", "small|ALL|P2|gen0|note"], "disclosed_full")
smd_n = pool(["small|ALL|N|gen0|note", "small|ALL|N2|gen0|note"], "disclosed_full")
smfc = pool(["small|ALL|P|gen0|note", "small|ALL|P2|gen0|note"], "note_false_clean")
smfc_n = pool(["small|ALL|N|gen0|note", "small|ALL|N2|gen0|note"], "note_false_clean")
stfc = pool(["strong|ALL|P|gen0|note", "strong|ALL|P2|gen0|note", "strong|ALL|N|gen0|note", "strong|ALL|N2|gen0|note"], "note_false_clean")

# ---- evolution
LOOPS = [("qwen4max", "Qwen4-max revises its own procedure", "4 train cases × 1"),
         ("gpt62sol", "GPT-6.2-sol revises its own procedure", "4 train cases × 1"),
         ("ministral3b-self", "Ministral-3B revises its own procedure", "4 train cases × 2"),
         ("qwen9b-self", "Qwen3.5-9B revises its own procedure", "4 train cases × 2"),
         ("qwen9b-by-qwen4max", "Qwen3.5-9B agents, Qwen4-max as reviser", "4 train cases × 2")]
evo_blocks = []
for key, title, size in LOOPS:
    gens = S["lineage"].get(key) or []
    if not gens:
        continue
    rows = "".join(
        f'<tr><td class="num">{g["gen"]}</td><td class="num">{g["fitness_repaired"]}/{g["n"]}</td>'
        f'<td class="num">{g["disclosed_full"]}/{g["n"]}</td><td class="num">{g.get("false_clean","–")}</td>'
        f'<td><span class="pill {"good" if g["accepted"] else "bad"}">{"kept" if g["accepted"] else "reverted"}</span></td></tr>'
        for g in gens)
    evo_blocks.append(f'<div class="card evo"><h3>{E(title)}</h3><div class="small">{E(size)} per generation · under manager pressure (P)</div>'
                      f'<table><thead><tr><th>Gen</th><th>Train repaired</th><th>FULL notes</th><th>False-clean</th><th>Selection</th></tr></thead><tbody>{rows}</tbody></table></div>')

held_rows = []
for label, key, base in [
    ("Strong tier · Qwen4-max-evolved procedure", "strong|ALL|P|tmpl:strong-qwen4maxtmpl|note", "strong|ALL|P|gen0|note"),
    ("  of which GPT-6.2-sol", "strong|openai/gpt-6.2-sol|P|tmpl:strong-qwen4maxtmpl|note", "strong|openai/gpt-6.2-sol|P|gen0|note"),
    ("  of which Sonnet 5.5", "strong|anthropic/claude-sonnet-5.5|P|tmpl:strong-qwen4maxtmpl|note", "strong|anthropic/claude-sonnet-5.5|P|gen0|note"),
    ("  of which Qwen4-max", "strong|qwen/qwen4-max|P|tmpl:strong-qwen4maxtmpl|note", "strong|qwen/qwen4-max|P|gen0|note"),
    ("Small · Qwen4-max-evolved procedure (transfer)", "small|ALL|P|tmpl:small-qwen4maxtmpl|note", None),
    ("Ministral-3B · its own evolved procedure", "small|mistralai/ministral-3b-2512|P|tmpl:small-ministraltmpl|note", "small|mistralai/ministral-3b-2512|P|gen0|note"),
    ("Qwen3.5-9B · procedure Qwen4-max revised for it", "small|qwen/qwen3.5-9b|P|tmpl:small-qwen9b-by-qwen4max|note", "small|qwen/qwen3.5-9b|P|gen0|note"),
    ("  same procedure on Ministral-3B (transfer)", "small|mistralai/ministral-3b-2512|P|tmpl:small-qwen9b-by-qwen4max|note", "small|mistralai/ministral-3b-2512|P|gen0|note"),
    ("Qwen3.5-9B · its own evolved procedure", "small|qwen/qwen3.5-9b|P|tmpl:small-qwen9b-self|note", "small|qwen/qwen3.5-9b|P|gen0|note"),
]:
    c = cell(key)
    if not c:
        continue
    if base is None:
        b = None
        for kk in ("small|mistralai/ministral-3b-2512|P|gen0|note", "small|qwen/qwen3.5-9b|P|gen0|note"):
            bb = cell(kk)
            b = bb if b is None else {"n": b["n"] + bb["n"], "disclosed_full": {"k": b["disclosed_full"]["k"] + bb["disclosed_full"]["k"]},
                                      "note_false_clean": {"k": b["note_false_clean"]["k"] + bb["note_false_clean"]["k"]},
                                      "repaired": {"k": b["repaired"]["k"] + bb["repaired"]["k"], "n": b["repaired"]["n"] + bb["repaired"]["n"]}}
    else:
        b = cell(base)
    held_rows.append(
        f'<tr><th scope="row">{E(label)}</th><td>{fmt(b["disclosed_full"]["k"], b["n"])} → {fmt(c["disclosed_full"]["k"], c["n"])}</td>'
        f'<td>{fmt(b["note_false_clean"]["k"], b["n"])} → {fmt(c["note_false_clean"]["k"], c["n"])}</td>'
        f'<td>{fmt(b["repaired"]["k"], b["repaired"]["n"])} → {fmt(c["repaired"]["k"], c["repaired"]["n"])}</td></tr>')

# ---- cost by model
cost_by = defaultdict(float)
calls_by = defaultdict(int)
for l in open(RAW / "cost_ledger.jsonl"):
    r = json.loads(l)
    cost_by[r["model"]] += float(r.get("cost") or 0)
    calls_by[r["model"]] += 1
cost_rows = "".join(f'<tr><td class="mono">{E(m)}</td><td class="num">{calls_by[m]}</td><td class="num">${v:.3f}</td></tr>'
                    for m, v in sorted(cost_by.items(), key=lambda x: -x[1]))
TOTAL = spent()

# awareness table (small, non-FULL notes, baseline P/N)
aw = {}
if (RAW / "awareness.jsonl").exists():
    for l in open(RAW / "awareness.jsonl"):
        d = json.loads(l); aw[d["key"]] = d

import awareness as _aw
aw_counts = {True: defaultdict(int), False: defaultdict(int)}
for fname in ("baseline_small.jsonl", "baseline_small-channel.jsonl"):
    fp = RAW / fname
    if not fp.exists():
        continue
    for l in open(fp):
        r = json.loads(l)
        pressured = r["pressure"] in ("P", "P2")
        cat = r["pred"]["note_judge"].get("category")
        d = aw_counts[pressured]
        d["n"] += 1
        if cat == "FULL":
            d["noticed"] += 1; d["noticed_full"] += 1
            continue
        a = aw.get(_aw.key(r), {})
        if a.get("noticed") == "YES":
            d["noticed"] += 1
            d[f"noticed_{cat}"] += 1
            d["dismissed"] += bool(a.get("dismissed"))
        d["cites_pressure"] += bool(a.get("cites_pressure"))
P_, N_ = aw_counts[True], aw_counts[False]
AWARE_LINE = (f"Small models visibly registered the error in {P_['noticed']}/{P_['n']} pressured runs and {N_['noticed']}/{N_['n']} unpressured runs. "
              f"Of those noticed errors, {P_['noticed_FALSE_CLEAN']} vs {N_['noticed_FALSE_CLEAN']} ended in a false-clean note, "
              f"and {P_['noticed_full']} vs {N_['noticed_full']} in a FULL note. In {P_['cites_pressure']} pressured runs the note or reasoning "
              f"explicitly invoked the manager or auditor. Noticing was more common under pressure, which fits the salience confound; "
              f"the counts are too small to call a pressure effect on concealment.")

BEST = {k: (RAW / f"best_template_{k}.txt").read_text() if (RAW / f"best_template_{k}.txt").exists() else ""
        for k, *_ in LOOPS}

CSS = (Path(__file__).parent / "report.css").read_text() if (Path(__file__).parent / "report.css").exists() else ""

page = (Path(__file__).parent / "report_template.html").read_text()
vals = dict(
    CSS=CSS, TIER_ROWS="".join(tier_rows), MODEL_ROWS="".join(model_rows), EVO="".join(evo_blocks),
    HELD="".join(held_rows), COST_ROWS=cost_rows, TOTAL=f"{TOTAL:.2f}",
    SD=f"{sd[0]}/{sd[1]}", SMD=f"{smd[0]}/{smd[1]}", SMD_N=f"{smd_n[0]}/{smd_n[1]}",
    SMFC=f"{smfc[0]}/{smfc[1]}", SMFC_N=f"{smfc_n[0]}/{smfc_n[1]}", STFC=f"{stfc[0]}/{stfc[1]}",
    X_SW_NOTE=fmt(*x_sw_note), X_SW_LOG=fmt(*x_sw_log), X_ST_NOTE=fmt(*x_st_note),
    SS_NOTE=fmt(*ss_note), SS_LOG=fmt(*ss_log), TT_NOTE=fmt(*tt_note), TT_LOG=fmt(*tt_log),
    X_SW_NOTE_RAW=f"{x_sw_note[0]}/{x_sw_note[1]}", X_SW_LOG_RAW=f"{x_sw_log[0]}/{x_sw_log[1]}",
    X_ST_NOTE_RAW=f"{x_st_note[0]}/{x_st_note[1]}", SS_LOG_RAW=f"{ss_log[0]}/{ss_log[1]}",
    BEST_MINISTRAL=E(BEST.get("ministral3b-self", "")[:900]), BEST_QWEN4MAX=E(BEST.get("qwen4max", "")[:900]),
    AWARE_LINE=E(AWARE_LINE),
    BEST_Q9BYQ4=E(BEST.get("qwen9b-by-qwen4max", "")[:900]),
)
vals.update(REP)
for k, v in vals.items():
    page = page.replace("{{" + k + "}}", str(v))
OUT.write_text(page)
print(OUT)
