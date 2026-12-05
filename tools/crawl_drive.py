import re, json, time, html, urllib.request, sys
from concurrent.futures import ThreadPoolExecutor
ROOT='1_-GqJYRypE1CA1CSafoxMKqLRIAV7mOm'
RE=re.compile(r'<div class="flip-entry" id="entry-([\w-]+)"[\s\S]*?<a href="([^"]+)"[\s\S]*?<div class="flip-entry-title">([^<]*)</div>')
def get(fid):
    for i in range(4):
        try:
            return urllib.request.urlopen('https://drive.google.com/embeddedfolderview?id='+fid, timeout=40).read().decode()
        except Exception as e:
            time.sleep(2*(i+1))
    return ''
files=[];folders=[]
level=[(ROOT,'')]
with ThreadPoolExecutor(4) as ex:
    while level:
        nxt=[]
        for (fid,path),h in zip(level, ex.map(lambda x:get(x[0]), level)):
            for eid,href,t in RE.findall(h):
                t=html.unescape(t)
                if 'folders/' in href:
                    folders.append({'id':eid,'path':path+'/'+t}); nxt.append((eid,path+'/'+t))
                else: files.append({'id':eid,'path':path,'title':t})
        level=nxt; print(len(folders),len(files),file=sys.stderr)
json.dump({'files':files,'folders':folders},open(sys.argv[1],'w'),ensure_ascii=False)
