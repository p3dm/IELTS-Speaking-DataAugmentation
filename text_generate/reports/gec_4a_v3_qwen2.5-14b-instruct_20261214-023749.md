# Prompt lab — gec_4a_v3_qwen2.5-14b-instruct_20261214-023749

model `qwen2.5:14b-instruct` · prompt `prompts\gec_4a_v3.txt` · exemplars `exemplars_si\exemplars_si_train_v1.jsonl` · k_shot 3 · n 1 · bands `config\bands_s1.yaml` · profiles `config\profiles_v3.yaml` · max_retries 0 · config_hash `65dbf7fba304`

Số lần gọi trung bình/mẫu: 1.00

| Band | N | JSON ok | Số từ (mục tiêu) | Lệch số từ | Từ/câu | TTR | Từ dài ≥7 | Liên từ phụ/câu | Chép 4-gram | Giống nhau 4-gram | Distinct-2 | Mở đầu khác nhau |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A2 | 1 | 100% | 20.0 (12–20) | 0.25 | 20.0 | 0.95 | 0.15 | 1.00 | 0.00 | nan | 1.00 | 1.00 |
| B1 | 1 | 100% | 17.0 (19–32) | 0.23 | 8.5 | 1.00 | 0.29 | 1.00 | 0.00 | nan | 1.00 | 1.00 |
| B2 | 1 | 100% | 45.0 (25–38) | 0.22 | 15.0 | 0.80 | 0.13 | 0.67 | 0.00 | nan | 0.98 | 1.00 |
| C1 | 1 | 100% | 28.0 (30–43) | 0.20 | 14.0 | 0.93 | 0.18 | 0.00 | 0.00 | nan | 1.00 | 1.00 |

**Các band có tách nhau không:**
- `n_words` tăng dần theo band: ❌  (20.00 → 17.00 → 45.00 → 28.00)
- `mean_sent_len` tăng dần theo band: ❌  (20.00 → 8.50 → 15.00 → 14.00)
- `long_word` tăng dần theo band: ❌  (0.15 → 0.29 → 0.13 → 0.18)
- `subord_per_sent` tăng dần theo band: ❌  (1.00 → 1.00 → 0.67 → 0.00)

Mong muốn: JSON ok ≈ 100%; lệch số từ < 0.2; chép/giống nhau 4-gram thấp; distinct-2 và mở đầu khác nhau cao.
TTR phụ thuộc độ dài câu trả lời nên chỉ so giữa các phiên bản prompt có độ dài tương tự.

## Mẫu sinh ra

- **A2** · SIQ-08 · 20/16 từ · a young office worker in a big city / has mixed feelings about it / mention a small problem or annoyance / start with a filler word like "Well" or "Hmm, actually": Well, I like watching TV and playing games but sometimes it's very noisy in the city so I can't relax.
- **B1** · SIQ-08 · 17/22 từ · a software developer who works from home / used to do it more often than now / mention a small problem or annoyance / start with a short personal fact about yourself: I like playing video games because it's relaxing. Sometimes it annoys me when the internet is slow.
- **B2** · SIQ-08 · 45/37 từ · a university student who shares a flat with friends / doesn't really like it / mention one specific place / start by answering the question directly with a short phrase: I prefer to stay at home and read books or watch movies. Sometimes I go to the park near my flat with my friends to play football. But honestly, I don't really enjoy sharing a flat with others as much as I do these activities.
- **C1** · SIQ-08 · 28/35 từ · a 17-year-old secondary school student / doesn't really like it / mention a recent example / start by repeating part of the question in your own words: I usually just zone out with some good tunes or dive into a book. Last weekend, I even skipped homework to binge-watch a new series on Netflix.
