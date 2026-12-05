# Roblox video botu (İngilizce: In This Town + Gorilla Dad)

Telegram'a **MP3 seslendirmeni** ve **story.json** dosyasını gönder. Başka bir şey yapma. Bot "çizim başlıyor, tahmini süre" der,
%25 / %50 / %75 / %100 yazar ve **videoyu** gönderir. Hata, yeniden deneme, parça listesi mesajı yok.

**Video:** 1080x1920, 60 kare/saniye, her 0,55-1,0 saniyede sert kamera kesmesi (alçak, yüksek, tepeden, yakın, geniş açılar),
cümlede geçen her nesne o kelime söylenirken kamerada. Altyazı tek kelime, beyaz, kadrajın alt kısmında. Müzik: In This Town'da 1,5 kat hızlı
arka plan müziği %20 (ses %80), Gorilla Dad'da müzik yok.

**Komutlar:** `/status` (genel ilerleme), `/test` (kısa deneme), `/devam`, `/cancel`, `/clear`, `/id`.

**Nasıl çalışır:** `cron-job.org` her 2 dakikada `poll` iş akışını uyandırır. Videolar sırayla çizilir (kuyruk). Hazırlık adımı sesi
kelimelere hizalar ve videoyu 5 saniyelik parçalara böler, en fazla 16 makine parçaları aynı anda çizer (4 makine botun hızlı cevap vermesi
için boş kalır), birleştirme adımı renk, altyazı ve müziği ekler ve videoyu Telegram'a gönderir.

**Dosyalar:** `bot/` Telegram botu, `pack/engine.txt` motor sürümü, `pack/overlay/` bizim eklemelerimiz (karakterler, yaratıklar,
kamera yönetmeni, altyazı, parçalı çizim), `.github/workflows/`, `docs/KURULUM.md`, `docs/KARAKTER_LISTESI.md`. Ayrıntı: `NOTICE.md`.
