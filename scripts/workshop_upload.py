#!/usr/bin/env python3
"""Publish or update a Rust skin on the Steam Workshop WITHOUT the in-game editor (Steamworks API).

EXPERIMENTAL - run it on the person's own Windows PC (e.g. from Claude Code), never in a cloud sandbox.
Needs: Windows, Python 3.9+, the Steam client running and logged in to an account that owns Rust.
No password is used anywhere: the running Steam client authenticates the upload.
The Steam DLL is taken from the person's own Rust install (no extra downloads).

  # first time: check what a real skin of this item looks like (manifest + tags) - see references/workshop_upload.md
  python workshop_upload.py --folder MySkin --title "Topo AK47" --description desc.txt \
      --preview MySkin/icon.png --tags Version3 Skin "Assault Rifle" --visibility private
  # update an existing item (same id keeps votes/subscribers)
  python workshop_upload.py --folder MySkin --item 3867482714 --change-note "Thinner lines"

--folder must contain manifest.txt + the texture files it names (build it with workshop_manifest.py).
Start with --visibility private, check the item in game (subscribe, Workshop list / skin preview), then
switch it to public on the Steam page.
"""
import argparse, ctypes, os, sys, time
from ctypes import c_bool, c_char_p, c_int, c_int32, c_uint32, c_uint64, c_void_p, POINTER, Structure, byref

RUST_APP_ID = 252490
FILE_TYPE = {'community': 0, 'microtransaction': 1}     # Rust skins are microtransaction items
VISIBILITY = {'public': 0, 'friends': 1, 'private': 2, 'unlisted': 3}
CB_CREATE_ITEM = 3403
CB_SUBMIT_UPDATE = 3404
ERESULT = {1: 'OK', 2: 'Fail', 3: 'NoConnection', 5: 'InvalidPassword', 8: 'InvalidParam', 9: 'FileNotFound',
           15: 'AccessDenied', 16: 'Timeout', 21: 'NotLoggedOn', 25: 'LimitExceeded', 33: 'InsufficientPrivilege'}


class CreateItemResult(Structure):          # Windows: VALVE_CALLBACK_PACK_LARGE (8-byte packing)
    _fields_ = [('eResult', c_int32), ('_pad', c_int32), ('fileId', c_uint64), ('needsLegal', c_bool), ('_pad2', ctypes.c_byte * 7)]


class SubmitItemUpdateResult(Structure):
    _fields_ = [('eResult', c_int32), ('needsLegal', c_bool), ('_pad', ctypes.c_byte * 3), ('fileId', c_uint64)]


class StringArray(Structure):
    _fields_ = [('strings', POINTER(c_char_p)), ('count', c_int32)]


def find_dll(explicit=None):
    if explicit: return explicit
    cands = []
    for root in [os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), os.environ.get('ProgramFiles', r'C:\Program Files')] + \
                [f'{d}:\\' for d in 'CDEFGH'] + [f'{d}:\\SteamLibrary' for d in 'CDEFGH']:
        for sub in [r'Steam\steamapps\common\Rust', r'steamapps\common\Rust', r'SteamLibrary\steamapps\common\Rust']:
            base = os.path.join(root, sub)
            for rel in [r'RustClient_Data\Plugins\x86_64\steam_api64.dll', r'RustClient_Data\Plugins\steam_api64.dll', 'steam_api64.dll']:
                cands.append(os.path.join(base, rel))
    for c in cands:
        if os.path.isfile(c): return c
    sys.exit('steam_api64.dll not found in a Rust install - pass --dll "path\\to\\steam_api64.dll"')


class Steam:
    def __init__(self, dll_path, init_app):
        # Steamworks reads the app id from steam_appid.txt in the working directory
        with open('steam_appid.txt', 'w') as f: f.write(str(init_app))
        os.add_dll_directory(os.path.dirname(dll_path))
        self.d = d = ctypes.CDLL(dll_path)
        ok = False
        if hasattr(d, 'SteamAPI_InitFlat'):
            msg = ctypes.create_string_buffer(1024)
            d.SteamAPI_InitFlat.restype = c_int
            ok = d.SteamAPI_InitFlat(msg) == 0
            if not ok: print('SteamAPI_InitFlat:', msg.value.decode(errors='replace'))
        elif hasattr(d, 'SteamAPI_Init'):
            d.SteamAPI_Init.restype = c_bool; ok = d.SteamAPI_Init()
        if not ok: sys.exit('Steam init failed: is Steam running and logged in to an account that owns Rust? Close Rust first.')
        self.ugc = self._iface('SteamAPI_SteamUGC_v', 30, 10)
        self.utils = self._iface('SteamAPI_SteamUtils_v', 12, 8)
        P = lambda name, res, *args: self._proto(name, res, args)
        self.CreateItem = P('SteamAPI_ISteamUGC_CreateItem', c_uint64, c_void_p, c_uint32, c_int)
        self.StartItemUpdate = P('SteamAPI_ISteamUGC_StartItemUpdate', c_uint64, c_void_p, c_uint32, c_uint64)
        self.SetItemTitle = P('SteamAPI_ISteamUGC_SetItemTitle', c_bool, c_void_p, c_uint64, c_char_p)
        self.SetItemDescription = P('SteamAPI_ISteamUGC_SetItemDescription', c_bool, c_void_p, c_uint64, c_char_p)
        self.SetItemVisibility = P('SteamAPI_ISteamUGC_SetItemVisibility', c_bool, c_void_p, c_uint64, c_int)
        self.SetItemTags = P('SteamAPI_ISteamUGC_SetItemTags', c_bool, c_void_p, c_uint64, POINTER(StringArray), c_bool)
        self.SetItemContent = P('SteamAPI_ISteamUGC_SetItemContent', c_bool, c_void_p, c_uint64, c_char_p)
        self.SetItemPreview = P('SteamAPI_ISteamUGC_SetItemPreview', c_bool, c_void_p, c_uint64, c_char_p)
        self.SubmitItemUpdate = P('SteamAPI_ISteamUGC_SubmitItemUpdate', c_uint64, c_void_p, c_uint64, c_char_p)
        self.GetItemUpdateProgress = P('SteamAPI_ISteamUGC_GetItemUpdateProgress', c_int, c_void_p, c_uint64, POINTER(c_uint64), POINTER(c_uint64))
        self.IsAPICallCompleted = P('SteamAPI_ISteamUtils_IsAPICallCompleted', c_bool, c_void_p, c_uint64, POINTER(c_bool))
        self.GetAPICallResult = P('SteamAPI_ISteamUtils_GetAPICallResult', c_bool, c_void_p, c_uint64, c_void_p, c_int, c_int, POINTER(c_bool))
        self.RunCallbacks = P('SteamAPI_RunCallbacks', None)
        self.Shutdown = P('SteamAPI_Shutdown', None)

    def _proto(self, name, res, args):
        f = getattr(self.d, name); f.restype = res; f.argtypes = list(args); return f

    def _iface(self, prefix, hi, lo):
        for v in range(hi, lo - 1, -1):
            name = f'{prefix}{v:03d}'
            if hasattr(self.d, name):
                f = getattr(self.d, name); f.restype = c_void_p; p = f()
                if p: return p
        sys.exit(f'no {prefix}xxx interface in this steam_api64.dll')

    def wait(self, call, struct, cb_id, label, handle=None, timeout=600):
        failed = c_bool(False); t0 = time.time(); last = -1
        while not self.IsAPICallCompleted(self.utils, call, byref(failed)):
            self.RunCallbacks()
            if handle is not None:
                done, total = c_uint64(0), c_uint64(0)
                self.GetItemUpdateProgress(self.ugc, handle, byref(done), byref(total))
                if total.value and int(100 * done.value / total.value) // 10 != last:
                    last = int(100 * done.value / total.value) // 10; print(f'  {label}: {10 * last}%')
            if time.time() - t0 > timeout: sys.exit(f'{label}: timed out')
            time.sleep(0.1)
        res = struct()
        if not self.GetAPICallResult(self.utils, call, byref(res), ctypes.sizeof(res), cb_id, byref(failed)) or failed.value:
            sys.exit(f'{label}: Steam API call failed')
        return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--folder', required=True, help='content folder: manifest.txt + textures')
    ap.add_argument('--item', type=int, help='existing Workshop item id to update (omit to create a new item)')
    ap.add_argument('--title'); ap.add_argument('--description', help='text or path to a .txt file')
    ap.add_argument('--preview', help='preview image (PNG/JPG, < 1 MB; 512x512 recommended)')
    ap.add_argument('--tags', nargs='*', help='e.g. Version3 Skin "Assault Rifle" - copy them from a real skin of the same item')
    ap.add_argument('--visibility', choices=list(VISIBILITY), default='private')
    ap.add_argument('--change-note', default='')
    ap.add_argument('--file-type', choices=list(FILE_TYPE), default='microtransaction')
    ap.add_argument('--init-app', type=int, default=RUST_APP_ID, help='app id Steam is initialised with (252490 = Rust)')
    ap.add_argument('--dll'); ap.add_argument('--yes', action='store_true', help='do not ask before uploading')
    a = ap.parse_args()

    folder = os.path.abspath(a.folder)
    if not os.path.isfile(os.path.join(folder, 'manifest.txt')): sys.exit('manifest.txt missing in --folder')
    if a.item is None and not (a.title and a.description and a.preview and a.tags):
        sys.exit('a new item needs --title, --description, --preview and --tags')
    desc = a.description
    if desc and os.path.isfile(desc): desc = open(desc, encoding='utf-8').read()
    if a.preview and os.path.getsize(a.preview) > 1024 * 1024: sys.exit('preview must be under 1 MB')

    print(f"About to {'UPDATE item ' + str(a.item) if a.item else 'CREATE a new item'} on the Rust Workshop "
          f"(visibility: {a.visibility}) from {folder}")
    if not a.yes and input('Type YES to continue: ').strip() != 'YES': sys.exit('cancelled')

    s = Steam(find_dll(a.dll), a.init_app)
    try:
        item = a.item
        if item is None:
            r = s.wait(s.CreateItem(s.ugc, RUST_APP_ID, FILE_TYPE[a.file_type]), CreateItemResult, CB_CREATE_ITEM, 'create')
            if r.eResult != 1: sys.exit(f'create failed: {ERESULT.get(r.eResult, r.eResult)}')
            item = r.fileId; print('created item', item)
            if r.needsLegal: print('! Accept the Steam Workshop legal agreement on the item page, or it stays hidden.')
        h = s.StartItemUpdate(s.ugc, RUST_APP_ID, item)
        if a.title: s.SetItemTitle(s.ugc, h, a.title.encode('utf-8'))
        if desc: s.SetItemDescription(s.ugc, h, desc.encode('utf-8'))
        s.SetItemVisibility(s.ugc, h, VISIBILITY[a.visibility])
        if a.tags:
            arr = (c_char_p * len(a.tags))(*[t.encode('utf-8') for t in a.tags])
            s.SetItemTags(s.ugc, h, byref(StringArray(arr, len(a.tags))), False)
        if not s.SetItemContent(s.ugc, h, folder.encode('utf-8')): sys.exit('SetItemContent refused the folder')
        if a.preview and not s.SetItemPreview(s.ugc, h, os.path.abspath(a.preview).encode('utf-8')): sys.exit('SetItemPreview refused the file')
        r = s.wait(s.SubmitItemUpdate(s.ugc, h, a.change_note.encode('utf-8')), SubmitItemUpdateResult, CB_SUBMIT_UPDATE, 'upload', handle=h)
        if r.eResult != 1: sys.exit(f'upload failed: {ERESULT.get(r.eResult, r.eResult)}')
        if r.needsLegal: print('! Accept the Steam Workshop legal agreement on the item page.')
        print(f'done: https://steamcommunity.com/sharedfiles/filedetails/?id={item}')
    finally:
        s.Shutdown()


if __name__ == '__main__':
    main()
