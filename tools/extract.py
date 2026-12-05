# usage: extract.py PDF OUTJSON  -> [{"p":n,"t":text,"ocr":bool}]
import sys, subprocess, json, re, tempfile, os, glob
pdf, out = sys.argv[1], sys.argv[2]
BIDI = re.compile('[‎‏‪-‮⁦-⁩﻿]')
def pages(pdf):
    o = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    m = re.search(r'Pages:\s+(\d+)', o); return int(m.group(1)) if m else 0
n = pages(pdf); res = []
txt = subprocess.run(['pdftotext', '-enc', 'UTF-8', pdf, '-'], capture_output=True).stdout.decode('utf-8', 'replace')
parts = txt.split('\f')
for i in range(n):
    t = BIDI.sub('', parts[i] if i < len(parts) else '')
    letters = len(re.findall(r'[א-תA-Za-z]', t))
    ocr = False
    if letters < 40:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['pdftoppm', '-f', str(i+1), '-l', str(i+1), '-r', '300', '-gray', pdf, d+'/p'], capture_output=True)
            imgs = glob.glob(d+'/p*')
            if imgs:
                o = subprocess.run(['tesseract', imgs[0], '-', '-l', 'heb+eng'], capture_output=True).stdout.decode('utf-8', 'replace')
                o = BIDI.sub('', o)
                if len(re.findall(r'[א-תA-Za-z]', o)) > letters: t, ocr = o, True
    t = re.sub(r'[ \t]+', ' ', t); t = re.sub(r'\n\s*\n+', '\n', t).strip()
    res.append({'p': i+1, 't': t, 'ocr': ocr})
json.dump(res, open(out, 'w'), ensure_ascii=False)
print(pdf, n, sum(r['ocr'] for r in res))
