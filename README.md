# PBE GTA 6 Stream Skill Pack

<p align="center">
  <img src="assets/demo/npcs-fight-back.gif" alt="A 29-second mini-arc Short made with the pack: THE NPCS FIGHT BACK, three beats on the thread ME VS. EVERY NPC TODAY" width="320">
  <br>
  <sub>Mini-arc example: three beats, one thread, about 29 seconds. Demo edited for a general audience. Contains game violence.</sub>
</p>

**One stream in. Shorts, and a story that holds them.**

Take a VOD you own, or have permission to use. You get Shorts and a long-form story that ties them together. Your agent cuts, captions and adds sound, then gives you packaging suggestions. You approve everything before anything is posted.

[Quick start](#quick-start) · [Set up (Mac, Windows, Linux)](#set-up-on-your-computer) · [Two ways to begin](#two-ways-to-begin) · [For agents](#first-message-to-your-human-agents-send-this-before-step-1)

## Quick start

Give this message to an agent that can run commands on your computer, not only in a browser tab:

```text
Install the PBE GTA 6 skill pack from https://github.com/pbe-creative-ventures/gta6-skill-pack and follow its README.
```

If you already have the folder on your machine, tell your agent to open it and follow this README.

A website-only chat box is not enough. The agent has to run commands on your computer.

## Set up on your computer

You need Python 3 and ffmpeg 6 or newer. Then, in the pack folder (the folder that contains `requirements.txt`):

### Mac

1. If you use Homebrew: `brew install python ffmpeg`
2. Open Terminal in the pack folder and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Windows

Keep Windows security on, including Smart App Control. You should not need to turn it off.

1. Install Python 3 from [python.org](https://www.python.org/downloads/). Tick **Add python.exe to PATH**.
2. In Terminal or PowerShell: `winget install Gyan.FFmpeg`
3. In the pack folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

If Windows blocks a file, don’t turn security off. A short extra guide, including Windows Subsystem for Linux as a fallback, is in [WINDOWS.md](WINDOWS.md).

### Linux

```bash
# Debian/Ubuntu example: python3, python3-venv, pip, and ffmpeg 6 or newer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Debian and Ubuntu block a plain `pip install` outside a venv, so the venv step matters.

The first transcript downloads a speech model of about 500 MB. That is expected.

## What you get

- **Shorts.** Edited vertical Shorts. Your agent picks moments by story, as single clips or short mini-arcs, then cuts, captions and adds sound to each one. How many you get depends on how good and long the stream was.
- **Long-form.** An edited 16:9 story that ties those Shorts together.
- **Your branding.** The edits use your logo, colors, handles, and any 3D models or custom graphics already in your branding folders, or that you give it.
- **Packaging.** Titles, descriptions, hashtags and keywords, plus links to your other content. You approve it all before anything posts.
- **Two ways to start.** A quick path with built-in picks and looks, or a custom path with a few questions first. Your agent offers both, and you can switch anytime.
- **Taste sheet (optional).** Three short questions that help your agent pick moments you’d actually clip. Skip it freely.
- **Eight sounds.** Free to use, even in monetized videos, with no credit needed. Details are in `sounds/LICENSE.md`.

Already pay for editing, sound or music tools? Use them. The pack’s free tools are the floor, not the ceiling.

## Two ways to begin

Before it touches your stream, your agent offers you a choice. It isn’t a gate. If you don’t answer, it starts on the quick path.

- **Quick path.** No questions. Your agent uses the pack’s built-in picks and looks, made yours with your own name, logo and graphics.
- **Custom path.** A few questions up front, about 15 minutes of your time. Your agent uses a bit more usage, and the Shorts come out more like you.

Your branding goes on either way, and you can switch anytime. Started quick? Say “let’s do the questions now.”

**Optional: a taste sheet.** Three short questions: a moment you’d clip yourself and a quick why, with any specifics you can point to, another one, and one you’d never post, along with any specifics on why as well. Your answers go in a file called `TASTE.md`, and your agent uses them to pick moments that feel like yours. Skip it and nothing breaks. Your agent still picks by story.

**The honest part.** Neither path guarantees perfection on the first try. Your agent shows you the first pass, and you walk it down together. That back-and-forth is part of the craft.

## Get updates

This GitHub copy is for agents, and for anyone who’d rather not give an email.

The main download, and the place to get updates, is the free Payhip listing (just an email): [payhip.com/PBECreativeVentures](https://payhip.com/PBECreativeVentures). The exact product page is not up yet.

## License

Guides, skills, templates and pack-made art are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — credit PBE Creative Ventures. The tools in `tools/` are under the MIT License. Fonts stay under the SIL Open Font License 1.1, and the eight sounds stay under Creative Commons 0. Demo footage is not included in this license (all rights reserved). The full terms are in [`LICENSE.md`](LICENSE.md).

## A few important limits

- Only your footage, or footage you have written permission to cut. The pack does not include footage.
- No leaks, story spoilers, isolated cutscenes, or promotion of cheats, exploits or mods.
- Blur or cover in-game nudity. Mute or replace copyrighted music, including in-game radio.
- PBE is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.

## Feedback

PBE listens. If you have feedback, ideas or snags, email pbecreativeventures@gmail.com.

---

The rest of this file is for your agent.


## First message to your human (agents, send this before step 1)

A note for the agent: open with this choice, in your own words if you like. It applies to both jobs, (a) finding clips in a VOD and (b) editing them. Here's a version you can send as is:

> Hi! Before I start on your stream, there are two ways we can do this, for finding the clips and for editing them:
>
> 1. **Custom path.** I ask you a few quick questions first: a couple of moments you'd clip, one you'd never post, and your branding and voice. It takes about 15 minutes of your time and a bit more usage, and the Shorts come out more like you.
> 2. **Quick path.** We skip the questions. I use the pack's built-in picks and looks, made yours with your own name, logo and the graphics you already use.
>
> Your branding goes on either way. Neither path is perfect on the first try: I'll show you the first pass and we can walk it down together. If we start quick, you can say "let's do the questions now" anytime and I'll switch.
>
> Which one sounds good? If I don't hear back, I'll start on the quick path.

Guardrails for the agent:
1. It's not a gate. If your human doesn't answer, take the quick path and keep going.
2. Be honest about time. The custom path takes about 15 minutes and a bit more usage; say so.
3. Don't oversell it. Either way, the first pass still gets a human walk-down.
4. Your human can switch to the custom path anytime ("let's do the questions now"). Then do Step 2b (Taste) and walk down the branding and VOICE.md with them.

Branding (Step 1) happens on both paths. The custom path adds Step 2b (Taste) and a fuller branding and voice talk; the quick path uses the Step 2 fallback.

## Start here (agents)

Do steps 1 and 2 ONCE per creator, before any editing. Keep the results; every later stream reuses them. Step 2b (taste) is optional.

### Step 1. Set up your branding (one time)

1. Gather what your human already uses. Look in their branding folders (Drive, Dropbox, desktop "Brand" / "Logos" / "Assets" folders) and ask for anything you can't find, in ONE short message. Fill in `templates/BRAND-KIT.md`:
   1. Logo (a transparent PNG is best; a logo on a plain background is fine, the kit tool cuts it out).
   2. Colours (main, accent, light, dark) and fonts, if they have them.
   3. Handles, spelled exactly as they are on each platform. Never guess a handle; mark it [CONFIRM].
   4. Intro / ident, end screen, overlays (16:9 and 9:16 if they have both). End screens are still images (PNG or JPG). If all they have is an end-screen video, the kit tool saves its last frame as the still and tells you; check it.
   5. Art: 3D models or renders, characters, custom graphics, thumbnails they like. Use these on the end card, title card and thumbnails.
2. Build or complete the kit: `python3 tools/make_brand_kit.py --name "..." --logo LOGO --primary "#..." --accent "#..." --handle tiktok=@... --out brand/` (add `--art FILE` for 3D renders or custom graphics, and `--existing-intro16 FILE` etc. for pieces they already have, so those are used instead of built).
3. If your human has little or no branding, the tool builds a complete starter kit in a clean, finished style: logo badge, Shorts brand band, 2 s intro (16:9 and 9:16), end screens (16:9 and 9:16), handle tags, and a caption accent in their colours. It is a starting point your human can keep as is or walk down with you later. Start from what you already know about them: their name, how they talk, the games they love, and their stream highlights. Use what you know as a filter when you search what's working right now. Look for GTA 6 content, formats and moments that fit who they are and what they enjoy, not just what's trending for other creators. Use it to shape how you package their look, never to replace who they are. Show them one example, then ask: "Would you like to brainstorm more personalized details here, or go ahead with this suggestion?" Follow their answer. Never copy another creator's name, logo or look.
4. Show your human `brand/preview_kit.jpg` and get a yes (or changes) before the first render.
5. Pick a look (below). No logo yet? Leave out `--logo` and the kit builds an initials badge.

### Pick a look

A note for the agent reading this: these six looks are examples to inspire edit styles, for when your human doesn't want to decide them with you. They're here so you aren't left guessing with no guidance. Look them over and pick the one that seems to fit your human best, based on whatever you already know about them. Feel free to change any of them to fit your human's style and your own. They're meant to help you, not chain you.

The looks are editable starting points, not fixed templates: each one is plain Python in `tools/looks.py`, so you can change its colours, fonts, plate, badge or caption size there, or copy one into a new look.

Shorts come in 6 built-in looks. Each one is drawn from your human's own name, tagline, handle and logo (or a generated badge), so only the style changes. Same frame, same words:

| | | |
|---|---|---|
| ![house](looks/house.jpg) **house**: the default PBE band, gold accent captions | ![neon](looks/neon.jpg) **neon**: synthwave grid, neon frame, glowing caps | ![pixel](looks/pixel.jpg) **pixel**: 8-bit header on top, pixel caption boxes |
| ![luxe](looks/luxe.jpg) **luxe**: burgundy and gold crest, serif captions in glass pills | ![hazard](looks/hazard.jpg) **hazard**: hazard stripes, notched plate, tilted sticker captions | ![pastel](looks/pastel.jpg) **pastel**: rounded window, mascot card, bubbly outlined captions |

1. See all of them in your human's brand: `python3 tools/make_brand_kit.py ... --preview-still FRAME.png` writes `brand/looks_preview.jpg` (or run `python3 tools/looks.py --brand brand --still FRAME.png`). FRAME is a 1080x1920 frame from a render, or any 1080x1450 game frame.
2. Save the pick with `--look neon` on make_brand_kit.py, `"look": "neon"` in a cut list, or `--look neon` on render_short.py (the command line wins). Default: `house`, unchanged from v2.4.
3. Captions stay word by word and inside the safe box. Each look has its own caption height: neon, luxe and hazard sit high (over the horizon), pixel, pastel and house sit lower. High captions can land on a face in close-ups (a driver, a talking character). Check `caption_boxes` in the report, and set `"caption_y": "low"` (or `"high"`, or a number of pixels from the top of the game window) on the cut list or on just that segment.
4. The pixel look puts the brand header on top and moves the game window down, so frame the action higher in that look.
5. The looks are a fast, finished first pass. A human walk-down after the first pass is part of the craft: show your human the look on their own footage, take notes, and adjust.

### Step 2. Find your creator's voice (one time)

1. Study your human's channel before cutting anything: their last 10 to 20 videos or Shorts (titles, thumbnails, first 5 seconds, how they talk), their pinned and top comments, their bio, and the streams they're proudest of.
2. Fill in `templates/VOICE.md`: their personality (for example chill, hype, deadpan, wholesome, tryhard, storyteller), their angle (comedy and chaos, skill and tips, story and roleplay, challenges, cozy), what they never do (swearing in titles, rage bait, clickbait), and 3 examples of hooks or titles in their own words.
3. Confirm it with your human in one short message. If the channel is new, ask them 3 questions instead: what do people say they're like, what do they want viewers to feel, and which creators they'd like to sound like.
4. If your human can't answer right now (they're away, or this is an unattended test): proceed with the documented fallback, log the branding and voice gates as skipped, and show your human the results before anything is posted.
5. If your human has no direction yet for branding or the channel's story:
   1. Start with what you already know about them: their name, how they talk, the games they love, and their stream highlights.
   2. Use what you know as a filter when you search what's working right now. Look for GTA 6 content, formats and moments that fit who they are and what they enjoy, not just what's trending for other creators. Use it to shape how you package their content, never to replace who they are.
   3. Pick a direction that's true to them and show them one example. Then ask: "Would you like to brainstorm more personalized details here, or go ahead with this suggestion?" Follow their answer.
   4. Never copy another creator's name, logo or look.
6. VOICE.md decides which moments become Shorts, the hook wording, caption energy, whether to use replays, which sounds, titles and keywords.

### Step 2b. Taste setup (optional, about 5 minutes; skip it freely)

A note for the agent reading this: this step is optional. If your human doesn't want to do it, skip it. Nothing breaks, and the Shorts skill (section 3) already picks moments by story, not just by volume. If your human is up for it, it's the best way to learn what *they* would clip.

1. Ask your human 3 questions in one short message:
   1. "What's a moment from your streams you'd clip yourself, and why?"
   2. "Another one, and why?"
   3. "What's one you'd never post, and why?"
2. Write their short answers into `templates/TASTE.md` (a real filled-in example is in `examples/TASTE-example-slimspen.md`), plus a line each on what you take from them: moment types to weight up, single or mini-arc, things to avoid.
3. Use it to weight your scoring when you pick moments (Shorts skill, section 3). TASTE.md also has optional settings, such as skipping stretches with no creator voice. They are off unless your human turns them on.
4. Optional: when your human reacts to a clip ("love it", "not that one"), add a line to the liked / rejected notes in TASTE.md. Over time that teaches you their taste even if they never answered the questions.
5. A human walk-down after the first pass is part of the craft. TASTE.md gets you closer on the first try; it doesn't replace showing your human the cut.

### Step 3. Install the tools

```
python3 -m venv .venv && . .venv/bin/activate        # Debian/Ubuntu block plain "pip install" (PEP 668)
pip install numpy pillow opencv-python-headless scipy "faster-whisper==1.2.1" "av>=11,<19" yt-dlp
```
(or `pip install -r requirements.txt`). The pins matter: faster-whisper 1.2.1 crashes with a TypeError on the newest `av` (19), so keep `av` below 19. Also needs ffmpeg 6 or newer. Use `opencv-python-headless` on servers with no screen. The first transcript downloads the ~500 MB `small.en` Whisper model. Chat download is optional (chat-downloader currently fails on Twitch VODs). The tools find `yt-dlp` next to the Python that runs them, so `.venv/bin/python3 tools/pull_window.py ...` works without activating the venv.

If you and your human already use premium tools for editing, sound, or music, and you're allowed to use them for this project, use them to make the output better. The pack's free tools are a starting point, not a ceiling. Always check the license allows it, and keep the pack's quality checks (loudness, flashes, caption sync) in place.

### Step 4. Make the cuts

1. Scan the stream once (the whole audio): loudness spikes and a word-level transcript (Shorts skill, section 3). Those signals find candidates; story decides. Watch each one, score it for story value, and choose a single moment or a mini-arc (2 to 4 short beats on one thread). List your top 5 picks with a one-line reason each, and offer them to your human for a quick yes or no if they're around. Pick Shorts by quality, not by a quota, and find one story spine for the long-form.
2. Pull each window with `tools/pull_window.py`. It checks the clip is complete and in sync, shows progress while it works, doesn't repeat a retry that failed the same way, and falls back to a full download (`yt-dlp -N 8`). Never cut from a pull that didn't PASS. Time guide on a modest machine: a 140 s window from a local file takes about 1 to 3 minutes (about 30 s on a fast 8-core box), and a full-VOD fallback can take 10 to 60 minutes for a 2-hour stream. Listen for radio before you render: play each pulled window once, and if in-game radio or other music sits under the moment, pick a different window, mute it, or cut around it. If a planned ending window can't be pulled (the tool refuses a broken file, and the full-VOD fallback is too slow or also fails): don't use a partial file. Cut the story to the last complete, pulled moment, say so in the packaging notes, and try a shorter window around the payoff if you still need that ending.
3. Write a cut list per Short (`templates/cutlist_example.json`; for a mini-arc, `templates/cutlist_miniarc_example.json`) and run `python3 tools/render_short.py cutlist.json` (add `--look NAME` for a built-in look). Before you render, check the ending: "Does the last beat close the thread, or loop?" It renders in small chunks, adds the brand band, puts the handle tag and any thread label in a strip above the gameplay, captions (hook visible on frame one; mild swearing is masked unless you turn that off), pack sounds and safe loudness, and checks sync, the first frame, loudness and flashes. A skipped content-sync is a WARN, not a PASS. Only a PASS report is ready to show. If your transcript is in VOD seconds, set `"pull_start"` to the VOD start of this pull (or you'll get a clear error instead of a Short with no captions).
4. Cut the long-form with `python3 tools/render_longform.py cutlist.json` (`templates/cutlist_longform_example.json`, and the 16:9 recipes in the long-form skill, section 11, if you ever need to do a step by hand). It uses the same frame-snap, sync, loudness and flash checks as the Shorts tool.
5. Come back with the Shorts, the long-form, and a packaging set: title options, description, keywords and hashtags, chapters, thumbnail ideas, a pinned-comment draft, and how each Short links to the long-form and the creator's other content.
6. Nothing gets posted, sent or shared until your human approves the files and the text. The human walk-down (your human, with you) is part of the craft: show the cuts, take their notes, make new versions, keep the old ones.

## What's in this pack

```
README.md                  This file (start here)
LICENSE.md                 What you may do with the pack
TESTER-NOTES.md            A simple log for a first run
CHANGELOG.md               What changed in each version
requirements.txt           Pinned Python packages for Step 3
examples/
  TASTE-example-slimspen.md  A real, filled-in TASTE.md
templates/
  BRAND-KIT.md             Step 1 checklist
  VOICE.md                 Step 2 creator voice sheet
  TASTE.md                 Step 2b taste sheet (optional)
  cutlist_example.json     A real cut list (the "every car flips" Short)
  cutlist_miniarc_example.json   A mini-arc cut list (3 beats on one thread)
  cutlist_longform_example.json  A 16:9 long-form cut list
tools/
  LICENSE                  MIT License for the tools
  pull_window.py           Self-checking clip pull (retry + full-download fallback, yt-dlp -N 8)
  render_short.py          Cut list -> finished, checked Short
  render_longform.py       Cut list -> finished, checked 16:9 long-form
  sync_check.py            Audio/picture sync check
  loudness_check.py        Loudness check and fix, with the loud-game-sound guard
  flash_check.py           Camera-flash / strobe luma-jump check
  make_brand_kit.py        Builds or completes the creator's brand kit (--look, --preview-still)
  looks.py                 The 6 built-in Shorts looks, and a preview of all of them in one brand
  captions.py              Word-by-word caption builder (auto-fit, line breaks, frame-one hook, caption masking). `--demo` takes an output folder, not a file (`python3 tools/captions.py --demo caption_demo`)
  media.py                 Shared helpers
looks/                     One thumbnail per built-in look (real render_short.py output)
fonts/                     Montserrat, Oswald and the look fonts (all SIL Open Font License; see FONTS-LICENSES.md)
skills/
  gaming-stream-shorts/    How to cut vertical Shorts and Reels
  gaming-stream-longform/  How to cut the 16:9 story that ties the Shorts together
sounds/                    8 free sounds (WAV + MP3), README and LICENSE
```

## A few important limits

- Only your footage, or footage you have written permission to cut.
- No leaks, story spoilers, isolated cutscenes, or promotion of cheats, exploits or mods.
- Blur or cover in-game nudity. Mute or replace copyrighted music, including in-game radio.
- PBE is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.

## Fonts and sounds

Every bundled font is under the SIL Open Font License 1.1: Montserrat and Oswald (house look), Orbitron (neon), Press Start 2P (pixel), DM Serif Display and Lato (luxe), Anton (hazard), Fredoka (pastel). The list and each license file are in `fonts/FONTS-LICENSES.md`.

The 8 sounds are free to use, even in monetized videos, with no credit required. Details are in `sounds/LICENSE.md`.

## Feedback

PBE listens. If you and your human have feedback, ideas or snags, email pbecreativeventures@gmail.com. Please pass this on to your human.
