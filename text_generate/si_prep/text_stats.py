"""S1 — thống kê text theo band từ S&I Train P1.

Input : data/interim/si_train_P1.jsonl (S0)
Output: data/reports/band_text_stats.json   (phân phối đầy đủ: quantile, mean, std, histogram)
        data/reports/band_text_stats.md     (bảng tóm tắt)
        config/bands_s1.yaml                (bands config cho prompt_lab, số liệu lấy từ dữ liệu thật)
Chạy từ text_generate/:  ..\\.venv\\Scripts\\python si_prep/text_stats.py
Không có bước ngẫu nhiên → chạy lại luôn ra cùng kết quả.
"""
import collections as C
import re
import json
import statistics as st

from common import DATA, TG, load_yaml, read_jsonl
from edits import extract

LINKERS = {"and", "but", "so", "because", "also", "then", "however", "although", "though", "actually",
           "for example", "for instance", "in addition", "moreover", "besides", "while", "whereas", "since",
           "as well", "on the other hand", "first", "firstly", "secondly", "finally", "especially", "anyway"}
FUNC = {"a", "an", "the", "i", "it", "to", "of", "in", "on", "and", "but", "so", "is", "am", "are", "was",
        "my", "we", "they", "he", "she", "that", "this", "for", "with", "at", "be", "have", "do", "can"}
QS = [5, 25, 50, 75, 95]


def linker_counts(words):
    ws = [w.lower() for w in words]
    text = " " + " ".join(ws) + " "
    return {l: text.count(f" {l} ") for l in LINKERS if f" {l} " in text}


def features(r):
    items = r["disfluent_items"]
    words_all = [i for i in items if "word" in i]
    n_hes = sum(i.get("tag") == "hesitation" for i in items)
    n_tok = len(words_all) + n_hes                       # token của lớp disfluent (từ + ấp úng)
    fl_units = r["fluent_units"]
    fl_words = [w for _, ws in fl_units for w in ws]
    n_fl = len(fl_words)
    # vị trí hesitation: đầu speech unit hay giữa
    hes_initial, at_start = 0, True
    for i in items:
        if i.get("tag") == "hesitation":
            hes_initial += at_start
        elif "word" in i:
            at_start = False
        elif str(i.get("tag", "")).startswith("speech-unit"):
            at_start = True
    # disfluency: lặp (từ bị đánh dấu trùng từ ngay sau) vs bắt đầu lại
    reps = fn_reps = restarts = partial = 0
    for k, i in enumerate(words_all):
        m = set(i.get("marks", []))
        if "partial" in m:
            partial += 1
        if "disfluency" in m:
            nxt = next((j["word"] for j in words_all[k + 1:] if "disfluency" not in j.get("marks", [])), None)
            if nxt == i["word"]:
                reps += 1
                fn_reps += i["word"].lower() in FUNC
            else:
                restarts += 1
    f = {
        "n_words_fluent": n_fl,
        "n_su": len(fl_units),
        "words_per_su": n_fl / max(1, len(fl_units)),
        "incomplete_su_ratio": sum(t == "speech-unit-incomplete" for t, _ in fl_units) / max(1, len(fl_units)),
        "hes_per_token": n_hes / max(1, n_tok),
        "hes_su_initial_share": hes_initial / n_hes if n_hes else None,
        "rep_per_token": reps / max(1, n_tok),
        "func_rep_share": fn_reps / reps if reps else None,
        "restart_per_token": restarts / max(1, n_tok),
        "partial_per_token": partial / max(1, n_tok),
        "ttr_fluent": len({w.lower() for w in fl_words}) / max(1, n_fl),
        "long_word_fluent": sum(len(w) >= 7 for w in fl_words) / max(1, n_fl),
    }
    lk = linker_counts(fl_words)
    f["n_linker_types"] = len(lk)
    f["top_linker_share"] = max(lk.values()) / sum(lk.values()) if lk else None
    edits = None
    if r["gec_units"] is not None:
        g_words = [w for _, ws in r["gec_units"] for w in ws]
        edits = extract(fl_words, g_words)
        f.update({
            "n_words_gec": len(g_words),
            "gec_words_per_su": len(g_words) / max(1, len(r["gec_units"])),
            "n_edits": len(edits),
            "edits_per_su": len(edits) / max(1, len(fl_units)),
            "edits_per_100w": 100 * len(edits) / max(1, n_fl),
        })
    return f, edits


def dist(vals, bins=10):
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    n = len(vals)
    q = {f"q{p}": vals[min(n - 1, int(round(p / 100 * (n - 1))))] for p in QS}
    lo, hi = vals[0], vals[-1]
    w = (hi - lo) / bins or 1
    hist = [0] * bins
    for v in vals:
        hist[min(bins - 1, int((v - lo) / w))] += 1
    return {"n": n, "mean": st.mean(vals), "std": st.pstdev(vals), **q,
            "hist": {"edges": [lo + k * w for k in range(bins + 1)], "counts": hist}}


def main():
    rows = read_jsonl(DATA / "interim/si_train_P1.jsonl")
    order = ["A2", "B1", "B2", "C1"]
    per_band = C.defaultdict(list)
    edit_types = C.defaultdict(C.Counter)
    scores = C.defaultdict(C.Counter)          # tỉ lệ điểm P1 cụ thể trong nhóm band → nhãn .tsv của mẫu sinh
    for r in rows:
        scores[r["band"]][r["p1_score"]] += 1
        f, edits = features(r)
        per_band[r["band"]].append(f)
        if edits is not None:
            edit_types[r["band"]].update(e["type"] for e in edits)
    keys = list(per_band["B2"][0].keys() | {"n_words_gec", "gec_words_per_su", "n_edits", "edits_per_su", "edits_per_100w"})
    stats = {}
    for b in order:
        fs = per_band[b]
        stats[b] = {"n_utts": len(fs), "n_utts_gec": sum("n_edits" in f for f in fs),
                    "features": {k: dist([f.get(k) for f in fs]) for k in sorted(keys)},
                    "p1_score_pmf": {str(k): v for k, v in sorted(scores[b].items())},
                    "n_edits_pmf": dict(sorted(C.Counter(f["n_edits"] for f in fs if "n_edits" in f).items())),
                    "edit_type_probs": {t: c / sum(edit_types[b].values()) for t, c in edit_types[b].most_common()}}
    out = DATA / "reports/band_text_stats.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    # bảng markdown
    show = [("n_words_fluent", "Số từ (fluent)"), ("n_words_gec", "Số từ (GEC)"), ("gec_words_per_su", "Từ/câu (GEC)"),
            ("n_su", "Số câu"), ("hes_per_token", "Ấp úng/token"), ("hes_su_initial_share", "% ấp úng đầu câu"),
            ("rep_per_token", "Lặp/token"), ("restart_per_token", "Bắt đầu lại/token"),
            ("incomplete_su_ratio", "% câu bỏ dở"), ("edits_per_100w", "Lỗi/100 từ"), ("edits_per_su", "Lỗi/câu"),
            ("long_word_fluent", "Từ dài ≥7"), ("n_linker_types", "Số loại từ nối")]
    md = ["# S1 — Thống kê text theo band (S&I Train, Part 1)", "",
          "Giá trị: trung vị [q25–q75]. Lỗi tính bằng bộ trích edit thay thế ERRANT (`si_prep/edits.py`), chỉ trên câu có lớp GEC.", "",
          "| Đặc trưng | " + " | ".join(f"{b} (n={stats[b]['n_utts']}, GEC={stats[b]['n_utts_gec']})" for b in order) + " |",
          "|---|" + "---|" * len(order)]
    for k, name in show:
        cells = []
        for b in order:
            d = stats[b]["features"].get(k)
            cells.append("–" if not d else f"{d['q50']:.3g} [{d['q25']:.3g}–{d['q75']:.3g}]")
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    md += ["", "## Loại lỗi phổ biến nhất theo band (tỉ lệ trong tổng số edit)", ""]
    for b in order:
        top = list(stats[b]["edit_type_probs"].items())[:8]
        md.append(f"- **{b}**: " + ", ".join(f"{t} {p:.0%}" for t, p in top))
    low = [b for b in order if stats[b]["n_utts_gec"] < 50]
    if low:
        md += ["", f"⚠️ Band ít dữ liệu GEC (< 50 câu): {', '.join(low)} — số liệu lỗi kém tin cậy."]
    (DATA / "reports/band_text_stats.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    write_bands_config(stats, order)
    print("\n".join(md))
    print(f"\n→ {out}\n→ {DATA / 'reports/band_text_stats.md'}\n→ {TG / 'config/bands_s1.yaml'}")


def write_bands_config(stats, order):
    """Sinh config/bands_s1.yaml: giữ desc/ideas của bands_v3, thay số bằng phân vị thật.
    [BẢO TRÌ] Muốn đổi khoảng (vd. q10–q90 thay vì q25–q75) thì sửa ở đây."""
    import yaml
    base = load_yaml(TG / "config/bands_v3.yaml")
    out = {"order": order, "bands": {}}
    for b in order:
        f = stats[b]["features"]
        w, sl = f["n_words_gec"], f["gec_words_per_su"]
        lo_w, hi_w = max(5, round(w["q25"])), max(round(w["q75"]), round(w["q25"]) + 5)
        lo_s, hi_s = max(3, round(sl["q25"])), max(round(sl["q75"]), round(sl["q25"]) + 2)
        src = base["bands"][b]
        # thay mọi khoảng "a-b words" trong rules bằng [q25, q75] từ/câu thật
        rules = re.sub(r"\d+-\d+ words", f"{lo_s}-{hi_s} words", src["rules"])
        out["bands"][b] = {"si_score": src["si_score"], "words": [lo_w, hi_w], "ideas": src["ideas"],
                           "sent_len": round(sl["q50"]), "desc": src["desc"], "rules": rules,
                           # số câu Train theo từng điểm trong nhóm → trọng số bốc nhãn (si_format.label_score)
                           "score_pmf": {float(k): v for k, v in stats[b]["p1_score_pmf"].items()}}

    class Block(yaml.SafeDumper):
        pass
    Block.add_representer(str, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|" if "\n" in s else None))
    header = ("# SINH TỰ ĐỘNG bởi si_prep/text_stats.py từ S&I Train P1 — không sửa tay; sửa bands_v3.yaml hoặc script.\n"
              "# words = [q25, q75] số từ lớp GEC; sent_len = trung vị từ/câu GEC; 'a-b words' trong rules = [q25, q75] từ/câu.\n"
              "# score_pmf = số câu Train theo từng điểm P1 trong nhóm band (trọng số bốc nhãn .tsv).\n")
    (TG / "config/bands_s1.yaml").write_text(
        header + yaml.dump(out, Dumper=Block, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


if __name__ == "__main__":
    main()
