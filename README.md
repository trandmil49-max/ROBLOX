# Roblox video botu (Türkçe)

Telegram'a **MP3 seslendirmeni** ve **story.json** dosyasını gönder. Başka bir şey yapma: video arka planda hazırlanır,
ilerleme çubuğu gelir, bitince videonun indirme bağlantısı ve videonun kendisi Telegram'a düşer.

**Komutlar:** `/status` (ilerleme çubuğu, şu an hangi 5 saniyelik parça çiziliyor), `/devam` (başarısız olan işi kaldığı
yerden sürdür), `/cancel`, `/clear`, `/test` (hızlı demo), `/testhd`, `/id`.

**Nasıl çalışır:** `cron-job.org` her 2 dakikada `poll` iş akışını uyandırır, bot Telegram'ı dinler. MP3 ve `story.json`
gelince `render` başlar:
1. Hazırlık: ses kelimelere hizalanır, sahneleme uyarıları sessizce kendiliğinden düzeltilir, video ~5 saniyelik parçalara bölünür.
2. En fazla 20 makine parçaları aynı anda çizer. Bir parça bozulursa sadece o parça yeniden çizilir.
3. Birleştirme: renk, tek kelimelik altyazı, müzik (%80 ses, %20 müzik).

**Dosyalar**
- `bot/` Telegram botu
- `pack/engine.txt` hangi motor sürümünün kullanıldığı
- `pack/overlay/` bizim eklemelerimiz (karakterler, hayvanlar, kamera düzeltici, altyazı, parçalı çizim)
- `.github/workflows/` `poll.yml` ve `render.yml`
- `docs/KURULUM.md` adım adım kurulum, `docs/KARAKTER_LISTESI.md` 600+ Türk karakter

Ayrıntı için `NOTICE.md`.
