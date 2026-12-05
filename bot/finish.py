"""Final step of a render: '%100', then the finished video itself with its title and hashtags as the caption.
Only when Telegram refuses the file (too big / network) the owner gets the download link instead."""
import os, sys, json, html
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tg, messages as T


def caption_of(info):
    title = (info.get('title') or '').strip(); tags = (info.get('hashtags') or '').strip()
    return '\n\n'.join(html.escape(x) for x in (title, tags) if x) or '🎬'


def main():
    chat = os.environ['CHAT_ID']; out = sys.argv[1]; link = os.environ.get('RELEASE_LINK', '')
    info = json.load(open(os.path.join(out, 'info.json')))
    tg.send(chat, T.DONE_PCT)
    path = os.path.join(out, info.get('tg_file', 'video.mp4'))
    ok = os.path.getsize(path) <= 49 * 1024 * 1024 and tg.send_video(chat, path, caption=caption_of(info), duration=info['duration'], width=1080, height=1920)
    if not ok and link: tg.send(chat, T.DONE_LINK.format(link=link))


if __name__ == '__main__': main()
