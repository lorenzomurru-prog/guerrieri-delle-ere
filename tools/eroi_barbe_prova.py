# prova: ogni uomo con le 3 scelte di barba, senza e con il primo elmo -> scratchpad/barbe_prova.jpg
import json, sys
from PIL import Image, ImageChops
E = json.load(open('assets/eroi/elmi.json')); V = json.load(open('tools/protagonisti_varianti.json')); O = json.load(open('tools/eroe_oggetti.json'))
ART = {'celti': 'baffi', 'germani': 'barba', 'arabi': 'barba'}
def comp(body, w, ids):
    im = Image.open(f'assets/eroi/{body}_{w}.webp').convert('RGBA'); c = Image.new('RGBA', (im.width + 200, im.height + 200)); c.paste(im, (100, 100))
    for i in ids:
        x, y, bw, bh = E[body][i][w]; sz = (max(1, round(bw)), max(1, round(bh))); p = (round(x) + 100, round(y) + 100)
        hole = Image.new('L', c.size, 0); hole.paste(Image.open(f'assets/eroi/elmi/{body}_{i}_m.webp').convert('RGBA').resize(sz).split()[-1], p)
        c.putalpha(ImageChops.subtract(c.split()[-1], hole)); c.alpha_composite(Image.open(f'assets/eroi/elmi/{body}_{i}.webp').convert('RGBA').resize(sz), p)
    t = Image.new('RGBA', c.size, (70, 70, 95, 255)); t.alpha_composite(c); t = t.crop(t.getbbox()); t.thumbnail((200, 240)); return t
tiles = []
for pop in ['romani', 'celti', 'germani', 'arabi', 'greci', 'giapponesi', 'mongoli', 'africani']:
    body = pop + '_m'; w = V['def'][body]; el = O['elmi'][pop][0][0]
    for hel in ['', el]:
        for b in ['no', 'baffi', 'barba']:
            L = ([] if b == ART.get(pop, 'no') else ['f_' + b]) + ([hel] if hel else [])
            tiles.append(comp(body, w, L))
cols = 6; s = Image.new('RGB', (cols * 200, (len(tiles) + cols - 1) // cols * 240), (40, 40, 60))
for i, t in enumerate(tiles): s.paste(t.convert('RGB'), ((i % cols) * 200 + (200 - t.width) // 2, (i // cols) * 240 + 240 - t.height))
s.save('/private/tmp/claude-501/s/571995040962/scratchpad/barbe_prova.jpg', quality=82)
