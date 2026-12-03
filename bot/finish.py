"""Final step of a render: sends %100, the download link and (when small enough for Telegram) the video itself."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tg, messages as T
chat = os.environ['CHAT_ID']; out = sys.argv[1]; link = os.environ.get('RELEASE_LINK', '')
info = json.load(open(os.path.join(out, 'info.json')))
tg.send(chat, T.DONE_PCT, note=False)
tg.send(chat, T.DONE_LINK.format(duration=int(info['duration']), size=info['size_mb'], link=link, took=info.get('took_min', '?')))
if info['size_mb'] <= 48:
    tg.send_video(chat, os.path.join(out, 'video.mp4'), caption='🎬', duration=info['duration'], width=1080, height=1920)
