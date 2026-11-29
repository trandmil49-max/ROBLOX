import os, sys, html
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tg, messages as T
kind = sys.argv[1]; chat = os.environ['CHAT_ID']
if kind == 'failed': tg.send(chat, T.FAILED.format(url=os.environ.get('RUN_URL', '')))
elif kind == 'error': tg.send(chat, '❌ <b>Hata ayrıntısı</b>\n<pre>' + html.escape(sys.argv[2][-1800:]) + '</pre>')
elif kind == 'plan': tg.send(chat, sys.argv[2])
