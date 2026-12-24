# Build the sharded search site from the text store.
# usage: build_full.py TEXTDIR CATALOGDIR OUTDIR
# Output: OUTDIR/catalog.json, OUTDIR/idx/NNN.gz (256 token buckets), OUTDIR/txt/NNN.gz (text shards)
import json, re, gzip, os, sys, glob, hashlib, collections
textd, catd, outd = sys.argv[1:4]
os.makedirs(outd + '/idx', exist_ok=True); os.makedirs(outd + '/txt', exist_ok=True)
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
JUNK = re.compile('[֑-ׇ"\'״׳`’�]')
PRE = set('ובהלכמשד')
def norm(s): return JUNK.sub('', s).translate(FIN).lower()
def variants(w):
    out = {w}; i = 0
    while i < 3 and len(w) - i > 2 and w[i] in PRE:
        i += 1; out.add(w[i:])
    return out
def bucket(k):  # must match the page's JS: sum of char codes of first 2 chars, mod 256
    return sum(ord(c) * (31 if i == 0 else 1) for i, c in enumerate(k[:2])) % 256
def year(*ss):
    for s in ss:
        m = re.search(r'\b(57[0-9]{2})\b', s or '')
        if m: return int(m.group(1))
    return None
key = lambda u: hashlib.sha1(u.encode()).hexdigest()[:16]

tesh = json.load(open(f'{catd}/teshura.json'))
drive = json.load(open(f'{catd}/drive.json'))['files']
extra = json.load(open(f'{catd}/extra.json')) if os.path.exists(f'{catd}/extra.json') else []
docs = []
for t in tesh + extra:
    docs.append({'t': re.sub(r'\.pdf$', '', t['title'], flags=re.I).replace('�', ''), 'u': t['url'].replace(' ', '%20'),
                 's': t.get('src', 'T'), 'y': year(t['title']), 'k': key(t['url'])})
for f in drive:
    p = f['path'].strip('/')
    du = 'https://drive.google.com/file/d/%s/view' % f['id']
    docs.append({'t': re.sub(r'\.pdf$', '', f['title'], flags=re.I).replace('�', ''), 'u': du,
                 's': 'D', 'y': year(p.split('/')[0] if p else '', f['title']), 'p': p, 'k': key(du)})

post = collections.defaultdict(list)
pid = 0; shard = []; shard_bytes = 0; shard_no = 0; SHARD_MAX = 900_000
def flush():
    global shard, shard_bytes, shard_no
    if not shard: return
    with open(f'{outd}/txt/{shard_no:03d}.gz', 'wb') as fh:
        fh.write(gzip.compress(json.dumps(dict(shard), ensure_ascii=False, separators=(',', ':')).encode(), 9))
    shard = []; shard_bytes = 0; shard_no += 1
import datetime
def up(s):
    try: return datetime.datetime.strptime(s, '%d %B %Y').date().isoformat()
    except Exception: return '0000'
for d, t in zip(docs, tesh + extra): d['_u'] = up(t.get('uploaded', ''))
full = 0
order = sorted((i for i, d in enumerate(docs) if 'k' in d and os.path.exists(f"{textd}/{d['k']}.json.gz")), key=lambda i: (docs[i].get('_u', '0000'), docs[i]['k']))
for di in order:
    d = docs[di]
    pages = json.loads(gzip.decompress(open(f"{textd}/{d['k']}.json.gz", 'rb').read()))['pages']
    texts = [p['t'].replace('\ufffd', '') for p in pages]
    d['f'] = pid; d['n'] = len(pages); d['o'] = [i + 1 for i, p in enumerate(pages) if p['ocr']]
    for t in texts:
        for w in set(re.findall(r'[\u05d0-\u05eaa-z0-9]{2,}', norm(t))):
            for v in variants(w): post[v].append(pid)
        pid += 1
    if shard_bytes > SHARD_MAX: flush()
    d['x'] = shard_no; shard.append((d['k'], texts)); shard_bytes += sum(len(t.encode()) for t in texts) // 3
    full += 1
flush()
for d in docs:
    d.pop('_u', None)
    if 'n' not in d: d.pop('k', None)
buckets = collections.defaultdict(dict)
for k, ids in post.items():
    prev = 0; o = []
    for i in ids: o.append(i - prev); prev = i
    buckets[bucket(k)][k] = ','.join(map(str, o))
for b in range(256):
    with open(f'{outd}/idx/{b:03d}.gz', 'wb') as fh:
        fh.write(gzip.compress(json.dumps(buckets.get(b, {}), ensure_ascii=False, separators=(',', ':')).encode(), 9))
json.dump({'docs': docs, 'pages': pid, 'full': full, 'built': __import__('datetime').date.today().isoformat()},
          open(f'{outd}/catalog.json', 'w'), ensure_ascii=False, separators=(',', ':'))
tot = sum(os.path.getsize(f) for f in glob.glob(f'{outd}/*/*.gz'))
print('docs', len(docs), 'full', full, 'pages', pid, 'vocab', len(post), 'txt shards', shard_no, 'total MB', round(tot / 1e6, 1))
