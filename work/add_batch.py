"""バッチ(JSON)を extra.json に取り込み、extra.js を書き出す。
使い方: python3 add_batch.py batch_N.json
バッチ形式: [{"url":..., "ref_title":..., "title":"英題", "ja":"邦題", "year":2020, "type":"game",
             "desc":"一言説明", "imp":3,
             "artists":[["Name", "Concept Artist", "画像URL or ''"], ...]}]
"""
import json, re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXTRA = os.path.join(HERE, 'extra.json')
data = json.load(open(EXTRA)) if os.path.exists(EXTRA) else {"artists": {}, "works": []}

# 既存 data.js のアーティスト（英名→id）
base = open(os.path.join(ROOT, 'data.js'), encoding='utf-8').read()
base_artists = {}
for m in re.finditer(r'^\s{4}(\w+):\s+\{ name: "((?:[^"\\]|\\.)*)"', base, re.M):
    base_artists[m.group(2).replace('\\"', '"').lower()] = m.group(1)
base_titles = {m.group(1).lower() for m in re.finditer(r'title: "((?:[^"\\]|\\.)*)", ja:', base)}

def slug(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')[:40] or 'x'

def artist_id(name, ja=''):
    key = name.lower()
    if key in base_artists: return base_artists[key]
    aid = 'x_' + slug(name)
    if aid not in data['artists']:
        data['artists'][aid] = {"name": name, "ja": ja or name, "born": None, "country": "", "bio": ""}
    return aid

added = merged = 0
rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()] if sys.argv[1].endswith('.jsonl') else json.load(open(sys.argv[1]))
for b in rows:
    src = "ArtStation Magazine「%s」" % b['ref_title'] if 'artstation.com' in b['url'] else b['ref_title']
    src = b.get('src', src)
    credits = {}
    for ent in b['artists']:
        name, role, img = ent[:3]
        aid = artist_id(name.strip(), ent[3] if len(ent) > 3 else '')
        c = credits.setdefault(aid, {"a": aid, "role": role, "pieces": []})
        if img:
            c['pieces'].append({"title": "%s のコンセプトアート" % b['ja'], "img": img, "source": src, "sourceUrl": b['url']})
    if not credits: continue
    ex = next((w for w in data['works'] if w['title'].lower() == b['title'].lower()), None)
    if ex:
        for c in credits.values():
            e2 = next((k for k in ex['credits'] if k['a'] == c['a']), None)
            if e2: e2['pieces'] += c['pieces']
            else: ex['credits'].append(c)
        merged += 1; continue
    wid = 'x_' + slug(b['title'])
    data['works'].append({"id": wid, "title": b['title'], "ja": b['ja'], "year": b['year'], "type": b['type'],
                          "imp": b.get('imp', 3), "desc": b.get('desc', ''), "ref": b['url'], "refTitle": src,
                          "credits": list(credits.values())})
    if b['title'].lower() in base_titles: merged += 1
    else: added += 1
json.dump(data, open(EXTRA, 'w'), ensure_ascii=False, indent=0)
with open(os.path.join(ROOT, 'extra.js'), 'w', encoding='utf-8') as f:
    f.write('// 出典つきで追加した作品（work/add_batch.py が生成）\nwindow.CA_EXTRA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
new_titles = {w['title'].lower() for w in data['works']} - base_titles
print('added', added, 'merged', merged, 'extra works total', len(data['works']), 'site total', len(base_titles) + len(new_titles), 'artists', len(data['artists']))
