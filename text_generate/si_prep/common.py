"""Hàm dùng chung cho S0–S2: đọc config, định dạng câu, tách lớp từ annotation S&I."""
import json
from pathlib import Path

TG = Path(__file__).resolve().parents[1]           # text_generate/
DATA = TG / "data"
SU_TAGS = {"speech-unit-statement": ".", "speech-unit-question": "?", "speech-unit-incomplete": "."}
DROP_MARKS = {"disfluency", "partial", "backchannel"}   # bỏ khi dựng lớp fluent (PIPELINE S0)


def load_yaml(p):
    import yaml
    return yaml.safe_load(Path(p).read_text(encoding="utf-8"))


def paths_cfg():
    cfg = load_yaml(TG / "config/si_paths.yaml")
    cfg["_root"] = (TG / cfg["root"]).resolve()
    return cfg


def read_scores(path):
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if "\t" in line:
            k, v = line.split("\t")[:2]
            out[k.strip()] = float(v)
    return out


def read_stm(path):
    """STM → {file_id: {"segments": [(start, end, text)], "audio_quality": "Q3", "grade": "C", "text": "..."}}.
    Dòng: <file-id> <kênh> <người nói> <bắt đầu> <kết thúc> <o,Q3,C,P1> <transcript>"""
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith(";;") or not line.strip():
            continue
        p = line.split(None, 6)
        if len(p) < 6 or not p[5].startswith("<"):
            continue
        lab = p[5].strip("<>").split(",")
        d = out.setdefault(p[0], {"segments": [], "audio_quality": lab[1] if len(lab) > 1 else None,
                                  "grade": lab[2] if len(lab) > 2 else None})
        d["segments"].append((float(p[3]), float(p[4]), p[6].strip() if len(p) > 6 else ""))
    for d in out.values():
        d["text"] = " ".join(t for _, _, t in d["segments"] if t)
    return out


def norm_words(text):
    """Chuẩn hoá để so khớp transcript giữa JSON và STM: chữ thường, bỏ ký tự ngoài chữ/'/-."""
    import re
    return re.findall(r"[a-z]+(?:['-][a-z]+)*", text.lower())


def band_of(score, groups):
    for b, (lo, hi) in groups.items():
        if lo <= score <= hi:
            return b
    return None


def units(items, keep_word):
    """Tách items thành các speech unit: [(type_tag, [WORD, ...]), ...]. keep_word(item) quyết định giữ từ nào."""
    out, cur = [], []
    for it in items:
        if "word" in it:
            if keep_word(it):
                cur.append(it["word"])
        elif it.get("tag") in SU_TAGS:
            if cur:
                out.append((it["tag"], cur))
            cur = []
    if cur:
        out.append(("speech-unit-incomplete", cur))
    return out


def is_fluent_word(it):
    return not (set(it.get("marks", [])) & DROP_MARKS)


def pretty(su_list):
    """[(tag, [WORDS])] → văn bản dạng câu thường có dấu câu, để làm ví dụ trong prompt.
    Chữ thường, viết hoa đầu câu và đại từ I/I'M/I'D/I'LL/I'VE. Tên riêng tiếng Anh sẽ bị viết thường (hạn chế đã biết)."""
    sents = []
    for tag, words in su_list:
        ws = [w.lower() for w in words]
        ws = [("I" + w[1:]) if (w == "i" or w.startswith("i'")) else w for w in ws]
        if ws:
            ws[0] = ws[0][0].upper() + ws[0][1:]
            sents.append(" ".join(ws) + SU_TAGS.get(tag, "."))
    return " ".join(sents)


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
