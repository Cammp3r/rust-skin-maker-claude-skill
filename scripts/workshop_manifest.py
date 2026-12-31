#!/usr/bin/env python3
"""Build the manifest.txt of a Rust Workshop skin from a real one (template) + your textures.

A Rust skin on the Workshop is a folder: manifest.txt (JSON) + texture files. Known structure (Version 3):
  {"Version": 3, "ItemType": "...", "AuthorId": <steamid64>, "PublishDate": "...",
   "Groups": [ {"Textures": {"_MainTex": "file.png", "_BumpMap": ...},
                "Floats": {"_Cutoff": 0.0, "_BumpScale": 1.0, "_Glossiness": ...},
                "Colors": {"_Color": {"r":1,"g":1,"b":1}, "_SpecColor": ..., "_EmissionColor": ...}}, ... ]}
One group per material (for the AK: barrel / maggrip / main / stock - check the order in the template!).
Do NOT guess ItemType, group order or key names: copy them from a real skin of the SAME item.
Where to find one: subscribe to any skin of that item (your own published one is best), then look in
  <Steam>\\steamapps\\workshop\\content\\252490\\<item id>\\manifest.txt
or use the editor's PUBLISH -> Export folder.

  python workshop_manifest.py --template ...\\manifest.txt --show
  python workshop_manifest.py --template ...\\manifest.txt --out MySkin \\
      --tex 0:_MainTex=ak_topo_barrel.png 1:_MainTex=ak_topo_maggrip.png 2:_MainTex=ak_topo_main.png \\
            3:_MainTex=ak_topo_stock.png --float 0:_Cutoff=0.5 2:_Cutoff=0.5 --copy-files
--tex G:KEY=FILE sets a texture of group G (0-based); FILE is copied into --out with --copy-files.
--clear-textures drops the template's own texture entries first (so only yours remain).
"""
import argparse, json, os, shutil, sys
from datetime import datetime, timezone


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--template', required=True); ap.add_argument('--out')
    ap.add_argument('--show', action='store_true')
    ap.add_argument('--tex', nargs='*', default=[]); ap.add_argument('--float', nargs='*', default=[])
    ap.add_argument('--color', nargs='*', default=[], help='G:KEY=r,g,b (0..1)')
    ap.add_argument('--author', type=int, help='your SteamID64 (default: keep the template value)')
    ap.add_argument('--clear-textures', action='store_true'); ap.add_argument('--copy-files', action='store_true')
    a = ap.parse_args()
    m = json.load(open(a.template, encoding='utf-8-sig'))
    if a.show or not a.out:
        print('Version', m.get('Version'), '| ItemType', m.get('ItemType'), '| AuthorId', m.get('AuthorId'))
        for i, g in enumerate(m.get('Groups', [])):
            print(f'group {i}: textures {g.get("Textures")}')
            print(f'          floats {g.get("Floats")}')
        if not a.out: return
    groups = m['Groups']
    if a.clear_textures:
        for g in groups: g['Textures'] = {}
    os.makedirs(a.out, exist_ok=True)
    for spec in a.tex:
        gi, rest = spec.split(':', 1); key, path = rest.split('=', 1); gi = int(gi)
        name = os.path.basename(path)
        groups[gi].setdefault('Textures', {})[key] = name
        if a.copy_files:
            if not os.path.isfile(path): sys.exit(f'missing {path}')
            if os.path.abspath(path) != os.path.abspath(os.path.join(a.out, name)): shutil.copy(path, os.path.join(a.out, name))
    for spec in a.float:
        gi, rest = spec.split(':', 1); key, val = rest.split('=', 1)
        groups[int(gi)].setdefault('Floats', {})[key] = float(val)
    for spec in a.color:
        gi, rest = spec.split(':', 1); key, val = rest.split('=', 1); r, g, b = map(float, val.split(','))
        groups[int(gi)].setdefault('Colors', {})[key] = {'r': r, 'g': g, 'b': b}
    if a.author: m['AuthorId'] = a.author
    m['PublishDate'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.0000000Z')
    # every referenced file must exist in the folder
    missing = [t for g in groups for t in g.get('Textures', {}).values() if not os.path.isfile(os.path.join(a.out, t))]
    with open(os.path.join(a.out, 'manifest.txt'), 'w', encoding='utf-8') as f: json.dump(m, f, indent=2)
    print('wrote', os.path.join(a.out, 'manifest.txt'))
    if missing: print('WARNING - files named in the manifest but not in the folder:', missing)


if __name__ == '__main__':
    main()
