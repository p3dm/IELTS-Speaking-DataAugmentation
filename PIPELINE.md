# PIPELINE.md — Hệ thống sinh dữ liệu IELTS Speaking (Part 1) để tăng cường dữ liệu

> Tài liệu này là đặc tả triển khai dành cho agent. Đọc hết mục 0–3 trước khi viết code.
> Mỗi stage ở mục 4 có: mục đích, input, output, các bước, tiêu chí nghiệm thu (DoD).
> Không bắt đầu stage sau khi stage trước chưa đạt DoD, trừ khi mục 5 cho phép chạy song song.

---

## 0. Mục tiêu và phạm vi

- **Mục tiêu:** sinh dữ liệu IELTS Speaking tổng hợp (transcript + audio + nhãn band) để tăng cường dữ liệu huấn luyện cho (a) ASR giọng người học L2 và (b) mô hình chấm điểm tự động.
- **Phạm vi giai đoạn 1:** IELTS Speaking **Part 1** (dạng phỏng vấn, câu trả lời ngắn). Tiêu chí ưu tiên: **Fluency & Coherence (FC)** và **Pronunciation (P)**. Lexical Resource (LR) và Grammatical Range & Accuracy (GRA) được kiểm soát ở tầng transcript.
- **Nguyên tắc cốt lõi — "lên kế hoạch trước, render sau":** với mỗi mẫu, quyết định band → transcript 3 lớp → kế hoạch phát âm/ngắt nghỉ → rồi mới render audio. Nhãn đúng theo cấu trúc; audio được đo lại để xác nhận.

## 1. Ràng buộc bắt buộc (không được vi phạm)

1. **License S&I:** Speak & Improve Corpus 2025 chỉ dùng phi thương mại. Dự án này là nghiên cứu cá nhân / môn học nên đạt điều kiện; **được dùng LLM local hoặc cloud** (đã bỏ ràng buộc "chỉ LLM local" — quyết định 2026-12-01). Hiện tại dùng Qwen2.5 14B qua Ollama.
2. **Không rò rỉ tập test:** chỉ dùng **S&I Train** để làm few-shot, thống kê, giọng mẫu. **S&I Dev/Eval chỉ dùng để đánh giá cuối.**
3. **Tập test luôn là dữ liệu thật.** Dữ liệu tổng hợp chỉ đi vào tập train.
4. **Không gán lại nhãn tự động bằng scorer** (tránh vòng lặp tự xác nhận). Lưu cả `target_band` và giá trị đo được; quyết định nhãn cuối do con người.
5. **Mọi con số trong `config/` là placeholder** cho đến khi Stage S1/S7 tính từ dữ liệu thật. Không hard-code ngưỡng trong code; đọc từ config.
6. **Tái lập được:** mọi bước ngẫu nhiên nhận `seed`; mọi output ghi kèm `config_hash` và ID mẫu few-shot đã dùng.

## 2. Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Lớp disfluent | Nguyên văn người nói, gồm ấp úng (`%hesitation%`), lặp, bắt đầu lại (mark `disfluency`) |
| Lớp fluent | Bỏ ấp úng/lặp/từ nói dở, **giữ nguyên lỗi ngữ pháp** |
| Lớp GEC | Grammatical Error Correction — bản đã sửa hết lỗi ngữ pháp |
| ERRANT | Công cụ trích và phân loại edit giữa fluent ↔ GEC (mã `VERB:SVA`, `DET`, `PREP`…) |
| Chỉ số L2S | Từ đệm/token, tự sửa/token, lỗi ngữ pháp/c-unit (định nghĩa theo LearnerVoice) |
| θ (theta) | Hồ sơ phát âm của một mẫu: vector đặc trưng P (mục 4, S6) |
| θ̂ | θ đo lại trên audio đã render |
| GOP | Goodness of Pronunciation — log-posterior trung bình của phoneme chuẩn |
| Giọng mẫu | Đoạn audio người học thật dùng làm speaker prompt cho TTS zero-shot |

**Quy đổi điểm (giả định, phải cấu hình được — `config/band_map.yaml`):**

| S&I | CEFR | IELTS (gần đúng) |
|---|---|---|
| 2.0–2.5 | A2–A2+ | 3.5–4.0 |
| 3.0–3.5 | B1–B1+ | 4.5–5.0 |
| 4.0–4.5 | B2–B2+ | 5.5–6.5 |
| 5.0–5.5 | C1–C1+ | 7.0–7.5 |

Band ≤ 3 và ≥ 8 **không có trong S&I** (S&I loại A1 trở xuống; C1+ chỉ 0.2%). Xem S2 về cách xử lý.

## 3. Dữ liệu vào và cấu trúc repo

### 3.1 Dữ liệu vào
- **S&I Corpus 2025** (người dùng cung cấp đường dẫn): audio `.flac` 16 kHz mono; transcript JSON (lớp disfluent có marks/tags, kèm câu hỏi); GEC JSON; điểm SLA `.tsv` (2.0–5.5, theo part và tổng); STM cho disfluent/fluent/GEC. **Agent phải tự kiểm tra tên trường thực tế** trước khi viết parser; ví dụ một bản ghi transcript ở Phụ lục A.
- **Tên file S&I bị xáo trộn khi tải về** (annotation/, sla/, stms/): ánh xạ tên logic → file thật được xác định theo nội dung (khớp mã bài nộp, so lớp) và ghi trong `text_generate/config/si_paths.yaml`. Luôn đọc qua file này, không đoán theo tên.
- **Tuỳ chọn:** dữ liệu IELTS riêng có điểm 4 tiêu chí; speechocean762, L2-ARCTIC (học bảng nhầm lẫn phoneme).

### 3.2 Cấu trúc repo đề xuất
```
config/            band_map.yaml, gen.yaml, thresholds.yaml, llm.yaml, tts.yaml
src/
  io/              si_reader.py            # đọc S&I (S0)
  stats/           text_stats.py, audio_stats.py, theta_model.py   (S1, S7)
  fewshot/         exemplar_bank.py        (S2)
  gen/             questions.py, part1_gen.py (đã có, cần sửa), disfluency.py   (S3, S4)
  validate/        text_checks.py, audio_checks.py   (S5, S10)
  pron/            si_pron_prep.py (đã có), align.py, gop.py, prosody.py   (S6)
  render/          plan.py, tts_backend.py, assemble.py   (S8, S9)
  package/         export_si_format.py     (S11)
  eval/            distribution.py, downstream/   (S12, S13)
data/              raw/ (S&I, chỉ đọc), interim/, synth/, reports/
tests/
```
Hai file có sẵn trong `src/`: `part1_gen.py` (sinh câu hỏi + transcript 3 lớp, có chế độ `--demo`) và `si_pron_prep.py` (parse transcript S&I, G2P CMUdict, chuẩn bị MFA). Tái sử dụng, không viết lại từ đầu.

---

## 4. Các stage

### S0 — Đọc dữ liệu S&I
- **Mục đích:** một API thống nhất để đọc S&I.
- **Output:** `data/interim/si_{split}.jsonl`, mỗi dòng = một utterance: `file_id, split, part, question, disfluent_items, fluent_text, gec_text, part_score, overall_score, audio_quality, audio_path`.
- **Bước:** parse JSON transcript + GEC + tsv điểm; ghép theo `File-id`; dựng `fluent_text` bằng cách bỏ items có mark `disfluency`/`partial` và tag `hesitation` (đối chiếu với STM fluent).
- **DoD:** đếm số utterance Part 1 Train khớp thống kê trong bài S&I (~18 nghìn utterance, 3068 submission); test đơn vị: `fluent_text` dựng lại khớp STM fluent ≥ 99% trên các câu có tham chiếu STM đầy đủ. Câu STM có marker `ignore time segment in scoring` là tham chiếu một phần, không tính là khớp hoặc lệch; report phải nêu riêng số lượng và độ phủ tham chiếu đầy đủ.

### S1 — Thống kê text theo band (từ S&I Train, Part 1)
- **Output:** `data/reports/band_text_stats.json` + bảng markdown.
- **Đặc trưng cho mỗi utterance:** số từ; số câu/c-unit; từ đệm/token; tự sửa/token; tỉ lệ hesitation theo vị trí (đầu câu / trước từ nội dung / chỗ khác); tỉ lệ lặp hư từ; tỉ lệ bắt đầu lại; số lỗi và phân bố loại lỗi ERRANT (fluent→GEC); số loại từ nối và tỉ trọng từ nối dùng nhiều nhất.
- **Gom:** theo nhóm band (mục 2), lưu **phân phối** (quantile, mean, std, và histogram), không chỉ trung bình.
- **DoD:** report có đủ 4 nhóm band; script chạy lại cho cùng kết quả với cùng seed; số liệu dùng để thay placeholder `BAND_CFG`/`ERROR_TYPES` trong `config/gen.yaml`.

### S2 — Ngân hàng mẫu few-shot
- **Output:** `data/interim/exemplars.jsonl` — mỗi bản ghi: `exemplar_id, band_group, question, topic, disfluent, fluent, gec, errant_edits, n_words, source_file_id`.
- **Lọc (chỉ Train):** điểm part gần điểm tổng của bài (|part − overall| ≤ 0.5, cấu hình được); audio quality ≥ 4; độ dài trong khoảng IQR của band; không chứa tag `unknown`/`code-switch`/`foreign-proper-noun`.
- **Gán `topic`** (phân loại câu hỏi bằng embedding hoặc LLM local) để loại mẫu cùng chủ đề khi bốc.
- **Band thiếu (≤ 3, ≥ 8):** không tự bịa mẫu. Tạo thư mục `data/interim/exemplars_manual/` để con người bổ sung (giáo viên viết/duyệt), và cờ `low_confidence_band=true` cho mẫu sinh ở các band này khi chưa có mẫu thật.
- **DoD:** mỗi nhóm band có ≥ N mẫu (N trong config, mặc định 50; báo cáo rõ band nào không đạt); không có mẫu nào từ Dev/Eval (test tự động).

### S3 — Ngân hàng câu hỏi Part 1
- **Output:** `data/interim/questions.jsonl` — `question_id, topic, form, text`.
- **Bước:** LLM sinh theo chủ đề và dạng câu hỏi (*Do you…, How often…, What kind of…, Why…, Did you… as a child*); loại trùng bằng embedding (cosine > ngưỡng); loại câu quá giống câu hỏi S&I; không chép đề IELTS chính thức.
- **DoD:** ≥ 15 chủ đề; không cặp nào vượt ngưỡng trùng; mỗi chủ đề có ≥ 3 dạng câu hỏi.

### S4 — Sinh transcript 3 lớp (sửa `part1_gen.py`)
- **Lưới sinh:** band × topic × dạng câu hỏi × hồ sơ người nói, có hạn ngạch từng ô (`config/gen.yaml`). Hạn ngạch band theo chiến lược ở S12 (mặc định: bù để tổng thật + sinh gần đều giữa các band).
- **Hồ sơ người nói:** lấy mẫu band, L1, nghề, thói quen từ đệm.
- **Giai đoạn 4a — lớp GEC (LLM):** prompt gồm mô tả band (diễn giải từ descriptor LR/GRA/FC), **3–5 mẫu GEC cùng band** bốc ngẫu nhiên mỗi lần gọi, **1 mẫu band liền kề để đối chiếu**, ràng buộc định lượng (số từ, số ý) lấy mẫu từ phân phối S1. Loại mẫu cùng topic với câu hỏi mục tiêu. Template ở Phụ lục B.
- **Giai đoạn 4b — lớp fluent (LLM có ràng buộc):** code bốc trước số lỗi và loại lỗi từ phân phối S1 của band; prompt kèm **cặp GEC→fluent + nhãn ERRANT** của band làm few-shot; LLM trả về câu có lỗi + danh sách edit.
- **Giai đoạn 4c — lớp disfluent (code, `add_disfluency`):** chèn hesitation/lặp/bắt đầu lại theo xác suất từ S1; gắn mark chính xác.
- **Output:** `data/synth/text/part1_{run_id}.jsonl` theo định dạng S&I (Phụ lục A) + trường thêm: `synthetic, target_band, profile, fluent_sentences, gec_sentences, edits, exemplar_ids, config_hash, seed`.
- **DoD:** chạy `--demo` qua; chạy thật 100 mẫu với LLM local; output đọc được bằng `si_pron_prep.py`.

### S5 — Kiểm tra lô text
- **Kiểm tra từng mẫu (loại nếu không đạt):**
  1. ERRANT(fluent, GEC) khớp loại/số lỗi đã yêu cầu; không có edit ngoài danh sách.
  2. Bỏ items `disfluency` + `hesitation` khỏi lớp disfluent ⇒ đúng lớp fluent.
  3. Không chép mẫu: độ trùng 4-gram/BLEU với các `exemplar_ids` của chính mẫu đó < ngưỡng.
  4. Band hợp lý: LLM local chấm theo descriptor (hoặc text scorer train trên S&I) lệch ≤ 1 band so với `target_band`.
- **Kiểm tra cả lô (theo band):** phân phối số từ, chỉ số L2S, loại lỗi so với S1 (KS test / Wasserstein); độ đa dạng (distinct-n, self-BLEU, trùng embedding).
- **Output:** `data/synth/text/part1_{run_id}.validated.jsonl` + `data/reports/text_validation_{run_id}.md`.
- **DoD:** report có bảng theo band; tỉ lệ loại và lý do loại được ghi lại.

### S6 — Bộ phân tích âm thanh (dùng chung cho S7 và S10)
- **Tầng 0:** MFA forced alignment (lexicon từ `si_pron_prep.py`, `<hes>` = AH0 | AH0 M); chuẩn hoá theo người nói (F0 → semitone quanh trung vị; độ dài, năng lượng → z-score).
- **Tầng 1 — phoneme:** GOP từng phoneme; phoneme recognizer CTC (wav2vec2 espeak) → căn với chuỗi canonical → thay/xoá/chèn; trọng số functional load (lỗi tạo cặp tối thiểu nặng hơn lỗi accent).
- **Tầng 2 — trọng âm từ:** âm tiết nổi bật nhất (độ dài + đỉnh F0 + cường độ, parselmouth) so với số trọng âm CMUdict.
- **Tầng 3 — nhịp, chia cụm:** nPVI-V, %V, ΔC; độ rút gọn hư từ; tốc độ phát âm; vị trí pause so với ranh giới cú pháp (spaCy + tag `speech-unit`).
- **Tầng 4 — ngữ điệu:** biên độ F0 (semitone); hướng ngữ điệu cuối cụm theo loại câu.
- **Tầng 5 — nối âm (proxy):** tỉ lệ weak form; khoảng hở giữa từ trong cùng cụm.
- **Tầng 6 — độ dễ hiểu:** WER của ASR chưa fine-tune L2 trên **từ nội dung**; confidence theo từ.
- **Đặc trưng FC:** tốc độ nói, độ dài đoạn nói liền, số/độ dài pause, hesitation giữa cụm vs ranh giới, tự sửa/token.
- **Output:** hàm `analyze(audio, transcript_json) -> features.json` (theo từ và theo câu trả lời).
- **DoD:** chạy trên 50 utterance S&I; nhãn `pronunciation` của S&I tương quan với % từ có GOP thấp (báo cáo AUC); các đặc trưng không phụ thuộc giới tính sau chuẩn hoá (kiểm tra nhanh).

### S7 — Mô hình phân phối θ theo band
- **Bước:** chạy S6 trên S&I Train (ưu tiên phần có transcript); gom theo band; fit **p(θ | b) nhiều chiều** (Gaussian copula hoặc tương đương) để giữ tương quan giữa thành phần; nội suy cho band thiếu theo thứ tự của descriptor (band 3/5/7 là nội suy).
- **Học bảng nhầm lẫn phoneme** P(realized | canonical, ngữ cảnh) từ S6 tầng 1 (+ speechocean762/L2-ARCTIC nếu có).
- **Output:** `data/interim/theta_model.pkl`, `data/interim/phone_confusion.json`, report.
- **DoD:** lấy mẫu 1000 θ mỗi band → phân phối biên khớp dữ liệu thật (KS p > 0.05 ở đa số chiều); ma trận tương quan gần dữ liệu thật.
- **Lưu ý:** S&I chỉ có điểm tổng ⇒ θ theo band bị lẫn ảnh hưởng FC/GRA. Ghi rõ trong report.

### S8 — Lập kế hoạch render (render spec)
- **Input:** mẫu đã qua S5 + `theta_model` + `phone_confusion` + thống kê pause S1/S6.
- **Bước:** lấy θ ~ p(θ | b); G2P → canonical; chèn lỗi phoneme (k ~ Binomial theo θ, band cao chỉ lỗi functional load thấp); dời trọng âm theo θ; kế hoạch pause (độ dài theo vị trí); tốc độ, hệ số nhịp α, hệ số F0 β; chọn **giọng mẫu S&I Train có band gần band mục tiêu**.
- **Output:** `data/synth/plans/{id}.json` (Phụ lục C).
- **DoD:** 100 spec hợp lệ theo JSON schema; phân phối tham số trong spec khớp p(θ | b).

### S9 — Render audio
- **Pilot chọn TTS (cần quyết định của con người, mục 6):** thử 1–2 model trên 100 spec; ưu tiên model AR/zero-shot train trên dữ liệu nói tự nhiên (kiểu Emilia/Amphion) và model nhận **đầu vào phoneme có trọng âm** + điều khiển độ dài.
- **Bước:** synthesize từng segment → ghép, chèn silence đúng độ dài; từ đệm "uh/um" lấy từ kho cắt từ audio S&I Train (không để TTS đọc); áp α (kéo độ dài âm tiết), β (nén F0); 24 kHz → 16 kHz; mô phỏng kênh thu để phân phối DNSMOS khớp S&I.
- **Output:** `data/synth/audio/{id}.flac`.
- **DoD:** 100 file render được; log thời gian/GPU; không file nào bị cắt/clip.

### S10 — Kiểm tra audio (vòng lặp đóng)
- **Bước:** chạy S6 trên audio sinh → θ̂ + đặc trưng FC; ASR giữ disfluency (whisper-small.en fine-tune trên S&I disfluent, cấu hình LearnerVoice: AdamW lr 1e-5, warmup 500, grad-accum 2, chọn theo val loss).
- **Tiêu chí chấp nhận (thresholds.yaml):**
  1. θ̂ trong vùng p(θ | b) (Mahalanobis < ngưỡng);
  2. pronunciation/holistic scorer lệch ≤ 0.5 band;
  3. hesitation đã chèn được tìm lại ≥ X%; không có "uh" ngoài kế hoạch quá Y lần;
  4. lỗi phoneme đã chèn được recognizer xác nhận ≥ Z%.
- **Không đạt:** chỉnh núm theo hướng ngược (tăng k, đổi giọng mẫu yếu hơn, tăng α…) → render lại; quá N lần → bỏ.
- **Output:** `data/synth/verify/{id}.json` (θ̂, kết quả từng tiêu chí, số lần render).
- **DoD:** report tỉ lệ đạt theo band và theo lý do trượt.

### S11 — Đóng gói theo định dạng S&I
- **Output:** `data/synth/release/` gồm audio `.flac` 16 kHz, transcript JSON có thời gian (từ MFA), GEC JSON, điểm `.tsv`, STM 3 lớp, và `manifest.jsonl` (`target_band, theta_target, theta_measured, verify_result, exemplar_ids, voice_prompt_id, low_confidence_band, config_hash`).
- **DoD:** reader S0 đọc được release như đọc S&I thật (test tự động).

### S12 — Kiểm soát và đánh giá phân phối
- **Hạn ngạch band:** hai chế độ (config): `match_real` (cho TSTR) và `balance` (n_sinh(b) = max(0, N_mục_tiêu − n_thật(b))).
- **Đo khớp (theo từng band):** KS/Wasserstein trên từng đặc trưng; khoảng cách Fréchet trên embedding (WavLM; emotion2vec như FSD của Emilia); PCA WavLM + SBERT (dạng Hình 3 Emilia); precision/recall cho mô hình sinh; histogram DNSMOS (mục tiêu *khớp* S&I, không phải *cao nhất*); bộ phân loại thật/giả (AUC → 0.5).
- **Chỉnh sau sinh:** rejection sampling theo tỉ lệ mật độ ước lượng từ bộ phân loại thật/giả; mọi bộ lọc áp **riêng trong từng band** (bộ lọc kiểu IQR thời lượng hay Whisper LID loại người nói chậm/accent nặng ⇒ lệch về band cao).
- **Output:** `data/reports/distribution_{run_id}.md`.

### S13 — Thí nghiệm downstream (phép thử quyết định)
- **Thiết lập:** train (a) chỉ thật, (b) thật + sinh ở tỉ lệ 1:0.5, 1:1, 1:2, (c) chỉ sinh; **test luôn trên S&I Eval thật**.
- **Model:** ASR (whisper-small.en fine-tune); scorer (WavLM embedding + BERT trên transcript ASR + đặc trưng FC/P thủ công → regression).
- **Chỉ số:** WER; RMSE, Pearson, % trong ±0.5 / ±1 band — **báo cáo theo từng band**.
- **DoD:** bảng ablation; kết luận band nào được lợi, band nào bị hại.

---

## 5. Thứ tự thực hiện và cổng kiểm soát

| Mốc | Stage | Cần audio S&I? | Cổng để đi tiếp |
|---|---|---|---|
| M1 — Text | S0, S1, S2, S3, S4, S5 | Không (chỉ transcript + điểm) | Report S5 đạt trên 100 mẫu; con người duyệt 20 mẫu ngẫu nhiên |
| M2 — Phân tích âm thanh | S6, S7 | Có | DoD S6, S7 đạt |
| M3 — Pilot audio | S8, S9, S10 trên 100 mẫu | Có | Con người chọn TTS; tỉ lệ đạt S10 chấp nhận được |
| M4 — Quy mô | S8–S12 toàn bộ | Có | Report S12 |
| M5 — Downstream | S13 | Có | — |

M1 và M2 có thể chạy song song. Không chạy M4 trước khi M3 có quyết định của con người.

## 6. Quyết định cần con người (agent dừng lại và hỏi)

1. Đường dẫn S&I và xác nhận đã đồng ý license.
2. Model LLM local cụ thể và phần cứng.
3. Bảng quy đổi CEFR ↔ IELTS cuối cùng (mục 2 là giả định).
4. Nguồn mẫu cho band ≤ 3 và ≥ 8 (dữ liệu IELTS riêng / giáo viên viết / chấp nhận `low_confidence_band`).
5. Model TTS sau pilot M3.
6. Ngưỡng chấp nhận trong `thresholds.yaml` sau khi xem phân phối thật.
7. Có bổ sung dữ liệu người Việt nói tiếng Anh hay không (S&I không công bố L1 từng người).

## 7. Tài liệu tham chiếu (trong project)

- Knill et al., *Speak & Improve Corpus 2025* (`2412.11986v2.pdf`) — định dạng dữ liệu, 3 lớp chú thích, phân phối band, license.
- Kim et al., *LearnerVoice*, Interspeech 2024 (`kim24v_interspeech.pdf`) — chỉ số L2S, cấu hình fine-tune Whisper, Whisper nhận nhầm giọng L2.
- He et al., *Emilia* (`2407.05361v3.pdf`) — Emilia-Pipe, so sánh DNSMOS, độ đa dạng WavLM/SBERT, FSD, TTS AR hưởng lợi từ dữ liệu tự nhiên.
- Zhou & Yu, CISAI 2025 (`3773365.3773381.pdf`) — ý tưởng scorer đa nhiệm (chỉ tham khảo kiến trúc).
- IELTS Speaking Band Descriptors (`ielts-speaking-band-descriptors.pdf`) — định nghĩa FC/LR/GRA/P theo band.
- Bài giảng L4–L8 — mô hình sinh (VAE, AR, diffusion, classifier-free guidance), đánh giá (FID, IS, precision/recall).

---

## Phụ lục A — Bản ghi transcript S&I (lớp disfluent)
```json
{"File-id": "SI114J-00011-P10005",
 "Transcript": [
   {"word": "WELL"}, {"word": "TO"}, {"word": "BE"}, {"word": "HONEST"},
   {"word": "I", "marks": ["disfluency"]}, {"word": "AM", "marks": ["disfluency"]},
   {"word": "NOT", "marks": ["disfluency"]}, {"word": "THAT", "marks": ["disfluency"]},
   {"word": "I'M"}, {"word": "NOT"}, {"word": "A"}, {"word": "BIG"}, {"word": "FAN"}, {"word": "OF"},
   {"tag": "hesitation"}, {"word": "ENVIRONMENT"}, {"tag": "speech-unit-statement"}],
 "Question": "{\"text\": \"How interested are you in the environment?\", \"speaking-time\": 20, \"thinking-time\": 0}"}
```
Marks có thể gặp: `disfluency`, `partial`, `pronunciation`, `backchannel`. Tags: `hesitation`, `code-switch`, `foreign-proper-noun`, `unknown`, `speech-unit-statement`, `speech-unit-question`, `speech-unit-incomplete`.

## Phụ lục B — Template prompt giai đoạn 4a (lớp GEC)
```
You are simulating an English learner at IELTS speaking band {band}.
What band {band} speech looks like (paraphrased from the official descriptors):
- Lexical: {LR_desc}
- Grammar: {GRA_desc}
- Coherence: {FC_desc}

Real answers from learners at this level (grammar already corrected):
{for e in exemplars_same_band}Q: {e.question}   A: {e.gec}
{end}
For contrast, a band {band_adjacent} answer is more like:
Q: {contrast.question}   A: {contrast.gec}

Now answer as a band {band} learner, about {n_words} words, {n_ideas} idea(s),
grammatically correct, same style as the band {band} examples but DIFFERENT content:
Q: {target_question}
Reply JSON only: {"sentences": ["..."]}
```
Giai đoạn 4b dùng few-shot dạng: `GEC: ...  →  fluent: ...  [edits: VERB:FORM "I still care"→"I am still care"]`.

## Phụ lục C — Render spec
```json
{"id": "SYN-P1-000042", "target_band": 5.0,
 "theta_target": {"phone_err_rate": 0.0, "stress_err_rate": 0.0, "npvi_v": 0.0,
                  "artic_rate": 0.0, "pause_midphrase_ratio": 0.0, "f0_range_st": 0.0},
 "voice_prompt": {"source_file_id": "<S&I train id>", "band": 5.0},
 "segments": [
   {"type": "speech", "text": "well to be honest", "phones": ["W","EH1","L","..."], "pause_after": 0.0},
   {"type": "filler", "token": "uh", "source": "filler_bank/<id>.flac", "pause_after": 0.35},
   {"type": "speech", "text": "environment", "phones_canonical": ["IH0","N","V","AY1","R","AH0","N","M","AH0","N","T"],
    "phones_realized": ["IH0","N","V","AY1","R","AH0","N","M","AH0","N"], "pause_after": 0.8}],
 "rate": 1.0, "rhythm_alpha": 0.0, "f0_range_scale": 1.0, "seed": 0}
```
(Mọi giá trị số ở đây là placeholder.)

---

## 8. Báo cáo triển khai M1: quy trình sinh dữ liệu text (cập nhật 2026-12-01)

Mục này ghi lại quy trình đã triển khai thực tế cho mốc M1 (sinh transcript), gồm:
- cách xử lý dữ liệu, thuật toán và tham số của từng bước;
- kết quả các lần thử nghiệm, các quyết định và các giới hạn.

Toàn bộ code nằm trong `text_generate/`, tách khỏi cấu trúc `src/` đề xuất ở §3.2. Cách chạy xem `text_generate/README.md`.

### 8.1 Tổng quan luồng xử lý

```
 S&I Train (annotation JSON, sla TSV, STM)
        │  config/si_paths.yaml (ánh xạ file thật)
        ▼
 S0 si_reader ── data/interim/si_train_P1.jsonl (1 dòng = 1 câu trả lời P1)
        │
        ├──► S1 text_stats ── band_text_stats.{json,md} ── config/bands_s1.yaml
        │                                   │                      │
        └──► S2 exemplar_bank ── exemplars_si_train_v1.jsonl       │
                                   │                               │
 câu hỏi (questions/*.jsonl) ──────┼───────────────────────────────┤
                                   ▼                               ▼
                4a prompt_lab ── LLM ── lớp GEC (câu đúng ngữ pháp, đúng phong cách band)
                                   ▼
                4b fluent_4b ── code bốc lỗi (phân phối S1) ── LLM chèn lỗi ── đo lại ── lớp fluent
                                   ▼
                4c disfluent_4c ── code chèn ấp úng/lặp/bắt đầu lại/cắt từ (tỉ lệ từ câu thật) ── lớp disfluent
                                   ▼
 outputs/<run>-gec.json · <run>-disfluent.json · <run>-sla-P1.tsv    (định dạng S&I, chỉ câu hỏi + câu trả lời)
 runs/<run>[.4b|.4c].jsonl · reports/<run>[.4b|.4c].md               (metadata, chỉ số)
```

Ý tưởng chính là **tách 3 lớp và tách phần ngẫu nhiên khỏi phần ngôn ngữ**:
- LLM chỉ làm việc nó giỏi: viết nội dung tự nhiên (4a) và chèn lỗi vào đúng chỗ (4b).
- **Số lượng** lỗi và hiện tượng disfluency do code quyết định, theo phân phối đo trên dữ liệu thật (S1).
- Nhờ vậy, đặc trưng phân biệt band là **có cơ sở thống kê**, không phụ thuộc vào việc LLM "hiểu" band.

Trạng thái từng bước:

| Bước | Script | Trạng thái |
|---|---|---|
| S0 | `si_prep/si_reader.py` | Đã chạy: rò rỉ OK; fluent khớp 463/463 (100%) trên STM đầy đủ. Có 293 STM một phần và 644 câu không có STM; độ phủ đầy đủ là 61.2% trên câu có STM (33.1% toàn bộ P1), nên kết luận khớp chỉ áp dụng cho tập đối chiếu được. |
| S1 | `si_prep/text_stats.py` | Đã chạy. Phần `score_pmf` mới thêm, **chưa chạy lại** |
| S2 | `si_prep/exemplar_bank.py` | Đã chạy bản **chưa lọc audio**. Bản lọc audio ≥ 4 **chưa chạy** |
| S3 | — | Chưa làm. Dùng câu hỏi có sẵn |
| 4a | `prompt_lab.py` | Đã chạy 5 lượt thử (v1 → v3, xem §8.6) |
| 4b | `fluent_4b.py` | Đã viết, **chưa chạy** |
| 4c | `disfluent_4c.py` | Đã viết, **chưa chạy** |
| S5 | — | Chưa làm |

### 8.2 Dữ liệu vào và ánh xạ file

**Corpus:** Speak & Improve Corpus 2025. Mỗi câu trả lời có 3 lớp chú thích:
- **disfluent**: lời nói nguyên văn, có mark và tag;
- **fluent**: đã bỏ hiện tượng không trôi chảy;
- **GEC**: đã sửa ngữ pháp.

Điểm SLA có theo từng part (P1, P3, P4, P5) và điểm tổng.

**Tên file bị xáo trộn khi tải về.** Ví dụ, file disfluent của Train có tên `annotation/eval-gec-ref (1).json`, còn file README thật của sla lại nằm trong `sla/dev-sla-P5.tsv`. Cách xác định file thật dựa vào **nội dung**:
1. Khớp mã bài nộp (`File-id[:12]`) với các file điểm và với thư mục audio để biết file thuộc split nào (Train/Dev/Eval).
2. Phân biệt lớp: file disfluent là file có mark `disfluency` và tag `hesitation`.
3. Phân biệt STM GEC với STM fluent bằng cách so với GEC trong annotation: 905 câu trùng khớp với một file, so với 72 câu của file còn lại.
4. File điểm P1 là file mà 100% bài nộp có câu P1. File điểm tổng có giá trị là bội của 0.125, vì đó là trung bình 4 part.

Kết quả ánh xạ nằm trong `text_generate/config/si_paths.yaml`, và mọi script đều đọc qua file này.

| Tên logic | File thật | Quy mô |
|---|---|---|
| Train disfluent | `annotation/eval-gec-ref (1).json` | 565 bài nộp, 1400 câu P1 |
| Train GEC | `annotation/dev-notrans-quesonly (1).json` | 237 bài nộp, 756 câu P1 (tập con) |
| Điểm P1 Train | `sla/eval-sla-P4.tsv` | 3068 bài nộp |
| Điểm tổng Train | `sla/eval-sla-P5.tsv` | 1742 bài nộp |
| STM disfluent / fluent / GEC | `stms/eval-asr.stm` / `stms/dev-fluent.stm` / `stms/dev-subset-gec.stm` | |
| File điểm Dev/Eval | 3 nhóm trong `heldout_score_files` | **Chỉ dùng để kiểm tra rò rỉ** |

**Định dạng một câu trả lời (annotation):**
- `{"File-id": "SI114J-00011-P10005", "Transcript": [...], "Question": "<json string>"}`.
- `Transcript` là danh sách các item, mỗi item có dạng `{"word"}`, `{"word", "marks"}` hoặc `{"tag"}`.
- Mark: `disfluency`, `partial`, `pronunciation`, `backchannel`.
- Tag: `speech-unit-statement/question/incomplete`, `hesitation`, `unknown`, `code-switch`, `foreign-proper-noun`.

**Thang điểm:** S&I chấm theo thang 0–6 kiểu Linguaskill/CEFR, bước 0.5 cho từng part. Dự án dùng **trực tiếp thang này** làm `target_band` và gom thành 4 nhóm:

| Nhóm | A2 | B1 | B2 | C1 |
|---|---|---|---|---|
| Điểm P1 | 2.0–2.5 | 3.0–3.5 | 4.0–4.5 | 5.0–5.5 |

### 8.3 S0: Đọc dữ liệu (`si_prep/si_reader.py`)

- **Input:** annotation disfluent và GEC của Train, điểm P1 và điểm tổng, STM.
- **Xử lý:**
  1. Lấy các câu có `File-id[13:15] == "P1"` và transcript không rỗng.
  2. **Kiểm tra rò rỉ bằng `assert`:** mỗi bài nộp phải có trong file điểm Train và không có trong bất kỳ file điểm Dev/Eval nào.
  3. Ghép điểm P1, điểm tổng và band. Lấy audio quality (Q2–Q5) và grade từ nhãn STM `<o,Q3,C,P1>`.
  4. Dựng lớp fluent bằng cách bỏ các từ có mark `disfluency`/`partial`/`backchannel` và tag `hesitation`, giữ ranh giới speech unit.
  5. So lớp fluent tự dựng với STM fluent chính thức (DoD ≥ 99%) và ghi ra `data/reports/s0_fluent_check.md`.
- **Output:** `data/interim/si_train_P1.jsonl`. Mỗi dòng gồm `file_id, submission, split, part, question, p1_score, overall_score, band, audio_quality, stm_grade, duration_s, disfluent_items, fluent_units, gec_units, tags`.
- **Kết quả:** **1400 câu P1** Train, trong đó **756 câu có lớp GEC**. Kiểm tra rò rỉ: OK.

### 8.4 S1: Thống kê text theo band (`si_prep/text_stats.py`)

**Đặc trưng tính cho mỗi câu:**
- **Độ dài:** số từ fluent/GEC, số speech unit, số từ trên câu.
- **Disfluency:**
  - ấp úng trên token, và tỉ lệ ấp úng nằm ở đầu câu;
  - lặp trên token: từ mang mark `disfluency` mà từ trôi chảy kế tiếp trùng với nó, kèm tỉ lệ lặp hư từ;
  - bắt đầu lại trên token: từ mang mark `disfluency` mà từ kế tiếp khác nó;
  - từ bị cắt trên token;
  - tỉ lệ câu bỏ dở.
- **Từ vựng:** TTR, tỉ lệ từ dài từ 7 ký tự trở lên, số loại từ nối và tỉ trọng của từ nối dùng nhiều nhất.
- **Lỗi** (chỉ tính trên câu có GEC): số edit fluent → GEC, edit trên câu, edit trên 100 từ, và loại edit.

**Trích edit (`si_prep/edits.py`, thay ERRANT):** căn từng từ bằng `difflib.SequenceMatcher`, rồi gán mã kiểu ERRANT gồm:
- tiền tố thao tác: `M:` (thiếu), `R:` (thay), `U:` (thừa);
- loại lỗi, xác định bằng tập hư từ (DET, PREP, PRON, CONJ, trợ động từ), luật hậu tố (-s/-es/-ies, -ing, -ed), bảng động từ bất quy tắc, khoảng cách chỉnh sửa và luật đảo trật tự.

**Gom theo band:** lưu **phân phối đầy đủ** (q5/q25/q50/q75/q95, mean, std, histogram 10 bin), không chỉ trung bình. Ngoài ra lưu thêm:
- `n_edits_pmf`: phân phối số lỗi trên câu;
- `edit_type_probs`: tỉ lệ từng loại lỗi;
- `p1_score_pmf`: số câu theo từng điểm cụ thể.

**Kết quả** (trung vị [q25–q75]):

| Đặc trưng | A2 (n=39, GEC=14) | B1 (n=393, GEC=215) | B2 (n=730, GEC=410) | C1 (n=238, GEC=117) |
|---|---|---|---|---|
| Số từ (GEC) | 13 [12–20] | 25 [19–32] | 32 [25–38] | 38 [30–43] |
| Từ/câu (GEC) | 11 [10–13] | 14 [9.5–19.5] | 14 [10.8–19.5] | 14.7 [10.8–19.7] |
| Ấp úng/token | 0.071 | 0.035 | 0.027 | 0.024 |
| Lỗi/100 từ | 14.3 [5–21.7] | 11.1 [7.7–16] | 7.7 [4.6–11.5] | 5.3 [2.7–8] |
| Lỗi/câu | 1 | 1.5 | 1 | 0.67 |
| Từ dài ≥ 7 | 0.18 | 0.16 | 0.15 | 0.16 |

**Nhận xét quan trọng:**
1. Câu trả lời P1 thật rất ngắn (13–38 từ), vì thời gian nói chỉ 20 giây.
2. Từ B1 đến C1, **số từ trên câu gần như không đổi** (khoảng 14), và tỉ lệ từ dài cũng không tăng.
3. Đặc trưng phân biệt band mạnh nhất là **số từ**, **tỉ lệ lỗi** (giảm 14.3 → 5.3) và **tỉ lệ ấp úng** (giảm 0.071 → 0.024).
4. Vì vậy pipeline giao tỉ lệ lỗi cho 4b và disfluency cho 4c, cả hai đều được kiểm soát bằng code.
5. Loại lỗi phổ biến nhất là R:OTHER (23–36%, phần lớn do bộ phân loại heuristic), sau đó đến U:OTHER, R:VERB:FORM, R:NOUN:NUM, M/U:DET và M/R:PREP.

**Sinh `config/bands_s1.yaml` từ số liệu thật:**
- `words` = [q25, q75] số từ GEC.
- `sent_len` = trung vị số từ trên câu.
- Mọi khoảng "a–b words" trong quy tắc band = [q25, q75] số từ trên câu.
- `score_pmf` = trọng số dùng để bốc nhãn.
- Mô tả và quy tắc band lấy từ `config/bands_v3.yaml`, là file viết tay.

### 8.5 S2: Ngân hàng ví dụ few-shot (`si_prep/exemplar_bank.py`)

**Tiêu chí lọc** (`si_paths.yaml → exemplar_filter`), chỉ áp dụng trên Train:
1. Câu phải có lớp GEC.
2. Không chứa tag `unknown`, `code-switch` hay `foreign-proper-noun`.
3. Audio quality ≥ 4.
4. |điểm P1 − điểm tổng| ≤ 0.5, khi bài có điểm tổng.
5. Có ít nhất 5 từ, và số từ GEC nằm trong [q25, q75] của band.
6. Câu hỏi đã được gán topic.

**Ngoại lệ cho A2** (`band_overrides`): bỏ lọc độ dài và lọc audio, vì A2 có quá ít mẫu.

**Gán topic:** gán tay 20 câu hỏi P1 có trong Train vào 15 topic, ví dụ english, travel, music, free_time, hometown, family… Topic dùng để **loại ví dụ cùng chủ đề** với câu hỏi đang sinh.

**Mỗi ví dụ lưu:**
- `exemplar_id`, band, topic, câu hỏi;
- `gec`, `fluent`, `disfluent`, viết lại thành câu thường có dấu câu;
- `edits` (danh sách lỗi fluent → GEC);
- `n_words`, `source_file_id`, `p1_score`, `audio_quality`.

**Kết quả** (bản chưa lọc audio): A2 **8** ❌, B1 **92**, B2 **178**, C1 **55**, so với mục tiêu ≥ 50 ví dụ mỗi band. Nguyên nhân loại nhiều nhất là thiếu lớp GEC. Kiểm tra rò rỉ: OK.

**Quy tắc khi bật lọc audio ≥ 4:** band nào còn dưới 50 ví dụ thì hạ ngưỡng audio riêng cho band đó.

### 8.6 4a: Sinh lớp GEC (`prompt_lab.py`)

**Mỗi lần gọi (câu hỏi q, band b, lần i):**
1. Tính `seed = base_seed + md5(q|b|i)`. Mọi lựa chọn ngẫu nhiên đều dùng `random.Random(seed)`.
2. Bốc **3 ví dụ cùng band b, khác topic của q** và **1 ví dụ đối chiếu** từ band liền kề, kèm câu "đừng viết như thế này".
3. Bốc **số từ mục tiêu** trong `words` của band. Từ đó tính số câu = số từ / `sent_len`, và khoảng cho phép ±15%.
4. Bốc **hồ sơ người nói** (`config/profiles_v3.yaml`) trên 4 chiều:
   - `who`: 10 kiểu người;
   - `attitude`: 5 thái độ;
   - `detail`: 5 loại chi tiết;
   - `opening`: 6 cách mở đầu.
5. Gọi Ollama `/api/chat`, với tham số:
   - model `qwen2.5:14b-instruct` (Q4_K_M, RTX 2060 12 GB);
   - temperature 0.8, top_p 0.95, num_ctx 4096;
   - **`format` = JSON schema** `{"sentences": [string]}`, để model buộc phải trả về JSON hợp lệ.
6. **Sinh lại** khi số từ lệch mục tiêu quá 25%: tối đa 2 lần nữa, với seed + k. Cuối cùng giữ **lần có số từ gần mục tiêu nhất**, không phải lần cuối.
7. Đo chỉ số:
   - JSON ok, độ lệch số từ, số từ trên câu (tách câu theo dấu câu);
   - TTR, tỉ lệ từ dài, liên từ phụ trên câu;
   - **tỉ lệ chép 4-gram từ ví dụ**, độ giống nhau 4-gram giữa các lần sinh;
   - distinct-2, tỉ lệ câu mở đầu khác nhau;
   - kiểm tra các chỉ số **tăng dần A2 → C1**.

**Quá trình tối ưu prompt:** 1 câu hỏi × 4 band × 5 lần sinh. Template lưu ở `prompts/gec_4a_vN.txt`.

| Lượt | Thay đổi | Số từ A2/B1/B2/C1 | Lệch số từ | Từ/câu | Nhận xét |
|---|---|---|---|---|---|
| v1 · 7B | Mô tả band + 3 ví dụ tự viết + 1 ví dụ đối chiếu | 15 / 27 / 31 / 56 | 0.39–0.45 | 6.9 → 21.0 | Quá ngắn so với mục tiêu (~40%) |
| v2 · 7B | Thêm quy tắc từng band, hồ sơ người nói, ràng buộc số câu và số từ | 28 / 27 / 60 / 57 | 0.26–0.40 | không tăng đều | Model 7B không giữ được độ dài, band không tách nhau |
| v2 · 14B | Như trên, đổi sang 14B | 25 / 38 / 76 / 95 | 0.11–0.29 | 6.2 → 23.0 | A2/B1 tốt; B2/C1 quá dài |
| v3 · 14B | Quy tắc band không có cụm từ mẫu; "never more than N words"; thêm chiều `opening`; sinh lại khi lệch độ dài | 23 / 41 / 58 / 85 | 0.10–0.16 | 5.9 → 21.6 | Độ dài đạt; câu mở đầu đa dạng hơn; 1.45 lần gọi/mẫu |
| **v3 + S&I · 14B** | Ví dụ thật từ S2 thay ví dụ tự viết; `bands_s1.yaml` lấy từ số liệu thật | **16 / 22 / 31 / 43** | 0.13–0.22 | 8.5 → 19.7 | Khớp độ dài thật của S&I (13/25/32/38); chép 4-gram = 0; 1.85 lần gọi/mẫu |

**Kết luận 4a:**
- Dùng **v3 + ví dụ S&I + `bands_s1.yaml` + Qwen2.5 14B**.
- JSON hợp lệ 100%, không chép ví dụ (copy 4-gram ≈ 0), độ giống nhau giữa các lần sinh ≤ 0.03.
- Còn tồn tại:
  - tỉ lệ từ dài không tăng theo band, giống dữ liệu thật;
  - C1 lạm dụng "to be honest";
  - số từ trên câu của mẫu sinh tăng mạnh hơn dữ liệu thật.

  Quyết định vẫn **giữ quy tắc độ dài câu** trong prompt.

**Câu hỏi:**
- `questions/pilot_v1.jsonl`: 3 câu tự viết, không có trong S&I.
- `questions/si_train_q_v1.jsonl`: 4 câu có trong S&I Train. Lượt sinh chính thức đầu tiên dùng **SIQ-08 "How do you enjoy spending your free time?"**, vì Train có sẵn câu trả lời thật ở mọi band cho đúng câu này để so sánh. Ví dụ cùng topic `free_time` vẫn bị loại khỏi prompt.

### 8.7 4b: Sinh lớp fluent bằng cách chèn lỗi có kiểm soát (`fluent_4b.py`)

**Mỗi mẫu 4a (seed riêng = `call_seed(seed, "4b")`):**
1. **Bốc số lỗi k** theo `n_edits_pmf` của band. Sau đó co giãn theo độ dài: `k × (số từ mẫu / trung vị số từ GEC của band)`, làm tròn ngẫu nhiên. Giới hạn tối đa 1 lỗi trên 4 từ.
2. **Bốc k loại lỗi** theo `edit_type_probs` của band, chuẩn hoá lại trên các loại được phép trong `config/error_types.yaml`:
   - có 22 loại, mỗi loại kèm mô tả và ví dụ cho LLM;
   - bỏ `R:ORTH` vì transcript viết hoa toàn bộ nên không thấy được lỗi này;
   - bỏ `R:SPELL` vì lời nói không có lỗi chính tả.
3. Nếu k = 0 thì lớp fluent = lớp GEC, không gọi model.
4. Prompt `prompts/fluent_4b_v1.txt` gồm:
   - **3 cặp thật** từ S2, cùng band, khác topic, mỗi cặp có 1–6 lỗi, theo dạng `Corrected → Learner → Errors`. Nếu band thiếu ví dụ thì bù bằng B1;
   - danh sách k lỗi cần chèn;
   - câu GEC.

   Yêu cầu: không thay đổi gì khác, giữ số câu, không thêm từ đệm. Temperature 0.3, JSON schema `{"sentences", "edits"}`.
5. **Đo lại** bằng `edits.extract(fluent, GEC)`. Mẫu **đạt** khi số lỗi đo được bằng số lỗi yêu cầu **và** ít nhất 50% loại lỗi khớp. Nếu không đạt thì sinh lại, tối đa 2 lần, với seed + k, rồi giữ lần gần yêu cầu nhất. Mẫu vẫn không đạt được gắn `edit_match.accepted = false` để S5 loại.
- **Output:** `runs/<run>.4b.jsonl`, gồm bản ghi 4a cộng thêm `fluent_sentences`, `requested_edits`, `llm_edits`, `measured_edits`, `edit_match` và `fluent_4b` (seed, attempts, exemplar_ids, prompt). Report `reports/<run>.4b.md` so lỗi/100 từ của mẫu sinh với [q25–q75] của S1.

### 8.8 4c: Sinh lớp disfluent (`disfluent_4c.py`, code thuần, không gọi LLM)

**Mỗi mẫu (seed = `call_seed(seed, "4c")`):**
1. **Chọn câu "donor":** bốc ngẫu nhiên 1 câu thật cùng band trong S&I Train và lấy bộ tỉ lệ của câu đó (ấp úng, lặp, bắt đầu lại và cắt từ trên token; tỉ lệ ấp úng đầu câu; tỉ lệ lặp hư từ). Cách này giữ được **tương quan giữa các tỉ lệ** và **độ khác nhau giữa người nói**, thay vì dùng một con số trung bình cho mọi mẫu.
2. Tính **số sự kiện** = tỉ lệ × số token dự kiến, với số token dự kiến = số từ fluent / (1 − tổng tỉ lệ), làm tròn ngẫu nhiên.
3. **Đặt vị trí** (`config/disfluency.yaml`):
   - **ấp úng:** ở đầu câu với xác suất bằng tỉ lệ đầu câu của donor, còn lại đặt giữa câu → `{"tag": "hesitation"}`;
   - **bắt đầu lại:** 1–2 từ bị bỏ dở, khác từ ngay sau, lấy từ danh sách từ mở đầu (I, IT, THE, AND, BECAUSE…) hoặc từ trong chính câu đó → mark `disfluency`;
   - **cắt từ:** 1–3 chữ cái đầu của từ ngay sau (từ dài ≥ 3 chữ cái) → mark `partial`, giống S&I ("OU OUTSIDE");
   - **lặp:** lặp 1 từ, ưu tiên hư từ theo tỉ lệ của donor; bản đứng trước mang mark `disfluency` ("THE* THE");
   - **thứ tự trong cùng một vị trí:** bắt đầu lại → ấp úng → cắt từ → lặp, để không làm sai cách S1 đếm.
4. **Kiểm tra vòng:** bỏ `disfluency`/`partial` và `hesitation` khỏi lớp disfluent thì phải ra **đúng** lớp fluent (`roundtrip_ok`).
5. Đo lại các tỉ lệ bằng chính hàm `features()` của S1 để so với số liệu thật.
- **Output:**
  - `runs/<run>.4c.jsonl`, có thêm `disfluent_items`, `donor_file_id`, `disfluency_counts`, `measured`, `roundtrip_ok`;
  - `outputs/<run>-disfluent.json`, `outputs/<run>-gec.json` và `outputs/<run>-sla-P1.tsv`;
  - `reports/<run>.4c.md`.

### 8.9 Định dạng output và nhãn (`si_format.py`)

**`outputs/` chỉ chứa câu hỏi và câu trả lời,** cấu trúc giống hệt annotation S&I:
- `{"ref-type": "transcription", "files": [{"File-id", "Transcript", "Question"}]}`.
- `Question` là chuỗi JSON `{"text", "speaking-time": 20, "thinking-time": 0}`.

**Token:**
- viết IN HOA, giữ `'` và `-`;
- **số chuyển sang chữ** (17 → SEVENTEEN, 1998 → NINETEEN NINETY EIGHT), vì S&I không có chữ số;
- mỗi câu kết thúc bằng tag `speech-unit-statement` hoặc `speech-unit-question`.

**File-id:** `SYN<3 ký tự md5 của run>-<số mẫu 5 chữ số>-P1<số câu hỏi 4 chữ số>`. Định dạng này giúp `File-id[:12]` là mã bài nộp và `File-id[13:15]` là part, giống cách đọc S&I.

**Nhãn `<run>-sla-P1.tsv`:** dạng `File-id<TAB>điểm`.
- Điểm là **1 giá trị cụ thể trong nhóm band, bước 0.5**, ví dụ A2 → 2.0 hoặc 2.5.
- Trọng số bốc là tỉ lệ điểm thật trong Train (`score_pmf`), nếu chưa có thì chia đều.
- Điểm cố định theo `call_seed(seed, "label")`.
- Đây là `target_band`, **không** phải điểm do scorer chấm (§1.4).

**Metadata chỉ nằm trong `runs/`**, gồm prompt, seed, gen_seed, exemplar_ids, contrast_id, profile, số từ mục tiêu, `low_confidence_band`, config_hash, model, số lần gọi và chỉ số.

### 8.10 Tái lập, chống rò rỉ, kiểm soát chất lượng

**Tái lập:**
- Mọi bước ngẫu nhiên dùng `random.Random(call_seed(base_seed, ...))`, tách theo bước (`"4b"`, `"4c"`, `"label"`).
- Model được gọi với `options.seed`.
- `config_hash` = sha256 của các file config, prompt và ví dụ, cộng model, số lần sinh lại và ngưỡng.
- S1 không có bước ngẫu nhiên, nên chạy lại luôn ra cùng kết quả.

**Chống rò rỉ:**
- `assert` trong S0 và S2 đảm bảo mọi câu và ví dụ thuộc Train, không thuộc bất kỳ file điểm Dev/Eval nào.
- Donor của 4c cũng lấy từ S0, nên cũng chỉ thuộc Train.

**Chống chép mẫu:** loại ví dụ cùng topic khỏi prompt và đo tỉ lệ chép 4-gram. Ở lượt v3 + S&I, tỉ lệ này bằng 0.

**Band ít dữ liệu:** A2 có dưới 50 ví dụ thật, nên mẫu sinh ở A2 được gắn `low_confidence_band=true`. Nội dung A2 được sinh theo quy tắc band, phân phối S1 và số ít ví dụ thật hiện có.

### 8.11 Quyết định đã chốt

1. `target_band` theo thang S&I/CEFR, 4 nhóm A2–C1. Quy đổi sang IELTS chỉ để hiển thị.
2. LLM là Qwen2.5 14B Instruct chạy qua Ollama trên máy cá nhân (i5-12400F, RTX 2060 12 GB). Được phép dùng cloud (§1.1).
3. Tối ưu prompt trên 1 câu hỏi trước khi sinh hàng loạt. Lượt chính thức đầu tiên dùng một câu hỏi có trong S&I Train (SIQ-08).
4. S2 lọc audio quality ≥ 4. Band nào dưới 50 ví dụ thì hạ ngưỡng riêng cho band đó.
5. A2 thiếu mẫu thật: sinh theo quy tắc và phân phối có sẵn, gắn `low_confidence_band`.
6. Giữ quy tắc độ dài câu trong prompt 4a.
7. Phân loại lỗi bằng bộ heuristic `edits.py`.
8. Nhãn `.tsv` là điểm cụ thể bước 0.5, bốc theo tỉ lệ thật.
9. `outputs/` chỉ có câu hỏi và câu trả lời theo định dạng S&I; metadata để ở `runs/`.

### 8.12 Giới hạn đã biết

- **ERRANT/spaCy không chạy được** trên máy hiện tại, vì Windows Application Control chặn DLL. Bộ thay thế không có POS tagger nên:
  - khoảng 25–36% edit rơi vào `R:OTHER`;
  - các edit liền nhau có thể bị gộp;
  - các số liệu lỗi và bước nghiệm thu 4b đều mang sai số này.

  Muốn có số liệu chính xác thì chạy ERRANT trên WSL hoặc máy khác.
- **Dữ liệu GEC hạn chế:** chỉ 756/1400 câu P1 có lớp GEC. A2 chỉ có 39 câu (14 câu có GEC), nên số liệu A2 kém tin cậy.
- Một số câu GEC gốc của S&I vẫn còn sai ngữ pháp, ví dụ "Sometimes two weeks because busy".
- Ví dụ few-shot lấy từ transcript viết hoa toàn bộ, nên tên riêng bị viết thường ("paris").
- 4c chưa sinh câu bỏ dở (`speech-unit-incomplete`) và `backchannel`. Mark `pronunciation` thuộc giai đoạn audio (S8).
- S5 (kiểm tra cả lô: so phân phối với S1, chấm band, đa dạng) chưa triển khai. Hiện mới có các chỉ số trong report của từng bước.

### 8.13 Lệnh chạy (từ `text_generate/`)

```
..\.venv\Scripts\python si_prep/si_reader.py          # S0
..\.venv\Scripts\python si_prep/text_stats.py         # S1
..\.venv\Scripts\python si_prep/exemplar_bank.py      # S2
..\.venv\Scripts\python prompt_lab.py --questions questions/si_train_q_v1.jsonl --questions-ids SIQ-08 --n 5 --prompt prompts/gec_4a_v3.txt --bands-config config/bands_s1.yaml --profiles config/profiles_v3.yaml --exemplars exemplars_si/exemplars_si_train_v1.jsonl --max-retries 2   # 4a
..\.venv\Scripts\python fluent_4b.py --run runs/<run>.jsonl --max-retries 2     # 4b
..\.venv\Scripts\python disfluent_4c.py --run runs/<run>.4b.jsonl               # 4c
```
