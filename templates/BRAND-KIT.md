# Brand kit (Step 1, one time)

Creator / channel name:
Short name or initials (for small spots):
Tagline (kept exactly as written; never forced into capitals):
Look for Shorts (house, neon, pixel, luxe, hazard, pastel; AGENTS.md, "Pick a look"; all 18 are in looks/menu.md and looks/menu.png):
Look for the long-form (broadcast is the default; film and crest are alternates; `python3 tools/longform_looks.py --list`):

## What they already have (path or "none")
| Item | Have it? | Where (path / link) | Notes |
|---|---|---|---|
| Logo, transparent PNG | | | |
| Profile picture / square avatar (for the phone cover) | | | |
| Logo, any other version | | | |
| Main colour (#hex) | | | |
| Accent colour (#hex), used for highlights | | | |
| Light / dark colours | | | |
| Extra colours (secondary, highlight, ink, surface, or others) | | | |
| Fonts | | | |
| Intro / ident 16:9 | | | |
| Intro / ident 9:16 | | | |
| End screen 16:9 | | | |
| End card 9:16 | | | |
| Overlays / frames | | | |
| 3D models or renders | | | |
| Characters / mascots / custom graphics | | | |
| Thumbnails they like | | | |

Look in: their branding folders (Drive, Dropbox, desktop "Brand", "Logos", "Assets", "Overlays", "Stream" folders), their stream overlay software, their channel banner and profile picture.

The in-game phone cover (`tools/make_phone_cover.py`) uses the avatar, mascot or logo, the short name, the handle, and the brand colours. If a mascot or avatar is part of the kit but the file is missing, the tool stops and says so; it will not silently substitute initials. If they have no mark at all, `make_brand_kit.py` needs `--allow-initials` for a starter badge, and it notes that loudly.

If they have little or no branding: start from what you already know about them, and use that as a filter when you search what's working right now. Look for GTA 6 content, formats and moments that fit who they are and what they enjoy, not just what's trending for other creators. Use it to package their look, never to replace who they are. Show them one example, then ask: "Would you like to brainstorm more personalized details here, or go ahead with this suggestion?" Follow their answer. Never copy another creator's name, logo or look.

## Handles (exact spelling per platform; never guess, write [CONFIRM])
| Platform | Handle |
|---|---|
| YouTube | |
| Twitch | |
| TikTok | |
| Instagram | |
| Kick / X / other | |

## Built by make_brand_kit.py (starters they can keep or walk down)
(copy the "built" list from brand/kit.json)

## Human's yes on brand/preview_kit.jpg
Date: ___  Changes asked for: ___
