# text_generate — sinh transcript IELTS Speaking Part 1 (PIPELINE M1: S0–S2, 4a/4b/4c)

Tách riêng khỏi pipeline chính. Dữ liệu gốc S&I đọc qua `config/si_paths.yaml` (tên file gốc bị xáo trộn).

```
config/si_paths.yaml      ánh xạ file S&I thật, nhóm band, topic 20 câu hỏi Train, tiêu chí lọc few-shot (S2)
config/llm.yaml           model Ollama, temperature, seed
config/bands_v3.yaml      mô tả + quy tắc band (sửa tay)
config/bands_s1.yaml      SINH TỰ ĐỘNG từ S1: số từ, từ/câu, score_pmf (không sửa tay)
config/profiles_v3.yaml   hồ sơ người nói
config/error_types.yaml   4b: loại lỗi được chèn + mô tả cho LLM + ngưỡng nghiệm thu
config/disfluency.yaml    4c: cách chèn ấp úng / lặp / bắt đầu lại / cắt từ
si_prep/                  S0 si_reader · S1 text_stats · S2 exemplar_bank · edits.py (thay ERRANT) · common.py
prompts/                  gec_4a_vN.txt (4a), fluent_4b_vN.txt (4b) — sửa prompt = tạo vN+1, không ghi đè
questions/                pilot_v1.jsonl (câu tự viết), si_train_q_v1.jsonl (câu có trong S&I Train)
prompt_lab.py             4a: lớp GEC
fluent_4b.py              4b: lớp fluent (chèn lỗi có kiểm soát)
disfluent_4c.py           4c: lớp disfluent (code, không LLM)
si_format.py              MỌI quy ước định dạng output S&I
outputs/<run>-gec.json        lớp GEC, định dạng annotation S&I (chỉ câu hỏi + câu trả lời)
outputs/<run>-disfluent.json  lớp disfluent có marks/tags như file annotation gốc (sau 4c)
outputs/<run>-sla-P1.tsv      nhãn: File-id<TAB>điểm cụ thể (2.0/2.5/…)
runs/<run>[.4b|.4c].jsonl     bản ghi đầy đủ từng bước: prompt, seed, exemplar_ids, lỗi yêu cầu/đo được, donor…
reports/<run>[.4b|.4c].md     bảng chỉ số theo band + mẫu
```

## Chạy (từ `text_generate/`)
```
# S0 → S1 → S2 (chạy lại khi đổi dữ liệu/tiêu chí)
..\.venv\Scripts\python si_prep/si_reader.py
..\.venv\Scripts\python si_prep/text_stats.py
..\.venv\Scripts\python si_prep/exemplar_bank.py

# 4a — 1 câu hỏi S&I × 4 band × 5
..\.venv\Scripts\python prompt_lab.py --questions questions/si_train_q_v1.jsonl --questions-ids SIQ-08 --n 5 ^
    --prompt prompts/gec_4a_v3.txt --bands-config config/bands_s1.yaml --profiles config/profiles_v3.yaml ^
    --exemplars exemplars_si/exemplars_si_train_v1.jsonl --max-retries 2

# 4b, 4c trên run vừa sinh
..\.venv\Scripts\python fluent_4b.py --run runs/<run>.jsonl --dry-run      # xem prompt trước
..\.venv\Scripts\python fluent_4b.py --run runs/<run>.jsonl --max-retries 2
..\.venv\Scripts\python disfluent_4c.py --run runs/<run>.4b.jsonl

# tiện ích 4a
..\.venv\Scripts\python prompt_lab.py --rescore runs/<run>.jsonl   # tính lại report
..\.venv\Scripts\python prompt_lab.py --export runs/<run>.jsonl    # xuất lại outputs/ (sau khi sửa định dạng)

# tùy chọn: kiểm tra và sửa ngữ pháp sau khi sinh (cần PyTorch + Transformers; lần đầu tải model từ Hugging Face)
..\.venv\Scripts\python prompt_lab.py --question-text "What do you like about your hometown?" --n 1 --coedit
```

`--coedit` chạy `grammarly/coedit-large` trên từng câu sau bước sinh và thay câu bằng phiên bản CoEdIT sửa nếu có khác biệt. Các câu bị chỉnh được lưu trong `grammar_corrections` của `runs/<run>.jsonl`; mặc định không bật để giữ luồng sinh hiện tại.

## Vòng tối ưu
1. 4a: đọc `reports/<run>.md` — JSON ok ≈ 100%, lệch số từ < 0.2, chỉ số tăng dần A2 → C1, chép 4-gram thấp.
2. 4b: đọc `reports/<run>.4b.md` — tỉ lệ "Đạt", lỗi/100 từ của mẫu sinh nằm trong [q25–q75] của S1.
3. 4c: đọc `reports/<run>.4c.md` — vòng fluent OK = 100%, tỉ lệ ấp úng/lặp gần trung bình S1.
4. Sửa prompt thành phiên bản mới, chạy lại **cùng seed**, so sánh report.

## Bảo trì (tìm chú thích `[BẢO TRÌ]`)
- **Định dạng output** — `si_format.py`: `si_units()/si_tokens()` (token IN HOA, số → chữ, tag speech-unit),
  `si_file_id()`, `label_score()` (bốc điểm nhãn), `write_si_json()/write_label_tsv()`, `SI_P1_SPEAKING_TIME`.
  Sửa xong: `prompt_lab.py --export runs/<run>.jsonl` (4a) hoặc chạy lại `disfluent_4c.py` (4c), không cần gọi model.
- **Số lỗi / loại lỗi 4b** — `fluent_4b.py: plan_errors()` + `config/error_types.yaml`.
- **Cách chèn disfluency 4c** — `disfluent_4c.py: plan_events()/build_items()` + `config/disfluency.yaml`.
- **Phân loại lỗi** — `si_prep/edits.py: classify()`.
- **Vòng sinh lại 4a** — `prompt_lab.py`, khối "Vòng sinh lại".
