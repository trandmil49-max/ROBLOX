# Kurulum (mevcut repoyu güncelleme)

Yeni repo açmana, yeni anahtar almana, ayar değiştirmene **gerek yok**. Telegram anahtarı, ALLOWED_CHAT_ID, TOKEN_EXPIRES
ve cron-job.org olduğu gibi kalır. Sadece dosyalar yenilenir.

## Adım adım (telefondan ya da bilgisayardan)
1. Zip dosyasını aç, içindeki dosyaları bir klasöre çıkar.
2. GitHub'da repona gir (`ROBLOX`). **Add file → Upload files** de.
3. Zip'ten çıkan **bütün klasör ve dosyaları** (`.github`, `assets`, `bot`, `docs`, `pack`, `README.md` ...) sürükle bırak. Toplam 43 dosya, tek seferde yüklenir.
4. En altta **Commit changes** düğmesine bas. Aynı isimli dosyalar kendiliğinden yenilenir.
5. Telefonda `.github` klasörü görünmüyorsa: repoda `.github/workflows/render.yml` dosyasını aç, kalem simgesine bas, içindekileri sil, zip'teki `render.yml` dosyasının içeriğini yapıştır, **Commit changes** de. (`poll.yml` değişmedi.)
6. Telegram'a `/test` yaz. Hızlı demo video gelirse sistem çalışıyor demektir.

## Silinebilecek eski dosyalar (silmesen de olur, zararsızlar)
`engine/` klasörü, `examples/` klasörü, `requirements-plan.txt`, `pack/update-0001.tar.gz`, `pack/gh/`, `pack/assets/`,
`pack/audio_tools/`, `pack/bounce/`, `pack/tests/`, `pack/CUSTOM.md`, `pack/CUSTOM_example_characters.json`.
Silmek için dosyayı aç, sağ üstteki üç nokta → **Delete file** (klasör için **Delete directory**).

## Her video için yapacağın
1. MP3 seslendirmeni Telegram'a gönder.
2. Claude'un verdiği `story.json` dosyasını gönder.
3. Bitti. İlerleme mesajları gelir, video bağlantısı ve videonun kendisi Telegram'a düşer.
   - `/status` yaz: ilerleme çubuğu ve hangi 5 saniyelik parçanın çizildiği görünür.
   - Bir parça bozulursa sistem onu **kendiliğinden** 5 kereye kadar yeniden dener. Hepsi bitmeden video verilmez.
   - 5 denemede de olmazsa Telegram'a haber gelir. `/devam` yaz, sadece eksik parçalar yeniden çizilir.

## Üç kanal için (sonra)
Her kanal için ayrı repo + ayrı Telegram botu + ayrı cron-job.org işi gerekir. Aynı GitHub hesabındaki repolar aynı
20 makineyi paylaşır. İngilizce paketleri bu Türkçe paket beğenilince hazırlanacak.
