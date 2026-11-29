"""Offline test of the Telegram pairing logic (no network). Run: python3 tests/test_bot.py"""
import os, sys, time, tempfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'bot')); sys.path.insert(0, os.path.join(ROOT, 'engine'))
os.environ.update(TELEGRAM_BOT_TOKEN='x', ALLOWED_CHAT_ID='42', STATE_DIR=tempfile.mkdtemp())
import tg, poll
sent = []; dispatched = []
tg.send = lambda chat, text, note=True, **k: sent.append(text)
tg.dispatch = lambda wf, inputs, ref=None: dispatched.append((wf, inputs)) or True
tg.download = lambda fid, dest: (open(dest, 'w').write(STORY) or dest)
STORY = "In this town, everyone walks upside down. My name is Max and I love my dog. One night my mom screamed in the basement!\n" * 3
msg = lambda **k: dict(chat=dict(id=42), **k)

def scenario_audio_then_pasted_text():
    sent.clear(); dispatched.clear(); st = {}
    poll.handle(msg(audio=dict(file_id='A1', file_size=1000)), st)
    assert 'Sesi aldım' in sent[-1]
    poll.handle(msg(text=STORY[:150]), st); poll.handle(msg(text=STORY[150:]), st)     # pasted text split in two messages
    poll.settle(st); assert not dispatched, 'must wait until the paste is complete'
    for c in st.values(): c['parts_ts'] -= 10
    poll.settle(st); assert len(dispatched) == 1 and dispatched[0][1]['audio_file_id'] == 'A1'

def scenario_story_file_then_audio():
    sent.clear(); dispatched.clear(); st = {}
    poll.handle(msg(document=dict(file_id='D1', file_name='senaryo.txt', file_size=500)), st)
    assert 'Senaryoyu aldım' in sent[-1] and not dispatched
    poll.handle(msg(audio=dict(file_id='A2', file_size=1000)), st)
    assert len(dispatched) == 1 and dispatched[0][1]['audio_file_id'] == 'A2'

def scenario_stranger_and_commands():
    sent.clear(); dispatched.clear(); st = {}
    poll.handle(dict(chat=dict(id=7), text='hello'), st); assert 'özel' in sent[-1]
    poll.handle(msg(text='/test'), st); assert dispatched[0][1]['mode'] == 'demo'

if __name__ == '__main__':
    scenario_audio_then_pasted_text(); scenario_story_file_then_audio(); scenario_stranger_and_commands(); print('bot tests passed')
