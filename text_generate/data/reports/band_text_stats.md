# S1 — Thống kê text theo band (S&I Train, Part 1)

Giá trị: trung vị [q25–q75]. Lỗi tính bằng bộ trích edit thay thế ERRANT (`si_prep/edits.py`), chỉ trên câu có lớp GEC.

| Đặc trưng | A2 (n=39, GEC=14) | B1 (n=393, GEC=215) | B2 (n=730, GEC=410) | C1 (n=238, GEC=117) |
|---|---|---|---|---|
| Số từ (fluent) | 21 [17–27] | 27 [21–33] | 34 [28–40] | 40 [35–45] |
| Số từ (GEC) | 13 [12–20] | 25 [19–32] | 32 [25–38] | 38 [30–43] |
| Từ/câu (GEC) | 11 [10–13] | 14 [9.5–19.5] | 14 [10.8–19.5] | 14.7 [10.8–19.7] |
| Số câu | 2 [1–3] | 2 [1–3] | 2 [2–3] | 3 [2–4] |
| Ấp úng/token | 0.0714 [0.0278–0.133] | 0.0345 [0–0.0698] | 0.027 [0–0.0638] | 0.0238 [0–0.0488] |
| % ấp úng đầu câu | 0.2 [0–0.5] | 0 [0–0.333] | 0 [0–0.333] | 0 [0–0.4] |
| Lặp/token | 0 [0–0.0435] | 0 [0–0.0286] | 0 [0–0.0244] | 0 [0–0.0208] |
| Bắt đầu lại/token | 0 [0–0.025] | 0 [0–0.0256] | 0 [0–0.0256] | 0 [0–0.0217] |
| % câu bỏ dở | 0 [0–0.25] | 0 [0–0] | 0 [0–0.25] | 0 [0–0.333] |
| Lỗi/100 từ | 14.3 [5–21.7] | 11.1 [7.69–16] | 7.69 [4.55–11.5] | 5.26 [2.7–8] |
| Lỗi/câu | 1 [0.5–3] | 1.5 [1–2.5] | 1 [0.5–1.5] | 0.667 [0.4–1] |
| Từ dài ≥7 | 0.182 [0.111–0.233] | 0.156 [0.105–0.214] | 0.152 [0.106–0.209] | 0.158 [0.111–0.2] |
| Số loại từ nối | 1 [1–2] | 2 [1–2] | 2 [1–3] | 2 [1–3] |

## Loại lỗi phổ biến nhất theo band (tỉ lệ trong tổng số edit)

- **A2**: R:OTHER 36%, R:VERB:FORM 15%, M:OTHER 9%, R:VERB:TENSE 6%, U:DET 6%, M:PREP 6%, U:OTHER 6%, R:PRON 3%
- **B1**: R:OTHER 25%, U:OTHER 14%, R:VERB:FORM 8%, R:NOUN:NUM 6%, M:OTHER 6%, U:DET 5%, M:PREP 5%, M:DET 4%
- **B2**: R:OTHER 23%, U:OTHER 19%, R:VERB:FORM 7%, M:OTHER 6%, R:NOUN:NUM 6%, R:PREP 5%, M:PREP 5%, U:DET 4%
- **C1**: R:OTHER 25%, U:OTHER 18%, R:VERB:FORM 7%, R:NOUN:NUM 7%, R:PREP 6%, M:OTHER 5%, U:DET 5%, M:DET 4%

⚠️ Band ít dữ liệu GEC (< 50 câu): A2 — số liệu lỗi kém tin cậy.
