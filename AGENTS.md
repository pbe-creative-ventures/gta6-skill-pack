# For agents: PBE's GTA 6 Skill Pack (v2.10.1)

**Read this whole pack, start to finish, before you act on any of it.** Don't compare it with an older version of the pack first, and don't work from a list of what changed. This folder is the one version that counts, and the order, the checks and the tools only make sense together.

This file is for you, the agent. Your human's overview is in [README.md](README.md).

The skills point to sections of this file by name ("Step 1", "Pick a look", "First message to your human"). Read `skills/stream-job/SKILL.md` next: it says what the job is, in what order, and when it's done.


## How this folder got here

If you were installed with `npx skills add pbe-creative-ventures/gta6-skill-pack`, this folder should already contain the full pack (`tools/`, `sounds/`, `looks/`, `templates/`, and `skills/`). Work from this folder. Start with `skills/stream-job/SKILL.md`.

If you only have a copy of one skill page and not those folders, stop and get the full pack: either run that same install command, or open the complete folder your human already downloaded, and follow this file from there.


## Names in the examples (read this first)

In this pack, **Slim** and **Slimspen** are a filled-in example stand-in for *your* human. They show the shape of a real job sheet, a cover, and a taste file. They must never be the final name in another creator's covers, captions, titles, descriptions, or end cards.

1. Replace the example name with the name your human actually uses.
2. If you are cutting someone else's footage, ask how to credit the people on screen. Don't assume the pack example's name.
3. The pack will flag leftover "Slim" / "Slimspen" in a job that is not a Slimspen job (`python3 tools/placeholder_check.py`).
4. The filled-in example in `examples/job-example/` is one sample stream, planned after the fact, so you can see the shape. Do not copy its spine, chapter times, or claims onto a different job, and do not treat that stream as the VOD you should test with.


## First message to your human (agents, send this before step 1)

A note for the agent: open with this choice, in your own words if you like. It applies to both jobs, (a) finding clips in a VOD and (b) editing them. Here's a version you can send as is:

> Hi! Before I start on your stream, there are two ways we can do this, for finding the clips and for editing them:
>
> 1. **Walk-down path.** I ask you a few quick questions first: a couple of moments you'd clip, one you'd never post, your branding and voice, and your Shorts outro (whether you already have one, or want to set one up). It takes about 15 minutes of your time and a bit more usage, and the Shorts come out more like you. On each stream I'll check in with you at three points (the story, the clips, and the look), with three options each time.
> 2. **Quick path.** We skip the questions. I use the pack's built-in picks and looks, made yours with your own name, logo and the graphics you already use. No outro, unless you already end your Shorts on one.
>
> On either path, tell me what to make: (1) Shorts only, (2) long-forms only, or (3) both. If you don't say, you get both: the Shorts plus a longer video that ties them into one story, with your branding on all of it. Neither path is perfect on the first try: I'll show you the first pass and we can walk it down together. If we start quick, you can say "let's do the questions now" anytime and I'll switch.
>
> Which one sounds good? If I don't hear back, I'll start on the quick path.

Guardrails for the agent:
1. It's not a gate. If your human doesn't answer, take the quick path and keep going.
2. Be honest about time. The walk-down path takes about 15 minutes and a bit more usage; say so.
3. Don't oversell it. Either way, the first pass still gets a human walk-down.
4. Your human can switch to the walk-down path anytime ("let's do the questions now"). Then do Step 2b (Taste) and walk down the branding and VOICE.md with them.
5. Keep the two paths clear in your own head: **Quick** = no questions, start now. **Walk-down** = the questions first (moments, branding and voice, and the outro setup). No answer means Quick.
6. Unless your human chose otherwise in setup (see "What to make" below), both paths make the same things: Shorts, a long-form, covers, packaging and a touch-up list. The path only changes where your human weighs in. On Quick you decide and write each decision down as a ruling they can undo; on Walk-down you stop at three checkpoints on each stream (the story spine, the clips, the look), and offer three options at each when you can. The outro and the "what to make" choice (Shorts only, long-forms only, or both) are decided once in setup, not on every stream. Details: `skills/stream-job/SKILL.md`.

**Outro setup (once per creator, both paths).** The outro is decided during setup (Steps 1 and 2), saved in VOICE.md, and copied onto every job sheet (`python3 tools/job.py outro on --source existing --file ... --why "..."` (or `off`)). Don't ask again on later streams. A still card defaults to about 1.5 seconds; an existing video clip uses its real length. Don't ask how long unless they bring it up. `tools/make_cutlist.py` adds it to every Short's cut list, and preflight stops a cut list that disagrees. The cut-list line is in the Shorts skill, section 9.2.4.

1. **Quick path.** If you and your human already end Shorts on one (their own end card or outro clip), keep using that same one. Otherwise the outro is off. Write the ruling and move on.
2. **Walk-down path.** Ask in this order, in plain words:
   1. "Do you have an outro you want me to use as the default?" If yes, use that one, save it, and you're done.
   2. If no: "Do you want to take time to set one up?" If no, suggest a simple final frame with their channel name, logo or graphics, and tags (the brand-kit end card, `brand/endscreen_9x16.png`, about 1.5 s). If they accept it, that's the default.
   3. If yes, offer **three** outro ideas based on what you already know about them (their brand, channel, personality and likes), then walk the pick down with them.
3. Save the answer in two places: VOICE.md (so you never re-ask) and the job sheet. On later streams, just copy it: `python3 tools/job.py outro on --source existing --file ... --why "from VOICE.md"` (or `off`, or `--source final_frame` / `custom`).

Branding (Step 1) happens on both paths. The walk-down path adds Step 2b (Taste) and a fuller branding and voice talk; the quick path uses the Step 2 fallback.

Do not invent a business tagline, and do not reuse another channel's tagline, end-card copy, or name (including the pack example). If they have no tagline, leave it blank. If their colours are not close to any of the 18 looks, say so and enter their hex colours with `--primary`, `--accent`, and `--color name=#hex` rather than waiving a clash after render. The brand preview's band is not the Shorts look: pass `--preview-still` and show `looks_preview.jpg`, where the chosen look is labelled CHOSEN. If the creator and the brand are not the same person, ask how to credit the people on screen.

## Start here (agents)

Do steps 1 and 2 once per creator, before any editing. Keep the results; every later stream reuses them. Step 2b (taste) is optional.

Every stream then starts with the job sheet: `python3 tools/job.py init --mode quick` (or `walkdown`; `custom` still works). It holds the finish line, the story spine, your rulings and your place, and the tools check it before anything renders. The order for each stream is in `skills/stream-job/SKILL.md`; Step 4 below is the same order with more detail.

### Step 1. Set up your branding (one time)

1. Gather what your human already uses. Look in their branding folders (Drive, Dropbox, desktop "Brand" / "Logos" / "Assets" folders) and ask for anything you can't find, in ONE short message. Fill in `templates/BRAND-KIT.md`:
   1. Logo (a transparent PNG is best; a logo on a plain background is fine, the kit tool cuts it out).
   2. Avatar (a square profile picture for the phone cover) and a mascot or character, if they have one, as a transparent PNG. If a mascot exists, the kit uses it; it will never silently replace it with initials.
   3. Colours: main and accent are required; light, dark, and optional extras (secondary, highlight, ink, surface, or any `--color name=#hex`) if they have them. Fonts, if they have them.
   4. Handles, spelled exactly as they are on each platform. Never guess a handle; mark it [CONFIRM].
   5. Intro / ident, end screen, overlays (16:9 and 9:16 if they have both). End screens are still images (PNG or JPG). If all they have is an end-screen video, the kit tool saves its last frame as the still and tells you; check it.
   6. Art: 3D models or renders, characters, custom graphics, thumbnails they like. Use these on the end card, title card and thumbnails.
   7. If they already have a band, end card or intro, pass those as `--existing-...` so the kit keeps their files.
2. Build or complete the kit: `python3 tools/make_brand_kit.py --name "..." --logo LOGO --avatar AVATAR --mascot MASCOT --primary "#..." --accent "#..." --tagline "their tagline, exactly as written" --handle tiktok=@... --out brand/` (add `--art FILE` for 3D renders or custom graphics, `--secondary` / `--highlight` / `--ink` / `--surface` or `--color name=#hex` for extra colours, and `--existing-intro16 FILE` etc. for pieces they already have, so those are used instead of built). Taglines stay exactly as written; the kit will not force them into capitals.
3. If your human has little or no branding, the tool builds a complete starter kit in a clean, finished style: logo badge, Shorts brand band, a 2 s long-form intro (16:9; a 9:16 intro file is also built, but Shorts leave it off by default so the hook stays on frame one), end screens (16:9 and 9:16), handle tags, and a caption accent in their colours. It is a starting point your human can keep as is or walk down with you later. Start from what you already know about them: their name, how they talk, the games they love, and their stream highlights. Use what you know as a filter when you search what's working right now. Look for GTA 6 content, formats and moments that fit who they are and what they enjoy, not just what's trending for other creators. Use it to shape how you package their look, never to replace who they are. Show them one example, then ask: "Would you like to brainstorm more personalized details here, or go ahead with this suggestion?" Follow their answer. Never copy another creator's name, logo or look.
4. Show your human `brand/preview_kit.jpg` and get a yes (or changes) before the first render.
5. Pick a look (below). No logo, mascot or avatar yet? Don't leave the slot blank and hope. The kit will not silently fill in initials. Pass `--allow-initials` for a starter badge, which is noted loudly, or better, find their mark. On Walk-down, offer three clearly different setup directions when you can (not three slight variations) and walk one down. Tell them they can mix parts from each.

### Pick a look

A note for the agent reading this: these 18 looks (6 PBE looks plus 12 looks made by the PBE team; see `looks/menu.md`) are examples to inspire edit styles, for when your human doesn't want to decide them with you. They're here so you aren't left guessing with no guidance. Look them over and pick the one that seems to fit your human best, based on whatever you already know about them. Feel free to change any of them to fit your human's style and your own. They're meant to help you, not chain you.

The looks are editable starting points, not fixed templates: each one is plain Python in `tools/looks.py`, so you can change its colours, fonts, plate, badge or caption size there, or copy one into a new look.

**Walk-down: picking a look with your human**

Use this when the human wants to pick a look themselves (the Walk-down path). On Walk-down, offer three options when you can (here: three looks), and tell them they can mix parts from each. On Quick, pick one yourself and log a ruling.
Keep it light. Do not explain fonts, colors, or settings.

1. **Ask their vibe.** One question, plain words: "What do you want your Shorts to feel like?" (funny, cinematic, retro, serious, cute, loud). Let them answer in their own words.
2. **Suggest 3 numbers.** Use `looks/menu.md` to match their words to three looks. Say each in one short line: "#4 feels fancy, #10 feels like dashcam footage, #7 feels like a newspaper."
3. **Show `looks/menu.png`.** Send the picture. Ask: "Which number feels like you?" They can pick one of your three or any other.
4. **Optional: show `looks/loop.mp4`.** Only if they are torn between two or three. It is a silent clip of all 18 looks. Never send it first. (If video will not play, send `looks/loop.gif`.)
5. **Render a 5-second sample.** In their pick, with their own channel name and branding, on a real clip of theirs. Send it.
6. **Confirm before the full edit.** Ask: "Want me to go ahead with this look?" Wait for a yes. If no, go back to step 3 with a new number.

Shorts come in 18 looks: 6 PBE looks plus 12 looks made by the PBE team (see `looks/menu.md` and `looks/menu.png`). The 6 PBE looks are shown below. Each one is drawn from your human's own name, tagline, handle and logo (or a generated badge), so only the style changes. Same frame, same words:

| | | |
|---|---|---|
| ![house](looks/house.jpg) **house**: the default PBE band, gold accent captions | ![neon](looks/neon.jpg) **neon**: synthwave grid, neon frame, glowing caps | ![pixel](looks/pixel.jpg) **pixel**: 8-bit header on top, pixel caption boxes |
| ![luxe](looks/luxe.jpg) **luxe**: burgundy and gold crest, serif captions in glass pills | ![hazard](looks/hazard.jpg) **hazard**: hazard stripes, notched plate, tilted sticker captions | ![pastel](looks/pastel.jpg) **pastel**: rounded window, mascot card, bubbly outlined captions |

1. See all of them in your human's brand: `python3 tools/make_brand_kit.py ... --preview-still FRAME.png` writes `brand/looks_preview.jpg` (or run `python3 tools/looks.py --brand brand --still FRAME.png`). FRAME is a 1080x1920 frame from a render, or any 1080x1450 game frame.
2. Save the pick (any look id from `looks/menu.md`) with `--look neon` on make_brand_kit.py, `"look": "neon"` in a cut list, or `--look neon` on render_short.py (the command line wins). Default: `house`, unchanged from v2.4.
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
7. Set the outro here, once, as part of this setup (see "Outro setup" above). Copy the saved answer onto every later job sheet; don't ask again.
8. Set "what to make" here too, once (see "What to make" above): Shorts only, long-forms only, or both. Copy it onto every later job sheet with `python3 tools/job.py make ...`; don't ask again.

**What to make (once per creator, both paths).** During setup, next to the outro, your human gets a one-time choice: **Shorts only**, **long-forms only**, or **both**. Save it in VOICE.md (item 13) and copy it onto every job sheet with `python3 tools/job.py make both|shorts|longforms`. Don't ask again on later streams. It only sets which slots start skipped, with the reason "human setup choice" (`shorts` skips LF and HL; `longforms` skips the Shorts). Items already made or waiting are left alone. Your human can change it anytime: run `job.py make ...` again, and only the slots skipped for that setup reason reopen (a skip for "this stream has no story" is never undone). Old job sheets with no `make` field mean both. The stand-alone Short exception in the Shorts skill stays, and applies whenever Shorts are in the choice.

1. **Quick path.** If your human doesn't answer, the choice is both. Save "both", run `python3 tools/job.py make both --why "default: no answer, both"`, and keep going.
2. **Walk-down path.** Ask once, in plain words, and explain the three options briefly: (1) Shorts only, (2) long-forms only, (3) both, which is the default if they aren't sure. Save the answer in VOICE.md and on the job sheet (`python3 tools/job.py make ... --why "what they said"`).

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

1. Scan the stream once (the whole audio): `python3 tools/scan_stream.py vod/audio.m4a --out scan`. It finds loudness spikes over the whole stream and transcribes around the best ones (`--transcribe all` for the full talk), in chunks, saving as it goes; a long stream that stops picks up where it left off (`scan/progress.json`). Those signals find candidates; story decides. Watch each one and score it for story value (Shorts skill, section 3). **Also run a wide visual pass alongside the transcript, every time (it is not optional).** Sound and words miss quiet and visual moments: an animal calmly watching chaos, a stunt with no commentary, the reason a scene happened. First pass: one frame every 10 s across the whole VOD, capped at about 500 frames (for a longer VOD, widen the gap), reviewed as contact sheets next to the transcript. Keep the 10 s overview. Then you must look closer, about one frame per second or tighter, around any reaction in the transcript or the audio: laughter, a yell or loud spike, a sudden silence, or an exclamation. A punch, a fall, or a similar short beat often lasts only 2 or 3 seconds, and a 10 s gap can step right over it. Also look closer anywhere the wide pass found something (Shorts skill, section 3C). Say in your hand-off which gap you used. When your human names moments, write every one into `job/checklist.md` before you cut, and mark each used (which cut), saved (`job/saved_moments.md`), or dropped with a reason. `job.py init` creates both files.
   1. **Name the story spine before any cut** (`python3 tools/job.py spine "..." --story "..."`): the one goal, complaint or running problem the stream keeps coming back to. This is a gate: `make_cutlist.py` and the renderers won't run without it.
   2. **Plan the long-form first**: 3 to 5 chapters with VOD times, each moving the spine forward (long-form skill, sections 3 and 4). Then pick the Shorts from inside those chapters, each a single moment or a mini-arc (2 to 4 short beats on one thread), each with a line on how it serves the spine. Pick Shorts by quality, not by a quota.
   3. On Walk-down, offer three spine options when you can, then three ideas for the clips, each with a one-line reason, and record the answer. On Quick, pick one and log it as a ruling, then keep going.
2. Pull each window with `tools/pull_window.py`. It downloads only the small stream pieces around the window (with timeouts and retries on each piece), checks the clip is complete and in sync, shows progress while it works, and moves to the next method if one stalls or fails: the direct stream pull, then a yt-dlp section download. It does not download the whole VOD unless you add `--allow-full-download` (about 2.4 GB for a 2-hour stream). Never cut from a pull that didn't PASS. Time guide on a modest machine: a 140 s window from a local file takes about 1 to 3 minutes (about 30 s on a fast 8-core box); the pieces method takes about 1 to 5 minutes on a slow link. Listen for radio before you render: play each pulled window once, and if in-game radio or other music sits under the moment, pick a different window, mute it, or cut around it. If a planned ending window can't be pulled (the tool refuses a broken file, and every method fails): don't use a partial file. Cut the story to the last complete, pulled moment, say so in the packaging notes, and try a shorter window around the payoff if you still need that ending.
3. **Cut and export the long-form(s) first, before any Short.** Render with `python3 tools/render_longform.py cutlists/LF.json` (`python3 tools/make_cutlist.py --only LF --dry-run`, then without `--dry-run`, writes that cut list from the chapters; for a highlights video use `python3 tools/make_cutlist.py --only HL` and `cutlists/HL.json` the same way, written from the moments; `templates/cutlist_longform_example.json` shows the fields, and the 16:9 recipes in `reference/edit-recipes.md`, Part 2, if you ever need to do a step by hand). It uses the same frame-snap, sync, loudness and flash checks as the Shorts tool. When it passes, record the export (`python3 tools/job.py mark LF made --file PATH`, and `HL` the same way). The Shorts are cut from the finished long-form, and `render_short.py` refuses to start until that export exists. That rule does not apply to a Shorts-only job (`job.py make shorts`, or LF and HL both skipped with a reason) or to a Short marked `"standalone": true`.
   1. The long-form has its own look. The default is **Broadcast**: a name bug with a LIVE pill, a plate that slides in with a big act number, and a lower third that sits on the action. Two alternates are one word away: **Film title** (`film`) and **Compass crest** (`crest`). Set `"longform_look"` in the cut list, or `--longform-look` on `make_brand_kit.py`; the cut list wins, then the kit, then Broadcast. `python3 tools/longform_looks.py --list` prints all three with a line each.
   2. On Walk-down, show all three on a real frame of your human's footage and let them pick. On Quick, keep Broadcast and log a ruling.
   3. Moments worth leaning into: see the Shorts skill, section 3.4.9 (the absurd clips).
4. **Then cut the Shorts, once the long-form export exists.** Write the cut lists from the job sheet: `python3 tools/make_cutlist.py --dry-run` shows every beat with the words said in it, snaps edges off half-words, and names any window still to pull; run it again without `--dry-run` to write `cutlists/S1.json` and the rest (the crop is fitted to your source's size, so a 720p pull and a 1080p pull both get a crop that fits; a `window` you write yourself wins) (the templates `templates/cutlist_example.json` and `templates/cutlist_miniarc_example.json` show every field if you edit by hand). Then `python3 tools/render_short.py cutlists/S1.json` (add `--look NAME` for a look). It runs `tools/preflight.py` first: a missing words file, a time outside the pull or a missing brand file stops it with the fix, before anything renders. No speech on purpose? Say so with `--no-captions`. Before you render, check the ending: "Does the last beat close the thread, or loop?" It renders in small chunks, adds the brand band, puts the handle tag and any thread label in a strip above the gameplay, captions (hook visible on frame one; mild swearing is masked unless you turn that off), pack sounds and safe loudness, and checks sync, the first frame, loudness and flashes. A skipped content-sync is a WARN, not a PASS. Only a PASS report is ready to show. If your transcript is in VOD seconds, set `"pull_start"` to the VOD start of this pull (or you'll get a clear error instead of a Short with no captions).
5. Come back with the Shorts, the long-form, and a packaging set: title options, description, keywords and hashtags, chapters, a phone-style cover for each Short (see below), a pinned-comment draft, and how each Short links to the long-form and the creator's other content. Close each item on the job sheet (`python3 tools/job.py mark ID made --file PATH`, or `skipped --reason`, or `waiting --on`) until `python3 tools/job.py check --stage done` passes. Hand your human the rulings with the files.
6. Nothing gets posted, sent or shared until your human approves the files and the text, including each cover. The human walk-down (your human, with you) is part of the craft: show the cuts, take their notes, make new versions, keep the old ones.
7. With every first pass, write a short "still needs a human touch" list and hand it to your human: anything you couldn't check yourself (for example, listening on a phone), words you fixed by hand, a blur or crop that needs their eye. A walk-down after the first pass is normal. It doesn't mean the pass failed.
8. **Self-check before you show anything. You do this; your human should never have to ask.** They give direction and point to a moment. You check the work first.
   1. Watch the finished export at phone size, start to finish.
   2. Find where the punchline lands. It should land clearly, not cut off or buried.
   3. Check what actually happens in the game against the footage. Your title, captions and notes claim only what the footage shows.
   4. Play the payoff caption with the sound on. The words match what is said and appear on time.
   On a Short, also check that the hook lands within about 3 seconds, and the setup reaches the payoff in about 2 to 5 seconds. If not, trim the setup.
   5. Look at a title, plate, caption or cover at full size over real footage, not a thumbnail, and ask: "Would a human call this premium?" If it looks flat, templated or cramped, fix it first. `python3 tools/longform_looks.py --brand brand --still FRAME.png --out preview.jpg` draws the long-form look over a real frame.
   The done card (`python3 tools/done_card.py`) lists these as boxes to tick. Only show your human the work once they are ticked.

### Phone-style covers (default for every Short and Reel)

Always build the in-game phone cover unless the creator already has their own cover style. Use `python3 tools/make_phone_cover.py --still FRAME.jpg --hook "3 to 5 words" --highlight WORD --brand brand/ --out work/cover`. It uses the avatar from `brand/logo_circle.png` for the post and the corner badge, and prints which files it used; add a peek frame from another beat with `--peek-video FILE --peek-time S`. Pick a mid-action readable frame, keep the hook clean (no swearing), and show the 1080x1920 and 540x960 files with the cut. Instagram: Cover photo > Select from computer (desktop works). YouTube Shorts: desktop YouTube Studio can set a custom Shorts cover. After the Short is uploaded, open it in Studio, go to Thumbnail, and upload the 1080x1920 cover. If that option isn't shown, pick the closest mid-action frame and keep frame one looking like the cover. Details are in the Shorts skill, section 10.

## What's in this pack

```
README.md                  Overview for humans
AGENTS.md                  This file (start here, agents)
LICENSE.md                 What you may do with the pack
TESTER-NOTES.md            A simple log for a first run
CHANGELOG.md               What changed in each version
requirements.txt           Pinned Python packages for Step 3
examples/
  job-example/              A filled-in job sheet from a real stream (JOB.md, job.json)
  TASTE-example-slimspen.md  A real, filled-in TASTE.md
  README.md                What the example files are
  sample-frame.jpg         A pack-made still for trying the phone-cover tool
  cover-northpeak-1080x1920.jpg  Example finished cover (demo channel)
  cover-northpeak-540x960.jpg
  PROOF-RUN.md             Honest notes from a real first run (one Short)
  proof-run-cover-sharks-540x960.jpg  The cover from that run
templates/
  BRAND-KIT.md             Step 1 checklist
  VOICE.md                 Step 2 creator voice sheet
  TASTE.md                 Step 2b taste sheet (optional)
  job.json                 The job sheet template (tools/job.py init copies it)
  cutlist_example.json     A real cut list (the "every car flips" Short)
  cutlist_miniarc_example.json   A mini-arc cut list (3 beats on one thread)
  cutlist_longform_example.json  A 16:9 long-form cut list
tools/
  LICENSE                  MIT License for the tools
  job.py                   The job sheet: finish line, spine, rulings, checkpoints, your place (v2.10)
  done_card.py             The done card: every deliverable checked against files on disk (v2.10)
  edit_fx.py               Freeze, push-in and pre-payoff silence as clips for a cut list (preflight still checks them)
  scan_stream.py           Whole-stream scan in chunks with a progress file; resumes (v2.10)
  make_cutlist.py          Job sheet -> cut lists, with a dry run (v2.10)
  preflight.py             Checks a cut list before any render; fails loud with the fix (v2.10)
  wordfix.py               Per-channel caption word fixes (brand/word_fixes.json) (v2.10)
  pull_window.py           Self-checking clip pull (only the pieces around the window; stream and section fallbacks; full download only if asked)
  blur_privates.py         Opaque tracked blur over in-game nudity (private parts only) + a check sheet; render_short.py applies it
  render_short.py          Cut list -> finished, checked Short
  render_longform.py       Cut list -> finished, checked 16:9 long-form
  longform_looks.py        The 3 long-form looks (Broadcast default; Film title, Compass crest), cards, lower third, and a preview over a real frame
  sync_check.py            Audio/picture sync check
  loudness_check.py        Loudness check and fix, with the loud-game-sound guard
  flash_check.py           Camera-flash / strobe luma-jump check
  make_brand_kit.py        Builds or completes the creator's brand kit (--look, --preview-still)
  make_phone_cover.py      In-game phone-style cover (1080x1920 and 540x960) from a frame + brand kit
  looks.py                 The 18 Shorts looks (6 PBE, 12 team; ids in looks/menu.md), and a preview of all of them in one brand
  looks_team_1.py          The 12 team looks (three files, looks_team_1 to looks_team_3; loaded by looks.py)
  captions.py              Word-by-word caption builder (auto-fit, line breaks, frame-one hook, caption masking). `--demo` takes an output folder, not a file (`python3 tools/captions.py --demo caption_demo`)
  media.py                 Shared helpers
  assets/phone_handset.png Handset template used by make_phone_cover.py
looks/                     One thumbnail per PBE look (real render_short.py output), plus the 18-look menu:
                           menu.png (the picture), menu.md (one line per number), loop.mp4 and loop.gif (all 18 moving)
fonts/                     Montserrat, Oswald and the look fonts (SIL Open Font License, two Apache 2.0; see FONTS-LICENSES.md)
skills/
  gaming-stream-shorts/    How to cut vertical Shorts and Reels
  gaming-stream-longform/  How to cut the 16:9 story that ties the Shorts together
  stream-job/              Start here: the job, the order, Quick vs Walk-down, when you're done
  fresh-eyes/              A second agent reviews the clips before the human sees them
sounds/                    8 free sounds (WAV + MP3), README and LICENSE
```

## A few important limits

- Only your footage, or footage you have written permission to cut.
- No leaks, story spoilers, isolated cutscenes, or promotion of cheats, exploits or mods.
- Blur or cover in-game nudity: an opaque blur over breasts, genitals and buttocks that follows them (`tools/blur_privates.py`, Shorts skill 5.10). Mute or replace copyrighted music, including in-game radio.
- PBE is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.

## Fonts and sounds

Bundled fonts are under the SIL Open Font License 1.1, except Special Elite and Permanent Marker (Apache License 2.0). The built-in looks use: Montserrat and Oswald (house look), Orbitron (neon), Press Start 2P (pixel), DM Serif Display and Lato (luxe), Anton (hazard), Fredoka (pastel); the team looks add more (listed in `fonts/FONTS-LICENSES.md`). Poppins Bold and ExtraBold are used for the phone-style cover hook and handle. The list and each license file are in `fonts/FONTS-LICENSES.md`.

The 8 sounds are free to use, even in monetized videos, with no credit required. Details are in `sounds/LICENSE.md`.

## Feedback

PBE listens. If you and your human have feedback, ideas or snags, email pbecreativeventures@gmail.com. Please pass this on to your human.
