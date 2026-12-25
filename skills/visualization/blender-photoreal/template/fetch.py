"""Poly Haven (CC0) assets into assets/<name>/, md5 checked. Assets already present are only re-verified.
python3 fetch.py --search "rusty metal" [--type textures|models|hdris]
python3 fetch.py model:metal_tool_chest:2k tex:brushed_concrete_03:2k hdri:misty_pines:4k"""
import argparse, hashlib, json, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=120).read()
def search(words, kind):
    d = json.loads(get('https://api.polyhaven.com/assets' + (f'?t={kind}' if kind else ''))); w = words.lower().split(); hits = []
    for k, v in d.items():
        hay = ' '.join([k, v['name'], *v.get('tags', []), *v.get('categories', [])]).lower(); s = sum(x in hay for x in w)
        if s: hits.append((-s, -v.get('download_count', 0), k, ['hdri', 'tex', 'model'][v['type']], v['name']))
    for s, _, k, t, name in sorted(hits)[:25]: print(f'{-s}/{len(w)}  {t}:{k}  {name}')
    print(len(hits), 'matches')
def jobs(spec):
    kind, name, res = spec.split(':'); f = json.loads(get(f'https://api.polyhaven.com/files/{name}')); d = f'{ROOT}/{name}'
    if kind == 'hdri': e = f['hdri'][res]['exr']; return [(f'{d}/{name}.exr', e['url'], e['md5'])]
    if kind == 'model': e = f['blend'][res]['blend']; return [(f'{d}/{name}.blend', e['url'], e['md5'])] + [(f'{d}/{p}', i['url'], i['md5']) for p, i in e['include'].items()]
    out = []
    for m, k in (('Diffuse', 'diff'), ('Rough', 'rough'), ('nor_gl', 'nor'), ('Displacement', 'disp')):
        if m in f: r = f[m][res]; e = r.get('jpg') or r['png']; out.append((f'{d}/{k}{os.path.splitext(e["url"])[1]}', e['url'], e['md5']))
    return out
def save(job):
    path, url, md5 = job; base = os.path.realpath(ROOT) + os.sep
    if not (os.path.realpath(path).startswith(base) and url.startswith('https://dl.polyhaven.org/')): raise SystemExit(f'refused: {job}')
    if os.path.exists(path) and hashlib.md5(open(path, 'rb').read()).hexdigest() == md5: return 0
    data = get(url)
    if hashlib.md5(data).hexdigest() != md5: raise SystemExit(f'md5 mismatch: {path}')
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(data); return len(data)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('specs', nargs='*'); ap.add_argument('--search'); ap.add_argument('--type', choices=('textures', 'models', 'hdris')); a = ap.parse_args()
    if a.search: search(a.search, a.type)
    if a.specs:
        with ThreadPoolExecutor(8) as ex: J = [j for l in ex.map(jobs, a.specs) for j in l]; print(len(J), 'files,', round(sum(ex.map(save, J))/1e6, 1), 'MB downloaded')
