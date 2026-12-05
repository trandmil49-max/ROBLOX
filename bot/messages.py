"""Every text the bot can send (Turkish, HTML parse mode). The owner only ever sees: the start notice (with the time
estimate), %25 / %50 / %75 / %100, the video itself, and answers to commands. Failures and retries are silent."""

HELP = (
    "🎬 <b>Roblox Video Botu</b>\n\n"
    "Sırayla gönder: önce <b>MP3</b>, sonra <b>story.json</b>.\n"
    "İkisi de gelince çizim kendiliğinden başlar, bitince video buraya gelir.\n\n"
    "/status – genel ilerleme\n"
    "/test – 15 saniyelik hızlı deneme\n"
    "/cancel – çizimi durdur\n"
    "/clear – bekleyen dosyaları ve sırayı sil\n"
    "/devam – takılan işi sürdür"
)
NOT_ALLOWED = "⛔ Bu bot özel kullanım içindir."
ID_TEXT = "🆔 Sohbet numaran: <code>{chat_id}</code>\nBunu GitHub'da <b>ALLOWED_CHAT_ID</b> secret'ı olarak kaydet."
NEED_ID = ("🔐 Güvenlik için bot henüz sadece sahibine bağlı değil.\n"
           "Sohbet numaran: <code>{chat_id}</code>\nGitHub → Settings → Secrets → <b>ALLOWED_CHAT_ID</b> adıyla kaydet, sonra tekrar dene.")
NEED_PLAN = "📄 Bu düz bir metin. Bana <b>story.json</b> dosyasını (belge olarak) gönder."
BAD_STORY = "⚠️ story.json okunamadı ya da içinde sahne yok. Claude'dan aldığın dosyayı değiştirmeden gönder."
TOO_BIG = "⚠️ story.json çok büyük ({kb} KB). En fazla {limit} KB olabilir."
AUDIO_TOO_BIG = "⚠️ Ses dosyası çok büyük (en fazla 20 MB). Daha düşük bitrate'li bir MP3 gönder."
CLEARED = "🧹 Bekleyen dosyalar ve sıra silindi."

START = "🎬 Çizim başlıyor.\n⌛ Tahmini süre hesaplanıyor…"
START_ETA = "🎬 Çizim başlıyor.\n⌛ Tahmini süre: ~{eta} dk"
QUEUED = "🎬 Alındı, sıraya girdi. Önceki video bitince çizim başlayacak."
PROGRESS = "⏳ <b>%{pct} bitti</b>, %{left} kaldı"
DONE_PCT = "✅ <b>%100 bitti</b>"
DONE_LINK = "🎬 Video hazır ama Telegram'a sığmadı.\n🔗 {link}"

STATUS = "🎬 <b>Genel ilerleme: %{pct}</b>\n{bar}"
STATUS_QUEUE = "⏳ Sırada bekleyen: {n} video"
NO_JOBS = "Çalışan iş yok."
CANCELLED = "🛑 Çizim durduruldu."
RESUMED = "▶️ Kaldığı yerden devam ediyorum."
NOTHING_TO_RESUME = "Devam ettirilecek iş yok."
GAVE_UP = "⚠️ Bu video çizilemedi. <b>/devam</b> yaz, kaldığı yerden bir kez daha deneyeyim."
