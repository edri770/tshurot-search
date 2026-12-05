# Refresh the teshura.com/teshurapdf listing. usage: fetch_teshura.py OUT.json
import re, json, html, sys, urllib.request, urllib.parse
h = urllib.request.urlopen('https://www.teshura.com/teshurapdf/index.php', timeout=60).read().decode('utf-8', 'replace')
rows = re.findall(r'href="([^"]*?\.pdf)"', h)
sz = re.findall(r'\.pdf</a>.*?</td>\s*<td[^>]*>([^<]*)</td>\s*<td[^>]*>([^<]*)</td>', h, re.S)
items = []
for r, (s, dt) in zip(rows, sz):
    u = urllib.parse.urljoin('https://www.teshura.com/teshurapdf/', html.unescape(r))
    items.append({'url': u, 'title': urllib.parse.unquote(u.rsplit('/', 1)[1]), 'size': s, 'uploaded': dt})
assert len(items) > 1000, len(items)
json.dump(items, open(sys.argv[1], 'w'), ensure_ascii=False)
print('teshura items', len(items))
