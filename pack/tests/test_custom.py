"""Offline test of the character builder: python tests/test_custom.py"""
import os, sys, json, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gh'))
import make_character as M
out = tempfile.mkdtemp()
M.build({'name': 'unit_test_char', 'like': 'dad', 'skin': '#c68a5e', 'shirt': {'style': 'hoodie', 'color': '#336'}, 'hat': {'type': 'fez'}, 'face_hair': {'type': 'beard'}}, out)
d = os.path.join(out, 'unit_test_char'); av = json.load(open(os.path.join(d, 'avatar.json')))
assert os.path.getsize(os.path.join(d, 'body.png')) > 10000 and len(av['accessories']) == 2 and av['name'] == 'unit_test_char'
print('custom character tests passed')
