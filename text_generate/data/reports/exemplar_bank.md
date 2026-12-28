# S2 — Ngân hàng ví dụ few-shot (S&I Train P1)

Tiêu chí: {"max_part_overall_gap": 0.5, "require_overall": false, "length_iqr": true, "min_words": 5, "exclude_tags": ["unknown", "code-switch", "foreign-proper-noun"], "min_audio_quality": 4, "band_overrides": {"A2": {"length_iqr": false, "min_audio_quality": null}}, "min_per_band": 50}

| Band | Giữ | Đạt ≥ 50 | Số topic | Lý do loại |
|---|---|---|---|---|
| A2 | 11 | ❌ | 8 | không có lớp GEC 25, có tag unknown 2, |P1 − overall| quá lớn 1 |
| B1 | 89 | ✅ | 13 | không có lớp GEC 178, ngoài IQR số từ 70, có tag unknown 29, |P1 − overall| quá lớn 12, có tag foreign-proper-noun 6, audio quality < 4 6, quá ngắn 1, có tag code-switch/foreign-proper-noun/unknown 1, có tag code-switch 1 |
| B2 | 174 | ✅ | 15 | không có lớp GEC 320, ngoài IQR số từ 137, có tag unknown 52, có tag foreign-proper-noun 21, |P1 − overall| quá lớn 15, audio quality < 4 6, có tag foreign-proper-noun/unknown 3, có tag code-switch 2 |
| C1 | 55 | ✅ | 11 | không có lớp GEC 121, ngoài IQR số từ 47, có tag unknown 9, có tag foreign-proper-noun 5, có tag foreign-proper-noun/unknown 1 |

Kiểm tra rò rỉ: mọi ví dụ thuộc bài nộp Train, không thuộc Dev/Eval (assert trong S0 và S2).
