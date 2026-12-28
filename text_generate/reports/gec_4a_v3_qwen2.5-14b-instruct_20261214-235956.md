# Prompt lab — gec_4a_v3_qwen2.5-14b-instruct_20261214-235956

model `qwen2.5:14b-instruct` · prompt `prompts/gec_4a_v3.txt` · exemplars `exemplars_si/exemplars_si_train_v1.jsonl` · k_shot 3 · n 5 · bands `config/bands_s1.yaml` · profiles `config/profiles_v3.yaml` · max_retries 2 · CoEdIT `grammarly/coedit-large` · config_hash `157d22ef5871`

Số lần gọi trung bình/mẫu: 1.60
Số câu được CoEdIT chỉnh: 13

| Band | N | JSON ok | Số từ (mục tiêu) | Lệch số từ | Từ/câu | TTR | Từ dài ≥7 | Liên từ phụ/câu | Chép 4-gram | Giống nhau 4-gram | Distinct-2 | Mở đầu khác nhau |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A2 | 5 | 100% | 19.0 (12–20) | 0.20 | 9.9 | 0.92 | 0.21 | 0.30 | 0.00 | 0.02 | 0.83 | 0.80 |
| B1 | 5 | 100% | 21.0 (19–32) | 0.19 | 10.5 | 0.93 | 0.20 | 0.50 | 0.00 | 0.01 | 0.84 | 1.00 |
| B2 | 5 | 100% | 31.6 (25–38) | 0.19 | 13.4 | 0.92 | 0.19 | 0.40 | 0.00 | 0.01 | 0.90 | 0.80 |
| C1 | 5 | 100% | 40.6 (30–43) | 0.19 | 20.8 | 0.90 | 0.20 | 0.53 | 0.00 | 0.00 | 0.94 | 1.00 |

**Các band có tách nhau không:**
- `n_words` tăng dần theo band: ✅  (19.00 → 21.00 → 31.60 → 40.60)
- `mean_sent_len` tăng dần theo band: ✅  (9.90 → 10.50 → 13.37 → 20.77)
- `long_word` tăng dần theo band: ❌  (0.21 → 0.20 → 0.19 → 0.20)
- `subord_per_sent` tăng dần theo band: ❌  (0.30 → 0.50 → 0.40 → 0.53)

Mong muốn: JSON ok ≈ 100%; lệch số từ < 0.2; chép/giống nhau 4-gram thấp; distinct-2 và mở đầu khác nhau cao.
TTR phụ thuộc độ dài câu trả lời nên chỉ so giữa các phiên bản prompt có độ dài tương tự.

## Mẫu sinh ra

- **A2** · SIQ-08 · 16/16 từ · a young office worker in a big city / has mixed feelings about it / mention a small problem or annoyance / start with a filler word like "Well" or "Hmm, actually": Well, I like watching TV and movies, but there are too many advertisements, so it's annoying.
- **A2** · SIQ-08 · 18/13 từ · a self-employed shop owner / rarely does it and finds it a bit boring / mention one specific place / start by repeating part of the question in your own words: I enjoy reading books and walking in the park. Sometimes I talk with friends, but I am busy.
- **A2** · SIQ-08 · 15/13 từ · a parent in their forties with two young children / has mixed feelings about it / mention a small problem or annoyance / start by saying it depends on something: It depends on the weather. I like reading books but also walking in the park.
- **A2** · SIQ-08 · 24/19 từ · a farmer's son living in the countryside / rarely does it and finds it a bit boring / mention a recent example / start by saying it depends on something: It depends on the weather. I like to stay at home and read books. Yesterday I read a book about farming. It was fun.
- **A2** · SIQ-08 · 22/18 từ · a 17-year-old secondary school student / has mixed feelings about it / mention a recent example / start with a time expression: Yesterday, I played video games with my friends, and it was fun. Now I like listening to music because it relaxes me.
- **B1** · SIQ-08 · 19/22 từ · a software developer who works from home / used to do it more often than now / mention a small problem or annoyance / start with a short personal fact about yourself: I like playing video games because it helps me relax. Sometimes my neck hurts when I play too long.
- **B1** · SIQ-08 · 24/28 từ · a nurse who works night shifts / rarely does it and finds it a bit boring / mention one specific person / start with a time expression: On the weekends, I like to spend time with my sister. We often watch TV or go for a walk because it is relaxing.
- **B1** · SIQ-08 · 22/30 từ · a nurse who works night shifts / used to do it more often than now / mention one specific place / start by answering the question directly with a short phrase: I like reading books and watching movies at home. Sometimes I go to the park near my house because it is relaxing.
- **B1** · SIQ-08 · 23/28 từ · a retired person living in a small town / has mixed feelings about it / mention one specific place / start with a filler word like "Well" or "Hmm, actually": Well, I like reading books and walking in the park. I also enjoy visiting the local library because it has many good books.
- **B1** · SIQ-08 · 17/22 từ · a software developer who works from home / really enjoys it / mention a recent example / start by answering the question directly with a short phrase: I enjoy reading books and watching movies. Yesterday I watched a movie, and it was very interesting.
- **B2** · SIQ-08 · 28/37 từ · a university student who shares a flat with friends / doesn't really like it / mention one specific place / start by answering the question directly with a short phrase: I prefer reading books at home. I find it relaxing and a great way to learn new things. The library near my flat is my go-to place.
- **B2** · SIQ-08 · 28/36 từ · a 17-year-old secondary school student / really enjoys it / mention how it has changed over time / start by saying it depends on something: It depends on my mood at the moment. Sometimes I enjoy reading books about other cultures, but recently, I've started playing video games with my friends more often.
- **B2** · SIQ-08 · 45/38 từ · a young office worker in a big city / rarely does it and finds it a bit boring / mention a small problem or annoyance / start by saying it depends on something: It depends on the day, but I usually prefer watching movies at home rather than going out. I find it relaxing and don't have to deal with crowds or noisy environments. However, sometimes I feel like I should do something more active to stay fit.
- **B2** · SIQ-08 · 26/33 từ · a 17-year-old secondary school student / used to do it more often than now / mention one specific place / start with a time expression: Lately, I prefer reading books to relax and learn new things. Recently, I visited Japan and loved exploring Tokyo, which got me into manga and anime.
- **B2** · SIQ-08 · 31/29 từ · a 17-year-old secondary school student / really enjoys it / mention a small problem or annoyance / start with a time expression: On weekends, I usually play video games or watch movies, which helps me relax after busy weeks. Sometimes, though, my phone keeps buzzing with notifications, which can be annoying and distracting.
- **C1** · SIQ-08 · 39/35 từ · a 17-year-old secondary school student / doesn't really like it / mention a recent example / start by repeating part of the question in your own words: I mostly enjoy reading or playing video games to unwind. Like yesterday, I beat a level I've been stuck on for ages. Sometimes I also like tinkering with my bike, getting it ready for a weekend ride with friends.
- **C1** · SIQ-08 · 35/35 từ · a farmer's son living in the countryside / used to do it more often than now / mention a recent example / start by answering the question directly with a short phrase: I really enjoy reading about farming techniques and environmental issues lately, which helps me a lot with my work. Though I used to spend more time outdoors, now I prefer the peace of indoor activities.
- **C1** · SIQ-08 · 38/34 từ · a self-employed shop owner / has mixed feelings about it / mention one specific person / start by saying it depends on something: It depends on what day it is; if it's a weekend, I usually spend time with my brother catching up on local sports news and playing chess, but weekdays, I prefer to work on my shop's online presence.
- **C1** · SIQ-08 · 30/36 từ · a software developer who works from home / rarely does it and finds it a bit boring / mention a recent example / start with a short personal fact about yourself: I'm mostly a homebody, to be honest; I rarely venture out these days. The truth is, I find coding and reading tech blogs way more engaging than most social activities.
- **C1** · SIQ-08 · 61/39 từ · a nurse who works night shifts / rarely does it and finds it a bit boring / mention a small problem or annoyance / start with a filler word like "Well" or "Hmm, actually": Well, I usually unwind by reading a good book or catching up on some light TV shows, you know, because it's quite relaxing. Hmm, actually, I find it a bit challenging to maintain social activities since working night shifts can be quite isolating. But hey, I always look forward to grabbing a coffee with friends on my days off to recharge.
