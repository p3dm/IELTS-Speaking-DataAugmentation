# Prompt lab — gec_4a_v1_qwen2.5-7b-instruct_20261130-184429 (rescore)

| Band | N | JSON ok | Số từ (mục tiêu) | Lệch số từ | Từ/câu | TTR | Từ dài ≥7 | Liên từ phụ/câu | Chép 4-gram | Giống nhau 4-gram | Distinct-2 | Mở đầu khác nhau |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A2 | 5 | 100% | 15.0 (20–40) | 0.45 | 6.9 | 0.89 | 0.21 | 0.20 | 0.00 | 0.11 | 0.59 | 0.20 |
| B1 | 5 | 100% | 27.0 (35–60) | 0.41 | 9.4 | 0.86 | 0.16 | 0.48 | 0.01 | 0.02 | 0.75 | 0.40 |
| B2 | 5 | 100% | 31.4 (50–80) | 0.45 | 12.3 | 0.90 | 0.19 | 0.37 | 0.01 | 0.06 | 0.72 | 0.40 |
| C1 | 5 | 100% | 55.8 (60–95) | 0.39 | 21.0 | 0.83 | 0.25 | 0.77 | 0.00 | 0.02 | 0.82 | 0.60 |

**Các band có tách nhau không:**
- `n_words` tăng dần theo band: ✅  (15.00 → 27.00 → 31.40 → 55.80)
- `mean_sent_len` tăng dần theo band: ✅  (6.93 → 9.40 → 12.27 → 21.03)
- `long_word` tăng dần theo band: ❌  (0.21 → 0.16 → 0.19 → 0.25)
- `subord_per_sent` tăng dần theo band: ❌  (0.20 → 0.48 → 0.37 → 0.77)

Mong muốn: JSON ok ≈ 100%; lệch số từ < 0.2; chép/giống nhau 4-gram thấp; distinct-2 và mở đầu khác nhau cao.
TTR phụ thuộc độ dài câu trả lời nên chỉ so giữa các phiên bản prompt có độ dài tương tự.

## Mẫu sinh ra

- **A2** · PQ-001 · 17/29 từ: I go shopping once a week at the local market. There are lots of fruits and vegetables.
- **A2** · PQ-001 · 15/25 từ: I go shopping once a week. I buy vegetables and fruit because they are healthy.
- **A2** · PQ-001 · 17/24 từ: I go shopping once a week. And I buy fruit and vegetables. But sometimes I buy clothes.
- **A2** · PQ-001 · 15/27 từ: I go shopping once a week. I buy vegetables and fruits because they are healthy.
- **A2** · PQ-001 · 11/35 từ: I go shopping every week. Sometimes I go with my mother.
- **B1** · PQ-001 · 21/42 từ: I don't go shopping very often, maybe once a week. Because I try to buy things only when I need them.
- **B1** · PQ-001 · 37/57 từ: I go shopping once a week. I buy food and other things I need at the supermarket near my home. Sometimes I go with my friends. We like to try new shops and eat out for lunch.
- **B1** · PQ-001 · 23/42 từ: I go shopping once a week, usually on Saturdays. If I need to buy food for the week, I go to the supermarket.
- **B1** · PQ-001 · 27/36 từ: I go shopping once a week. It's usually on Saturdays when I have more time. I like buying fresh vegetables and fruits. They make me feel healthy.
- **B1** · PQ-001 · 27/53 từ: I go shopping usually once a week. I buy fruit and vegetables because they are healthy. Sometimes I also get some clothes when I have extra money.
- **B2** · PQ-001 · 37/77 từ: I usually go shopping once a week, mainly for groceries. I like to buy fresh vegetables and fruits from the local market because they are more organic. Sometimes I also pick up some snacks for the week.
- **B2** · PQ-001 · 33/51 từ: I usually go shopping once or twice a week, mainly for groceries. It helps me save time in the long run because I don't have to spend too much time cooking every day.
- **B2** · PQ-001 · 28/55 từ: I usually go shopping once a week. I go to a large supermarket near my home. It’s convenient because I can buy almost everything I need there.
- **B2** · PQ-001 · 38/55 từ: I usually go shopping once a week, mainly for groceries. It’s convenient to do it on Saturdays when the stores aren’t too crowded. Sometimes I buy fresh vegetables and fruits, which are good for my health.
- **B2** · PQ-001 · 21/51 từ: I go shopping once a week, usually on Saturdays. It's my chance to buy fresh fruits and vegetables for the week.
- **C1** · PQ-001 · 103/75 từ: I shop quite regularly, usually once a week, but sometimes more often if we run out of essentials. The local market is my favorite place to buy fresh produce, but I also do a lot of online shopping for convenience. On weekends, I often go for a leisurely stroll around the neighborhood while doing some errands. It’s a good way to get some exercise and see what’s new in the shops. Occasionally, I treat myself to a day of window shopping in the city center, looking at fashion and electronics stores. It’s more about the experience than actually buying anything.
- **C1** · PQ-001 · 39/78 từ: I tend to go shopping once or twice a week, usually to pick up groceries and any other essentials. The local market is my favorite because the variety of fresh produce is fantastic and the atmosphere is always bustling.
- **C1** · PQ-001 · 46/92 từ: I tend to shop weekly, usually on Saturdays when the local market is in full swing, which offers a wider variety of fresh produce and handmade goods. The atmosphere there is bustling and lively, and I often meet up with friends to grab a coffee afterwards.
- **C1** · PQ-001 · 53/61 từ: I usually go shopping once a week, typically on Saturdays, when the market stalls are particularly lively and offer a wide range of fresh produce. Shopping then becomes more of a leisurely activity, and I often take my time browsing and buying items that aren't strictly necessary but add variety to my routine.
- **C1** · PQ-001 · 38/70 từ: I usually go shopping once a week, but sometimes more if I run out of essentials quickly. It's usually a relaxing way to spend the afternoon, especially when I pick up some fresh produce from the local market.
