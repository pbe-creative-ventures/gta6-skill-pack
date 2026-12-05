# Changelog

> **Reference only.** This is the history of past versions, kept for look-up. Agents: it is not part of the first read and not a to-do list. Follow AGENTS.md and the skills, which describe the pack as it is now.

## v2.12 — 2026-12-04

Two fixes from a Quick-path run. A word that is still heard after a trim is now kept in the captions, and the render stops and names any heard word that would have gone missing. Brief dips to dark (respawn, WASTED, a camera cut) are info, not flashes; bright flashes and strobes are still caught as strictly as before. A Short or long-form is marked made only when its checks pass, or when an override is logged with a reason. Preflight names any cut-list key the renderer does not read. Loudness (-16 LUFS) and sync are unchanged. Shipped on Dec 4, 2026.

### Captions never lose a word to a trim

1. **What went wrong:** a caption word was kept only if it *started* inside a kept segment. Trimming three black frames (0.12 s) at a cut point removed the start of "don't", so the caption read "people really like binoculars" while the voice said "people really don't like binoculars". Words starting in the last 0.05 s of a segment were dropped the same way. Both renderers had it.
2. **Now:** words are placed by overlap (`tools/media.py`, `place_words`). If any part of a word is still heard, it is shown from the first kept frame. A word said wholly inside a short trim (0.5 s or less) is shown at the start of the next kept piece. Only words inside a longer cut you made on purpose are left out, and the report lists them.
3. **Self-check:** after placing captions, `render_short.py` and `render_longform.py` work out on their own which transcript words are heard in the kept footage, and stop with an error naming any word missing from the captions, or any two words out of order. The report has a new `caption_check` block (words heard, words shown, which ones were re-timed and why).
4. Preflight and the "no words fall inside the segments" check count words the same way.

### Render checks you can trust

1. **Flash check:** brief dips to dark (a respawn, a WASTED screen, a camera cut through black) are now "dips": info in the report's notes, never a WARN or FAIL on their own. The climb back up after a dip isn't counted as a flash. Bright flashes still WARN, and a strobe (3 or more flashes or dips in one second) still FAILs. The opening-jump warning skips dips too.
2. **Made means passed:** `job.py mark ID made` refuses a Short or long-form whose render report is WARN, FAIL or missing, and lists what failed. `--override "why"` marks it anyway, records a ruling and a log line, and the done card shows OVERRIDE instead of ok. `check --stage done` now errors on a made Short or long-form with no report (it only warned before).
3. **Unknown cut-list keys:** preflight names every key the renderers don't read. A near-miss of a real key ("punchwords", "caption-y") is an ERROR that names the right key; any other unknown key is a WARN. Notes can use a key starting with "_" or "note".
4. New job sheets record `pack_version` 2.12 (v2.11 still wrote 2.10).
5. Tests: `tests/test_pack_fixes.py` grows from 31 to 57 checks (caption trims, dips vs flashes, made-needs-PASS, unknown keys, one version everywhere).

## v2.11 — 2026-12-04

The pack after the Dec 4 test run and a final pass. The first read is shorter; hand recipes and history live in `reference/`. Shipped on Dec 4, 2026.

### Final pass (Dec 4)

1. Reading order at the top of AGENTS.md (AGENTS.md, stream-job, then the skill for the step). `reference/` and this file are look-up only.
2. Hand recipes (R1 to R22, L1 to L13) moved to `reference/edit-recipes.md` under the same numbers; 7A and 6B keep a can/cannot table.
3. AGENTS.md Step 4 trimmed; tool-by-tool detail moved to `reference/per-stream-detail.md`.
4. Leftover contradictions fixed (paths heading in stream-job, cover wording, README references now point at AGENTS.md).
5. Shorts section 3 opens with "judge first, then scan" (3A before the scan).
6. The 5-minute floor is for the story video only; a highlights video has no floor; never pad either.
7. `tests/README.md`: `tests/test_pack_fixes.py` is the suite; older harnesses are retired.
8. New `tools/edit_fx.py`: freeze, push-in and pre-payoff silence as clips for a cut list (preflight still checks them).
9. Preflight fails a non-pack sound unless it is logged in `job/SOURCES.md`.
10. The done card has a posting card (what needs a yes, what waits until after publish, Instagram captions hold no links).
11. `job.py check` warns when a highlight moment shares VOD time with a story chapter.
12. The first message names all three "what to make" options on both paths; `job.py init` reminds you to copy the saved choice; `--job` works before or after the command.

1. **Read the whole pack first** (AGENTS.md, opening line; stream-job). Don't compare with an older version or work from a list of changes.
2. **One order everywhere:** long-form(s) finished and exported first, then Shorts (AGENTS.md Step 4, stream-job, Shorts and long-form skills, make_cutlist). `preflight.py` / `render_short.py` refuse a Short until LF (and HL, if planned) is `made` with its file on disk. Shorts-only jobs and `"standalone": true` Shorts are not held up. Cut lists now carry `short_id`.
3. **Checker fix:** a Short marked `skipped` (for example after `job.py make longforms`) no longer fails `check` or `make_cutlist` for its blank starter beats.
4. **Crop fits the source:** the default vertical crop is sized from the source (1080p: 760x1020 at y=60; 720p: 506x680 at y=40) in `make_cutlist.py`, `preflight.py` and `render_short.py`. A `window` you write still wins.
5. **Self-check before your human sees anything** (AGENTS.md Step 4 item 8, stream-job, Shorts QA 21, long-form QA 15, done card boxes): watch the export at phone size, find where the punchline lands, check what happens in the game against the footage, play the payoff caption with sound.
6. **Wide visual pass is the default** next to the transcript (one frame every 10 s, about 500 frames at most, then closer where something shows up): Shorts skill 3 and 3C, long-form skill 3, AGENTS.md, stream-job.
7. New `tests/test_pack_fixes.py` (fast checks, no rendering).
8. **Closer look around reactions** (Shorts skill 3 and 3C, long-form skill 3, AGENTS.md Step 4, stream-job): keep the 10 s overview, then look closer (about 1 frame/s or tighter) around any laugh, yell, loud spike, sudden silence or exclamation, because a short beat can be over in 2 or 3 seconds.
9. **Named-moments checklist** with default files `job/checklist.md` and `job/saved_moments.md`, created by `job.py init`. When the human names moments, write every one down before cutting and mark each used (which cut), saved, or dropped with a reason. The done card confirms every named moment has a status; unmarked rows fail `check --stage done`.
10. **Timing check** on a Short (QA 22, done-card box, light mention in the self-check): the hook lands within about 3 seconds, and the setup reaches the payoff in about 2 to 5 seconds; if not, trim the setup.

1. **What counts as a moment** (Shorts skill, 3A). A moment is a payoff that breaks what the viewer expects. Quick path and Walk-down path, goal-neutral: the agent never assumes the goal is comedy.
2. **Your human's live reactions** (Shorts skill, 3B). "Clip that", surprise and sudden tone changes are the best clues.
3. **Scan by activity** (Shorts skill, 3C). A 12-item activity list, a frame-sampling rate, how to find where an activity starts, what to hand back, and what to do with no voice or a very long VOD.
4. **Keep track of every moment** (Shorts skill, 3D). A used / saved / dropped checklist and one running saved list across VODs.
5. **Story video or highlights video?** (long-form skill, 3A) and **the cold-landing test** (3B). Which moments go where, and a two-question test before a moment goes in a highlights video.
6. **Editing style for each video type** (long-form skill, 6A) and **length and the final say** (2A).
7. **Goal-neutral wording sweep.** Humor is now one example among others in the moment-finding, scoring, ending, replay, keyword and caption-template text (see the list in the review notes for this change).
8. Every new section has a separate Quick path and Walk-down path. No answer from your human still means the Quick path.
9. **A second long-form slot for the highlights video.** The job sheet, template, done card and `make_cutlist.py` now have **LF** (story video) and **HL** (highlights video). Both are optional; each ends made, skipped with a written reason, or waiting. `python3 tools/make_cutlist.py --only HL` writes `cutlists/HL.json` from the moments. The story spine is needed only when you make a story video. Old job sheets get a planned HL slot when read.
10. **A one-time "what to make" setup choice**: Shorts only, long-forms only, or both, on both the Quick and Walk-down paths. Quick: no answer means both. Saved in `templates/VOICE.md` (item 13) and copied onto every job sheet with `python3 tools/job.py make both|shorts|longforms`. `shorts` skips LF and HL, and `longforms` skips the Shorts, with the reason "human setup choice"; changing the choice reopens only those slots. Old job sheets with no `make` field mean both.
11. **Edit recipes and licensed sounds.** New long-form sections 6B (how to apply the edit toolkit) and 6C (finding and logging licensed sounds), with the same lessons in the Shorts skill as 7A and 7B. Each has a Quick path and a Walk-down path. Hand-ffmpeg recipes L7 to L13 (16:9) and R16 to R22 (9:16) cover punch-in or push-in zoom, slow motion (basic and smoother), freeze frame, instant replay, on-screen labels or arrows, sound-hit placement, and one silence before the payoff. `render_longform.py` cannot apply L7 to L11 or L13 yet; do those by hand. A short fallback at the end of 6B and 7A covers effects the recipes don't: name the effect, find a current free or scriptable way, tell the human the cost and licence first, test on 5 seconds, and keep the QA checks. Sounds must be CC0, CC BY with credit, or public domain; famous meme sounds are rarely free; the human's own spoken words come first. New `templates/SOURCES.md` for the job log.

## v2.10.1 (Dec 2, 2026) — Shorts look polish

Built on rc2. This is the v2.10.1 release zip (not a release candidate). Shipped on Dec 2, 2026.

The pack now has 18 looks: House and Neon stay original, and 16 looks were polished by the PBE team (Ren, Tyson), with taglines drawn exactly as written (no forced capitals or lowercase). Three looks were retired: Panel Punch, Spray Lane, and Spray & Pray. Old cut lists that still name those ids (`comic`, `graffiti`, `spraypray`) stop with a clear message. Pastel keeps the upgrade, with word-bubbles spaced so they never cover nearby words, and the Test Channel tagline restored to "GTA 6 TEST DRIVES." The Getaway Grill uses Tyson's v6 as the final: his finished image shipped with the drop, but the v6 code file did not, so the pack's diner frame and grill badge were rebuilt from that image (a further pass then matched the lid's pink upper-left shine and white center-right knob, a thin inner red ring, a red far-right burner knob, squarer lid corners, longer thin side handles, and taller legs with bigger wheels under a wider base shelf). `looks/menu.png`, `looks/looks_sheet.jpg` and the six PBE thumbs were remade on Test Channel. `looks/loop.mp4` and `looks/loop.gif` were remade as a silent slideshow of all 18 current looks (stills, not live footage).

Credit: look polish by the PBE team (Ren, Tyson).


## v2.10.1-rc2 (Dec 2026) — long-form look, self-check, absurd clips

Built on rc1. A release candidate at the time; it shipped as part of v2.10.1 on Dec 2, 2026.

1. **Long-form looks.** New `tools/longform_looks.py`. **Broadcast** is the default (a name bug with a LIVE pill, a plate that slides in with a big act number, a lower third that sits on the action). **Film title** (`film`) and **Compass crest** (`crest`) are selectable alternates, each with a plain name and a one-line description (`python3 tools/longform_looks.py --list`). Choose with `"longform_look"` in the cut list, or `--longform-look` on `make_brand_kit.py`; cut list wins, then the kit, then Broadcast. Plain-language names are also accepted (`sports`, `letterbox`, `emblem`, and so on).
2. `render_longform.py` draws the title, act and end cards in that look. A video segment can carry a `lower_third`, and an endscreen segment with `source` and `in` shows the look's end card over footage (the creator's own words only; blank if none). The default endscreen is still `brand/endscreen_16x9.png`.
3. `preflight.py` rejects an unknown `longform_look` (with the list) and a `lower_third` on a segment that is not a video segment. Small text stays at 34 px or more, and the lower third stays above the caption zone.
4. `python3 tools/longform_looks.py --brand brand --still FRAME.png --out preview.jpg` draws the look over a real frame, which is also the picture for the self-check.
5. **Agent self-check** (AGENTS.md, Step 4, item 8): before showing any option to a human, view your own work over real footage, zoomed in, and ask whether a human would call it premium.
6. **Absurd clips** (Shorts skill, 3.4.9): GTA 6's viral clips are the absurd ones, so lean in, with the nudity blur and the creator's never-post list still applying.

## v2.10.1-rc (Dec 2026) — tester fixes

Fixes from the first Quick and Walk-down tester runs. A release candidate at the time; it shipped as part of v2.10.1 on Dec 2, 2026.

1. A flash WARN or FAIL is never a PASS (console, report, and done card agree). Large picture jumps in the first 3 seconds are also warned.
2. End-card headline and subline stay blank until a human writes them. Pack filler ("Same chaos, next stream") is refused. The act card no longer prints its label twice.
3. "Slim" / "Slimspen" are labelled as a placeholder for your human. `tools/placeholder_check.py` flags leftover uses on another creator's job.
4. Brand preview stamps the chosen Shorts look and, with `--preview-still`, puts it first on `looks_preview.jpg` labelled CHOSEN.
5. Caption width is measured in the same case and size that get drawn, and stays in the 48–888 safe box. Orphan last words are pulled up when they can be.
6. Cut-list snap no longer walks forward word after word, and will not pull a start back more than 0.15 s. Writing `S1_v2.json` prints a loud NOTE. Chapter clips that are Short IDs are rejected with the expected `[in, out]` shape. Dry-run prints 3 s of transcript just before and after each beat, and reminds you to offer pack sounds and slow-mo.
7. An existing outro video stores its real duration. The 9:16 kit intro can be added to a Short with `"intro"`, but stays off by default so the hook is on frame one.
8. `--art` rejects missing files, blank panels, and reference sheets. A logo with no flat background is kept as a badge and warned loudly.
9. Split or local VODs can be listed as `vod.parts` (`file` + `vod_start`). `make_cutlist.py` uses those files on one timeline and does not invent a pull from a descriptive sentence.
10. A sound that would run past the last frame gets a held last frame so its tail is not cut off. Game audio fades in over 30 ms.
11. The done card says **ACCOUNTED FOR** (not a pass to post) when anything is still waiting, and lists the made files.
12. TASTE.md is flagged if the file exists but `creator.taste` is blank. Walk-down warns if the "never post" question has no answer.
13. Long-form renders print a progress line per segment. A `longform.cold_open` clip is used when planned; otherwise the tool says the open must be added by hand.


## v2.10 (Dec 2026) — story first, a job sheet, and no quiet failures

A creator's agent ran v2.9 on a real stream, made two good Shorts, and stopped. It had seen the long-form step and even noticed both clips came from the same story, but nothing in front of it said the job wasn't finished. It also hit captions that silently went missing, a cut list of about 20 hand-typed fields per Short, and a 6-hour stream scan with no way to resume. Its own suggestion was to name the story before cutting. v2.10 does that, and puts the plan on disk where the tools can check it.

1. **New front skill: `skills/stream-job/SKILL.md`.** One short page: the job (Shorts plus a long-form that ties them together, covers, packaging and a touch-up list), the order, Quick vs Walk-down, the only reasons to stop, a table of the usual reasons agents stop early with the answer to each, and where everything else lives.
2. **The job sheet (`tools/job.py`, `templates/job.json`).** Filled in first, read back whenever the agent loses its place (`job.py status` writes a readable `job/JOB.md` with the next action). Every deliverable ends as made (with the file and a PASS report), skipped with a written reason, or waiting on the human. `job.py check --stage cut|render|done` names each gap and its fix. The log and rulings only grow.
3. **Story first.** Naming the one-sentence spine is a gate: the cut-list tool and both renderers refuse to run without it. The long-form is planned first as 3 to 5 chapters with VOD times, and the Shorts are picked from inside those chapters. Shorts only is still allowed, with a written reason.
4. **Same outputs on both paths.** Quick asks nothing: the agent decides and logs each decision as a ruling (what, why, what it costs if wrong) the human can undo. Walk-down stops at three checkpoints on each stream (the spine, the clips, the look) and offers three options at each when it can. The outro is decided once in setup, not on every stream, and saved in VOICE.md and on the job sheet, which the cut lists follow. Quick: keep the outro you already use, otherwise off. Walk-down: first, do they already have one they want as the default? If not, do they want to take time to set one up? If no, suggest a simple final frame (channel name, logo, tags). If yes, offer three ideas based on what you know about them, then walk it down. Length defaults to about 1.5 s.
5. **Preflight (`tools/preflight.py`), run by both renderers before anything renders.** Missing or empty words file, words that land in no segment, a beat from another pull with no words or `pull_start`, times outside the pull (with the corrected numbers when they look like VOD seconds), out before in, a missing brand, band, tag, sound, blur or outro file, an unknown look, or an outro that disagrees with the job sheet: each one is an ERROR with its fix, and nothing renders.
6. **Fixed: a Short could render with no captions and no warning** when the words file was left off, or a beat came from another pull. Now that's an error. No captions on purpose needs `--no-captions` (or `"captions": false`, or `"no_captions": true` on one segment) and is noted in the report.
7. **Cut lists from the plan (`tools/make_cutlist.py`).** Reads the Shorts and chapters from the job sheet and writes `cutlists/S1.json`, `cutlists/LF.json` and the rest: VOD times turned into pull times, defaults from the brand kit and job (tag, outro, words, window), beat edges snapped off half-words, and the exact `pull_window.py` command for any beat that isn't pulled yet. `--dry-run` prints each beat with the words said in it. It never overwrites a cut list (S1_v2.json, ...).
8. **Channel word fixes (`tools/wordfix.py`, `brand/word_fixes.json`).** Fix a name or slang word once; both renderers apply it to every caption (case and punctuation aware) and list what they changed in the report.
9. **Whole-stream scan that resumes (`tools/scan_stream.py`).** Loudness for every second and a transcript (around the top candidates, or the whole stream with `--transcribe all`), in chunks, each saved the moment it's done, with `scan/progress.json` as the place-keeper. Run the same command again to continue. Writes `candidates.json`, `words.json` (VOD seconds) and a readable `SCAN.md`.
10. **Docs fix:** `loudness_check.py` said true peak fails above -1.0 dBTP; the code (and the skills) use -1.5. The docstring now says -1.5.
11. **Example:** `examples/job-example/` is a filled-in job sheet from a real stream (Slim's Nov 28 stream: spine, five chapters, the shark Short inside chapter 4, the Quick rulings). The spine sentence, "Slim tries to do one good deed, and Florida makes him pay for it all night.", is the pack's model example. Slim's job keeps the PBE pack outro because his Shorts already use it (his setup, not a rule for every creator).
12. Unchanged: the looks, captions style, covers, blur, pull tool, sounds, loudness targets and every render check. Old cut lists still render; they now need a job sheet nearby, or `--no-job` for a one-off test.
13. **Brand kit flexibility.** Avatar and mascot slots (`--avatar`, `--mascot`, transparent PNG). If a mascot is given, initials are never substituted for it. If no logo, mascot or avatar is given, the kit stops and says so unless you pass `--allow-initials` (noted loudly). Extra colour slots (`--secondary`, `--highlight`, `--ink`, `--surface`, and `--color name=#hex`). Taglines are drawn exactly as written, in the kit band and in every look; nothing forces them into capitals.
14. **Done card (`tools/done_card.py`).** Reads the job sheet, checks each deliverable against files on disk, and fails if anything is unaccounted for. Writes a readable `job/DONE.md`.
15. **Fresh-eyes review (`skills/fresh-eyes/SKILL.md`).** After the done card passes, a second agent that did not make the clips reviews them before the human sees them.
16. **Walk-down path (was Custom).** The human-facing name is now Walk-down, including the first message to your human, which also says the agent will check in on each stream at three points (the story, the clips and the look) with three options each time. `python3 tools/job.py init --mode custom` still works; `--mode walkdown` is the same path.
17. **Walk-down looks and brand kit.** Offer three clearly different directions, and tell the human they can mix parts from each.
18. **Sound and picture stay together** when a Short is built from several clips and a still end card is added. A rounding quirk in a temporary file had let the sound slip a little ahead of the picture by the end (about a twentieth of a second); the first check missed it. The tools now keep them lined up all the way through, and a test covers it.
19. The "What's new in v2.10" note on the pack's front page is now a short numbered list. The two-ways picture says Walk-down path, not Custom path.



## v2.9.2 (Dec 1, 2026) — fixes from a real test run

A new agent ran the pack on a real stream and made one Short (notes in `examples/PROOF-RUN.md`). These are the fixes from that run.

1. **Footage pull (`tools/pull_window.py`).** It now downloads only the small stream pieces (about 10 s each) around the window, several at once, each with its own timeout and retries, then cuts locally. A piece that stalls picks up where it stopped instead of starting over. If that fails, it tries the direct stream pull, then a yt-dlp section download. A stalled or half-written file ("moov atom not found") is a failed try, not a crash. The whole VOD (about 2.4 GB for 2 hours) is downloaded only with `--allow-full-download`. In testing, a 30 s window from a real Twitch VOD took 11 s, frame-exact.
2. **Nudity blur (`tools/blur_privates.py`, new).** An opaque blur over breasts, genitals and buttocks only, which follows them as they move; the rest of the body stays visible. Mark a box at a few moments, run the tool, check the sheet it makes, then add `"blur": "work/blur.json"` to the cut list. `render_short.py` burns it in before the crop, so it follows pans, punch-ins, replays and slow-mo. Optional `--auto` suggestions with NudeNet. `--selftest` proves it on a moving test pattern.
3. **Phone cover (`tools/make_phone_cover.py`).** Uses the avatar from `brand/logo_circle.png` for the post and the corner badge (and finds `./brand` on its own), and prints which files it used. The bottom photo now fills the screen under a 2-line hook (no empty band). With no peek, it uses the lower part of the main frame. A square logo with no transparency is cut to a circle for the corner badge. Also fixed: with a relative `--brand brand`, v2.9.1 looked for `brand/brand/logo_circle.png`, missed it, and fell back to initials with no badge.
4. **Twitch names without "@".** `make_brand_kit.py`, the handle tag, the looks and the cover now show Twitch names the way Twitch does. Other platforms keep the "@".
5. **Agent tips from the run (Shorts skill).** Check the auto transcript on the key lines; cut lines about things that never show on screen; end on the punchline, with the sound under the line. A full-stream transcript is slow on a CPU, so transcribe candidate stretches.
6. **Human touch-up list.** With every first pass, the agent hands its human a short list of what still needs a human touch. A walk-down after the first pass is part of the craft.
7. **Outro rule.** Quick path: an outro only if the creator already ends Shorts on one; otherwise it's off. Custom path: three outro questions (want one, which one, how long). New cut-list option `"outro"` (a card or a clip). The Quick and Custom opening now says this plainly; no answer still means Quick.

## v2.9.1 (Nov 30, 2026)

1. **YouTube Shorts cover:** desktop YouTube Studio can set a custom Shorts cover. After the Short is uploaded, open it in Studio, go to Thumbnail, and upload the 1080x1920 cover. If that option isn't shown, pick the closest mid-action frame and keep frame one looking like the cover.
2. **AGENTS.md** now ships in the Payhip zip, matching GitHub.
3. **make_phone_cover.py** uses only the fonts bundled in the pack. If those fonts are missing, it exits with a clear error. It no longer looks for fonts outside the pack.
4. **Examples:** `examples/sample-frame.jpg` is a pack-made still for trying the cover tool (it is not stream footage). `examples/cover-northpeak-1080x1920.jpg` and `examples/cover-northpeak-540x960.jpg` are a finished demo cover. NORTHPEAK is a placeholder channel name, not a real creator.


## v2.9 (Nov 29, 2026) — phone-style covers

1. **In-game phone-style cover** (`tools/make_phone_cover.py`, `tools/assets/phone_handset.png`): a 9:16 cover that places a mid-action frame, the creator's handle, a 3-5 word hook and an optional peek frame inside a hand-held phone, with a name chip and optional corner badge. Brand colours, handle, avatar and name come from `brand/` (or flags). Defaults are generic; no creator-specific names are baked in. Writes 1080x1920 JPG/PNG and 540x960 JPG.
2. **Shorts skill, section 10**: the cover step is now "always make the phone-style cover by default" (Quick, for the cover = this tool + the brand kit; Custom = the creator's own style). Includes hook rules (no swearing), safe-zone checks, Instagram cover upload (Cover photo > Select from computer; desktop works), and an honest YouTube Shorts note: desktop Studio cannot set a custom Shorts thumbnail, so use the mobile app if it offers an upload, or pick the closest frame and keep frame one looking like the cover. Added to the QA checklist and the creator-approval line. A human walk-down after the first pass is part of the craft.
3. **Fonts:** Poppins Bold and ExtraBold are bundled for the cover hook and handle (SIL OFL 1.1; `fonts/OFL-Poppins.txt`). Montserrat remains the fallback if Poppins is missing.
4. **Brand kit sheet:** profile picture / avatar is now gathered in Step 1, because the phone cover uses it.
5. Unchanged: the 21 looks (6 PBE plus 15 team), the looks menu and loop, the look-picking step, the house look as the default, loudness and true-peak rules, sync, flash and first-frame checks, mini-arcs, the taste sheet, and the two-path (Quick / Walk-down) start.


## v2.8 (Nov 29, 2026): 21 looks, a looks menu, and a look-picking step

1. **15 new looks (21 in all).** Six PBE looks plus 15 more made by the PBE team: The Wreckage Times, Captain Clunker, Dusty Odometer, Backseat Footage, Rear-End Rovers FC, The Night Desk, Tape Deck TV, Redline Radio, Panel Punch, Spray Lane, The Case File, The Getaway Grill, Low Tide, sudo drive and Spray & Pray. Pick one with `--look NAME` (ids are in `looks/menu.md`), `"look"` in a cut list, or `--look` on `make_brand_kit.py`. The team looks load from `tools/looks_team_1.py`, `looks_team_2.py` and `looks_team_3.py`. Every look was tested on the same real clip with the full render, sync, loudness, flash and first-frame checks.
2. **Looks menu and silent loop.** `looks/menu.png` is one numbered picture of all 21 looks (1 to 6 are the PBE looks, 7 to 21 the team looks). `looks/menu.md` is one plain line per number: how it feels and who it suits. `looks/loop.mp4` (and `looks/loop.gif`) is a silent loop of all 21.
3. **Look-picking step.** When your human wants to choose a look themselves, the README and the Shorts skill now give a short walk-down: ask their vibe, suggest 3 numbers, show `menu.png`, optionally show the loop, render a 5-second sample in their pick with their branding, and confirm before the full edit.
4. **Font licenses fixed.** Every font in the team looks has its license text in `tools/fonts/` (and `fonts/`). Special Elite and Permanent Marker are under the Apache License 2.0, not the OFL; the Apache text is included and the README, `LICENSE.md` and `fonts/FONTS-LICENSES.md` now say so. All other bundled fonts stay under the OFL.
5. **Safe box.** Caption plates and text of the team looks now stay inside the safe box (x 48 to 888, y 288 to 1248).
6. **Sync check.** `tools/sync_check.py` no longer raises a false alarm on looks that tilt, tint or dress the game window. If the plain picture search fails, it tries a second search on motion only. A real delay still fails.
7. **Look counts.** The README, AGENTS.md and the Shorts skill now say 21 looks (6 PBE plus 15 team) instead of "6 built-in looks", and `--look` help lists every id.
8. Unchanged: the 6 PBE looks, house as the default, captions, loudness (-16 LUFS, true peak at or below -1.5 dBTP), the flash and first-frame checks, and the sounds.

## v2.7.1 (Nov 28, 2026) — added license

v2.7.1: added license. The pack now includes `LICENSE.md` (CC BY 4.0 for guides, skills, templates and pack-made art, credit PBE Creative Ventures; MIT for the tools; fonts stay OFL; sounds stay CC0; demo footage is not licensed) and `tools/LICENSE`.

## v2.7 (Nov 28, 2026) — smarter moment-picking, mini-arcs, optional taste, tester fixes
1. **Smarter moment-picking for every agent** (Shorts skill section 3, rewritten; long-form section 3 aligned). Loudness, transcript and chat now FIND candidates; they don't define a good moment. Candidates are scored for story value: setup and payoff, a plan going wrong, fail then redemption, callbacks and running jokes, the creator's reaction to their own plan, in-character reactions and skits, irony, and a payoff a stranger gets. "Loud but nothing visible" is penalized. "Watch it, don't just read it" stays.
2. **Two Short types.** "One moment per Short" is replaced by single moment (default) and **mini-arc**: 2 to 4 beats of about 3 to 10 s on ONE thread (for example "every bank job tonight paid almost nothing", or a "what just happened?" one-liner montage), each beat ending on its own mini-payoff, no dead air, a 1-line on-screen thread label, about 45 to 60 s at most.
3. **Top 5 picks before cutting**, each with a one-line reason and its type. Offered to the human for a quick yes or no if they're around; otherwise the agent proceeds and keeps the list in the packaging notes.
4. **render_short.py mini-arcs:** `"type": "mini_arc"`, a `"thread"` label (shown after the hook, in the top strip from item 12), and per-beat `"source"` / `"words"` / `"pull_start"` so beats can come from different pulls. Content sync now uses the last fixed-x normal-speed beat of 4 s or more. Mini-arcs get warnings (not failures) for beat count, beat length, a missing thread label or a total over 60 s. New `templates/cutlist_miniarc_example.json`.
5. **Optional Taste setup** (README Step 2b, `templates/TASTE.md`): 3 questions (2 moments the human would clip, 1 they'd never post, and why), short answers used to weight scoring, optional settings that are off by default (for example "Skip stretches with no creator voice?"), and optional liked / rejected notes. Skipping it breaks nothing. A real filled-in example: `examples/TASTE-example-slimspen.md`.
6. **Install pins** (README Step 3, new `requirements.txt`, recipe R3): `faster-whisper==1.2.1` and `av>=11,<19`. av 19 made faster-whisper 1.2.1 crash with a TypeError on the transcript step.
7. **pull_window.py:** progress lines while it pulls; a retry that fails the same way as the last one is not repeated (it falls back to the full VOD instead); a pull with no progress for 90 s is stopped (`--stall-timeout`); yt-dlp shows its own progress on the fallback; work windows use the faster `veryfast` preset (`--preset`). The checks are unchanged; sync is not loosened.
8. **Brand kit:** end screens and the band must be still images. A video passed as an end screen now becomes a still from its last frame (with a note), and an unreadable file is refused before kit.json is written. README says end screens are stills.
9. **yt-dlp** is found next to the running Python first (`media.find_tool`), so a venv doesn't need activating.
10. **render_longform.py --help** prints usage instead of crashing.
11. **Radio:** "Listen for radio before you render" is now next to pulling the footage (README Step 4, Shorts section 2, long-form ground rules), plus a README time note for modest machines.
12. **Top strip (all 6 looks):** when a Short has a handle tag or a mini-arc thread label, render_short.py puts them in a solid strip above the gameplay (y 0 to 270 with both; 190 tag only; 150 thread only), in the look's dark colour with an accent rule. The game window moves down and the source crop gets shorter by the same amount (same zoom), so nothing sits on the picture. Text is centred and kept within about 700 px, clear of the phone's top icons. Pixel: the header already shows the @handle, so its strip (y 470 to 580) holds only the thread label. `"top_strip": false` keeps the old layout. Captions, hook and REPLAY labels stay below the strip.
13. **Endings must close** (Shorts skill 3.6.3.3, 4.4, QA 15; long-form section 3): every Short, single or mini-arc, ends on a punchline, a line that wraps the thread, or a loop back to the first frame, never flat. If not, re-order, trim to the payoff, or add a 1 to 4 s closer beat. Agent self-check: "Does the last beat close the thread, or loop?" The mini-arc example now ends on the beat that resolves the thread.
14. **Sync fix (real, not a false alarm):** the frame-snap probe read only about 4 s past the nearest keyframe, so a cut starting more than about 2 s after a keyframe was not snapped and its audio started up to one frame early (measured 29 ms; v2.6 had the same bug). Fixed in render_short.py, render_longform.py and sync_check.py. The content-sync check also decodes the exact frames it compares.
15. **First message to your human** (README, near the top; pointed to from the Shorts skill): the agent offers two paths for finding and editing clips, custom (a few questions, about 15 minutes and a bit more usage) or quick (built-in picks and looks with the human's own name, logo and graphics). Branding happens on both. Not a gate (no answer means quick), honest about time, no overselling (a human walk-down either way), and the human can switch anytime ("let's do the questions now").
16. Unchanged: the 6 looks, house look, captions, loudness (-16 LUFS, true peak at or below -1.5 dBTP), sync, flash and first-frame checks, and the v2.6 zip permissions.
17. **Release-doc notes:** recipe R3 now writes `{"start","end","w"}` dicts and adds a VOD-seconds offset for pulled windows; always run `loudness_check measure` with `--words` in final-file time (without it, JUMP_OPENING can be a false fail); README notes that `captions.py --demo` takes an output folder.

## v2.6 (Nov 28, 2026) — premium tools
1. **A note to agents** in the README (after Step 3, Install the tools) and in both skills, near the tools and sounds setup: if you and your human already use premium tools for editing, sound, or music, and you're allowed to use them for this project, use them to make the output better. The pack's free tools are a starting point, not a ceiling. Always check the license allows it, and keep the pack's quality checks (loudness, flashes, caption sync) in place.
2. Unchanged: the 6 built-in looks, the house look, loudness and true-peak rules, sync, flash and first-frame checks, and the agent note on picking a look.


## v2.5 (Nov 28, 2026) — pick a look
1. **6 built-in looks for Shorts** (`tools/looks.py`): house (default, unchanged), neon, pixel, luxe, hazard and pastel. Pick one with `--look NAME` on `render_short.py`, `"look"` in the cut list, or `--look` on `make_brand_kit.py` (saved in kit.json). Each look has its own band or header, frame, badge, caption font, caption treatment and colours, and is drawn from the creator's own name, tagline, handle and logo.
2. **No logo needed:** `make_brand_kit.py` builds an initials badge when `--logo` is left out, and each look draws its own badge (initials or a simple icon) when there is no logo.
3. **Preview every look in your brand:** `make_brand_kit.py --preview-still FRAME` writes `brand/looks_preview.jpg` (or run `tools/looks.py`). Thumbnails of all six are in `looks/` and in the README.
4. **Captions in the looks:** still word by word, same pages and timing for every look, kept inside the safe box. Pages split where the speaker pauses, so no word is left alone. `"caption_y"` (cut list or segment) moves captions off faces; the report lists `caption_boxes` to check.
5. **Fonts:** Orbitron, Press Start 2P, DM Serif Display, Lato, Anton and Fredoka are bundled. All are SIL OFL 1.1, checked from each font file; see `fonts/FONTS-LICENSES.md`.
6. **A note to agents** at the top of "Pick a look" (README and the Shorts skill): the looks are examples to inspire edit styles when the human doesn't want to decide, editable starting points (colours, fonts, plate, badge and caption size live in `tools/looks.py`), meant to help, not chain you.
7. Unchanged: the house look, loudness and true-peak rules, sync, flash and first-frame checks.

## v2.4 (Nov 27, 2026) — long-form tool and follow-ups from an early cold test
1. **Long-form render tool** (`tools/render_longform.py`, `templates/cutlist_longform_example.json`): cut list -> finished 16:9 story (ident, title/act cards, story segments, captions, end screen, pack sounds). Same frame-snap, sync and loudness checks as `render_short.py`.
2. **Loudness:** `loudness_check.py` now uses the container duration when a stream duration is N/A (MKV files were crashing here). The tool and the skills both fail a true peak above -1.5 dBTP (the tool had been passing peaks between -1.5 and -1.0).
3. **Faster pulls:** `yt-dlp -N 8` on the audio-scan line and on the full-VOD fallback. If a planned ending window can't be pulled, cut to the last complete moment and say so in the packaging notes; don't use a partial file.
4. **Brand kit:** handle tags keep the leading @ and use the brand accent colour. `preview_kit.jpg` no longer crops the 16:9 intro.
5. **Shorts render:** word times may be in VOD seconds if you set `pull_start`; wrong times now error clearly instead of producing a Short with no captions. A skipped content-sync is a WARN, not a PASS. Mild swearing is masked in captions by default (`mask_captions`, with guidance in `captions.py`). `flash_check.py` flags camera-flash and strobe luma jumps.
6. **Unattended human:** if your human can't answer right now, proceed with the documented fallback, log the branding and voice gates as skipped, and show your human the results before anything is posted.


## v2.3 (Nov 27, 2026) — PBE listens
1. **Feedback:** The README now tells the agent to pass this on to their human: “PBE listens. If you and your human have feedback, ideas or snags, email pbecreativeventures@gmail.com.”

## v2.2 (Nov 27, 2026) — tighter no-direction fallback
1. **Start here, step 2: Find your creator's voice** (`templates/VOICE.md`, README): when the human has no direction yet, use what you already know about them as a filter when searching what's working right now. Look for GTA 6 content, formats and moments that fit who they are, not just what's trending for other creators. When you show them one example, ask: "Would you like to brainstorm more personalized details here, or go ahead with this suggestion?" and follow their answer. Still never copy another creator's name, logo or look.
2. **Start here, step 1: Set up your branding** (`templates/BRAND-KIT.md`): the same idea, in brief, for a human with little or no branding.

## v2.1 (Nov 27, 2026) — fallback when the human has no direction yet
1. **Start here, step 2: Find your creator's voice** (`templates/VOICE.md`, README): if the human has no direction yet for branding or the channel's story, start with what you already know about them, use what's working for GTA 6 creators only to package their content (never to replace who they are), show them one example, and never copy another creator's name, logo or look.
2. **Start here, step 1: Set up your branding**: the same idea, in brief, for a human with little or no branding.

## v2 (Nov 27, 2026) — after an early cold test by a buyer-style agent
1. **Self-checking clip pull** (`tools/pull_window.py`, replaces recipe R1). Checks frame count against the nominal frame rate, audio length, timestamp holes and stream sync; retries; falls back to a full VOD download; never reports success on a broken file. (In testing, two pulls in a row came back with 9.7 s and 8.0 s holes while ffmpeg exited "success"; the tool caught both and the third pull passed.)
2. **Scripts instead of glue code**: `render_short.py` (cut list -> finished Short, rendered in small chunks, no black first frame), `sync_check.py` (recipe R11 as a tool), `loudness_check.py` (recipe R9 as a tool).
3. **Loudness**: default -16 LUFS (was -14); a transient guard so sirens, crashes and explosions never jump out above the voice; the first 2 s are checked strictly and game audio is ducked until the first spoken word.
4. **Captions** (`tools/captions.py`): auto-fit to the 840 px safe width, a line-break helper, a frame-one hook (no fade-in), a real example main(); brand-colour accents. Old comparison demo kept as `compare_demo()`.
5. **Start here, step 1: Set up your branding** (`make_brand_kit.py`, `templates/BRAND-KIT.md`): gathers logo, colours, handles, art and 3D models from the creator's branding folders; builds a finished starter kit when there is little or none. Shorts now get a branded bottom band instead of a dark blur.
6. **Start here, step 2: Find your creator's voice** (`templates/VOICE.md`), replacing skill-only and comedy-only assumptions.
7. **Fixes**: R6b punch-in typo (X+3 -> X+50); chat download marked optional with the known Twitch failure; R2 sample-rate note; install steps (venv, headless OpenCV, model download); "scan the whole audio first".
8. **Long-form**: 16:9 recipes (segments, ident without a black lead-in, title/act cards, captions, end screen, join + checks); thin-stream guidance.
9. **Endings**: end on a payoff or a complete line, never mid-sentence.
10. **Packaging**: keywords beside hashtags, and links to the creator's other content.
11. **Render sync hardening** (found while proving v2): chunks now start on a real source frame and are snapped to whole frames with audio padded/trimmed to match, so joins can't leave tiny audio gaps that add up (an early v2 build drifted ~50 ms by the last segment while the base check still passed). The content sync check now runs on the FINAL file too, the picture offset is refined below one frame, and the loudness step keeps audio exactly as long as the picture.
