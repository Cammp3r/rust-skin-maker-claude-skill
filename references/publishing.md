# Publishing a skin

## In the editor
1. Final check: all material tabs have the right Diffuse files and settings
   (Alpha Cutoff 0.5 where cut-outs are used; Glossiness 1.00).
2. **ITEM** tab: name (if the field exists).
3. **PUBLISH** tab:
   - Icon Override: None (auto icon).
   - Additional Preview Images: optional; PNG/JPG. `.jxr` screenshots must be converted first
     (`scripts/jxr_to_png.py`).
   - Description: short English text about the idea.
   - Change Log: "Initial release".
   - Export: saves a local backup - recommend it.
   - **PUBLISH**. The editor renders several preview images by itself - that is normal.
4. To update later: open the same item in the editor, change textures, Publish again. The Steam
   page, votes and comments stay.

## On the Steam page (Workshop → Your Files)
- Accept the Workshop legal agreement if a banner asks for it.
- Visibility: Hidden while adding screenshots, then Public.
- Add 4-6 screenshots: both sides, first-person, close-ups, nice lighting.
- Note: the page HTML contains hidden template notices ("removed for violating guidelines",
  "incompatible with Rust") that a scraper can see even when nothing is wrong. Only a visible
  coloured banner for the logged-in owner means a real problem. Check in an incognito window:
  if the item shows with title and images, it is public and fine.
- Revenue share box: 100% to the author unless there are co-authors. "Enter payment info" opens
  Steam's own form (bank IBAN/SWIFT, correspondent bank from the person's bank details, tax
  interview / W-8BEN). Help explain fields; never type the numbers yourself; warn about
  phishing - only official Steam domains.

## Promotion
Reddit r/playrust, Rust Discord servers, friends. Votes and subscriptions help visibility.
