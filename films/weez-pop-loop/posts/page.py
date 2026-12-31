"""A real 2001 newsgroup post set as plain monospaced text on cream, with names and emails left out.
Usage: python3 page.py INDEX OUT.png"""
import json, sys, os, textwrap, datetime
from PIL import Image, ImageDraw, ImageFont
p = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'posts.json')))[int(sys.argv[1])]
W, H = 1920, 1080; im = Image.new('RGB', (W, H), '#efeadf'); d = ImageDraw.Draw(im)
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSansMono{b}.ttf', s)
ink, dim = '#1a1816', '#8b857a'; x, y = 250, 210
day = datetime.date.fromisoformat(p['date']).strftime('%d %b %Y')
for k, v in (('Newsgroups', p['group']), ('Date', day), ('From', '\u2588'*14)):
    d.text((x, y), k+':', font=f(26), fill=dim); d.text((x+230, y), v, font=f(26), fill=dim if k == 'From' else ink); y += 44
d.text((x, y), 'Subject:', font=f(26), fill=dim); d.text((x+230, y-4), p['subject'], font=f(34, '-Bold'), fill=ink); y += 74
d.line((x, y, W-x, y), fill='#c9c2b4', width=2); y += 50
for para in p['body'].split('\n\n'):
    for l in textwrap.wrap(' '.join(para.split()), 68)[:9]: d.text((x, y), l, font=f(32), fill=ink); y += 52
    y += 30
im.save(sys.argv[2])
