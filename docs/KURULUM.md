# Kurulum (mevcut repoyu güncelleme)

Yeni repo açmana, yeni anahtar almana, ayar değiştirmene **gerek yok**. Telegram anahtarı, ALLOWED_CHAT_ID, TOKEN_EXPIRES
ve cron-job.org olduğu gibi kalır. Sadece dosyalar yenilenir. Bu paket **sadece İngilizce videolar** içindir
(In This Town + Gorilla Dad). Türkçe için ayrı repo ve ayrı zip gelecek.

## Adım adım
1. Zip'i aç, içindeki dosyaları bir klasöre çıkar.
2. GitHub'da repona gir. **Add file → Upload files** de.
3. Zip'ten çıkan **bütün klasör ve dosyaları** (`.github`, `assets`, `bot`, `docs`, `pack`, `tests`, `README.md` ...) sürükle bırak.
4. En altta **Commit changes** düğmesine bas. Aynı isimli dosyalar kendiliğinden yenilenir.
5. Telefonda `.github` klasörü görünmüyorsa: repoda `.github/workflows/render.yml` dosyasını aç, kalem simgesine bas, içindekileri sil,
   zip'teki `render.yml` içeriğini yapıştır, **Commit changes** de. (`poll.yml` değişmedi.)
6. Eski Türk karakter dosyası artık kullanılmıyor: `pack/overlay/gh/characters_tr.json` dosyasını silebilirsin (silmesen de zararsız).
7. Telegram'a `/clear` yaz (eski sırayı temizler). Sonra `/test` yaz.

## Her video için
1. MP3 seslendirmeni Telegram'a gönder.
2. Claude'un verdiği `story.json` dosyasını gönder.
3. Bot "Çizim başlıyor, tahmini süre" der. Sonra %25, %50, %75, %100 yazar ve **videoyu** gönderir. Başka mesaj yok.
   - `/status`: sadece genel ilerleme.
   - Bir parça bozulursa sistem onu sessizce yeniden çizer.
   - Videolar **sırayla** çizilir: birini gönderdikten sonra diğerini hemen gönderebilirsin, sıraya girer.
