# Process all teshura.com PDFs that have no text JSON yet. Resumable.
# usage: run_all.py LIST.json OUTDIR TMPDIR TOOLSDIR
import json, sys, os, hashlib, time, subprocess, urllib.request, urllib.parse, threading, queue, socket
socket.setdefaulttimeout(120)  # a site that stops answering must not hang the run
lst, outd, tmpd, tools = sys.argv[1:5]
os.makedirs(tmpd, exist_ok=True)
items = json.load(open(lst))
key = lambda u: hashlib.sha1(u.encode()).hexdigest()[:16]
todo = [x for x in items if not os.path.exists(f"{outd}/{key(x['url'])}.json.gz")]
print('todo', len(todo), flush=True)
q = queue.Queue(maxsize=6)
BUDGET = float(os.environ.get('MAX_SECONDS', '1e12')); T0 = time.time()
def dl():
    for x in todo:
        if time.time() - T0 > BUDGET: print('time budget reached', flush=True); break
        k = key(x['url']); fn = f'{tmpd}/{k}.pdf'
        for i in range(3):
            try:
                u = urllib.parse.quote(x['url'], safe=':/%')
                urllib.request.urlretrieve(u, fn); break
            except Exception as e:
                print('dl fail', x['title'], e, flush=True); time.sleep(5 * (i + 1)); fn = None
        if fn and os.path.exists(fn): q.put((k, fn, x))
        time.sleep(1.0)
    for _ in range(4): q.put(None)
def work():
    while True:
        it = q.get()
        if it is None: return
        k, fn, x = it
        tmpout = f'{tmpd}/{k}.json'
        r = subprocess.run(['python3', '-I', f'{tools}/extract.py', fn, tmpout], capture_output=True, text=True, env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
        if os.path.exists(tmpout):
            d = {'url': x['url'], 'title': x['title'], 'pages': json.load(open(tmpout))}
            open(f'{outd}/{k}.json.gz', 'wb').write(__import__('gzip').compress(json.dumps(d, ensure_ascii=False).encode(), 9))
            os.remove(tmpout); print('ok', len(d['pages']), sum(p['ocr'] for p in d['pages']), x['title'], flush=True)
        else:
            print('fail', x['title'], r.stderr[-200:], flush=True)
        os.remove(fn)
ts = [threading.Thread(target=dl)] + [threading.Thread(target=work) for _ in range(4)]
[t.start() for t in ts]; [t.join() for t in ts]
print('DONE', flush=True)
