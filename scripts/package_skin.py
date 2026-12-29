#!/usr/bin/env python3
"""Zip finished textures with a short settings note for the editor.

usage: python package_skin.py --name "AK Retro Stripe" --out AK_Retro_Stripe.zip \
          ak47_barrel=barrel.png:0.5 ak47_maggrip=maggrip.png ak47_main=main.png:0.5 ak47_stock=stock.png
Each item: <material tab>=<file>[:<alpha cutoff>]
"""
import argparse, os, zipfile

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('items', nargs='+')
    a = ap.parse_args()
    lines = [f'{a.name}', '', 'Load in the Rust Workshop editor (EDIT tab):', '']
    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED) as z:
        for it in a.items:
            tab, rest = it.split('=', 1)
            f, _, cut = rest.partition(':')
            arc = f'{tab}.png'
            z.write(f, arc)
            lines.append(f'- {tab}: Diffuse = {arc}, Alpha Cutoff = {cut or "0"}')
        lines += ['', 'Color 255/255/255, Spec Color 255/255/255, Glossiness 1.00.',
                  'Re-select the item after changing textures (first-person view caches them).']
        z.writestr('SETTINGS.txt', '\n'.join(lines) + '\n')
    print(a.out)
