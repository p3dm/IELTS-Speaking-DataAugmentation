# S0 — Kiểm tra lớp fluent tự dựng so với STM fluent

Tổng câu P1 Train: 1400 · có STM: 756 · STM đầy đủ dùng để đối chiếu: 463 · STM có đoạn bị bỏ qua: 293 · không có STM: 644

Khớp sau chuẩn hóa trên STM đầy đủ: 463/463 (100.0%) · DoD ≥ 99%: ✅

Độ phủ STM đầy đủ: 463/756 câu có STM (61.2%); 463/1400 toàn bộ câu P1 (33.1%)

Chuẩn hóa so sánh: chữ thường, bỏ dấu câu và coi dấu gạch nối như khoảng trắng.

Các bản ghi có marker `ignore time segment in scoring` là tham chiếu một phần; không tính là khớp hoặc lệch trong phép so sánh toàn câu. Tỷ lệ khớp cần được đọc cùng độ phủ tham chiếu.

## Ví dụ lệch (tối đa 15)


## Ví dụ STM một phần (không tính vào tỷ lệ khớp)

- `SI114J-00077-P10005`
  - tự dựng: i would say a lot i have a youtube channel who upload music for this channel is focus on electronic dance music or e d m and i think it's very important for them to be recognised in the society because there are so many tracks and artists
  - STM:     i would say a lot IGNORE_TIME_SEGMENT_IN_SCORING this channel is focus on electronic dance music or e d m and i think it's very important for them to be recognised in the society because there are so many tracks and artists
- `SI114J-00077-P10006`
  - tự dựng: i would say a lot because for me it's very important to discover new places but the main reason is that i can feel relaxed so i can be a lot of distracted and i can learn also about new cultures from the people that lives there how they way of life
  - STM:     i would say a lot because for me it's very important to discover new places IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00077-P10007`
  - tự dựng: i would say rafael nadal who is a tennis player and a spanish player and the main reason is that for example i think probably but i think he's very humble and a hard worker because all that he has is
  - STM:     i would say rafael nadal who is a tennis player and a spanish player IGNORE_TIME_SEGMENT_IN_SCORING IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00088-P10006`
  - tự dựng: it depends for example during summer holidays i love to travel i usually go to warm places with my friends but during winter holidays i love to stay in with my family or with my friends and play for example
  - STM:     it depends for example during summer holidays i love to travel i usually go to warm places with my friends IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00132-P10005`
  - tự dựng: i'm really interested in the environment i think that we must respect it because if we want to continue living here we aren't going to have another world to make
  - STM:     i'm really interested in the environment i think that we must respect it IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00132-P10006`
  - tự dựng: i enjoy going to the cinema with them or going to a restaurant to have dinner have lunch and also doing different sport like swimming running or cycling we like spend the weekends
  - STM:     i enjoy going to the cinema with them or going to a restaurant to have dinner have lunch and also doing different sport like swimming running or cycling IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00132-P10007`
  - tự dựng: the most similar person in my family is my father because we love doing sport for example cycling we go cycling together and i started going cycling for
  - STM:     the most similar person in my family is my father because we love doing sport for example cycling we go cycling together IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00134-P10005`
  - tự dựng: so i love to learn about the other countries mainly the countries in the europe because i love the culture and i love the food and everything that it's from italy for example and i love to understand the language the different ones and i would like to learn two
  - STM:     so i love to learn about the other countries mainly the countries in the europe because i love the culture and i love the food and everything that it's from italy for example and i love to understand the language the different ones IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00134-P10006`
  - tự dựng: so first of all i like to do gym and i like to go to practise some yoga and i go for a run every day at least one hour and i love to do that also i love to go to cinema and theatre enjoy a lot of food and
  - STM:     so first of all i like to do gym and i like to go to practise some yoga and i go for a run every day at least one hour and i love to do that also i love to go to cinema and theatre enjoy a lot of food IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00134-P10007`
  - tự dựng: so i think to improve your english you must listen and probably do a course near to your home or even online but i think you have to practice there's with your neighbourhoods or even with a friend speaking with them and listening
  - STM:     IGNORE_TIME_SEGMENT_IN_SCORING but i think you have to practice IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00134-P10008`
  - tự dựng: i would like to be able to speak a different language for example i love italian and latin language for example but it's really difficult for me but i know a lot of people can do it easily but i can't do that if i could do it would be
  - STM:     i would like to be able to speak a different language for example i love italian and latin language for example but it's really difficult for me but i know a lot of people can do it easily but i can't do that IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00147-P10005`
  - tự dựng: i'm really interested in learning about other countries and other cultures i love to travel is one of my biggest hobbies and always that i have some time i like to travel mostly to asia because i think they have a really different
  - STM:     i'm really interested in learning about other countries and other cultures i love to travel is one of my biggest hobbies IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00147-P10006`
  - tự dựng: at my leisure time i like to go to the beach here in valencia we have a really nice weather so we can go to the beach from may to september i love to go there play football and that
  - STM:     at my leisure time i like to go to the beach here in valencia we have a really nice weather so we can go to the beach from may to september IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00147-P10007`
  - tự dựng: when i am willing to improve my english one of the things that i think it works better is to use this application speak and improve also i like to use a writing application called writing and improve i think that way i could improve my english without moving
  - STM:     when i am willing to improve my english one of the things that i think it works better is to use this application speak and improve also i like to use a writing application called writing and improve IGNORE_TIME_SEGMENT_IN_SCORING
- `SI114J-00149-P10007`
  - tự dựng: in my opinion the best way is reading why reading because when you are reading you discover new words and also the words that you know before you are knowing how to put in a context and also you are knowing the grammar structure the grammatical
  - STM:     in my opinion the best way is reading why reading because when you are reading you discover new words and also the words that you know before you are knowing how to put in a context IGNORE_TIME_SEGMENT_IN_SCORING
