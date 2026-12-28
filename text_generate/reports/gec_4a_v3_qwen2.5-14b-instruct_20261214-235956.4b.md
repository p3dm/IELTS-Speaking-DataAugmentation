# 4b — lớp fluent · gec_4a_v3_qwen2.5-14b-instruct_20261214-235956

model `qwen2.5:14b-instruct` · prompt `prompts/fluent_4b_v3.txt` · k_shot 3 · max_retries 2 · temperature 0.5 · luật dự phòng True · config_hash `f86595f3023c`

| Band | N | Gọi model | Lỗi yêu cầu (TB) | Lỗi đo được (TB) | Từ LLM / luật / đổi ô | Lỗi/100 từ (sinh) | Lỗi/100 từ S1 q50 [q25–q75] | Khớp loại (kế hoạch / gốc) | Đạt |
|---|---|---|---|---|---|---|---|---|---|
| A2 | 5 | 4 | 2.0 | 1.8 | 4 / 0 / 5 | 9.1 | 14.3 [5.0–21.7] | 96% / 48% | 60% |
| B1 | 5 | 5 | 3.4 | 3.4 | 6 / 1 / 10 | 16.8 | 11.1 [7.7–16.0] | 100% / 50% | 40% |
| B2 | 5 | 5 | 4.0 | 4.0 | 9 / 3 / 8 | 12.1 | 7.7 [4.5–11.5] | 100% / 63% | 60% |
| C1 | 5 | 4 | 1.6 | 1.6 | 2 / 1 / 5 | 3.8 | 5.3 [2.7–8.0] | 100% / 47% | 40% |

Lỗi đo bằng `si_prep/edits.py` (heuristic, không phải ERRANT).

## Edit bị bỏ (theo lý do)

| Lý do | Số |
|---|---|
| không tìm thấy 'correct' trong câu | 83 |
| đo được <loại> không còn ô loại này | 40 |
| chạm/kề lỗi đã chèn | 13 |
| wrong = correct | 2 |
| đo được 0 edit (cần đúng 1) | 2 |
| đo được 2 edit (cần đúng 1) | 1 |

## Mẫu

- **A2** · SYN98F-00001-P10001 · yêu cầu ['U:DET', 'U:OTHER'] · đo được ['U:DET', 'U:OTHER'] · ✅
  - GEC:    Well, I like watching TV and movies, but there are too many advertisements, so it's annoying.
  - fluent: Well, I like watching the TV and movies discuss about, but there are too many advertisements, so it's annoying.
  - chèn: U:DET "I like watching TV and movies" → "I like watching the TV and movies" (llm0); U:OTHER "I like watching the TV and movies" → "I like watching the TV and movies discuss about" (llm1)
- **A2** · SYN98F-00002-P10001 · yêu cầu ['M:OTHER', 'R:VERB:FORM'] · đo được ['M:PREP', 'M:PREP'] · ❌
  - GEC:    I enjoy reading books and walking in the park. Sometimes I talk with friends, but I am busy.
  - fluent: I enjoy reading books and walking the park. Sometimes I talk friends, but I am busy.
  - chèn: M:PREP "talk with friends" → "talk friends" (rule, thay M:OTHER); M:PREP "walking in the" → "walking the" (rule, thay R:VERB:FORM)
  - không đạt: đổi 2/2 ô (> 50%) thiếu []
- **A2** · SYN98F-00003-P10001 · yêu cầu [] · đo được [] · ✅
  - GEC:    It depends on the weather. I like reading books but also walking in the park.
  - fluent: It depends on the weather. I like reading books but also walking in the park.
- **A2** · SYN98F-00004-P10001 · yêu cầu ['R:OTHER'] · đo được ['M:PREP'] · ❌
  - GEC:    It depends on the weather. I like to stay at home and read books. Yesterday I read a book about farming. It was fun.
  - fluent: It depends on the weather. I like stay at home and read books. Yesterday I read a book about farming. It was fun.
  - chèn: M:PREP "like to stay" → "like stay" (rule, thay R:OTHER)
  - không đạt: đổi 1/1 ô (> 50%) thiếu []
- **A2** · SYN98F-00005-P10001 · yêu cầu ['U:OTHER', 'R:VERB:FORM', 'U:PRON', 'U:DET', 'R:OTHER'] · đo được ['M:PREP', 'U:OTHER', 'R:OTHER', 'R:PRON'] · ✅
  - GEC:    Yesterday, I played video games with my friends, and it was fun. Now I like listening to music because it relaxes me.
  - fluent: Yesterday, I played video games my friends, and it was very fun. Now I like listening to it because it relaxes I.
  - chèn: U:OTHER "Yesterday, I played video games with my friends, and it was fun." → "Yesterday, I played video games with my friends, and it was very fun." (llm0); R:OTHER "listening to music" → "listening to it" (llm1); M:PREP "games with my" → "games my" (rule, thay R:VERB:FORM); R:PRON "me" → "I" (rule, thay U:PRON)
  - không đạt:  thiếu ['U:DET']
- **B1** · SYN98F-00006-P10001 · yêu cầu ['R:OTHER', 'R:OTHER', 'R:VERB:SVA', 'U:OTHER'] · đo được ['U:VERB', 'R:VERB:SVA', 'R:PRON', 'M:PRON'] · ❌
  - GEC:    I like playing video games because it helps me relax. Sometimes my neck hurts when I play too long.
  - fluent: I am like playing video games because it help me relax. Sometimes me neck hurts when play too long.
  - chèn: R:VERB:SVA "because it helps me relax" → "because it help me relax" (llm0); U:VERB "I like" → "I am like" (rule, thay R:OTHER); M:PRON "when I play" → "when play" (rule, thay R:OTHER); R:PRON "my" → "me" (rule, thay U:OTHER)
  - không đạt: đổi 3/4 ô (> 50%) thiếu []
- **B1** · SYN98F-00007-P10001 · yêu cầu ['M:OTHER', 'R:OTHER', 'U:OTHER', 'R:OTHER'] · đo được ['R:DET', 'R:VERB:FORM', 'M:OTHER', 'M:VERB'] · ❌
  - GEC:    On the weekends, I like to spend time with my sister. We often watch TV or go for a walk because it is relaxing.
  - fluent: On a weekends, I like to spending time with my sister. We often watch TV or go walk because it relaxing.
  - chèn: M:OTHER "We often watch TV or go for a walk" → "We often watch TV or go walk" (llm1); M:VERB "it is relaxing" → "it relaxing" (rule, thay R:OTHER); R:DET "the weekends" → "a weekends" (rule, thay R:OTHER); R:VERB:FORM "like to spend" → "like to spending" (rule, thay U:OTHER)
  - không đạt: đổi 3/4 ô (> 50%) thiếu []
- **B1** · SYN98F-00008-P10001 · yêu cầu ['R:VERB:FORM', 'M:PREP', 'U:DET', 'U:DET'] · đo được ['M:CONJ', 'M:PREP', 'U:DET', 'U:DET'] · ✅
  - GEC:    I like reading books and watching movies at home. Sometimes I go to the park near my house because it is relaxing.
  - fluent: I like reading books watching movies at home. Sometimes I go the park the near my house because it is a relaxing.
  - chèn: M:PREP "Sometimes I go to the park near my house" → "Sometimes I go the park near my house" (llm0); U:DET "it is relaxing" → "it is a relaxing" (llm0); U:DET "park near my house" → "park the near my house" (llm0); M:CONJ "books and watching" → "books watching" (rule, thay R:VERB:FORM)
- **B1** · SYN98F-00009-P10001 · yêu cầu ['U:OTHER', 'M:DET', 'R:PRON', 'R:OTHER'] · đo được ['M:CONJ', 'M:DET', 'R:DET', 'M:PRON'] · ❌
  - GEC:    Well, I like reading books and walking in the park. I also enjoy visiting the local library because it has many good books.
  - fluent: Well, I like reading books walking in park. I also enjoy visiting a local library because has many good books.
  - chèn: M:DET "walking in the park" → "walking in park" (llm0); R:DET "the local" → "a local" (rule, thay U:OTHER); M:PRON "because it has" → "because has" (rule, thay R:PRON); M:CONJ "books and walking" → "books walking" (rule, thay R:OTHER)
  - không đạt: đổi 3/4 ô (> 50%) thiếu []
- **B1** · SYN98F-00010-P10001 · yêu cầu ['R:VERB:SVA'] · đo được ['R:VERB:SVA'] · ✅
  - GEC:    I enjoy reading books and watching movies. Yesterday I watched a movie, and it was very interesting.
  - fluent: I enjoy reading books and watching movies. Yesterday I watched a movie, and it were very interesting.
  - chèn: R:VERB:SVA "was" → "were" (rule)
- **B2** · SYN98F-00011-P10001 · yêu cầu ['R:OTHER', 'R:VERB:SVA', 'R:OTHER'] · đo được ['R:NOUN:NUM', 'M:DET', 'R:OTHER'] · ✅
  - GEC:    I prefer reading books at home. I find it relaxing and a great way to learn new things. The library near my flat is my go-to place.
  - fluent: I prefer reading book at home. I find it relaxing and a great way to learn new things. library near my flat is my go to place.
  - chèn: R:OTHER "The library near my flat is my go-to place" → "The library near my flat is my go to place" (llm1); R:VERB:SVA "I prefer reading books at home." → "I prefer reading book at home." (llm2); M:DET "The library" → "library" (rule, thay R:OTHER)
- **B2** · SYN98F-00012-P10001 · yêu cầu ['M:CONJ'] · đo được ['M:CONJ'] · ✅
  - GEC:    It depends on my mood at the moment. Sometimes I enjoy reading books about other cultures, but recently, I've started playing video games with my friends more often.
  - fluent: It depends on my mood at the moment. Sometimes I enjoy reading books about other cultures recently, I've started playing video games with my friends more often.
  - chèn: M:CONJ "cultures, but recently" → "cultures recently" (rule)
- **B2** · SYN98F-00013-P10001 · yêu cầu ['R:NOUN:NUM', 'U:OTHER', 'U:OTHER', 'U:PRON', 'M:OTHER', 'R:NOUN:NUM', 'U:OTHER'] · đo được ['R:NOUN:NUM', 'U:OTHER', 'U:OTHER', 'R:VERB:FORM', 'R:NOUN:NUM', 'M:OTHER', 'U:PRON'] · ✅
  - GEC:    It depends on the day, but I usually prefer watching movies at home rather than going out. I find it relaxing and don't have to deal with crowds or noisy environments. However, sometimes I feel like I should do something more active to stay fit.
  - fluent: It depends on the day, but I usually prefer watching movie at home rather than going out out. I find it relaxing and relaxing and don't have to dealing with crowds or noisy environment. However, sometimes I feel like I should do something to stay fit I.
  - chèn: R:NOUN:NUM "watching movies" → "watching movie" (llm0); R:NOUN:NUM "noisy environments" → "noisy environment" (llm0); U:OTHER "going out" → "going out out" (llm0); U:OTHER "I find it relaxing" → "I find it relaxing and relaxing" (llm0); U:PRON "I feel like I should do something more active to stay fit" → "I feel like I should do something more active to stay fit I" (llm0); M:OTHER "should do something more active" → "should do something" (llm2); R:VERB:FORM "have to deal" → "have to dealing" (rule, thay U:OTHER)
- **B2** · SYN98F-00014-P10001 · yêu cầu ['U:OTHER', 'R:OTHER', 'R:OTHER', 'R:NOUN:NUM', 'M:PREP'] · đo được ['U:VERB', 'M:PREP', 'U:PREP', 'R:VERB:TENSE', 'R:NOUN:NUM'] · ❌
  - GEC:    Lately, I prefer reading books to relax and learn new things. Recently, I visited Japan and loved exploring Tokyo, which got me into manga and anime.
  - fluent: Lately, I am prefer reading books relax and learn new things. Recently, I visited to Japan and loved exploring Tokyo, which make me into manga and animes.
  - chèn: R:NOUN:NUM "manga and anime" → "manga and animes" (llm2); M:PREP "books to relax" → "books relax" (rule); U:PREP "visited Japan" → "visited to Japan" (rule, thay U:OTHER); R:VERB:TENSE "got" → "make" (rule, thay R:OTHER); U:VERB "I prefer" → "I am prefer" (rule, thay R:OTHER)
  - không đạt: đổi 3/5 ô (> 50%) thiếu []
- **B2** · SYN98F-00015-P10001 · yêu cầu ['R:OTHER', 'R:VERB:SVA', 'U:DET', 'U:OTHER'] · đo được ['R:PREP', 'R:PRON', 'R:PRON', 'U:DET'] · ❌
  - GEC:    On weekends, I usually play video games or watch movies, which helps me relax after busy weeks. Sometimes, though, my phone keeps buzzing with notifications, which can be annoying and distracting.
  - fluent: in weekends, I usually play video games or watch movies, which helps I relax after busy weeks. Sometimes, though, me phone keeps buzzing with the notifications, which can be annoying and distracting.
  - chèn: U:DET "with notifications" → "with the notifications" (rule); R:PREP "On weekends" → "in weekends" (rule, thay R:OTHER); R:PRON "me" → "I" (rule, thay R:VERB:SVA); R:PRON "my" → "me" (rule, thay U:OTHER)
  - không đạt: đổi 3/4 ô (> 50%) thiếu []
- **C1** · SYN98F-00016-P10001 · yêu cầu ['R:VERB:SVA'] · đo được ['R:NOUN:NUM'] · ❌
  - GEC:    I mostly enjoy reading or playing video games to unwind. Like yesterday, I beat a level I've been stuck on for ages. Sometimes I also like tinkering with my bike, getting it ready for a weekend ride with friends.
  - fluent: I mostly enjoy reading or playing video games to unwind. Like yesterday, I beat a levels I've been stuck on for ages. Sometimes I also like tinkering with my bike, getting it ready for a weekend ride with friends.
  - chèn: R:NOUN:NUM "a level" → "a levels" (rule, thay R:VERB:SVA)
  - không đạt: đổi 1/1 ô (> 50%) thiếu []
- **C1** · SYN98F-00017-P10001 · yêu cầu [] · đo được [] · ✅
  - GEC:    I really enjoy reading about farming techniques and environmental issues lately, which helps me a lot with my work. Though I used to spend more time outdoors, now I prefer the peace of indoor activities.
  - fluent: I really enjoy reading about farming techniques and environmental issues lately, which helps me a lot with my work. Though I used to spend more time outdoors, now I prefer the peace of indoor activities.
- **C1** · SYN98F-00018-P10001 · yêu cầu ['R:VERB:FORM', 'R:VERB:FORM'] · đo được ['U:VERB', 'R:PREP'] · ❌
  - GEC:    It depends on what day it is; if it's a weekend, I usually spend time with my brother catching up on local sports news and playing chess, but weekdays, I prefer to work on my shop's online presence.
  - fluent: It depends on what day it is; if it's a weekend, I usually spend time with my brother catching up on local sports news and playing chess, but weekdays, I am prefer to work in my shop's online presence.
  - chèn: R:PREP "on my" → "in my" (rule, thay R:VERB:FORM); U:VERB "I prefer" → "I am prefer" (rule, thay R:VERB:FORM)
  - không đạt: đổi 2/2 ô (> 50%) thiếu []
- **C1** · SYN98F-00019-P10001 · yêu cầu ['U:DET', 'R:DET'] · đo được ['R:DET', 'U:DET'] · ✅
  - GEC:    I'm mostly a homebody, to be honest; I rarely venture out these days. The truth is, I find coding and reading tech blogs way more engaging than most social activities.
  - fluent: I'm mostly the homebody, to be honest; I rarely venture out these days. The truth is, I find coding and the reading tech blogs way more engaging than most social activities.
  - chèn: R:DET "I'm mostly a homebody" → "I'm mostly the homebody" (llm0); U:DET "I find coding and reading tech blogs" → "I find coding and the reading tech blogs" (llm1)
- **C1** · SYN98F-00020-P10001 · yêu cầu ['U:OTHER', 'U:PREP', 'R:PREP'] · đo được ['M:DET', 'M:DET', 'R:PREP'] · ❌
  - GEC:    Well, I usually unwind by reading a good book or catching up on some light TV shows, you know, because it's quite relaxing. Hmm, actually, I find it a bit challenging to maintain social activities since working night shifts can be quite isolating. But hey, I always look forward to grabbing a coffee with friends on my days off to recharge.
  - fluent: Well, I usually unwind by reading a good book or catching up on some light TV shows, you know, because it's quite relaxing. Hmm, actually, I find it bit challenging to maintain social activities since working night shifts can be quite isolating. But hey, I always look forward to grabbing coffee with friends in my days off to recharge.
  - chèn: R:PREP "on my" → "in my" (rule); M:DET "a bit" → "bit" (rule, thay U:OTHER); M:DET "a coffee" → "coffee" (rule, thay U:PREP)
  - không đạt: đổi 2/3 ô (> 50%) thiếu []
