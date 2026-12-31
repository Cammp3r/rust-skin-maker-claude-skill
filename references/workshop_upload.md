# Publishing without the in-game editor (Steamworks API) - EXPERIMENTAL

Loading every texture into every material tab of the editor is slow. A Rust skin on the Workshop is
just a folder (`manifest.txt` + textures) uploaded as a Workshop item of Rust (app 252490), so it can
be published straight through the Steamworks API.

**Where it runs:** only on the person's own Windows PC (e.g. Claude Code), with the Steam client
running and logged in to an account that owns Rust. Never in a cloud sandbox. No password is typed
or stored anywhere: the running Steam client authenticates. The Steam DLL comes from the person's own
Rust install (`RustClient_Data\Plugins\x86_64\steam_api64.dll`), nothing else is downloaded.
Do not use third-party uploaders that ship their own patched/shim `steam_api64.dll`.

**Status:** written from how existing uploaders do it (item type *microtransaction*, tags
`Version3` + `Skin`, manifest Version 3). Not yet confirmed end-to-end - the first upload must be a
**private** test item, checked in game, before anything goes public.

## Steps (Claude Code on the person's PC)
1. **Template from a real skin of the same item** - the only reliable source of `ItemType`, the group
   order (one group per material) and the texture key names. Best: the person's own published skin of
   that item. Subscribe to it, then read
   `<Steam>\steamapps\workshop\content\252490\<item id>\manifest.txt`
   (`workshop_manifest.py --template ... --show`). Also note the item's tags on its Steam page
   (e.g. `Version3`, `Skin` and the item tag such as `Pants`).
2. **Build the folder:**
   `workshop_manifest.py --template <that manifest> --out MySkin --clear-textures --copy-files
   --tex 0:_MainTex=... 1:_MainTex=... --float 0:_Cutoff=0.5 ...`
   Keep the template's texture key names (`_MainTex`, `_BumpMap`, ...). Unchanged slots: leave them
   out (the game uses the default texture) unless the template shows otherwise.
3. **Preview image:** `showcase.py` -> `<name>_icon.png` (512x512, < 1 MB). The editor makes its own
   preview; via the API you choose it - a clean studio render looks like accepted store tiles.
4. **Upload (asks for YES before doing anything):**
   `python workshop_upload.py --folder MySkin --title "..." --description desc.txt
   --preview previews\<name>_icon.png --tags Version3 Skin <item tag> --visibility private`
   Close Rust first (Steam can only run one "Rust" at a time).
5. **Check:** open the item page (accept the Workshop legal agreement if Steam asks), subscribe, check
   it in game. Only then set Visibility to Public on the Steam page, and add the gallery images.
6. **Updates:** `--item <id>` updates the same item (votes and subscribers stay).

## If something fails
- `Steam init failed` - Steam not running / not logged in / Rust running / wrong DLL path (`--dll`).
- Item shows up but not as a skin in game - compare `manifest.txt`, tags and file names with the
  template again; also try `--init-app 391750` (the app id one public uploader initialises with) only
  if the default does not work.
- Never retry uploads in a loop: each run creates a new item unless `--item` is given.
