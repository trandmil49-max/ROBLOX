# Claude'a (story.json yazan) not

Bunu master prompt'a ekle ya da Claude'a her seferinde ver. Sistem story.json'daki sorunları kendiliğinden düzeltir,
ama şu kurallar sonucu en iyi yapar.

1. `"lang": "tr"` yaz.
2. Karakter adlarını `docs/KARAKTER_LISTESI.md` içinden **aynen** kullan (`ahmet_cocuk`, `fatma_anne`, `kasap_...`).
   `cast`: `{"ben": "ahmet_cocuk", "anne": "fatma_anne"}`. Listede olan karakter için `new_characters` yazma.
3. Cümlede geçen her önemli nesneyi o sahnenin `props` listesine, cümlede geçen kelimeyle **aynı kökte** bir `name` ile ekle
   (`"name": "bilgisayar"`). Sistem o kelime söylenirken kamerayı nesneye çevirir.
4. Hayvanlar `turkeys` listesinde, stili Türkçe yazılabilir: `kedi`, `martı`, `tavuk`, `horoz`, `ördek`, `koyun`, `keçi`, `inek`,
   `eşek`, `at`, `tavşan`, `kaplumbağa`, `köpek`, `güvercin`. Renk için `kedi:#d98c3f` gibi.
5. İlk sahne dış mekân ise (`school_front`, `driveway`, `park`, `baseplate`) video otomatik olarak karakterlerin kameraya
   doğru yürüdüğü giriş animasyonuyla başlar. İstemezsen ilk sahneye `"intro": false` yaz.
6. Kamera açısı yazmak zorunda değilsin, `shots` boş kalabilir. Sistem en temiz açıyı kendisi seçer.
