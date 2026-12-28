"""Trích và phân loại edit fluent → GEC (thay thế gọn cho ERRANT).

ERRANT cần spaCy, mà DLL của spaCy/thinc bị Windows Application Control chặn trên máy này.
Bộ này căn từng từ bằng difflib rồi gán mã theo kiểu ERRANT (M:/R:/U: + loại) bằng luật đơn giản.
Độ chính xác thấp hơn ERRANT (không có POS tagger) — đủ để thống kê phân bố loại lỗi theo band.
[BẢO TRÌ] Thêm/sửa luật phân loại trong classify().
"""
import re
from difflib import SequenceMatcher

DET = {"a", "an", "the", "this", "that", "these", "those", "some", "any", "much", "many", "each", "every"}
PREP = {"in", "on", "at", "to", "for", "of", "with", "from", "about", "by", "into", "during", "since",
        "after", "before", "between", "through", "over", "under", "around", "like", "than", "towards"}
PRON = {"i", "me", "my", "mine", "you", "your", "he", "him", "his", "she", "her", "it", "its", "we", "us",
        "our", "they", "them", "their", "myself", "yourself", "himself", "herself", "itself", "ourselves",
        "themselves", "who", "which", "what", "there"}
CONJ = {"and", "but", "or", "so", "because", "if", "when", "while", "although", "though", "as", "that"}
BE = {"am", "is", "are", "was", "were", "be", "been", "being", "'m", "'s", "'re"}
DO = {"do", "does", "did", "done", "doing"}
HAVE = {"have", "has", "had", "having"}
MODAL = {"can", "could", "will", "would", "shall", "should", "may", "might", "must"}
AUX = BE | DO | HAVE | MODAL
PRESENT = {"am", "is", "are", "do", "does", "have", "has"}
PAST = {"was", "were", "did", "had"}
SG3 = {"he", "she", "it", "this", "that", "who", "everyone", "everybody", "someone", "nobody"}


def word_class(w):
    for name, s in (("DET", DET), ("PREP", PREP), ("PRON", PRON), ("CONJ", CONJ)):
        if w in s:
            return name
    if w in AUX:
        return "VERB"
    if w == "to":
        return "PART"
    return None


def _same_base(a, b):
    """a và b chỉ khác nhau ở đuôi số nhiều / ngôi 3 (-s, -es, -ies)."""
    for x, y in ((a, b), (b, a)):
        if y in (x + "s", x + "es") or (x.endswith("y") and y == x[:-1] + "ies"):
            return True
    return False


IRREG = {}  # dạng quá khứ / phân từ → nguyên mẫu
# Nhóm tách bằng "|" HOẶC xuống dòng (trước đây chỉ tách "|" nên "make made / get got gotten" bị gộp: got → make).
# Bộ phân loại không đổi kết quả (hai dạng cùng gốc vẫn là cùng gốc), nhưng luật chèn lỗi 4b dùng bảng này.
for base, *forms in [l.split() for l in re.split(r"\||\n", """go went gone|be was were been|have had|do did done|buy bought|make made
    get got gotten|take took taken|see saw seen|come came|know knew known|think thought|tell told|say said
    find found|give gave given|feel felt|leave left|meet met|pay paid|spend spent|keep kept|begin began begun
    become became|bring brought|write wrote written|read read|eat ate eaten|teach taught|learn learnt learned
    grow grew grown|choose chose chosen|forget forgot forgotten|speak spoke spoken|travel travelled traveled""")]:
    for f in forms:
        IRREG[f] = base


def _edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def classify(o, c, prev_word):
    """o: list từ ở fluent, c: list từ ở GEC (chữ thường). Trả về mã kiểu ERRANT."""
    op = "M" if not o else "U" if not c else "R"
    toks = o or c
    if op in ("M", "U"):
        classes = {word_class(w) for w in toks}
        return f"{op}:{classes.pop() if len(classes) == 1 and None not in classes else 'OTHER'}"
    if len(o) == 1 and len(c) == 1:
        a, b = o[0], c[0]
        if a.replace("'", "").replace("-", "") == b.replace("'", "").replace("-", ""):
            return "R:ORTH"
        ca, cb = word_class(a), word_class(b)
        if ca and ca == cb and ca != "VERB":
            return f"R:{ca}"
        if a in AUX and b in AUX:
            if (a in PRESENT) == (b in PRESENT) or (a in PAST) == (b in PAST):
                return "R:VERB:SVA"
            return "R:VERB:TENSE"
        if _same_base(a, b):
            return "R:VERB:SVA" if prev_word in SG3 or prev_word in {"i", "you", "we", "they"} else "R:NOUN:NUM"
        if IRREG.get(a, a) == IRREG.get(b, b) and (a in IRREG or b in IRREG):
            return "R:VERB:TENSE"
        stems = {a, b}
        if any(w.endswith("ing") for w in stems) or {a, b} & {"to"}:
            return "R:VERB:FORM"
        if any(w.endswith("ed") for w in stems) and a[:3] == b[:3]:
            return "R:VERB:TENSE"
        if a[:4] == b[:4] and len(a) > 3:
            return "R:MORPH"
        if _edit_distance(a, b) <= 2 and min(len(a), len(b)) > 3:
            return "R:SPELL"
        return "R:OTHER"
    if len(o) + len(c) <= 4 and {w for w in o + c} & AUX:
        return "R:VERB:FORM"
    if sorted(o) == sorted(c):
        return "R:WO"
    return "R:OTHER"


def extract(fluent_words, gec_words):
    """→ [{"op","type","o","c","o_start","o_end"}] trên chữ thường."""
    a = [w.lower() for w in fluent_words]
    b = [w.lower() for w in gec_words]
    out = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        o, c = a[i1:i2], b[j1:j2]
        prev = b[j1 - 1] if j1 > 0 else ""
        t = classify(o, c, prev)
        out.append({"type": t, "o": " ".join(o), "c": " ".join(c), "o_start": i1, "o_end": i2})
    return out


if __name__ == "__main__":
    tests = [("i am still care about the environment", "i still care about the environment"),
             ("he like music very much", "he likes music very much"),
             ("i go to shopping every week", "i go shopping every week"),
             ("i have many friend", "i have many friends"),
             ("yesterday i go to a park", "yesterday i went to the park")]
    for f, g in tests:
        print(f"{f!r} → {[(e['type'], e['o'], e['c']) for e in extract(f.split(), g.split())]}")
