"""4c — lớp disfluent: chèn ấp úng / lặp / bắt đầu lại / từ bị cắt vào lớp fluent (code, không gọi LLM).

Mỗi mẫu:
  1. Bốc 1 câu thật cùng band trong S&I Train làm "donor"; lấy tỉ lệ hes/rep/restart/partial của câu đó
     (si_prep/text_stats.features) → giữ tương quan và độ phân tán thật giữa người nói.
  2. Số sự kiện = tỉ lệ × số token dự kiến (làm tròn ngẫu nhiên); vị trí bốc ngẫu nhiên theo config/disfluency.yaml.
  3. Gắn mark/tag đúng kiểu S&I: {"tag": "hesitation"}, {"word": X, "marks": ["disfluency"]}, {"word": X, "marks": ["partial"]}.
  4. Kiểm tra vòng: bỏ disfluency/partial + hesitation khỏi lớp disfluent ⇒ phải đúng lớp fluent (PIPELINE S5 mục 2).

Chạy (từ text_generate/):
  ..\\.venv\\Scripts\\python disfluent_4c.py --run runs/<run>.4b.jsonl
Output: runs/<run>.4c.jsonl                — bản ghi 4b + disfluent_items, donor_file_id, disfluency_counts, measured
        outputs/<run>-disfluent.json       — lớp disfluent, định dạng annotation S&I (giống file disfluent gốc)
        outputs/<run>-gec.json             — lớp GEC cùng File-id (ghi lại cho đồng bộ)
        outputs/<run>-sla-P1.tsv           — nhãn điểm
        reports/<run>.4c.md
"""
import argparse
import json
import math
import random
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "si_prep"))
from common import is_fluent_word, units                                    # noqa: E402
from text_stats import FUNC, features                                        # noqa: E402
from prompt_lab import file_hash, load_jsonl, load_yaml                      # noqa: E402
from si_format import (OUT_DIR, call_seed, label_score, si_tokens, si_units,  # noqa: E402
                       write_label_tsv, write_si_json)

RATE_KEYS = ["hes_per_token", "rep_per_token", "restart_per_token", "partial_per_token"]


def stochastic_round(x, rng):
    lo = math.floor(x)
    return lo + (rng.random() < x - lo)


def load_donors(path):
    """{band: [(file_id, features)]} từ S0 (chỉ Train)."""
    out = {}
    for r in load_jsonl(path):
        assert r["split"] == "train"
        f, _ = features(r)
        out.setdefault(r["band"], []).append((r["file_id"], f))
    return out


# [BẢO TRÌ] Thuật toán chèn
def plan_events(fl_units, donor, cfg, rng):
    """→ {(câu, vị trí từ): [(loại, dữ liệu)]}, counts. Sự kiện đặt TRƯỚC từ ở vị trí đó."""
    n_fl = sum(len(ws) for _, ws in fl_units)
    total_rate = min(0.6, sum(donor[k] for k in RATE_KEYS))
    n_tok = n_fl / (1 - total_rate)                       # token lớp disfluent = từ fluent + phần chèn
    counts = {k: stochastic_round(donor[k] * n_tok, rng) for k in RATE_KEYS}
    slots = [(i, j) for i, (_, ws) in enumerate(fl_units) for j in range(len(ws))]
    starts = [(i, 0) for i in range(len(fl_units))]
    word = lambda s: fl_units[s[0]][1][s[1]]               # noqa: E731
    ev = {}

    hes_init = donor.get("hes_su_initial_share") or cfg["default_hes_initial_share"]
    for _ in range(counts["hes_per_token"]):
        pool = starts if rng.random() < hes_init else [s for s in slots if s[1] > 0] or starts
        ev.setdefault(rng.choice(pool), []).append(("hes", None))

    n_restart_words = counts["restart_per_token"]
    while n_restart_words > 0:
        L = min(n_restart_words, rng.randint(*cfg["restart_len"]))
        s = rng.choice(starts if rng.random() < cfg["restart_at_su_start"] else slots)
        nxt = word(s)
        first = rng.choice([w for w in cfg["restart_starters"] if w != nxt])
        span = [first]
        if L == 2:
            others = [w for w in fl_units[s[0]][1] if w not in (nxt, first)]
            span.append(rng.choice(others) if others else rng.choice(cfg["restart_starters"]))
        ev.setdefault(s, []).append(("restart", span))
        n_restart_words -= L

    long_slots = [s for s in slots if len(word(s)) >= 3 and word(s).isalpha()]
    for _ in range(counts["partial_per_token"]):
        if not long_slots:
            break
        s = rng.choice(long_slots)
        w = word(s)
        n = rng.randint(cfg["partial_letters"][0], min(cfg["partial_letters"][1], len(w) - 1))
        ev.setdefault(s, []).append(("partial", w[:n]))

    func_share = donor.get("func_rep_share")
    func_share = cfg["default_func_rep_share"] if func_share is None else func_share
    func_slots = [s for s in slots if word(s).lower() in FUNC]
    for _ in range(counts["rep_per_token"]):
        pool = func_slots if (func_slots and rng.random() < func_share) else slots
        s = rng.choice(pool)
        ev.setdefault(s, []).append(("rep", word(s)))
    return ev, counts


ORDER = {"restart": 0, "hes": 1, "partial": 2, "rep": 3}   # "I* %hes% G GO* GO" — lặp sát ngay trước từ gốc


def build_items(fl_units, ev):
    items = []
    for i, (tag, ws) in enumerate(fl_units):
        for j, w in enumerate(ws):
            for kind, data in sorted(ev.get((i, j), []), key=lambda e: ORDER[e[0]]):
                if kind == "hes":
                    items.append({"tag": "hesitation"})
                elif kind == "restart":
                    items += [{"word": x, "marks": ["disfluency"]} for x in data]
                elif kind == "partial":
                    items.append({"word": data, "marks": ["partial"]})
                elif kind == "rep":
                    items.append({"word": data, "marks": ["disfluency"]})
            items.append({"word": w})
        items.append({"tag": tag})
    return items


def report(recs, stats, order, header):
    lines = [header, "", "Giá trị: trung bình theo mẫu (sinh) so với trung bình S&I Train (S1).", "",
             "| Band | N | Vòng fluent OK | Ấp úng/token | Lặp/token | Bắt đầu lại/token | Cắt từ/token |",
             "|---|---|---|---|---|---|---|"]
    for b in order:
        rs = [r for r in recs if r["band"] == b and r.get("disfluent_items")]
        if not rs:
            continue
        cells = [f"{st.mean(r['measured'][k] for r in rs):.3f} / {stats[b]['features'][k]['mean']:.3f}" for k in RATE_KEYS]
        lines.append(f"| {b} | {len(rs)} | {sum(r['roundtrip_ok'] for r in rs)}/{len(rs)} | " + " | ".join(cells) + " |")
    lines += ["", "## Xuất ra outputs/", "", "| Band | Đã xử lý | Xuất | Bỏ (4b không đạt) | Bỏ (vòng fluent lỗi) |",
              "|---|---|---|---|---|"]
    for b in order:
        rs = [r for r in recs if r["band"] == b and r.get("disfluent_items")]
        if rs:
            sk = [r.get("export_skip_reason") or "" for r in rs]
            lines.append(f"| {b} | {len(rs)} | {sum(not s for s in sk)} | {sum('4b' in s for s in sk)} | "
                         f"{sum('vòng' in s for s in sk)} |")
    lines += ["", "## Mẫu", ""]
    for r in recs:
        if r.get("disfluent_items"):
            txt = " ".join("%hesitation%" if i.get("tag") == "hesitation" else i["word"] + ("*" if i.get("marks") else "")
                           for i in r["disfluent_items"] if "word" in i or i.get("tag") == "hesitation")
            skip = f" · ⛔ không xuất ({r['export_skip_reason']})" if r.get("export_skip_reason") else ""
            lines.append(f"- **{r['band']}** · {r['file_id']} · donor {r['donor_file_id']}{skip}: {txt}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="runs/<run>.4b.jsonl do fluent_4b.py ghi")
    ap.add_argument("--config", default="config/disfluency.yaml")
    ap.add_argument("--stats", default="data/reports/band_text_stats.json")
    ap.add_argument("--bands-config", default=None, help="mặc định: bands_file ghi trong bản ghi 4a")
    ap.add_argument("--keep-rejected", action="store_true", help="xuất cả mẫu 4b không đạt ra outputs/")
    a = ap.parse_args()

    cfg = load_yaml(ROOT / a.config)
    stats = json.loads((ROOT / a.stats).read_text(encoding="utf-8"))
    donors = load_donors(ROOT / cfg["donor_source"])
    src = ROOT / a.run
    recs = load_jsonl(src)
    bands_cfg = load_yaml(ROOT / (a.bands_config or recs[0].get("bands_file") or "config/bands_s1.yaml"))
    cfg_hash = file_hash(ROOT / a.config, ROOT / cfg["donor_source"])
    order = [b for b in ("A2", "B1", "B2", "C1") if b in stats]

    bad = 0
    for r in recs:
        if not r.get("fluent_sentences"):
            continue
        rng = random.Random(call_seed(r["seed"], "4c"))
        fl_units = si_units(r["fluent_sentences"])
        donor_id, donor = rng.choice(donors[r["band"]])
        ev, counts = plan_events(fl_units, donor, cfg, rng)
        items = build_items(fl_units, ev)
        back = [(t, ws) for t, ws in units(items, is_fluent_word)]
        ok = back == [(t, ws) for t, ws in fl_units]
        bad += not ok
        m, _ = features({"disfluent_items": items, "fluent_units": back,
                         "gec_units": si_units(r["sentences"])})
        r.update(disfluent_items=items, donor_file_id=donor_id, disfluency_counts=counts, roundtrip_ok=ok,
                 measured={k: m[k] for k in RATE_KEYS + ["edits_per_100w", "n_edits"] if k in m},
                 disfluent_4c={"seed": call_seed(r["seed"], "4c"), "config": a.config, "config_hash": cfg_hash})

    stem = src.name.removesuffix(".jsonl").removesuffix(".4b")   # run_id có dấu chấm (qwen2.5) → không split(".")
    processed = [r for r in recs if r.get("disfluent_items")]
    for r in processed:
        label_score(r, bands_cfg)
    # [BẢO TRÌ] Chỉ xuất ra outputs/ mẫu 4b đạt (edit_match.accepted) và vòng fluent đúng. Mẫu bị loại vẫn có
    # đủ trong runs/<run>.4c.jsonl (kèm export_skip_reason) để xem lại. --keep-rejected: xuất cả mẫu bị loại.
    done = []
    for r in processed:
        why = [] if a.keep_rejected else \
            (["4b không đạt"] if not r.get("edit_match", {}).get("accepted", True) else []) + \
            (["vòng fluent lỗi"] if not r["roundtrip_ok"] else [])
        r["export_skip_reason"] = ", ".join(why) or None
        if not why:
            done.append(r)
    (src.with_name(stem + ".4c.jsonl")).write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    # [BẢO TRÌ] outputs/ chỉ có câu hỏi + câu trả lời theo định dạng S&I (xem si_format.py)
    write_si_json(OUT_DIR / f"{stem}-disfluent.json", [(r["file_id"], r["question"], r["disfluent_items"]) for r in done])
    write_si_json(OUT_DIR / f"{stem}-gec.json", [(r["file_id"], r["question"], si_tokens(r["sentences"])) for r in done])
    write_label_tsv(OUT_DIR / f"{stem}-sla-P1.tsv", done, bands_cfg)
    rep = ROOT / "reports" / f"{stem}.4c.md"
    rep.write_text(report(recs, stats, order, f"# 4c — lớp disfluent · {stem}\n\nconfig `{a.config}` · "
                                               f"config_hash `{cfg_hash}`"), encoding="utf-8")
    print(f"4c: xử lý {len(processed)} mẫu, xuất {len(done)}, vòng fluent lỗi {bad}\nruns:    {src.with_name(stem + '.4c.jsonl')}\n"
          f"outputs: {OUT_DIR / (stem + '-disfluent.json')}\nreport:  {rep}")


if __name__ == "__main__":
    main()
