# Master prompt için kısa kurallar (İngilizce videolar)

- `meta.lang` hep `"en"`, `meta.music` In This Town için `true`, Gorilla Dad için `false`.
- In This Town: 1:30 - 2:50. Gorilla Dad: 0:40 - 1:10.
- Karakterler `docs/KARAKTER_LISTESI.md` içinden aynen. In This Town ve Gorilla Dad havuzları ayrı. Yaratıklar `turkeys` listesinde.
- Cümlede geçen her nesne o sahnenin `props` listesinde, cümledeki kelimeyle aynı `name` ile olmalı. Sistem o kelime söylenirken kamerayı nesneye çevirir.
- Kamera: sistem kendisi her 0,55 - 1,0 saniyede sert kesme yapar ve açıları (alçak, yüksek, tepeden, yakın, geniş) kendisi seçer. `shots` yazmak gerekmez.
- Hava durumu / gün zamanı her hikâyede kendiliğinden değişir (gündüz, gün batımı). İstenirse beat'e `"look": "dusk"` yazılır.
