# Roblox video bot

Telegram'dan MP3 + `story.json` gönder, GitHub'da çizilen 1080p dikey video geri gelsin.

**Nasıl çalışır:** `cron-job.org` her 2 dakikada `poll` iş akışını uyandırır, bot Telegram'ı dinler. MP3 ve
`story.json` gelince `render` başlar: ses kelimelere hizalanır, video en fazla 20 makineye bölünüp paralel çizilir
(her zaman en son Blender sürümüyle), sonra renk, tek kelimelik altyazı ve ses (%80 ses, %20 müzik, efekt yok) eklenir.

**Komutlar:** `/test` hızlı demo, `/testhd` 1080p demo, `/status`, `/cancel`, `/clear`, `/id`.

**Dosyalar**
- `bot/` Telegram botu
- `pack/engine.txt` hangi motor sürümünün kullanıldığı
- `pack/update-NNNN.tar.gz` bizim eklemelerimiz (yeni karakter, dünya, ayar). Yenisi gelince `pack/` klasörüne yükle
- `.github/workflows/` `poll.yml` ve `render.yml`

Ayrıntı için `NOTICE.md`.
