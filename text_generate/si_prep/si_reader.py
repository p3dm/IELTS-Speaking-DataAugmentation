"""S0 — đọc S&I Train Part 1 → data/interim/si_train_P1.jsonl (mỗi dòng 1 câu trả lời).

Nguồn: annotation JSON (3 lớp: disfluent có marks/tags, GEC) + điểm sla + STM (audio quality, grade, thời gian).
Kiểm tra: (1) rò rỉ Train ∩ Dev/Eval; (2) lớp fluent khớp STM đầy đủ ≥ 99%.
STM có marker "ignore time segment in scoring" là tham chiếu một phần, không tính là khớp hay lệch.
Report: data/reports/s0_fluent_check.md
Chạy từ text_generate/:  ..\\.venv\\Scripts\\python si_prep/si_reader.py
"""
import json

from common import (DATA, band_of, is_fluent_word, norm_words, paths_cfg, read_scores, read_stm, units,
                    write_jsonl)


def heldout_submissions(cfg):
    subs = {}
    for split, files in cfg["heldout_score_files"].items():
        subs[split] = set().union(*(read_scores(cfg["_root"] / f).keys() for f in files))
    return subs


def normalize_fluent_text(text):
    """Normalize transcript spelling variants such as "T-V" versus "T V"."""
    return norm_words(text.replace("-", " "))


def fluent_check(rows, stm_fluent, out_path):
    """Compare reconstructed fluent text against complete STM references only."""
    ignored_marker = norm_words("ignore time segment in scoring")
    total = len(rows)
    with_stm = partial = eligible = same = 0
    diffs = []
    partial_examples = []
    for r in rows:
        ref = stm_fluent.get(r["file_id"])
        if ref is None:
            continue
        with_stm += 1
        mine = normalize_fluent_text(" ".join(w for _, ws in r["fluent_units"] for w in ws))
        theirs = normalize_fluent_text(ref["text"])
        if any(theirs[i:i + len(ignored_marker)] == ignored_marker
               for i in range(len(theirs) - len(ignored_marker) + 1)):
            partial += 1
            if len(partial_examples) < 15:
                partial_examples.append((r["file_id"], " ".join(mine), ref["text"]))
            continue
        eligible += 1
        if mine == theirs:
            same += 1
        elif len(diffs) < 15:
            diffs.append((r["file_id"], " ".join(mine), " ".join(theirs)))
    missing = total - with_stm
    rate = same / eligible if eligible else 0.0
    coverage_all = eligible / total if total else 0.0
    coverage_stm = eligible / with_stm if with_stm else 0.0
    if not eligible:
        dod = "⚠️ Chưa thể đánh giá: không có STM đầy đủ"
    else:
        dod = "✅" if rate >= 0.99 else "❌"
    md = ["# S0 — Kiểm tra lớp fluent tự dựng so với STM fluent", "",
          f"Tổng câu P1 Train: {total} · có STM: {with_stm} · STM đầy đủ dùng để đối chiếu: {eligible} · "
          f"STM có đoạn bị bỏ qua: {partial} · không có STM: {missing}", "",
          f"Khớp sau chuẩn hóa trên STM đầy đủ: {same}/{eligible} ({rate:.1%}) · "
          f"DoD ≥ 99%: {dod}", "",
          f"Độ phủ STM đầy đủ: {eligible}/{with_stm} câu có STM ({coverage_stm:.1%}); "
          f"{eligible}/{total} toàn bộ câu P1 ({coverage_all:.1%})", "",
          "Chuẩn hóa so sánh: chữ thường, bỏ dấu câu và coi dấu gạch nối như khoảng trắng.", "",
          "Các bản ghi có marker `ignore time segment in scoring` là tham chiếu một phần; "
          "không tính là khớp hoặc lệch trong phép so sánh toàn câu. Tỷ lệ khớp cần được đọc cùng độ phủ tham chiếu.", "",
          "## Ví dụ lệch (tối đa 15)", ""]
    for fid, a, b in diffs:
        md += [f"- `{fid}`", f"  - tự dựng: {a}", f"  - STM:     {b}"]
    md += ["", "## Ví dụ STM một phần (không tính vào tỷ lệ khớp)", ""]
    for fid, a, b in partial_examples:
        md += [f"- `{fid}`", f"  - tự dựng: {a}", f"  - STM:     {b}"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    return {"total": total, "with_stm": with_stm, "partial": partial, "eligible": eligible,
            "missing": missing, "same": same, "rate": rate, "coverage_all": coverage_all,
            "coverage_stm": coverage_stm}


def main():
    cfg = paths_cfg()
    R, tr = cfg["_root"], cfg["train"]
    p1 = read_scores(R / tr["sla"]["P1"])
    overall = read_scores(R / tr["sla"]["overall"])
    train_subs = set().union(*(read_scores(R / f).keys() for f in tr["sla"].values()))
    held = heldout_submissions(cfg)

    dis = json.loads((R / tr["disfluent"]).read_text(encoding="utf-8"))["files"]
    gec = {x["File-id"]: x for x in json.loads((R / tr["gec"]).read_text(encoding="utf-8"))["files"]}
    stm_asr = read_stm(R / tr["stm"]["asr"])        # audio quality / grade / thời gian cho mọi câu có transcript
    stm_fluent = read_stm(R / tr["stm"]["fluent"])

    rows, skipped = [], 0
    for x in dis:
        fid = x["File-id"]
        sub, part = fid[:12], fid[13:15]
        if part != "P1" or not x["Transcript"]:
            continue
        # kiểm tra rò rỉ: bài nộp phải thuộc Train và không thuộc Dev/Eval
        assert sub in train_subs, f"{fid} không có trong file điểm Train"
        for split, s in held.items():
            assert sub not in s, f"RÒ RỈ: {fid} thuộc {split}"
        if sub not in p1:
            skipped += 1
            continue
        items = x["Transcript"]
        g = gec.get(fid)
        st = stm_asr.get(fid, {})
        q = st.get("audio_quality")
        tags = sorted({i["tag"] for i in items if "tag" in i} | ({i["tag"] for i in g["Transcript"] if "tag" in i} if g else set()))
        rows.append({
            "file_id": fid, "submission": sub, "split": "train", "part": "P1",
            "question": json.loads(x["Question"])["text"],
            "p1_score": p1[sub], "overall_score": overall.get(sub),
            "band": band_of(p1[sub], cfg["band_groups"]),
            "audio_quality": int(q[1]) if q and q[1:].isdigit() else None,   # Q2–Q5; QX/không có → None
            "stm_grade": st.get("grade"),
            "duration_s": (st["segments"][-1][1] - st["segments"][0][0]) if st.get("segments") else None,
            "disfluent_items": items,
            "fluent_units": units(items, is_fluent_word),
            "gec_units": units(g["Transcript"], lambda it: True) if g else None,
            "tags": tags,
        })
    out = DATA / "interim/si_train_P1.jsonl"
    write_jsonl(out, rows)
    n_gec = sum(r["gec_units"] is not None for r in rows)
    print(f"S0: {len(rows)} câu P1 Train ({n_gec} có lớp GEC), bỏ {skipped} không có điểm P1 → {out}")
    print("    kiểm tra rò rỉ Train ∩ Dev/Eval: OK")
    check = fluent_check(rows, stm_fluent, DATA / "reports/s0_fluent_check.md")
    print(f"    STM đầy đủ: {check['eligible']}; khớp: {check['same']} ({check['rate']:.1%}); "
          f"một phần: {check['partial']}; thiếu: {check['missing']}; "
          f"độ phủ: {check['coverage_stm']:.1%} trên câu có STM, "
          f"{check['coverage_all']:.1%} toàn bộ P1 → data/reports/s0_fluent_check.md")


if __name__ == "__main__":
    main()
