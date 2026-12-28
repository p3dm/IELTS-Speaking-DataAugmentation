"""Prompt lab cho giai đoạn 4a (lớp GEC) — thử và so sánh phiên bản prompt trên LLM local (Ollama).

Chạy (từ thư mục text_generate/):
  python prompt_lab.py --dry-run                      # chỉ in prompt, không gọi model
  python prompt_lab.py --n 5                          # 1 câu hỏi × 4 band × 5 lần
  python prompt_lab.py --questions-ids PQ-001,PQ-002 --model qwen2.5:14b-instruct
  python prompt_lab.py --rescore outputs/<run>.jsonl  # tính lại report, không gọi model

Output: outputs/<run_id>-gec.json + outputs/<run_id>-sla-P1.tsv (định dạng S&I, chỉ câu hỏi + câu trả lời)
        runs/<run_id>.jsonl   (mỗi dòng 1 mẫu, kèm prompt, exemplar_ids, seed, config_hash)
        reports/<run_id>.md   (bảng chỉ số theo band)
Bước sau: fluent_4b.py --run runs/<run_id>.jsonl → disfluent_4c.py --run runs/<run_id>.4b.jsonl
Chỉ dùng thư viện chuẩn + PyYAML.
"""
import argparse, datetime, hashlib, itertools, json, random, re, statistics as st, sys, urllib.request
from pathlib import Path

from si_format import call_seed, export_si

ROOT = Path(__file__).resolve().parent
WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
SUBORD = {"because", "when", "if", "although", "though", "while", "whereas", "since", "which",
          "who", "that", "unless", "until", "so", "whether", "where", "as"}
SCHEMA = {"type": "object", "properties": {"sentences": {"type": "array", "items": {"type": "string"}}},
          "required": ["sentences"]}


def load_yaml(p):
    import yaml
    return yaml.safe_load(Path(p).read_text(encoding="utf-8"))


def load_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def file_hash(*paths, extra=""):
    h = hashlib.sha256(extra.encode())
    for p in paths:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:12]


# ---------------------------------------------------------------- prompt building
def build_prompt(template, bands_cfg, band, question, exemplars, k_shot, rng, profiles=None):
    order = bands_cfg["order"]
    cfg = bands_cfg["bands"][band]
    pool = [e for e in exemplars if e["band"] == band and e["topic"] != question["topic"]]
    if len(pool) < k_shot:
        raise SystemExit(f"Band {band}: chỉ có {len(pool)} exemplar khác topic '{question['topic']}' (< {k_shot})")
    shots = rng.sample(pool, k_shot)
    i = order.index(band)
    neigh = [order[j] for j in (i - 1, i + 1) if 0 <= j < len(order)]
    cband = rng.choice(neigh)
    cpool = [e for e in exemplars if e["band"] == cband and e["topic"] != question["topic"]]
    contrast = rng.choice(cpool)
    n_words = rng.randint(*cfg["words"])
    n_ideas = rng.randint(*cfg["ideas"])
    n_sent = max(1, round(n_words / cfg.get("sent_len", 12)))
    prof = {k: rng.choice(v) for k, v in (profiles or {}).items()}
    prompt = template.format(
        band_rules=cfg.get("rules", "").strip(), n_sent=n_sent,
        lo_words=round(n_words * 0.85), hi_words=round(n_words * 1.15),
        **{f"profile_{k}": v for k, v in prof.items()},
        band=band, band_desc=cfg["desc"].strip(),
        exemplars="\n".join(f"Q: {e['question']}\nA: {e['gec']}" for e in shots),
        contrast_band=cband, contrast_q=contrast["question"], contrast_a=contrast["gec"],
        n_words=n_words, n_ideas=n_ideas, question=question["text"])
    meta = {"exemplar_ids": [e["exemplar_id"] for e in shots], "contrast_id": contrast["exemplar_id"],
            "contrast_band": cband, "n_words_target": n_words, "n_ideas_target": n_ideas,
            "n_sent_target": n_sent, "profile": prof}
    return prompt, meta, shots


def ollama_chat(llm, model, prompt, seed, schema=SCHEMA):
    body = {"model": model, "stream": False, "format": schema,
            "messages": [{"role": "user", "content": prompt}],
            "options": {**llm.get("options", {}), "seed": seed}}
    req = urllib.request.Request(llm["host"].rstrip("/") + "/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=llm.get("timeout_s", 180)) as r:
        out = json.loads(r.read())
    return out["message"]["content"], out.get("eval_count"), out.get("total_duration")


class CoeditCorrector:
    def __init__(self, model):
        try:
            import torch
            from transformers import AutoTokenizer, T5ForConditionalGeneration
        except ImportError as e:
            raise SystemExit("CoEdIT cần PyTorch và Transformers. Cài bằng: pip install torch transformers") from e
        self.torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model)
        self.model = T5ForConditionalGeneration.from_pretrained(model).to(self.device)
        self.model.eval()

    def correct(self, sentence):
        input_text = f"Fix grammatical errors in this sentence: {sentence}"
        input_ids = self.tokenizer(input_text, return_tensors="pt").input_ids.to(self.device)
        with self.torch.no_grad():
            outputs = self.model.generate(input_ids, max_length=256)
        corrected = self.tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        if not corrected:
            raise ValueError(f"CoEdIT trả về câu rỗng cho: {sentence}")
        return corrected


def split_sentences(sentences):
    return [s for s in re.split(r"(?<=[.!?])\s+", " ".join(sentences).strip()) if WORD.search(s)]


def correct_generated_sentences(sentences, corrector):
    corrected, changes = [], []
    for i, sentence in enumerate(split_sentences(sentences), start=1):
        revised = corrector.correct(sentence)
        corrected.append(revised)
        if revised != sentence:
            changes.append({"sentence_index": i, "original": sentence, "corrected": revised})
    return corrected, changes


# ---------------------------------------------------------------- metrics
def ngrams(toks, n):
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def toks_of(text):
    return [w.lower() for w in WORD.findall(text)]


def sample_metrics(rec, shots_text):
    m = {"json_ok": rec["sentences"] is not None}
    if not m["json_ok"] or not rec["sentences"]:
        return m
    # tách câu theo dấu câu, không tin số phần tử mảng (model nhỏ hay gộp nhiều câu vào một phần tử)
    sents = split_sentences(rec["sentences"])
    toks = toks_of(" ".join(sents))
    n = len(toks)
    m.update(
        n_words=n,
        word_err=abs(n - rec["n_words_target"]) / rec["n_words_target"],
        n_sent=len(sents),
        mean_sent_len=n / max(1, len(sents)),
        ttr=len(set(toks)) / max(1, n),
        long_word=sum(len(t) >= 7 for t in toks) / max(1, n),
        subord_per_sent=sum(t in SUBORD for t in toks) / max(1, len(sents)),
    )
    g = ngrams(toks, 4)
    ex = set().union(*(ngrams(toks_of(t), 4) for t in shots_text)) if shots_text else set()
    m["copy_4gram"] = len(g & ex) / max(1, len(g))
    return m


def jaccard(a, b):
    return len(a & b) / max(1, len(a | b))


def report(records, bands_cfg, header):
    order = bands_cfg["order"]
    keys = ["n_words", "word_err", "n_sent", "mean_sent_len", "ttr", "long_word", "subord_per_sent", "copy_4gram"]
    rows, means = [], {}
    for b in order:
        rs = [r for r in records if r["band"] == b]
        if not rs:
            continue
        ok = [r for r in rs if r["metrics"].get("json_ok") and "n_words" in r["metrics"]]
        agg = {k: st.mean(r["metrics"][k] for r in ok) if ok else float("nan") for k in keys}
        # độ giống nhau giữa các lần sinh cùng (câu hỏi, band)
        sims = []
        for _, grp in itertools.groupby(sorted(ok, key=lambda r: r["question_id"]), key=lambda r: r["question_id"]):
            gs = [ngrams(toks_of(" ".join(r["sentences"])), 4) for r in grp]
            sims += [jaccard(x, y) for x, y in itertools.combinations(gs, 2)]
        agg["self_sim_4gram"] = st.mean(sims) if sims else float("nan")
        # đa dạng nội dung: tỉ lệ bigram khác nhau trên cả band, và tỉ lệ câu mở đầu (3 từ đầu) khác nhau
        bt = [toks_of(" ".join(r["sentences"])) for r in ok]
        allbi = [g for t in bt for g in zip(t, t[1:])]
        agg["distinct2"] = len(set(allbi)) / max(1, len(allbi))
        agg["opener_div"] = len({tuple(t[:3]) for t in bt}) / max(1, len(bt))
        agg["json_ok"] = len(ok) / len(rs)
        means[b] = agg
        tgt = bands_cfg["bands"][b]["words"]
        rows.append(f"| {b} | {len(rs)} | {agg['json_ok']:.0%} | {agg['n_words']:.1f} ({tgt[0]}–{tgt[1]}) | "
                    f"{agg['word_err']:.2f} | {agg['mean_sent_len']:.1f} | {agg['ttr']:.2f} | {agg['long_word']:.2f} | "
                    f"{agg['subord_per_sent']:.2f} | {agg['copy_4gram']:.2f} | {agg['self_sim_4gram']:.2f} | "
                    f"{agg['distinct2']:.2f} | {agg['opener_div']:.2f} |")
    mono = []
    present = [b for b in order if b in means]
    for k in ["n_words", "mean_sent_len", "long_word", "subord_per_sent"]:
        vals = [means[b][k] for b in present]
        ok = all(x < y for x, y in zip(vals, vals[1:]))
        mono.append(f"- `{k}` tăng dần theo band: {'✅' if ok else '❌'}  ({' → '.join(f'{v:.2f}' for v in vals)})")
    lines = [header, "",
             "| Band | N | JSON ok | Số từ (mục tiêu) | Lệch số từ | Từ/câu | TTR | Từ dài ≥7 | Liên từ phụ/câu | Chép 4-gram | Giống nhau 4-gram | Distinct-2 | Mở đầu khác nhau |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|", *rows, "",
             "**Các band có tách nhau không:**", *mono, "",
             "Mong muốn: JSON ok ≈ 100%; lệch số từ < 0.2; chép/giống nhau 4-gram thấp; distinct-2 và mở đầu khác nhau cao.",
             "TTR phụ thuộc độ dài câu trả lời nên chỉ so giữa các phiên bản prompt có độ dài tương tự.", "",
             "## Mẫu sinh ra", ""]
    for r in records:
        text = " ".join(r["sentences"]) if r["sentences"] else f"(lỗi: {r.get('raw', '')[:200]})"
        prof = " / ".join(r.get("profile", {}).values())
        lines.append(f"- **{r['band']}** · {r['question_id']} · {r['metrics'].get('n_words', '-')}/{r['n_words_target']} từ"
                     f"{' · ' + prof if prof else ''}: {text}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- xuất định dạng S&I
# [BẢO TRÌ] Định dạng output (token, File-id, nhãn điểm, cấu trúc JSON/TSV) nằm ở si_format.py.


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="prompts/gec_4a_v1.txt")
    ap.add_argument("--exemplars", default="exemplars_manual/exemplars_v1.jsonl")
    ap.add_argument("--questions", default="questions/pilot_v1.jsonl")
    ap.add_argument("--questions-ids", default="PQ-001", help="danh sách question_id, cách nhau dấu phẩy; 'all' = tất cả")
    ap.add_argument("--question-text", default=None, help="sinh cho 1 câu hỏi nhập trực tiếp (bỏ qua --questions)")
    ap.add_argument("--question-topic", default="custom", help="topic của --question-text, để loại ví dụ cùng chủ đề")
    ap.add_argument("--min-exemplars", type=int, default=50,
                    help="band có ít ví dụ hơn mức này → low_confidence_band=true trong runs/")
    ap.add_argument("--bands", default="all")
    ap.add_argument("--n", type=int, default=5, help="số lần sinh mỗi (câu hỏi, band)")
    ap.add_argument("--k-shot", type=int, default=3)
    ap.add_argument("--profiles", default="config/profiles.yaml", help="'none' để tắt hồ sơ người nói")
    ap.add_argument("--bands-config", default="config/bands.yaml")
    ap.add_argument("--max-retries", type=int, default=0,
                    help="sinh lại (seed khác) khi số từ lệch mục tiêu > --len-tol; 0 = tắt (v1, v2)")
    ap.add_argument("--len-tol", type=float, default=0.25)
    ap.add_argument("--coedit", action="store_true",
                    help="kiểm tra và sửa ngữ pháp từng câu bằng CoEdIT sau khi sinh")
    ap.add_argument("--coedit-model", default="grammarly/coedit-large",
                    help="Hugging Face model dùng cho --coedit")
    ap.add_argument("--model", default=None)
    ap.add_argument("--tag", default=None, help="tên phiên bản, mặc định lấy từ tên file prompt")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--rescore", default=None, help="runs/<run>.jsonl → tính lại reports/<run>.md")
    ap.add_argument("--export", default=None, help="runs/<run>.jsonl → xuất lại outputs/<run>.json định dạng S&I")
    a = ap.parse_args()

    llm = load_yaml(ROOT / "config/llm.yaml")
    bands_cfg = load_yaml(ROOT / a.bands_config)
    exemplars = load_jsonl(ROOT / a.exemplars)
    ex_by_id = {e["exemplar_id"]: e for e in exemplars}

    if a.rescore:
        p = ROOT / a.rescore
        recs = load_jsonl(p)
        for r in recs:
            r["metrics"] = sample_metrics(r, [ex_by_id[i]["gec"] for i in r["exemplar_ids"] if i in ex_by_id])
        out = ROOT / "reports" / (p.stem + ".md")
        out.write_text(report(recs, bands_cfg, f"# Prompt lab — {p.stem} (rescore)"), encoding="utf-8")
        print("report:", out)
        return

    if a.export:
        p = ROOT / a.export
        recs = load_jsonl(p)
        out = export_si(recs, p.stem, bands_cfg)
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")  # lưu file_id
        print("outputs:", out)
        return

    model = a.model or llm["model"]
    template = (ROOT / a.prompt).read_text(encoding="utf-8")
    profiles = None if a.profiles == "none" else load_yaml(ROOT / a.profiles)
    questions = load_jsonl(ROOT / a.questions)
    if a.question_text:
        questions = [{"question_id": "Q-CLI", "topic": a.question_topic, "form": "custom", "text": a.question_text}]
    elif a.questions_ids != "all":
        want = a.questions_ids.split(",")
        questions = [q for q in questions if q["question_id"] in want]
    bands = bands_cfg["order"] if a.bands == "all" else a.bands.split(",")
    n_ex = {b: sum(e["band"] == b for e in exemplars) for b in bands}
    low_conf = {b for b, k in n_ex.items() if k < a.min_exemplars}
    cfg_hash = file_hash(ROOT / "config/llm.yaml", ROOT / a.bands_config, ROOT / a.prompt, ROOT / a.exemplars,
                         *([] if a.profiles == "none" else [ROOT / a.profiles]),
                         extra=f"model={model}|retries={a.max_retries}|tol={a.len_tol}|"
                               f"coedit={a.coedit}|coedit_model={a.coedit_model if a.coedit else ''}")
    tag = a.tag or Path(a.prompt).stem
    run_id = f"{tag}_{model.replace(':', '-').replace('/', '-')}_{datetime.datetime.now():%Y%m%d-%H%M%S}"

    records = []
    total = len(questions) * len(bands) * a.n
    for q in questions:
        for b in bands:
            for i in range(a.n):
                seed = call_seed(llm["base_seed"], q["question_id"], b, i)
                rng = random.Random(seed)
                prompt, meta, shots = build_prompt(template, bands_cfg, b, q, exemplars, a.k_shot, rng, profiles)
                if a.dry_run:
                    print(f"\n{'=' * 70}\n[{q['question_id']} · {b} · #{i} · seed {seed}] {meta}\n{'-' * 70}\n{prompt}")
                    continue
                rec = {"run_id": run_id, "question_id": q["question_id"], "question": q["text"],
                       "question_topic": q.get("topic"), "band": b,
                       "target_band": bands_cfg["bands"][b]["si_score"], "seed": seed, "model": model,
                       "config_hash": cfg_hash, "prompt_file": a.prompt, "bands_file": a.bands_config,
                       "profiles_file": a.profiles, "low_confidence_band": b in low_conf,
                       **meta, "prompt": prompt}
                # [BẢO TRÌ] Vòng sinh lại: lần 0 dùng seed gốc (so sánh được với run khác); lần k dùng seed + k.
                best = None   # nếu hết lượt mà vẫn lệch, giữ lần có số từ gần mục tiêu nhất (không phải lần cuối)
                for attempt in range(a.max_retries + 1):
                    try:
                        raw, n_tok, dur = ollama_chat(llm, model, prompt, seed + attempt)
                        rec.update(raw=raw, eval_tokens=n_tok, duration_s=(dur or 0) / 1e9)
                        sents = json.loads(raw).get("sentences")
                        rec["sentences"] = sents if isinstance(sents, list) else None
                    except json.JSONDecodeError:
                        rec["sentences"] = None
                    except OSError as e:
                        sys.exit(f"Không gọi được Ollama ở {llm['host']} ({e}). Mở Ollama rồi chạy: ollama pull {model}")
                    rec["attempts"], rec["gen_seed"] = attempt + 1, seed + attempt
                    rec["metrics"] = sample_metrics(rec, [s["gec"] for s in shots])
                    err = rec["metrics"].get("word_err", float("inf"))
                    if best is None or err < best[0]:
                        best = (err, {k: rec.get(k) for k in ("raw", "eval_tokens", "duration_s", "sentences",
                                                              "gen_seed", "metrics")})
                    if err <= a.len_tol:
                        break
                rec.update(best[1])   # attempts = tổng số lần đã gọi; gen_seed = seed của bản được giữ
                rec["grammar_checked"] = False
                rec["grammar_model"] = None
                rec["grammar_corrections"] = []
                records.append(rec)
                print(f"[{len(records)}/{total}] {q['question_id']} {b} #{i}: "
                      f"{rec['metrics'].get('n_words', 'JSON lỗi')}/{rec['n_words_target']} từ, lần {rec['attempts']}, "
                      f"{rec.get('duration_s', 0):.1f}s")
    if a.dry_run:
        return
    corrector = None
    if a.coedit:
        corrector = CoeditCorrector(a.coedit_model)
        print(f"\nCoEdIT: bắt đầu kiểm tra batch gồm {len(records)} mẫu.")
        for i, rec in enumerate(records, start=1):
            rec["grammar_model"] = a.coedit_model
            if rec.get("sentences"):
                rec["sentences"], rec["grammar_corrections"] = correct_generated_sentences(
                    rec["sentences"], corrector)
                rec["grammar_checked"] = True
                rec["metrics"] = sample_metrics(
                    rec, [ex_by_id[eid]["gec"] for eid in rec["exemplar_ids"] if eid in ex_by_id])
            print(f"  [{i}/{len(records)}] {rec['question_id']} {rec['band']}: "
                  f"sửa {len(rec['grammar_corrections'])} câu")
    # [BẢO TRÌ] Nơi ghi file: outputs/ = chỉ câu hỏi + câu trả lời (định dạng S&I, xem export_si);
    #           runs/ = bản ghi đầy đủ (prompt, seed, exemplar_ids, profile, metrics) để tái lập và tính report.
    (ROOT / "runs").mkdir(exist_ok=True)
    (ROOT / "reports").mkdir(exist_ok=True)
    out = export_si(records, run_id, bands_cfg)            # gán file_id vào records trước khi lưu runs/
    meta = ROOT / "runs" / f"{run_id}.jsonl"
    meta.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    rep = ROOT / "reports" / f"{run_id}.md"
    header = (f"# Prompt lab — {run_id}\n\nmodel `{model}` · prompt `{a.prompt}` · exemplars `{a.exemplars}` · "
              f"k_shot {a.k_shot} · n {a.n} · bands `{a.bands_config}` · profiles `{a.profiles}` · "
              f"max_retries {a.max_retries} · CoEdIT "
              f"`{a.coedit_model if a.coedit else 'tắt'}` · config_hash `{cfg_hash}`\n\n"
              f"Số lần gọi trung bình/mẫu: {st.mean(r['attempts'] for r in records):.2f}")
    if corrector:
        header += f"\nSố câu được CoEdIT chỉnh: {sum(len(r['grammar_corrections']) for r in records)}"
    rep.write_text(report(records, bands_cfg, header), encoding="utf-8")
    print("\noutputs:", out, "\nruns:   ", meta, "\nreport: ", rep)


if __name__ == "__main__":
    main()
