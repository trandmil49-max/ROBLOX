# story.json özeti

```
{
  "lang": "tr",
  "cast": {"ben": "ahmet_cocuk", "anne": "fatma_anne"},      rol -> karakter (docs/KARAKTER_LISTESI.md)
  "beats": [
    {"text": "Sahnede seslendirmenin söyleyeceği kelimeler, sırayla.",
     "set": "school_front",                                      mekân (bilinmeyen mekân otomatik baseplate olur)
     "place": {"ben": [-6, 0.5, 20], "anne": [6, 0.5, -20]},     x, y, yön (0 = kameraya bakar)
     "do": [{"who": "ben", "do": "wave", "at": "w2"}],           w2 = sahnenin 3. kelimesi
     "props": [{"name": "bilgisayar", "pos": [1, 3, 0.8], "size": [1, 0.8, 0.6], "color": "#444"}],
     "turkeys": [{"id": "k1", "style": "kedi", "at": [3, 2, 0]}],
     "life": [4, 2]}                                             figüran yürüyen, duran grup sayısı
  ],
  "new_characters": [ ... ]     (isteğe bağlı) listede olmayan özel karakter, bkz. make_character.py
}
```

* Kamera, altyazı, renk, müzik sistem tarafından yapılır; `shots` yazmak şart değil.
* Hata ya da sahneleme uyarısı Telegram'a gönderilmez, sistem kendisi düzeltir (`repair_log.txt` içinde kayıt tutulur).
* Her videonun ilk sahnesi dış mekânsa giriş yürüyüşü otomatik eklenir (`"intro": false` ile kapatılır).
