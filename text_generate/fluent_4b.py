"""4b — lớp fluent: chèn lỗi ngữ pháp CÓ KIỂM SOÁT vào lớp GEC do 4a sinh ra (PIPELINE S4, giai đoạn 4b).

Mỗi mẫu:
  1. Code bốc trước số lỗi (n_edits_pmf của band, co giãn theo độ dài) và loại lỗi (edit_type_probs của band) từ S1.
     Danh sách này là các "ô" cần lấp.
  2. Prompt gồm: few-shot cặp GEC → fluent + danh sách lỗi từ ngân hàng ví dụ S&I Train (cùng band, khác topic),
     danh sách lỗi cần chèn, câu hiện tại của mẫu.
     --mode rewrite (mặc định, prompt v4): LLM viết lại CẢ câu trả lời (2 bản) có chèn lỗi; code diff từng từ với
       câu hiện tại (diff_candidates) → mỗi chỗ khác là một edit ứng viên, chép nguyên văn từ câu gốc.
     --mode edits (prompt v3): LLM trả cặp correct/wrong; hay hỏng vì LLM không chép đúng nguyên văn.
  3. KIỂM TỪNG EDIT RIÊNG (Draft.try_edit): áp lên câu hiện tại, đo lại bằng si_prep/edits.extract → phải ra đúng
     1 edit, không chạm/kề lỗi đã chèn, qua bộ lọc tự nhiên (unnatural: không tạo lặp từ, không gắn từ cuối câu),
     dài ≤ max_edit_words. Loại đo được (không phải loại LLM khai) quyết định edit lấp ô nào; edit có loại không
     còn ô thì không áp (= hoàn nguyên) → không bao giờ có edit ngoài danh sách.
  4. Còn ô trống → gọi lại model CHỈ cho các ô đó, trên câu đã chèn một phần (seed + k).
     Hết lượt mà vẫn thiếu ô loại từ đóng (DET/PREP/PRON/VERB/CONJ/NOUN:NUM) → chèn bằng luật code (RULES).
  5. Đo lại cả câu fluent so với GEC → edit_match (ngưỡng trong config/error_types.yaml).
  Số lỗi bốc = 0 → lớp fluent = lớp GEC, không gọi model.

Chạy (từ text_generate/):
  ..\\.venv\\Scripts\\python fluent_4b.py --run runs/<run>.jsonl --dry-run      # chỉ in prompt
  ..\\.venv\\Scripts\\python fluent_4b.py --run runs/<run>.jsonl --max-retries 2
Output: runs/<run>.4b.jsonl (bản ghi 4a + fluent_sentences, requested_edits, injected_edits, rejected_edits,
        measured_edits, edit_match, fluent_4b), reports/<run>.4b.md
Bước sau: disfluent_4c.py --run runs/<run>.4b.jsonl
"""
import argparse
import collections as C
import json
import math
import os
import random
import re
import statistics as st
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "si_prep"))
from edits import IRREG, extract                                            # noqa: E402
from prompt_lab import file_hash, load_jsonl, load_yaml, ollama_chat       # noqa: E402
from si_format import call_seed, si_units                                   # noqa: E402

SCHEMA_4B = {"type": "object", "required": ["edits"], "properties": {
    "edits": {"type": "array", "items": {"type": "object", "required": ["type", "wrong", "correct"], "properties": {
        "type": {"type": "string"}, "wrong": {"type": "string"}, "correct": {"type": "string"}}}}}}

SCHEMA_REWRITE = {"type": "object", "required": ["versions"], "properties": {
    "versions": {"type": "array", "items": {"type": "string"}}}}

TYPE_RE = re.compile(r"[MRU]:[A-Z]+(?::[A-Z]+)?")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*")      # cùng cách tách từ với si_format.si_units


def norm_quotes(s):
    return (s or "").replace("’", "'").replace("‘", "'").strip()


def norm_type(t):
    """LLM hay trả 'U:DET: add an unnecessary…' → 'U:DET'."""
    m = TYPE_RE.search(t or "")
    return m.group(0) if m else (t or "").strip()


def words_of(sentences):
    return [w.lower() for _, ws in si_units(sentences) for w in ws]


def stochastic_round(x, rng):
    lo = math.floor(x)
    return lo + (rng.random() < x - lo)


def _changed_region(correct, wrong):
    """Phần ký tự thực sự khác giữa correct và wrong: (độ dài tiền tố chung, độ dài hậu tố chung)."""
    p = len(os.path.commonprefix([correct, wrong]))
    q = len(os.path.commonprefix([correct[::-1], wrong[::-1]]))
    q = min(q, len(correct) - p, len(wrong) - p)
    return p, q


def _snap(s, a, b):
    """Nới [a, b) ra trọn từ."""
    while a > 0 and re.match(r"[\w']", s[a - 1]):
        a -= 1
    while b < len(s) and re.match(r"[\w']", s[b]):
        b += 1
    return a, b


def unnatural(old, new):
    """[BẢO TRÌ] Bộ lọc tự nhiên cho một edit (old → new là cùng một câu trước/sau khi chèn). Trả về lý do bỏ."""
    ow = [w.lower() for w in WORD_RE.findall(old)]
    nw = [w.lower() for w in WORD_RE.findall(new)]
    dup = lambda ws: sum(x == y for x, y in zip(ws, ws[1:]))                   # noqa: E731
    if dup(nw) > dup(ow):
        return "tạo lặp từ liền nhau (là disfluency, không phải lỗi)"
    if len(nw) > len(ow) and nw[:len(ow)] == ow:
        return "chỉ gắn thêm từ vào cuối câu"
    return None


class Draft:
    """Lớp fluent đang dựng: câu hiện tại + vùng đã chèn lỗi (lỗi sau không được chạm hoặc kề sát lỗi trước,
    vì difflib sẽ gộp hai edit liền nhau thành một và số lỗi đo được bị hụt)."""

    def __init__(self, sentences):
        self.sents = [norm_quotes(s) for s in sentences]
        self.spans = []          # (câu, đầu, cuối) của vùng đã đổi, toạ độ trong câu hiện tại
        self.accepted = []

    def _free(self, i, a, b):
        s = self.sents[i]
        for j, pa, pb in self.spans:
            if j != i:
                continue
            if a < pb and b > pa:
                return False
            gap = s[pb:a] if a >= pb else s[b:pa]
            if not re.search(r"\w", gap):
                return False
        return True

    def try_edit(self, correct, wrong):
        """→ (câu mới, vị trí, edit đo được, None) hoặc (None, None, None, lý do bỏ)."""
        correct, wrong = norm_quotes(correct), norm_quotes(wrong)
        if not correct:
            return None, None, None, "correct rỗng"
        if wrong == correct:
            return None, None, None, "wrong = correct"
        p, q = _changed_region(correct, wrong)
        found_any = False
        for flags in (0, re.I):
            pat = re.compile(rf"(?<!\w){re.escape(correct)}(?!\w)", flags)
            for i, s in enumerate(self.sents):
                for m in pat.finditer(s):
                    found_any = True
                    a, b = _snap(s, m.start() + p, m.end() - q)
                    if not self._free(i, a, b):
                        continue
                    ms, me, w = m.start(), m.end(), wrong
                    # xoá trọn cụm (hoặc xoá chữ ở đầu/cuối cụm) → bỏ luôn một dấu cách để không thành "a  b"
                    if not w.strip() and ms > 0 and s[ms - 1] == " ":
                        ms, w = ms - 1, ""
                    new = list(self.sents)
                    new[i] = re.sub(r" {2,}", " ", s[:ms] + w + s[me:])
                    shrink = len(s[:ms] + w + s[me:]) - len(new[i])
                    meas = extract(words_of(new), words_of(self.sents))
                    if len(meas) != 1:
                        return None, None, None, f"đo được {len(meas)} edit (cần đúng 1)"
                    why = unnatural(s, new[i])
                    if why:
                        return None, None, None, why
                    pp, qq = (0, 0) if ms != m.start() else (p, q)
                    return new, (i, ms, me, pp, qq, len(w) - shrink), meas[0], None
        return None, None, None, ("chạm/kề lỗi đã chèn" if found_any else "không tìm thấy 'correct' trong câu")

    def commit(self, new, loc):
        i, a, b, p, q, lw = loc
        delta = lw - (b - a)
        self.spans = [(j, pa + delta, pb + delta) if j == i and pa >= b else (j, pa, pb) for j, pa, pb in self.spans]
        self.sents = new
        self.spans.append((i, *_snap(new[i], a + p, a + lw - q)))


def fill_slots(draft, slots, candidates, equiv, origin, rejected, max_edit_words=4):
    """Thử lần lượt các edit ứng viên; edit đạt thì lấp một ô theo loại đo được."""
    for ed in candidates:
        if sum(slots.values()) == 0:
            break
        declared = norm_type(ed.get("type"))
        correct, wrong = ed.get("correct") or "", ed.get("wrong") or ""
        new, loc, meas, why = draft.try_edit(correct, wrong)
        if why is None and max(len(meas["o"].split()), len(meas["c"].split())) > max_edit_words:
            why = f"edit dài quá {max_edit_words} từ (viết lại, không phải lỗi cục bộ)"
        if why is None:
            t = meas["type"]
            if slots[t] > 0:
                eff = t
            elif slots[declared] > 0 and frozenset((t, declared)) in equiv:
                eff = declared
            elif not declared and any(slots[s] > 0 and frozenset((t, s)) in equiv for s in list(slots)):
                # rewrite: LLM không khai loại → lấy ô còn trống cùng nhóm tương đương
                eff = next(s for s in list(slots) if slots[s] > 0 and frozenset((t, s)) in equiv)
            else:
                eff, why = None, f"đo được {t}, không còn ô loại này"
        if why:
            rejected.append({"origin": origin, "type": declared, "correct": correct, "wrong": wrong, "reason": why})
            continue
        draft.commit(new, loc)
        slots[eff] -= 1
        draft.accepted.append({"origin": origin, "declared": declared, "measured": meas["type"], "type": eff,
                               "correct": norm_quotes(correct), "wrong": norm_quotes(wrong),
                               "o": meas["o"], "c": meas["c"]})


# ---------------------------------------------------------------------------------------------------------
# [BẢO TRÌ] Luật chèn lỗi dự phòng cho loại từ đóng. Mỗi luật: (regex trên câu, hàm match → chuỗi 'wrong').
# Ứng viên vẫn đi qua Draft.try_edit, nên luật sai chỉ bị bỏ, không làm hỏng mẫu.
# ---------------------------------------------------------------------------------------------------------
def _ing(w):
    w = w.lower()
    if w.endswith("ie"):
        return w[:-2] + "ying"
    if w.endswith("e") and not w.endswith(("ee", "ye", "oe")):
        return w[:-1] + "ing"
    return w + "ing"


def _drop_s(w):
    lw = w.lower()
    if lw.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if lw.endswith(("ches", "shes", "sses", "xes", "oes")):
        return w[:-2]
    return w[:-1]


PAST2BASE = {f: b for f, b in IRREG.items() if f != b and b not in ("be", "have", "do")}
PAST2BASE.update({"was": "is", "were": "are", "did": "do", "had": "have"})
def SWAP(table):
    """Đổi từ ở nhóm 2 theo bảng, giữ chữ hoa đầu từ ("On weekends" → "In weekends", không phải "in")."""
    def f(m):
        old, new = m.group(2), table[m.group(2).lower()]
        if old[:1].isupper() and new != "I":
            new = new[:1].upper() + new[1:]
        return m.group(1) + new + m.group(3)
    return f
BE_FOR = {"i": "am", "you": "are", "we": "are", "they": "are"}

RULES = {
    "M:DET": [(r"\b(?:the|a|an) (\w+)", lambda m: m.group(1))],
    "U:DET": [(r"\b(in|at|on|with|about|from|for) (?!(?:the|a|an|my|your|his|her|our|their|its|this|that|these|those"
               r"|some|any|me|him|her|them|us|it|you|i|we|they|example|instance|sure)\b)([a-z]{3,})\b",
               lambda m: f"{m.group(1)} the {m.group(2)}")],
    "R:DET": [(r"\bthe ([b-df-hj-np-tv-z]\w+)", lambda m: f"a {m.group(1)}"),
              (r"\ba (\w+)", lambda m: f"the {m.group(1)}")],
    "M:PREP": [(r"\b(\w+) (?:in|at|on|for|with|about|to) (\w+)", lambda m: f"{m.group(1)} {m.group(2)}")],
    "U:PREP": [(r"\b(go|went|going) (shopping|home|swimming|camping|fishing|abroad|downtown)\b",
                lambda m: f"{m.group(1)} to {m.group(2)}"),
               (r"\b(discuss|discussed|discussing) (\w+)", lambda m: f"{m.group(1)} about {m.group(2)}"),
               (r"\b(visit|visited|visiting|attend|attended|attending) (\w+)", lambda m: f"{m.group(1)} to {m.group(2)}")],
    "R:PREP": [(r"\b()(in|on|at)( \w+)", SWAP({"in": "on", "on": "in", "at": "in"}))],
    "R:NOUN:NUM": [(r"\b(many|some|two|three|four|five|few|several|these|those|other|different|my|your|our|their)"
                    r" ([a-z]{2,}[^su'\W])s\b", lambda m: f"{m.group(1)} {m.group(2)}"),
                   (r"\b(a|one|every|each) (?!(?:lot|bit|little|few|lot|kind|way|time)\b)([a-z]{3,}[^s\W])\b",
                    lambda m: f"{m.group(1)} {m.group(2)}s")],
    "R:VERB:SVA": [(r"\b()(is|was|has|does)\b()", SWAP({"is": "are", "was": "were", "has": "have", "does": "do"})),
                   (r"\b(he|she|it) (?!(?:is|was|has|does|always|also|usually|often|sometimes|really|just)\b)"
                    r"([a-z]{2,}s)\b", lambda m: f"{m.group(1)} {_drop_s(m.group(2))}"),
                   (r"\b(they|we|you) (are|were|have)\b",
                    lambda m: f"{m.group(1)} {dict(are='is', were='was', have='has')[m.group(2).lower()]}")],
    "R:VERB:TENSE": [(r"\b()(" + "|".join(sorted(PAST2BASE, key=len, reverse=True)) + r")\b()", SWAP(PAST2BASE))],
    "M:PRON": [(r"\b(because|and|but|so|when|think|said) (?:it|they|he|she|i|we) (\w+)",
                lambda m: f"{m.group(1)} {m.group(2)}")],
    "R:PRON": [(r"\b()(me|them|him|my)\b()", SWAP({"me": "I", "them": "they", "him": "he", "my": "me"}))],
    "U:PRON": [(r"\b((?:my|the|this) [a-z]+) (is|was)\b", lambda m: f"{m.group(1)} it {m.group(2)}")],
    "M:VERB": [(r"\b(i|you|we|they|he|she|it) (?:am|is|are|was|were) (\w+)", lambda m: f"{m.group(1)} {m.group(2)}")],
    "U:VERB": [(r"\b(i|you|we|they) (like|love|enjoy|agree|want|prefer|feel)\b",
                lambda m: f"{m.group(1)} {BE_FOR[m.group(1).lower()]} {m.group(2)}")],
    "M:CONJ": [(r"\b(\w+),? (?:and|because|but|so) (\w+)", lambda m: f"{m.group(1)} {m.group(2)}")],
    "R:CONJ": [(r"\b()(and|but|or)\b()", SWAP({"and": "but", "but": "and", "or": "and"}))],
    "R:VERB:FORM": [(r"\b(want|wants|wanted|need|needs|try|tried|like|love|plan|hope|decided|going|have|has) to "
                     r"(?!(?:the|a|an|my|be)\b)([a-z]{2,})\b", lambda m: f"{m.group(1)} to {_ing(m.group(2))}")],
}


def diff_candidates(sents, answer):
    """Chế độ rewrite: diff từng từ giữa câu hiện tại và bản LLM viết lại → mỗi chỗ khác = một edit ứng viên
    {"correct", "wrong"}, lấy nguyên văn từ câu hiện tại (kèm 1 từ ngữ cảnh mỗi bên, cùng câu) nên luôn tìm thấy.
    Dấu câu/chữ hoa của câu gốc được giữ; chỉ từ thay đổi lấy từ bản LLM. Chỗ khác trải qua 2 câu thì bỏ."""
    toks = [(i, m.start(), m.end()) for i, s in enumerate(sents) for m in WORD_RE.finditer(s)]
    a = [sents[i][x:y].lower() for i, x, y in toks]
    new = WORD_RE.findall(norm_quotes(answer))
    out = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, [w.lower() for w in new], autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        ins = " ".join(new[j1:j2])
        if i2 > i1:                                            # thay / xoá từ i1..i2-1
            if len({toks[k][0] for k in range(i1, i2)}) > 1:
                continue
            s, cs, ce, rep = toks[i1][0], toks[i1][1], toks[i2 - 1][2], ins
            lk, rk = i1 - 1, i2
        elif i1 < len(toks) and (i1 == 0 or toks[i1][0] == toks[i1 - 1][0]):   # chèn trước từ i1
            s, cs = toks[i1][0], toks[i1][1]
            ce, rep, lk, rk = cs, ins + " ", i1 - 1, i1
        else:                                                  # chèn sau từ cuối câu (i1-1)
            s, cs = toks[i1 - 1][0], toks[i1 - 1][2]
            ce, rep, lk, rk = cs, " " + ins, i1 - 1, i1
        text = sents[s]
        L = toks[lk][1] if lk >= 0 and toks[lk][0] == s else cs
        R = toks[rk][2] if rk < len(toks) and toks[rk][0] == s else ce
        out.append({"type": "", "correct": text[L:R], "wrong": text[L:cs] + rep + text[ce:R]})
    return out


def weighted_order(probs, rng):
    """Thứ tự ngẫu nhiên có trọng số, không lặp (loại xác suất cao thường đứng trước)."""
    items, out = [(t, p) for t, p in probs.items() if p > 0], []
    while items:
        t = rng.choices([x[0] for x in items], weights=[x[1] for x in items])[0]
        out.append(t)
        items = [x for x in items if x[0] != t]
    return out


# [BẢO TRÌ] Đổi ô lỗi không lấp được sang loại từ đóng (config: substitute_missing, max_substituted_frac)
def substitute_missing(draft, slots, probs, equiv, rng):
    subs = []
    for t in list(slots.elements()):
        if slots[t] == 0:
            continue
        for nt in weighted_order({x: p for x, p in probs.items() if x in RULES}, rng):
            before = len(draft.accepted)
            fill_slots(draft, C.Counter([nt]), rule_candidates(draft, nt, rng)[:30], equiv, "rule", [])
            if len(draft.accepted) > before:
                draft.accepted[-1]["substituted_for"] = t
                slots[t] -= 1
                subs.append({"from": t, "to": draft.accepted[-1]["type"]})
                break
    return subs


def rule_candidates(draft, t, rng):
    out = []
    for pat, fn in RULES.get(t, []):
        for s in draft.sents:
            for m in re.finditer(pat, s, re.I):
                wrong = fn(m)
                if wrong and wrong != m.group(0):
                    out.append({"type": t, "correct": m.group(0), "wrong": wrong})
    rng.shuffle(out)
    return out


# [BẢO TRÌ] Cách bốc số lỗi / loại lỗi
def plan_errors(band_stats, etypes, n_words, rng):
    pmf = band_stats["n_edits_pmf"]
    k = int(rng.choices(list(pmf), weights=list(pmf.values()))[0])
    med = band_stats["features"]["n_words_gec"]["q50"] or n_words
    k = stochastic_round(k * n_words / med, rng)                    # câu dài hơn trung vị → nhiều lỗi hơn
    k = min(k, max(1, n_words // etypes["max_words_per_edit"]))
    probs = {t: p for t, p in band_stats["edit_type_probs"].items() if t in etypes["types"]}
    return rng.choices(list(probs), weights=list(probs.values()), k=k) if k else []


def pick_exemplars(exemplars, band, topic, k, rng):
    usable = [e for e in exemplars if e["topic"] != topic and 1 <= len(e.get("edits", [])) <= 6]
    same = [e for e in usable if e["band"] == band]
    shots = rng.sample(same, min(k, len(same)))
    if len(shots) < k:   # band ít ví dụ (A2): bù bằng band liền kề B1
        other = [e for e in usable if e["band"] == "B1" and e not in shots]
        shots += rng.sample(other, min(k - len(shots), len(other)))
    return shots


def fmt_exemplar(e):
    def one(x):
        if not x["c"]:
            return f'{x["type"]} added "{x["o"]}"'
        if not x["o"]:
            return f'{x["type"]} left out "{x["c"]}"'
        return f'{x["type"]} "{x["c"]}" -> "{x["o"]}"'
    errs = ", ".join(one(x) for x in e["edits"])
    return f"Corrected: {e['gec']}\nLearner:   {e['fluent']}\nErrors:    {errs}"


def build_prompt(template, r, shots, slots, etypes, draft):
    remaining = list(slots.elements())
    avoid = ""
    if draft.accepted:
        avoid = ("- These errors are already in the answer, do NOT touch them or the words next to them: "
                 + "; ".join(f'"{x["wrong"]}"' for x in draft.accepted) + "\n")
    return template.format(
        band=r["band"], exemplars="\n\n".join(fmt_exemplar(e) for e in shots), n_errors=len(remaining),
        n_items=2 * len(remaining),
        error_list="\n".join(f"{i}. {t}: {etypes['types'][t]}" for i, t in enumerate(remaining, 1)),
        question=r["question"], gec=" ".join(draft.sents), avoid=avoid)


def match(requested, measured_types, acc):
    req, meas = C.Counter(requested), C.Counter(measured_types)
    hit = sum((req & meas).values())
    recall = hit / len(requested) if requested else 1.0
    diff = abs(len(measured_types) - len(requested))
    ok = diff <= acc["max_count_diff"] and recall >= acc["min_type_recall"]
    return {"n_req": len(requested), "n_meas": len(measured_types), "count_diff": diff, "type_recall": recall,
            "accepted": ok, "score": diff + (len(requested) - hit)}       # score: thấp hơn = gần yêu cầu hơn


def final_types(draft, measured):
    """Loại lỗi cuối cùng. Nếu số edit đo trên cả câu khớp số edit đã chèn thì dùng loại hiệu lực của từng edit
    (đã xử lý nhóm tương đương); nếu không (difflib gộp/tách edit) thì dùng nguyên loại đo được."""
    if len(measured) == len(draft.accepted):
        return [x["type"] for x in draft.accepted]
    return [e["type"] for e in measured]


def report(recs, stats, order, header):
    lines = [header, "",
             "| Band | N | Gọi model | Lỗi yêu cầu (TB) | Lỗi đo được (TB) | Từ LLM / luật / đổi ô | Lỗi/100 từ (sinh) | "
             "Lỗi/100 từ S1 q50 [q25–q75] | Khớp loại (kế hoạch / gốc) | Đạt |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for b in order:
        rs = [r for r in recs if r["band"] == b and r.get("fluent_sentences")]
        if not rs:
            continue
        m = [r["edit_match"] for r in rs]
        per100 = [100 * x["n_meas"] / max(1, len(words_of(r["fluent_sentences"]))) for r, x in zip(rs, m)]
        d = stats[b]["features"]["edits_per_100w"]
        inj = [x for r in rs for x in r.get("injected_edits", [])]
        n_sub = sum("substituted_for" in x for x in inj)
        n_rule = sum(x["origin"] == "rule" for x in inj) - n_sub
        lines.append(f"| {b} | {len(rs)} | {sum(r['fluent_4b']['attempts'] > 0 for r in rs)} | "
                     f"{st.mean(x['n_req'] for x in m):.1f} | {st.mean(x['n_meas'] for x in m):.1f} | "
                     f"{len(inj) - n_rule - n_sub} / {n_rule} / {n_sub} | {st.mean(per100):.1f} | "
                     f"{d['q50']:.1f} [{d['q25']:.1f}–{d['q75']:.1f}] | {st.mean(x['type_recall'] for x in m):.0%} / "
                     f"{st.mean(x.get('type_recall_orig', x['type_recall']) for x in m):.0%} | "
                     f"{sum(x['accepted'] for x in m) / len(m):.0%} |")
    reasons = C.Counter(re.sub(r"R:\S+|M:\S+|U:\S+", "<loại>", x["reason"])
                        for r in recs for x in r.get("rejected_edits", []))
    lines += ["", "Lỗi đo bằng `si_prep/edits.py` (heuristic, không phải ERRANT).", "",
              "## Edit bị bỏ (theo lý do)", "", "| Lý do | Số |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in reasons.most_common()]
    lines += ["", "## Mẫu", ""]
    for r in recs:
        if not r.get("fluent_sentences"):
            continue
        x = r["edit_match"]
        inj = r.get("injected_edits", [])
        lines += [f"- **{r['band']}** · {r.get('file_id', '')} · yêu cầu {r['requested_edits']} · "
                  f"đo được {[e['type'] for e in r['measured_edits']]} · {'✅' if x['accepted'] else '❌'}",
                  f"  - GEC:    {' '.join(r['sentences'])}", f"  - fluent: {' '.join(r['fluent_sentences'])}"]
        if inj:
            lines.append("  - chèn: " + "; ".join(
                f'{e["type"]} "{e["correct"]}" → "{e["wrong"]}" ({e["origin"]}'
                + (f', thay {e["substituted_for"]}' if "substituted_for" in e else "") + ")" for e in inj))
        if x.get("reject_reason") or r.get("missing_edits"):
            lines.append(f"  - không đạt: {x.get('reject_reason', '')} thiếu {r.get('missing_edits', [])}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="runs/<run>.jsonl do prompt_lab.py (4a) ghi")
    ap.add_argument("--mode", choices=("rewrite", "edits"), default="rewrite",
                    help="rewrite: LLM viết lại cả câu, code diff (mặc định) · edits: LLM trả cặp correct/wrong (v3)")
    ap.add_argument("--prompt", default=None, help="mặc định: fluent_4b_v4.txt (rewrite) / fluent_4b_v3.txt (edits)")
    ap.add_argument("--exemplars", default="exemplars_si/exemplars_si_train_v1.jsonl")
    ap.add_argument("--error-types", default="config/error_types.yaml")
    ap.add_argument("--stats", default="data/reports/band_text_stats.json")
    ap.add_argument("--k-shot", type=int, default=3)
    ap.add_argument("--max-retries", type=int, default=2, help="số lần gọi lại model cho các ô lỗi còn trống")
    ap.add_argument("--model", default=None)
    ap.add_argument("--temperature", type=float, default=0.5, help="thấp hơn 4a: đây là sửa có kiểm soát")
    ap.add_argument("--no-rule-fallback", action="store_true", help="không chèn lỗi bằng luật code khi LLM thiếu")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    a.prompt = a.prompt or ("prompts/fluent_4b_v4.txt" if a.mode == "rewrite" else "prompts/fluent_4b_v3.txt")

    llm = load_yaml(ROOT / "config/llm.yaml")
    llm = {**llm, "options": {**llm.get("options", {}), "temperature": a.temperature}}
    stats = json.loads((ROOT / a.stats).read_text(encoding="utf-8"))
    etypes = load_yaml(ROOT / a.error_types)
    use_rules = etypes.get("rule_fallback", True) and not a.no_rule_fallback
    use_subs = etypes.get("substitute_missing", True)
    max_sub_frac = etypes.get("max_substituted_frac", 0.5)
    max_ew = etypes.get("max_edit_words", 4)
    equiv = {frozenset(p) for g in etypes.get("equivalent", []) for p in
             ((x, y) for x in g for y in g if x != y)}
    exemplars = load_jsonl(ROOT / a.exemplars)
    template = (ROOT / a.prompt).read_text(encoding="utf-8")
    src = ROOT / a.run
    recs = load_jsonl(src)
    model = a.model or recs[0].get("model") or llm["model"]
    cfg_hash = file_hash(ROOT / "config/llm.yaml", ROOT / a.prompt, ROOT / a.exemplars, ROOT / a.error_types,
                         ROOT / a.stats, ROOT / "fluent_4b.py",
                         extra=f"mode={a.mode}|model={model}|retries={a.max_retries}|temp={a.temperature}|rules={use_rules}"
                               f"|subs={use_subs}:{max_sub_frac}")
    order = [b for b in ("A2", "B1", "B2", "C1") if b in stats]

    for n, r in enumerate(recs, 1):
        if not r.get("sentences"):
            continue
        rng = random.Random(call_seed(r["seed"], "4b"))
        gec_words = words_of(r["sentences"])
        requested = plan_errors(stats[r["band"]], etypes, len(gec_words), rng)
        r["requested_edits"] = requested
        info = {"seed": call_seed(r["seed"], "4b"), "attempts": 0, "mode": a.mode, "prompt_file": a.prompt,
                "config_hash": cfg_hash,
                "model": model, "exemplar_ids": [], "prompts": []}
        if not requested:
            r.update(fluent_sentences=list(r["sentences"]), llm_edits=[], injected_edits=[], rejected_edits=[],
                     measured_edits=[], edit_match=match([], [], etypes["accept"]), fluent_4b=info)
            print(f"[{n}/{len(recs)}] {r['band']}: 0 lỗi → fluent = GEC")
            continue
        shots = pick_exemplars(exemplars, r["band"], topic_of(r), a.k_shot, rng)
        info["exemplar_ids"] = [e["exemplar_id"] for e in shots]
        draft, slots = Draft(r["sentences"]), C.Counter(requested)
        llm_edits, rejected = [], []
        if a.dry_run:
            print(f"\n{'=' * 70}\n[{r['band']} · {r.get('file_id', n)}] yêu cầu {requested}\n{'-' * 70}\n"
                  f"{build_prompt(template, r, shots, slots, etypes, draft)}")
            continue
        for k in range(a.max_retries + 1):
            if sum(slots.values()) == 0:
                break
            prompt = build_prompt(template, r, shots, slots, etypes, draft)
            info["prompts"].append(prompt)
            info["attempts"] = k + 1
            key, schema = ("versions", SCHEMA_REWRITE) if a.mode == "rewrite" else ("edits", SCHEMA_4B)
            try:
                raw, _, _ = ollama_chat(llm, model, prompt, info["seed"] + k, schema=schema)
                out = json.loads(raw)
                got = out.get(key) if isinstance(out.get(key), list) else []
            except json.JSONDecodeError:
                got = []
            except OSError as e:
                sys.exit(f"Không gọi được Ollama ở {llm['host']} ({e}).")
            if a.mode == "rewrite":
                # mỗi bản viết lại → diff với câu HIỆN TẠI → edit ứng viên; edit không lấp ô nào thì không áp
                # (= hoàn nguyên). Bản 2 diff sau khi bản 1 đã chèn: chỗ bản 2 "bỏ" lỗi của bản 1 chạm vùng đã
                # chèn nên tự bị loại.
                versions = [v for v in got if isinstance(v, str) and v.strip()]
                llm_edits.append(versions)
                for v in versions:
                    fill_slots(draft, slots, diff_candidates(draft.sents, v), equiv, f"llm{k}", rejected, max_ew)
            else:
                cands = [e for e in got if isinstance(e, dict)]
                llm_edits.append(cands)
                # ứng viên đúng loại LLM khai được thử trước, rồi mới tới phần còn lại
                cands.sort(key=lambda e: slots[norm_type(e.get("type"))] == 0)
                fill_slots(draft, slots, cands, equiv, f"llm{k}", rejected, max_ew)
        if use_rules:
            for t in list(slots.elements()):
                if slots[t] > 0:
                    fill_slots(draft, slots, rule_candidates(draft, t, rng)[:30], equiv, "rule", [])
        subs = []
        if use_rules and use_subs and sum(slots.values()):
            probs = {t: p for t, p in stats[r["band"]]["edit_type_probs"].items() if t in etypes["types"]}
            subs = substitute_missing(draft, slots, probs, equiv, rng)
        # kế hoạch hiệu lực = yêu cầu gốc, thay các ô đã đổi
        plan = list(requested)
        for s in subs:
            plan[plan.index(s["from"])] = s["to"]
        fluent = draft.sents
        measured = extract(words_of(fluent), gec_words)
        types = final_types(draft, measured)
        em = match(plan, types, etypes["accept"])
        em.update(type_recall_orig=match(requested, types, etypes["accept"])["type_recall"], n_substituted=len(subs))
        if len(subs) > max_sub_frac * len(requested):
            em.update(accepted=False, reject_reason=f"đổi {len(subs)}/{len(requested)} ô (> {max_sub_frac:.0%})")
        r.update(fluent_sentences=fluent, llm_edits=llm_edits, injected_edits=draft.accepted,
                 rejected_edits=rejected, missing_edits=list(slots.elements()), substitutions=subs,
                 effective_plan=plan, measured_edits=[{k2: e[k2] for k2 in ("type", "o", "c")} for e in measured],
                 edit_match=em, fluent_4b=info)
        x = r["edit_match"]
        n_rule = sum(e["origin"] == "rule" for e in draft.accepted)
        print(f"[{n}/{len(recs)}] {r['band']}: yêu cầu {x['n_req']}, đo {x['n_meas']} (luật {n_rule}, đổi {len(subs)}), "
              f"khớp loại {x['type_recall']:.0%}, {info['attempts']} lần gọi, {'đạt' if x['accepted'] else 'KHÔNG đạt'}"
              + (f", thiếu {r['missing_edits']}" if r["missing_edits"] else "")
              + (f" ({x['reject_reason']})" if x.get("reject_reason") else ""))
    if a.dry_run:
        return

    stem = src.name[:-len(".jsonl")]
    dst = src.with_name(stem + ".4b.jsonl")
    dst.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    rep = ROOT / "reports" / f"{stem}.4b.md"
    rep.parent.mkdir(exist_ok=True)
    header = (f"# 4b — lớp fluent · {stem}\n\nmodel `{model}` · prompt `{a.prompt}` · k_shot {a.k_shot} · "
              f"max_retries {a.max_retries} · temperature {a.temperature} · luật dự phòng {use_rules} · "
              f"config_hash `{cfg_hash}`")
    rep.write_text(report(recs, stats, order, header), encoding="utf-8")
    print(f"\nruns:   {dst}\nreport: {rep}")


def topic_of(r):
    """Topic của câu hỏi 4a (để loại ví dụ cùng chủ đề). prompt_lab không lưu topic → tra si_paths.yaml."""
    if r.get("question_topic"):
        return r["question_topic"]
    topics = load_yaml(ROOT / "config/si_paths.yaml")["question_topics"]
    return topics.get(r["question"], "custom")


if __name__ == "__main__":
    main()
