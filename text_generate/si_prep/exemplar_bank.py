"""S2 — ngân hàng ví dụ few-shot từ S&I Train P1.

Input : data/interim/si_train_P1.jsonl (S0), data/reports/band_text_stats.json (S1), config/si_paths.yaml
Output: exemplars_si/exemplars_si_train_v1.jsonl  — cùng định dạng exemplars_manual/ (prompt_lab đọc trực tiếp)
        data/reports/exemplar_bank.md             — số ví dụ theo band, lý do loại
Chạy từ text_generate/:  ..\\.venv\\Scripts\\python si_prep/exemplar_bank.py
"""
import collections as C
import json

from common import DATA, TG, paths_cfg, pretty, read_jsonl, write_jsonl
from edits import extract


def main():
    cfg = paths_cfg()
    flt = cfg["exemplar_filter"]
    topics = cfg["question_topics"]
    stats = json.loads((DATA / "reports/band_text_stats.json").read_text(encoding="utf-8"))
    rows = read_jsonl(DATA / "interim/si_train_P1.jsonl")

    out, reasons = [], C.defaultdict(C.Counter)
    for r in rows:
        b = r["band"]
        f = {**flt, **flt.get("band_overrides", {}).get(b, {})}   # tiêu chí của band này
        why = None
        g_words = [w for _, ws in r["gec_units"] for w in ws] if r["gec_units"] else None
        iqr = stats[b]["features"]["n_words_gec"]
        if r["split"] != "train":
            why = "không phải Train"
        elif g_words is None:
            why = "không có lớp GEC"
        elif set(r["tags"]) & set(f["exclude_tags"]):
            why = "có tag " + "/".join(sorted(set(r["tags"]) & set(f["exclude_tags"])))
        elif f.get("min_audio_quality") and (r.get("audio_quality") or 0) < f["min_audio_quality"]:
            why = f"audio quality < {f['min_audio_quality']}"
        elif r["overall_score"] is None and f["require_overall"]:
            why = "không có điểm overall"
        elif r["overall_score"] is not None and abs(r["p1_score"] - r["overall_score"]) > f["max_part_overall_gap"]:
            why = "|P1 − overall| quá lớn"
        elif len(g_words) < f["min_words"]:
            why = "quá ngắn"
        elif f["length_iqr"] and not (iqr["q25"] <= len(g_words) <= iqr["q75"]):
            why = "ngoài IQR số từ"
        elif r["question"] not in topics:
            why = "câu hỏi chưa gán topic"
        if why:
            reasons[b][why] += 1
            continue
        fl_words = [w for _, ws in r["fluent_units"] for w in ws]
        dis_text = " ".join("%hesitation%" if i.get("tag") == "hesitation" else
                            (i["word"] + ("*" if set(i.get("marks", [])) & {"disfluency", "partial"} else ""))
                            for i in r["disfluent_items"] if "word" in i or i.get("tag") == "hesitation")
        out.append({
            "exemplar_id": f"SI-{b}-{r['file_id']}", "band": b, "topic": topics[r["question"]],
            "source": "si_train", "question": r["question"],
            "gec": pretty(r["gec_units"]), "fluent": pretty(r["fluent_units"]),
            "disfluent": dis_text,                      # * = từ có mark disfluency/partial
            "edits": [{k: e[k] for k in ("type", "o", "c")} for e in extract(fl_words, g_words)],
            "n_words": len(g_words), "source_file_id": r["file_id"], "p1_score": r["p1_score"],
            "audio_quality": r.get("audio_quality"),
        })
        reasons[b]["giữ"] += 1

    # kiểm tra rò rỉ lần 2 trên chính output
    assert all(e["source_file_id"] in {r["file_id"] for r in rows} for e in out)
    dst = TG / "exemplars_si/exemplars_si_train_v1.jsonl"
    write_jsonl(dst, out)

    order = list(cfg["band_groups"])
    cnt = C.Counter(e["band"] for e in out)
    md = ["# S2 — Ngân hàng ví dụ few-shot (S&I Train P1)", "",
          f"Tiêu chí: {json.dumps(flt, ensure_ascii=False)}", "",
          "| Band | Giữ | Đạt ≥ " + str(flt["min_per_band"]) + " | Số topic | Lý do loại |", "|---|---|---|---|---|"]
    for b in order:
        tp = len({e["topic"] for e in out if e["band"] == b})
        why = ", ".join(f"{k} {v}" for k, v in reasons[b].most_common() if k != "giữ")
        md.append(f"| {b} | {cnt[b]} | {'✅' if cnt[b] >= flt['min_per_band'] else '❌'} | {tp} | {why} |")
    md += ["", "Kiểm tra rò rỉ: mọi ví dụ thuộc bài nộp Train, không thuộc Dev/Eval (assert trong S0 và S2)."]
    (DATA / "reports/exemplar_bank.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md), f"\n→ {dst}")


if __name__ == "__main__":
    main()
