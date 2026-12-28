# Prompt lab — gec_4a_v3_si_qwen2.5-14b-instruct_20261201-011449

model `qwen2.5:14b-instruct` · prompt `prompts/gec_4a_v3.txt` · exemplars `exemplars_si/exemplars_si_train_v1.jsonl` · k_shot 3 · n 5 · bands `config/bands_s1.yaml` · profiles `config/profiles_v3.yaml` · max_retries 2 · config_hash `4f5ace5ad719`

Số lần gọi trung bình/mẫu: 1.85

| Band | N | JSON ok | Số từ (mục tiêu) | Lệch số từ | Từ/câu | TTR | Từ dài ≥7 | Liên từ phụ/câu | Chép 4-gram | Giống nhau 4-gram | Distinct-2 | Mở đầu khác nhau |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A2 | 5 | 100% | 16.0 (12–20) | 0.22 | 8.5 | 0.94 | 0.19 | 0.40 | 0.00 | 0.01 | 0.79 | 0.60 |
| B1 | 5 | 100% | 22.0 (19–32) | 0.15 | 10.4 | 0.86 | 0.15 | 0.67 | 0.00 | 0.03 | 0.73 | 0.40 |
| B2 | 5 | 100% | 31.2 (25–38) | 0.13 | 14.1 | 0.90 | 0.17 | 0.57 | 0.00 | 0.03 | 0.85 | 0.40 |
| C1 | 5 | 100% | 42.8 (30–43) | 0.21 | 19.7 | 0.87 | 0.15 | 1.30 | 0.00 | 0.00 | 0.92 | 0.60 |

**Các band có tách nhau không:**
- `n_words` tăng dần theo band: ✅  (16.00 → 22.00 → 31.20 → 42.80)
- `mean_sent_len` tăng dần theo band: ✅  (8.53 → 10.40 → 14.10 → 19.73)
- `long_word` tăng dần theo band: ❌  (0.19 → 0.15 → 0.17 → 0.15)
- `subord_per_sent` tăng dần theo band: ❌  (0.40 → 0.67 → 0.57 → 1.30)

Mong muốn: JSON ok ≈ 100%; lệch số từ < 0.2; chép/giống nhau 4-gram thấp; distinct-2 và mở đầu khác nhau cao.
TTR phụ thuộc độ dài câu trả lời nên chỉ so giữa các phiên bản prompt có độ dài tương tự.

## Mẫu sinh ra

- **A2** · PQ-001 · 12/16 từ · a self-employed shop owner / used to do it more often than now / mention a recent example / start with a time expression: I go shopping less now because my shop is not busy anymore
- **A2** · PQ-001 · 17/14 từ · a retired person living in a small town / doesn't really like it / mention a recent example / start with a filler word like "Well" or "Hmm, actually": Hmm, actually not very often because I don't need much. Yesterday I went just to get food.
- **A2** · PQ-001 · 18/14 từ · a retired person living in a small town / doesn't really like it / mention one specific place / start by answering the question directly with a short phrase: I go shopping once a week because I need food. Not much other times but sometimes for gifts.
- **A2** · PQ-001 · 13/19 từ · a nurse who works night shifts / used to do it more often than now / mention a recent example / start by answering the question directly with a short phrase: I go shopping once a week. Yesterday I bought some food and clothes.
- **A2** · PQ-001 · 20/19 từ · a factory worker who lives with their parents / has mixed feelings about it / mention how it has changed over time / start by saying it depends on something: It depends on the week. I need food and clothes. Sometimes I go every day but mostly once a week.
- **B1** · PQ-001 · 25/22 từ · a self-employed shop owner / used to do it more often than now / mention one specific place / start by answering the question directly with a short phrase: I go shopping not often now because I am busy running my shop. Sometimes I go to the market near my home to buy food.
- **B1** · PQ-001 · 21/20 từ · a parent in their forties with two young children / doesn't really like it / mention one specific person / start with a filler word like "Well" or "Hmm, actually": Hmm, actually not very often because I am busy with my kids. Well, I go shopping when I really need something.
- **B1** · PQ-001 · 18/24 từ · a 17-year-old secondary school student / rarely does it and finds it a bit boring / mention one specific place / start by answering the question directly with a short phrase: I go shopping once a week. It helps me relax. Sometimes I go more when I need something.
- **B1** · PQ-001 · 22/19 từ · a factory worker who lives with their parents / has mixed feelings about it / mention one specific person / start by answering the question directly with a short phrase: I go shopping once a week because I need to buy food. I like going with my mum because she helps me.
- **B1** · PQ-001 · 24/28 từ · a young office worker in a big city / has mixed feelings about it / mention how it has changed over time / start with a short personal fact about yourself: I go shopping once a week now. Before, I used to shop every day but now I have no time because work is busy.
- **B2** · PQ-001 · 45/38 từ · a self-employed shop owner / has mixed feelings about it / mention one specific person / start with a short personal fact about yourself: I go shopping once a week, usually on Saturdays when the market is crowded. My friend Jane often comes with me; she loves trying out new beauty products. It's a nice way to relax and meet people, but sometimes it's tiring to deal with crowds.
- **B2** · PQ-001 · 28/27 từ · a university student who shares a flat with friends / used to do it more often than now / mention a recent example / start with a filler word like "Well" or "Hmm, actually": Well, I don't go shopping very often now since I share a flat with friends. We used to go more often, but now we order online for groceries.
- **B2** · PQ-001 · 23/27 từ · a self-employed shop owner / has mixed feelings about it / mention one specific place / start by answering the question directly with a short phrase: I go shopping once a week usually, because it's close to my shop. Sometimes I visit the market on weekends for fresh produce.
- **B2** · PQ-001 · 37/32 từ · a retired person living in a small town / has mixed feelings about it / mention a small problem or annoyance / start by answering the question directly with a short phrase: I go shopping once a week, but sometimes it can be quite frustrating because there aren't many choices here in the small town. I miss the variety of big cities, but the convenience is pretty good too.
- **B2** · PQ-001 · 23/27 từ · a 17-year-old secondary school student / has mixed feelings about it / mention one specific place / start with a filler word like "Well" or "Hmm, actually": Well, I don't go shopping very often just once a month or so. I prefer online shopping because it's more convenient for me.
- **C1** · PQ-001 · 50/39 từ · a parent in their forties with two young children / rarely does it and finds it a bit boring / mention how it has changed over time / start by repeating part of the question in your own words: I don't go shopping that often these days, probably once a week at most. It used to be more frequent when the kids were younger and we needed more supplies. Nowadays, with online shopping being so convenient, I find it a bit boring to go out and browse physical stores.
- **C1** · PQ-001 · 60/43 từ · a parent in their forties with two young children / has mixed feelings about it / mention one specific place / start by repeating part of the question in your own words: To be honest, I'm not much of a shopper, but every now and then, like once a month, I do pop into the local market to pick up fresh veggies and some groceries. I prefer the small, family-run stores over the big supermarkets because there's a friendly atmosphere and you can chat with the owners, which is pretty nice.
- **C1** · PQ-001 · 38/37 từ · a software developer who works from home / doesn't really like it / mention how it has changed over time / start by answering the question directly with a short phrase: I go shopping once a week now, which is less than before. I used to shop almost every day when I worked in an office, but working from home has made me more efficient with my trips out.
- **C1** · PQ-001 · 42/37 từ · a university student who shares a flat with friends / used to do it more often than now / mention one specific person / start by repeating part of the question in your own words: I don't go shopping as often as I used to because my friend Lisa and I are trying to cut down on unnecessary expenses. Nowadays, we only hit the stores when we really need something, which is way more sustainable, I think.
- **C1** · PQ-001 · 24/30 từ · a young office worker in a big city / doesn't really like it / mention a small problem or annoyance / start by repeating part of the question in your own words: I don't go shopping often because the crowds in the city bother me. I prefer ordering online where I can browse without the hassle.
