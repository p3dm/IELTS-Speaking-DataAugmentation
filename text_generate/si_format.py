"""Định dạng S&I dùng chung cho 4a (prompt_lab.py), 4b (fluent_4b.py), 4c (disfluent_4c.py).

[BẢO TRÌ] Mọi quy ước định dạng output nằm ở file này:
  - si_units() / si_tokens(): tách câu → từ IN HOA (giữ ' và -, số → chữ) + tag speech-unit-* cuối câu
  - si_file_id():  File-id cho mẫu sinh
  - label_score(): điểm ghi vào file nhãn .tsv (bốc 1 điểm cụ thể trong nhóm band, bước 0.5)
  - write_si_json() / write_label_tsv(): cấu trúc file trong outputs/ (giống annotation S&I)
Metadata (prompt, seed, exemplar_ids, profile...) KHÔNG vào outputs/ mà nằm ở runs/<run>*.jsonl.
"""
import hashlib
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "outputs"
SI_P1_SPEAKING_TIME = 20      # S&I Part 1: speaking-time 20, thinking-time 0
_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def call_seed(base, *parts):
    return base + int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()[:7], 16)


def num_to_words(n):
    """0–9999 → chữ (S&I không có chữ số trong transcript)."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + num_to_words(n % 100))
    if 2000 <= n < 2010:
        return "two thousand" + ("" if n == 2000 else " and " + _ONES[n % 10])
    if 1100 <= n < 2100:  # năm: 1998 → nineteen ninety eight
        return num_to_words(n // 100) + " " + (num_to_words(n % 100) if n % 100 else "hundred")
    return _ONES[n // 1000] + " thousand" + ("" if n % 1000 == 0 else " " + num_to_words(n % 1000))


def si_units(sentences):
    """Danh sách câu → [(tag speech-unit, [WORD, ...])]. Câu tách lại theo dấu câu (model hay gộp câu)."""
    text = " ".join(sentences or []).replace("’", "'").replace("‘", "'")
    out = []
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        words = []
        for tok in re.findall(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*", sent):
            parts = [num_to_words(int(x)) if x.isdigit() and len(x) <= 4 else x for x in tok.split("-")]
            if len(parts) == 1:          # "17" → SEVENTEEN ; "21" → TWENTY ONE (2 từ)
                words += parts[0].split()
            else:                        # "17-year-old" → SEVENTEEN-YEAR-OLD (1 từ có gạch nối, như PART-TIME)
                words.append("-".join(p.replace(" ", "-") for p in parts))
        if words:
            tag = "speech-unit-question" if sent.rstrip().endswith("?") else "speech-unit-statement"
            out.append((tag, [w.upper() for w in words]))
    return out


def items_from_units(units):
    """[(tag, [WORDS])] → items S&I không có mark: [{"word": ...}, ..., {"tag": tag}]."""
    items = []
    for tag, words in units:
        items += [{"word": w} for w in words]
        items.append({"tag": tag})
    return items


def si_tokens(sentences):
    """Danh sách câu → items S&I: [{"word": "I'M"}, ..., {"tag": "speech-unit-statement"}]."""
    return items_from_units(si_units(sentences))


def si_file_id(run_id, sample_no, question_no):
    """Dạng giống S&I 'SI114J-00011-P10005': 6 ký tự (SYN + mã run) - số mẫu 5 chữ số - P1 + số câu hỏi 4 chữ số.
    file_id[:12] = mã 'bài nộp', file_id[13:15] = part — khớp cách đọc S&I."""
    code = hashlib.md5(run_id.encode()).hexdigest()[:3].upper()
    return f"SYN{code}-{sample_no:05d}-P1{question_no:04d}"


def label_score(rec, bands_cfg):
    """Điểm cụ thể trong nhóm band (bước 0.5 như dữ liệu thật), cố định theo seed của mẫu.
    Trọng số: score_pmf trong bands config (S1 sinh từ tỉ lệ điểm thật của Train), không có thì chia đều."""
    if rec.get("label_score") is not None:
        return rec["label_score"]
    cfg = bands_cfg["bands"][rec["band"]]
    pmf = cfg.get("score_pmf")
    if not pmf:
        lo, hi = cfg["si_score"]
        pmf = {lo + 0.5 * k: 1 for k in range(int(round((hi - lo) / 0.5)) + 1)}
    keys = sorted(pmf, key=float)
    rng = random.Random(call_seed(rec["seed"], "label"))
    rec["label_score"] = float(rng.choices(keys, weights=[pmf[k] for k in keys])[0])
    return rec["label_score"]


def question_json(text):
    return json.dumps({"text": text, "speaking-time": SI_P1_SPEAKING_TIME, "thinking-time": 0})


def write_si_json(path, files):
    """files: [(file_id, question_text, items)] → {"ref-type": "transcription", "files": [...]} như annotation S&I."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    body = {"ref-type": "transcription",
            "files": [{"File-id": f, "Transcript": items, "Question": question_json(q)} for f, q, items in files]}
    Path(path).write_text(json.dumps(body, indent=4), encoding="utf-8")
    return Path(path)


def write_label_tsv(path, records, bands_cfg):
    """File nhãn dạng S&I sla: File-id<TAB>điểm."""
    lines = [f"{r['file_id']}\t{label_score(r, bands_cfg):.1f}" for r in records]
    Path(path).write_text("".join(l + "\n" for l in lines), encoding="utf-8")


def assign_file_ids(records, run_id):
    qno = {qid: i + 1 for i, qid in enumerate(dict.fromkeys(r["question_id"] for r in records))}
    for k, r in enumerate(records, 1):
        r.setdefault("file_id", si_file_id(run_id, k, qno[r["question_id"]]))


def export_si(records, run_id, bands_cfg):
    """4a: outputs/<run>-gec.json (lớp GEC) + outputs/<run>-sla-P1.tsv. Bỏ qua mẫu lỗi JSON."""
    assign_file_ids(records, run_id)
    ok = [r for r in records if r.get("sentences")]
    out = write_si_json(OUT_DIR / f"{run_id}-gec.json", [(r["file_id"], r["question"], si_tokens(r["sentences"])) for r in ok])
    write_label_tsv(OUT_DIR / f"{run_id}-sla-P1.tsv", ok, bands_cfg)
    return out
