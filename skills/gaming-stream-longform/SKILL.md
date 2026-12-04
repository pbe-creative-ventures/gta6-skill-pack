---
name: gaming-stream-longform
description: >-
  Use when turning an owned or permitted gaming stream VOD into a long-form
  YouTube story that ties together the Shorts cut from the same VOD, including
  finding the story spine, acts and chapters, 16:9 edits with the creator's
  branding and the included sound pack, packaging suggestions, and approval
  before posting.
---
# Gaming Stream to Long-Form Story

This skill is the long-form half of the pack. Use it together with `gaming-stream-shorts`. One VOD goes in. You get a set of Shorts, based on how good and long the stream was, and one long-form story that ties them together.

Pack v2.10 (Dec 2026). Start with `skills/stream-job/SKILL.md`. Since v2.10 the long-form is planned FIRST: you name the story spine, lay out the chapters with VOD times on the job sheet, and then pick the Shorts from inside those chapters. That's what keeps the long-form from becoming an afterthought. Do AGENTS.md, Steps 1 and 2 once first (brand/ folder and VOICE.md). The Taste setup (Step 2b, TASTE.md) is optional. If your human has no direction yet, use the fallback in those steps. If your human can't answer right now, proceed with that fallback, log the gates as skipped, and show your human the results before anything is posted. The long-form uses the same brand kit and voice as the Shorts, so the channel looks and sounds like one creator. Prefer `python3 tools/make_cutlist.py --only LF` (it writes the long-form cut list from the chapters; `--only HL` does the same for a highlights video, from its moments) and then `python3 tools/render_longform.py cutlists/LF.json` (fields: `templates/cutlist_longform_example.json`); the recipes below are the manual fallback.

## 0. Ground rules (read first)

1. Only use footage the channel owns or has written permission to cut. A creator's own stream VOD is fine. Other streamers' streams are not.
2. The long-form is a running story, not a clip compilation. A stranger should always know why the next bit matters.
3. Shorts and the long-form come from the same VOD. Rebuild the big Shorts moments in 16:9 with more context. Do not paste a 9:16 Short into the widescreen cut.
4. Use the creator's own branding (colors, wordmark, ident, end-screen elements, fonts if they have them). If they have no kit yet, keep type and color consistent and note what is missing.
5. Use the included PBE Free Shorts Sound Pack for hits, fails and reveals. Keep sounds under the voice. Do not bury a real reaction under a meme sound.
6. Nothing is posted, sent or shared without the creator's yes on the final file and all of its text: title, description, chapters, thumbnail, pinned comment, and end-screen notes.
7. Never alter or delete an approved or delivered file. Every new version is a copy in its own folder.
8. Follow the same publisher guardrails as the Shorts skill: no leaks, pre-release footage, story spoilers, isolated cutscenes, or cheat, exploit or mod promotion. Blur or cover in-game nudity. Mute or replace copyrighted music, including in-game radio that could trigger a claim. Listen for radio before you render: play each pulled window once and mute, replace or cut around any music under the story.

## 1. What you need

1. The VOD (or the segments that make up one stream session).
2. The creator's brand kit from AGENTS.md, Step 1 (brand/): logo_circle.png, intro_16x9.mp4 (their own ident if they have one), endscreen_16x9.png, colours and caption accent in kit.json, plus any 3D renders or custom graphics they keep in their branding folders.
3. This pack's sound pack (`sounds/` at the pack root) and the Shorts skill, including its caption tools and fonts if you want the same word-by-word style in 16:9.
4. Tools: ffmpeg, Python 3, and the pack's tools/ (see AGENTS.md, "What's in this pack"). faster-whisper for a transcript; chat is optional (chat-downloader currently fails on Twitch VODs). If you and your human already use premium tools for editing, sound, or music, and you're allowed to use them for this project, use them to make the output better. The pack's free tools are a starting point, not a ceiling. Always check the license allows it, and keep the pack's quality checks (loudness, flashes, caption sync) in place.
5. VOICE.md from AGENTS.md, Step 2: it decides which moments make the story, how the title and cards talk, and how hard the edit leans into its angle (jokes, hype, tension, skill or something else).

## 2. Specs

1. Canvas 1920x1080 (16:9). Match the source frame rate (often 29.97 or 30 fps).
2. Export: H.264 High, yuv420p, AAC-LC stereo 48 kHz, MP4 with faststart. Master at a high quality (CRF 16 to 18 is a solid target).
3. Target length for the story video (LF): about 8 to 12 minutes for a medium stream. A short, thin stream can go a little under 8 if the story is already tight. Do not pad. (Length and the human's final say: section 2A.) A richer stream can run longer if every minute still earns its place.
   Thin stream (most of it is cutscenes, story spoilers, nudity or other excluded material): keep the story video short (5 to 8 min is fine), say why in the packaging notes ("most of this stream was story cutscenes, which we don't upload"), and lean on the cold open and the running gag. Never pad with cutscenes.
4. Loudness: -16 LUFS integrated by default, true peak at or below -1.5 dBTP, with the transient guard (sirens, crashes and explosions never jump out above the voice): `python3 tools/loudness_check.py fix master_premix.mov master.mp4`. Do not push to -14 if it sounds harsher.
5. Safe typography: keep titles, act bands, captions and lower-thirds out of the center of the final end-screen, so YouTube's end-screen elements have a clear place to sit.

## 2A. Length and the final say

The target in 2.3 (about 8 to 12 minutes for a medium stream) is a guide for the story video. This section is the floor you check against, and the rule about who decides. The floor is for the story video (LF) only. A highlights video (HL) has no floor: it is as long as its moments that pass the cold-landing test (3B), because one more weak moment costs more viewers than a shorter video does. Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Let the moments set the length. Never pad either video with filler to hit a number; padding is where viewers leave. Aim for at least 5 minutes on a story video when the moments support it. If it comes in shorter, say so and ask the human before posting. A highlights video can be any length its strong moments fill. Nothing gets posted without the human's clear go-ahead.

### Walk-down path

Let the moments set the length, and never pad either video; padding is where viewers leave. The 5-minute floor is for the story video only; a highlights video can be any length its strong moments fill. Ask your human what length they want for long-forms and whether a shorter video is okay when there aren't enough strong moments. Nothing gets posted without their clear go-ahead. After posting, ask what they'd change next time and add it to your notes.

## 3. Find the story, then the Shorts

The order matters. Name the spine (step 4 below) before you cut anything; it's a gate, and the tools check for it. Then plan the chapters, then choose the Shorts from inside them. Write each step on the job sheet (`tools/job.py`), so the plan survives a lost context and your human can see it.

Order of making is different from order of planning: you plan the chapters first and then pick the Shorts inside them, and you also *finish and export the long-form(s) first* (LF, and HL if you make one; record each with `python3 tools/job.py mark LF made --file PATH`), then cut the Shorts from them. `render_short.py` refuses to start until that export exists. A Shorts-only job and a `"standalone": true` Short are not held up.

1. Scan the VOD the same way the Shorts skill does (section 3): loudness spikes, transcript, repeats, chat velocity, and any moments the streamer marked. When your human names moments, write every one into `job/checklist.md` before you cut (Shorts skill, 3D). Also run a wide visual pass next to the transcript, on every job (it is not optional): one frame every 10 s across the whole VOD, about 500 frames at most; then you must look closer, about one frame per second or tighter, around any reaction in the transcript or the audio (laughter, a yell or loud spike, a sudden silence, or an exclamation), because a punch, a fall, or a similar short beat often lasts only 2 or 3 seconds and a 10 s gap can step right over it (Shorts skill, section 3C). Quiet and visual moments never show up in the audio or the words. Those signals FIND candidates; story value decides which ones matter. If your human did the optional Taste setup, read TASTE.md first and let it weight your picks. If not, nothing is missing.
2. Watch every candidate, don't just read it, and score it the way the Shorts skill does (3.4): setup and payoff, a plan going wrong, fail then redemption, callbacks and running gags (a running joke is one example), the creator's reaction to their own plan, in-character reactions and skits, irony, and a payoff a stranger gets. Also lean into the absurd ones (Shorts skill, 3.4.9): weird NPCs, broken physics, things that would be alarming in real life. Penalize "loud but nothing visible" (3.5): in the long-form a great line over a menu can still work as a bridge, but it can't carry a chapter.
3. Count Shorts by quality, not by a quota. A strong, long stream yields more Shorts. A quiet or short stream yields fewer. Each Short is either a single moment or a mini-arc of 2 to 4 beats on one thread (Shorts skill, 3.6). Two great moments make two Shorts. Every Short you mark must end on a punchline, a line that wraps the thread, or a loop back to the start (Shorts skill, 3.6.3.3 and 4.4).
4. Then find the story spine: one complaint, goal, or running problem that the stream actually keeps coming back to. The model example in this pack (Slim's Nov 28 stream, `examples/job-example/`): "Slim tries to do one good deed, and Florida makes him pay for it all night." Other shapes: "I just want to do one mission," "we are only here for this heist," "I am trying to get home." The spine is what ties the Shorts together. If you cannot name it in one sentence, keep looking. A mini-arc's thread is often a small version of the spine; when it is, the long-form tells the full version.
5. List the biggest moments in stream order. Mark which ones are Shorts (single or mini-arc), which are smaller gems that only belong in the long-form (setups that pay off later, callbacks), and which are noise.
6. Write a one-paragraph story in plain language: how it starts, what keeps getting in the way, and how it ends. If that paragraph is only a list of clips, you do not have a story yet.
7. Put it on the job sheet: `python3 tools/job.py spine "one sentence" --story "the paragraph"`, then the chapters (3 to 5, each with `vod_in`, `vod_out`, a `serves_spine` line, and the `clips` you keep), then the Shorts with `from_chapter`. On Walk-down, offer three spine options when you can, each with a one-line reason for how it changes the chapters, and record their answer (`job.py checkpoint spine approved --note "..."`). On Quick, choose one yourself and log it as a ruling (`--by agent --why ... --cost ...`), then keep going.
8. Only if the stream has no story at all (for example, 20 minutes of one moment), skip the long-form with a written reason: `python3 tools/job.py mark LF skipped --reason "..."`. "The Shorts are enough" is not a reason.

## 3A. Story video or highlights video?

By default the job is one long-form story (sections 3 and 4); that is the "story video" below. When a stream also has strong moments that need no setup, you can make a second long-form, a "highlights video", from them. The job sheet and the done card track two long-form slots side by side: **LF** (the story video, planned from chapters) and **HL** (the highlights video, planned from moments with `vod_in`, `vod_out` and a short `why`). Both are optional: a stream may give a story video, a highlights video, both, or neither. Each slot must end made, skipped with a written reason ("two Shorts is enough" is not a reason by itself), or waiting (`python3 tools/job.py mark HL made --file PATH`, `skipped --reason "..."` or `waiting --on "..."`). `python3 tools/make_cutlist.py --only HL` writes `cutlists/HL.json` from the moments, and you render it with `render_longform.py` the same way as LF. The story spine is needed only when you make a story video. Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Moments that need context go in a story-style video. Moments that land with no setup go in a highlights video. A moment never appears in both (`job.py check` warns when a highlight moment shares VOD time with a story chapter). If unsure, ask: would a stranger get it in 3 seconds? If yes, it's a highlight. If no, it's story.

1. **Only enough for one video?** If one side has too few moments to stand on its own, make one video and save the rest for a future VOD. Don't pad.
2. **What makes a story spine.** A story video needs a thread: a mission, a running gag, a rivalry, or a goal for the day. If there isn't one, it's not a story video.
3. **Setup and payoff pairs.** If a moment only lands with a quick setup right before it, keep the pair together as one highlight, as long as the setup stays tight.
4. **Short-form comes from inside.** Short clips come from moments already in a long-form, re-edited for vertical, not from leftovers.

### Walk-down path

Moments that need context go in a story-style video, and moments that land with no setup go in a highlights video. A moment never appears in both (`job.py check` warns when a highlight moment shares VOD time with a story chapter). Show your human the borderline ones and ask where each lands harder for their viewers. Note their reasons for next time.

1. **Only enough for one video?** If one side has too few moments to stand on its own, make one video and save the rest for a future VOD. Don't pad.
2. **What makes a story spine.** A story video needs a thread: a mission, a running gag, a rivalry, or a goal for the day. If there isn't one, it's not a story video.
3. **Setup and payoff pairs.** If a moment only lands with a quick setup right before it, keep the pair together as one highlight, as long as the setup stays tight.
4. **Short-form comes from inside.** Short clips come from moments already in a long-form, re-edited for vertical, not from leftovers.

## 3B. The cold-landing test for highlights

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Before a moment goes in a highlights video, test it. (1) Grab one still from the peak. Can a stranger see what's happening? (2) Does the payoff land without anyone explaining it? If either answer is no, move it to a story video or save it. A glitch counts only if a single still shows it clearly. Pick the still from the peak frame, not the setup, and check it at phone size.

### Walk-down path

Before a moment goes in a highlights video, test it. (1) Grab one still from the peak. Can a stranger see what's happening? (2) Does the payoff land without anyone explaining it? A glitch counts only if a single still shows it clearly. Show your human the stills for borderline moments and ask if they read at a glance. If a moment fails, offer it for a story video or the saved list instead of dropping it.

## 4. Structure

Use this shape unless the VOD clearly wants something else:

1. **Cold open (about 15 to 25 seconds).** Rapid payoffs (punchlines, big plays, wild results) and pictures from later in the stream. No slow lead-in. End the cold open on the line or image that states the spine.
2. **Ident and title (a few seconds).** brand/intro_16x9.mp4 (2 s), then a title card in their type and colors. The title should name the spine, not just the game. No black lead-in: a vertical ident dropped into 16:9 with black around it reads as a mistake (recipe L2).
3. **Acts.** Group moments into 3 to 5 acts with clear names. Each act advances the spine or makes the next detour make sense. A short on-screen act band (creator badge or wordmark plus the act name) helps a stranger keep their place.
4. **Short "gems"** can sit between the bigger stories so the pace stays alive, as long as each one is readable and brief.
5. **Finale.** Give the ending room: the last trouble, the payoff, and the reaction. If a Short already covers this moment, rebuild it widescreen and a little longer, and add any replay or emphasis the story needs.
6. **End screen (about 10 to 15 seconds).** Brand, a short line that points to the next stream or the channel, and a subscribe cue. Leave the middle of the frame clear for YouTube end-screen elements. Long-form videos go on YouTube only, not Instagram.

Chapters should match the acts, start at 0:00, run at least 10 seconds each, and number at least 3.

## 5. Edit in 16:9

1. Cut from the VOD, not from the finished Shorts. Start later than feels natural. Drop menus, loading, walking and dead air.
2. When a Shorts moment comes back, give it more context than the vertical cut had: the setup, the line that makes it land, and the aftermath if it serves the story.
3. Use punch-ins, freezes and a single instant replay the same way the Shorts skill does, but keep them rare in a story video (a highlights video can use more, see 6A). A long-form that slow-mos everything feels cheap.
4. A running on-screen device can help (a counter, a label, a recurring chip) if it teaches a stranger why the next bit matters. Keep it consistent and do not let it cover faces or the action.
5. Captions: caption all speech. Use the same word-by-word PBE caption style as the Shorts skill at 16:9 sizes (recipe L4: punch about 72 px, connectors about 44 px, centred around y 880, max width 1500 px), or a simpler lower-third if VOICE.md says the creator prefers it. Fix names, slang and game terms by hand. Nothing over faces, the minimap or the payoff.
6. Sync: never trust a stream-copy HLS pull. Confirm audio and picture on a visible and audible moment before you cut, and again on the master (Shorts skill, section 2 and recipe R11).

## 6. Audio and the sound pack

1. Voice first. If the VOD is one mixed track, keep a steady level rather than heavy compression that squashes shouts. loudness_check.py fix uses a gentle compressor only to stop sirens, crashes and explosions from jumping out above the voice; check it on a phone.
2. Duck or dip the game a little under a packed sound, about 3 to 6 dB, so the hit reads on a phone speaker.
3. Put a sound on the frame where the action happens. The impact sounds in the pack (slow-mo sub drop, gong, glass break, car crash) work best exactly on the cut or the hit.
4. One or two well-placed sounds beat a sound on every cut. If the real reaction is funny or strong, let it play.
5. Only royalty-free or pack sounds. Credit any music bed in the description, with the source and licence. How to find and log them: section 6C.
6. Check the mix on a phone speaker, not only on headphones.

## 6A. Editing style for each video type

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

A story video stays light. Let the game audio and the human's voice carry it, use chapter cards, and add effects rarely. A highlights video can use the full toolkit: zooms, slow motion, freeze frames, replays, sound hits and punchy captions. Every effect must make the payoff hit harder, never cover a weak moment. Use the human's own spoken words as sound hits before stock sounds, and use only sounds licensed for reuse (CC0, CC BY with credit, or public domain). How to apply the toolkit: section 6B. Where to find more licensed sounds: section 6C.

### Walk-down path

A story video stays light, carried by the game audio and the human's voice, with chapter cards and rare effects. A highlights video can use the full toolkit: zooms, slow motion, freeze frames, replays, sound hits and punchy captions, but every effect must make the payoff hit harder. Show your human one moment edited two ways, light and full, and ask which fits their channel. Play any new sound for them on its own before using it, and use only sounds licensed for reuse (CC0, CC BY with credit, or public domain). How to apply the toolkit: section 6B. Where to find more licensed sounds: section 6C.

## 6B. How to apply the edit toolkit

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Treat these recipes as the minimum standard. If you have no better option, use the base example exactly as written. Then add your human's personal touches wherever you can, such as using their own spoken words as a sound hit, matching their channel colors or caption style, or repeating a running joke from their earlier videos.

Every effect must make the payoff hit harder, never cover a weak moment. Don't add effects to hide a weak moment.

The copy-paste commands are in section 11, L7 to L13. Run them from the pack root so `fonts/` and `sounds/` resolve. `render_longform.py` cannot apply a punch-in, a push-in zoom, slow motion, a freeze frame, an instant replay, an on-screen label or arrow, or a silence before the payoff. Do those with the hand-ffmpeg recipes (L7 to L11 and L13), then join with L6 and run the QA checks in section 9. The renderer can still mix pack sounds from the cut list (`sounds`) and burn captions. Use L12 when you need to place a hit, or a word from the human's voice, by hand.

Light default:

1. On a story video, add effects rarely, or not at all. Chapter cards and captions are enough unless one payoff truly needs a single punch-in, a short slow-mo, or a sound hit.
2. On a highlights video, use at most one slow-mo or punch-in and one sound hit on the payoff, plus captions. Skip the freeze, the replay, and extra labels unless a stranger would miss the detail without one.

Concrete recipes (all in section 11):

1. **Punch-in or push-in (L7).** A punch-in is a tight 1.15x to 1.25x crop on the impact or the subject, held under 1 second. A push-in slowly moves from 1.0x to about 1.25x over the beat. Check that the subject is not cut off.
2. **Slow motion (L8).** Slow the key 1 to 2 seconds around the payoff to 0.5x. Try the smoother option (L8b) first; if it fails, looks smeary, or takes too long, use the basic option (L8a).
3. **Freeze frame (L9).** Hold the peak frame for 0.3 to 0.8 seconds, only if it adds a beat of suspense. Add a hit sound or a one-word label if it helps.
4. **Instant replay (L10).** Play the moment in real time first, then repeat the key 1 to 2 seconds at 0.5x from a tighter crop, once, with a REPLAY label. Skip this if the payoff is a line of speech rather than something visual.
5. **Label or arrow (L11).** One or two words, placed where they don't cover the face, the minimap, or the payoff. Use an arrow only if a stranger would miss the detail.
6. **Sound hit (L12).** Use the human's own spoken words first: cut the word or shout from the VOD and place it on the payoff. If you still need a stock sound, use a pack sound (`sounds/wav/`, see section 6C) on the action frame, under the voice, starting around -14 to -16 dB, and duck the game about 3 to 6 dB under the hit.
7. **One silence before the payoff (L13).** Hold a still, or dip the audio to silence, for about 0.3 to 0.5 seconds just before the payoff, then cut to the hit. Don't do this on every moment.

If a recipe in section 11 won't run, or you need an effect those recipes don't cover:

1. Name the effect and why it helps the payoff.
2. Search for a current, free, scriptable way to do it (an ffmpeg filter, an open-source editor you can run from the command line, or a tool your human already pays for and has allowed you to use).
3. Tell your human the name, the cost, and the licence BEFORE you use it. On the Quick path, use only free tools unless they already have a paid one you're allowed to use, and say so.
4. Test it on one 5-second clip and watch the result.
5. Keep the pack's QA checks (loudness, flashes, caption sync, section 9). Don't skip a check because a new tool wrote the file.

### Walk-down path

Treat these recipes as the minimum standard. If you have no better option, use the base example exactly as written. Then add your human's personal touches wherever you can, such as using their own spoken words as a sound hit, matching their channel colors or caption style, or repeating a running joke from their earlier videos.

Every effect must make the payoff hit harder, never cover a weak moment. Don't add effects to hide a weak moment.

The copy-paste commands are in section 11, L7 to L13. Run them from the pack root so `fonts/` and `sounds/` resolve. `render_longform.py` cannot apply a punch-in, a push-in zoom, slow motion, a freeze frame, an instant replay, an on-screen label or arrow, or a silence before the payoff. Do those with the hand-ffmpeg recipes (L7 to L11 and L13), then join with L6 and run the QA checks in section 9. The renderer can still mix pack sounds from the cut list (`sounds`) and burn captions. Use L12 when you need to place a hit, or a word from the human's voice, by hand.

Pick one strong moment from this stream. Edit it two ways and show both to your human:

1. **Light:** captions, and at most one slow-mo or punch-in and one sound hit on the payoff.
2. **Full:** a slow-mo or punch-in, a freeze or a replay, a label or arrow if a stranger would miss the detail, a sound hit, and one short silence before the payoff.

Ask which fits their channel. Follow that pick for the rest of this video, and write their reasons down for next time.

Concrete recipes (all in section 11):

1. **Punch-in or push-in (L7).** A punch-in is a tight 1.15x to 1.25x crop on the impact or the subject, held under 1 second. A push-in slowly moves from 1.0x to about 1.25x over the beat. Check that the subject is not cut off.
2. **Slow motion (L8).** Slow the key 1 to 2 seconds around the payoff to 0.5x. Try the smoother option (L8b) first; if it fails, looks smeary, or takes too long, use the basic option (L8a).
3. **Freeze frame (L9).** Hold the peak frame for 0.3 to 0.8 seconds, only if it adds a beat of suspense. Add a hit sound or a one-word label if it helps.
4. **Instant replay (L10).** Play the moment in real time first, then repeat the key 1 to 2 seconds at 0.5x from a tighter crop, once, with a REPLAY label. Skip this if the payoff is a line of speech rather than something visual.
5. **Label or arrow (L11).** One or two words, placed where they don't cover the face, the minimap, or the payoff. Use an arrow only if a stranger would miss the detail.
6. **Sound hit (L12).** Use the human's own spoken words first: cut the word or shout from the VOD and place it on the payoff. If you still need a stock sound, use a pack sound (`sounds/wav/`, see section 6C) on the action frame, under the voice, starting around -14 to -16 dB, and duck the game about 3 to 6 dB under the hit.
7. **One silence before the payoff (L13).** Hold a still, or dip the audio to silence, for about 0.3 to 0.5 seconds just before the payoff, then cut to the hit. Don't do this on every moment.

If a recipe in section 11 won't run, or you need an effect those recipes don't cover:

1. Name the effect and why it helps the payoff.
2. Search for a current, free, scriptable way to do it (an ffmpeg filter, an open-source editor you can run from the command line, or a tool your human already pays for and has allowed you to use).
3. Tell your human the name, the cost, and the licence, and wait for a yes before you use a paid tool. If they say no, stay on the free recipes in section 11.
4. Test it on one 5-second clip and watch the result together if they want to see it.
5. Keep the pack's QA checks (loudness, flashes, caption sync, section 9). Don't skip a check because a new tool wrote the file.

## 6C. Finding and logging licensed sounds

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Use only sounds licensed for reuse: CC0, CC BY with the credit written down, or public domain. Famous meme sounds (the ones people already know from other videos) are rarely free. Don't grab them from a random video or a "meme sound" pack unless the page for that exact file shows CC0, CC BY, or public domain.

1. **The human's own spoken words first.** If they already said the reaction (a shout, a catchphrase, a short line), cut that word or line from the VOD and use it as the hit (L12) before any stock sound.
2. **Next, the pack's 8 sounds** in `sounds/wav/`. `sounds/README.md` says what each is good for. `sounds/LICENSE.md` has the CC0 sources.
3. **If you still need something the pack doesn't have,** search a library that lets you filter by licence. Freesound and Wikimedia Commons both do. Open the licence page for the exact file before you download it. If it is not CC0, CC BY (you must write the credit line), or public domain, skip it.
4. If you generate a sound with a tool, read that tool's licence, log the tool and settings, and don't use it if the licence forbids this kind of video.
5. A paid sound pack is your human's call, not yours to buy.
6. Listen to every new sound on its own, before you drop it in the cut. If it doesn't read as itself on a phone speaker, skip it.
7. Log every non-pack sound in `job/SOURCES.md` (copy `templates/SOURCES.md`). Preflight fails a non-pack sound that is not listed there, because a sound with an unknown licence can get the video muted or claimed. Pack sounds are already credited in `sounds/LICENSE.md`; still note which ones you used.
8. Mix: under the voice, start around -14 to -16 dB, duck the game 3 to 6 dB under the hit, and put the hit on the action frame (L12). Run `loudness_check`.

SOURCES file format (one block per sound):

```
- File: work/sounds/whoosh.wav
  Title: ...
  Source: https://freesound.org/people/.../sounds/.../
  Licence: CC0 1.0
  Credit line (if CC BY): ...
  Used at: HL H1, 0:12 (impact)
```

### Walk-down path

Use only sounds licensed for reuse: CC0, CC BY with the credit written down, or public domain. Famous meme sounds (the ones people already know from other videos) are rarely free. Don't grab them from a random video or a "meme sound" pack unless the page for that exact file shows CC0, CC BY, or public domain.

1. **The human's own spoken words first.** If they already said the reaction (a shout, a catchphrase, a short line), cut that word or line from the VOD and use it as the hit (L12) before any stock sound.
2. **Next, the pack's 8 sounds** in `sounds/wav/`. `sounds/README.md` says what each is good for. `sounds/LICENSE.md` has the CC0 sources.
3. **If you still need something the pack doesn't have,** search a library that lets you filter by licence. Freesound and Wikimedia Commons both do. Open the licence page for the exact file before you download it. If it is not CC0, CC BY (you must write the credit line), or public domain, skip it.
4. If you generate a sound with a tool, read that tool's licence, log the tool and settings, and don't use it if the licence forbids this kind of video.
5. A paid sound pack is your human's call, not yours to buy.
6. Listen to every new sound on its own, and play it for your human on its own, before it goes in the cut. If it doesn't read as itself on a phone speaker, skip it. If they want a famous meme sound, tell them it is rarely free, show the licence you found (or that you didn't find one), and don't use it without their clear go-ahead.
7. Log every non-pack sound in `job/SOURCES.md` (copy `templates/SOURCES.md`). Preflight fails a non-pack sound that is not listed there, because a sound with an unknown licence can get the video muted or claimed. Pack sounds are already credited in `sounds/LICENSE.md`; still note which ones you used.
8. Mix: under the voice, start around -14 to -16 dB, duck the game 3 to 6 dB under the hit, and put the hit on the action frame (L12). Run `loudness_check`.

SOURCES file format (one block per sound):

```
- File: work/sounds/whoosh.wav
  Title: ...
  Source: https://freesound.org/people/.../sounds/.../
  Licence: CC0 1.0
  Credit line (if CC BY): ...
  Used at: HL H1, 0:12 (impact)
```

## 7. Branding

1. Carry the creator's look through the ident, title card, act bands, handle tag, end screen and thumbnail, using brand/ from AGENTS.md, Step 1. The title, act and lower-third styling comes from the long-form look (Broadcast by default; see L3 in section 11). If they gave 3D renders or custom graphics (their branding folders), use them on the title card, end card and thumbnail before falling back to the logo.
2. If this is a test or the creator is still choosing a look, pick one consistent palette and typeface, use it everywhere, and say what was invented versus what came from their kit.
3. Spelling of every handle, URL and display name must match the real accounts, letter by letter.
4. Do not claim the creator is live right now in a video that will be watched later.

## 8. Packaging suggestions (for approval, not for posting)

Offer the creator a short package they can accept, change or reject. Do not upload anything yourself.

1. **Three title options** in different styles (plain action, reaction or idea, stakes). Under about 60 characters when you can. Firsts and stakes only when true.
2. **Description draft:** a plug line such as "Streamed live on Twitch: HANDLE", one or two lines of context with the main search phrase in the first line, the chapter list, a music credit if needed, the free skill-pack line from the Shorts skill (section 16), and 2 to 3 hashtags.
3. **Chapters:** paste-ready, starting at 0:00.
4. **Thumbnail ideas:** two or three frames with a short label. The subject must read at a glance. No nudity, no spoiler of a story beat the publisher would care about, no tiny text.
5. **Pinned first comment:** the free skill-pack call to action from the Shorts skill, section 16.
6. **Related video / cross-links:** once the long-form is live, every Short and Reel from this VOD should point back to it (Shorts skill, section 16). Include that as a follow-up step in the package.
7. **End-screen notes:** what should sit in YouTube's end-screen slots (for example the latest Short, the channel, a subscribe prompt).
8. **Keywords:** the main search phrase (in the title and first description line) plus 8 to 15 keyword phrases for YouTube tags: game, mission or area names, mechanics, the spine in plain words, the creator's name, and the angle from VOICE.md. Only what is really in the video.
9. **Links to other content:** every Short from this VOD, any earlier long-form this continues, and the playlist or series it belongs in (end-screen slot, description line, pinned comment).

## 9. QA checklist (all must pass)

1. Story test: someone who never saw the stream can say, in one sentence, what the creator was trying to do and what kept going wrong.
2. The cold open is already interesting on frame one, and it ends on the spine.
3. Every act earns its place. There is no clip that is only there to use up footage.
4. Big Shorts moments appear in 16:9 with more context, not as pasted vertical videos.
5. A/V sync is under one frame on a visible and audible moment.
6. Captions are correct, names are spelled right, and nothing important is covered.
7. Branding is consistent and handles match the real accounts.
8. Levels: loudness_check passes (about -16 LUFS, true peak at or below -1.5 dBTP, no game sound jumping over the voice), audible audio throughout.
9. No copyrighted music, isolated cutscenes, story spoilers, exploit or cheat promotion, or un-blurred in-game nudity.
10. End screen leaves room for YouTube's elements.
11. The packaging set (title options, description, chapters, thumbnails, pinned comment, cross-link plan) is ready for the creator to approve.
12. Creator approval of the final file and all of its text before anything is uploaded, sent or shared.
13. If you also made a highlights video: every moment in it passed the cold-landing test (3B), no moment appears in both videos (3A), and the length was checked against 2A.
14. Every added sound is logged in the job's SOURCES file, or is from the pack, and every effect still lets the payoff read (sections 6B and 6C).
15. Self-check before you show it. This is yours to do; your human gives direction and points to moments, and shouldn't have to ask you to check. (a) Watch the finished export at phone size, start to finish; (b) find where the punchline lands in each act, and make sure it lands clearly, not cut off or buried; (c) check what actually happens in the game against the footage, so your title, captions and notes claim only what the footage shows; (d) play the payoff caption with the sound on, and the words match what is said and appear on time.

## 10. How this pairs with Shorts

1. Do the scan once (`tools/scan_stream.py`). Name the spine and plan the long-form chapters first, then pick the Shorts from inside them, all from the same pass.
2. Cut and export the long-form with this skill first. Then cut the Shorts from it with `gaming-stream-shorts`.
3. The number of Shorts follows the stream: more good moments and a longer VOD mean more Shorts. The long-form is always one story, not one video per moment.
4. After the creator posts the long-form, go back and attach the same-VOD links to the Shorts and Reels, as in the Shorts skill, section 16.

## 11. 16:9 recipes (v2)

Prefer `python3 tools/render_longform.py cutlist.json`. It does L1–L6 (ident, title/act cards, segments, captions, end screen, join, sounds, loudness, sync and flash checks) with the same frame-snap and checks as render_short.py. A skipped content-sync is a WARN, not a PASS. If you ever need to do a step by hand, replace values in CAPS, use the pack root tools/, render one piece at a time with the SAME settings, then join with the concat demuxer; never build the whole episode in one filter graph. loudness_check.py now reads the container duration when a stream duration is N/A, so it works on the .mkv parts below. True peak must stay at or below -1.5 dBTP.

L1. A story segment from a checked pull (pull_window.py), re-encoded:
```
ffmpeg -ss IN -t DUR -i work/raw.mp4 -vf "scale=1920:1080:flags=lanczos,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_segment.mkv
```

L2. Ident without a black lead-in. Use brand/intro_16x9.mp4. If the creator only has a VERTICAL ident, cut its black lead-in and put it on a blurred copy of itself (never on black):
```
ffmpeg -i ident.mp4 -vf "blackdetect=d=0.05:pix_th=0.10" -an -f null - 2>&1 | grep black_end   # first black_end = START
ffmpeg -ss START -i ident.mp4 -filter_complex "[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:2,eq=brightness=-0.15[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/01_ident.mkv
```

L3. Title card and act cards (2 to 3 s) built as PNGs in the brand colours (Oswald from fonts/, accent from kit.json), shown over a slowed, darkened clip of the act's first moment:
```
ffmpeg -ss IN -t 2.5 -i work/raw.mp4 -loop 1 -i cards/act1.png -filter_complex "[0:v]scale=1920:1080,eq=brightness=-0.25:saturation=0.8,boxblur=6:1[bg];[bg][1:v]overlay=0:0:shortest=1,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_act1.mkv
```
Act band (small, top-left, during the act): overlay a 600x90 PNG with enable='between(t,0,4)'.

`tools/render_longform.py` does L3 for you in the chosen long-form look (`tools/longform_looks.py`), so you only need the hand recipe above if you build a step yourself. The default is **Broadcast**; the other two are alternates your human can pick:
   1. **Broadcast** (`broadcast`, the default): a live-sports package: a name bug, a plate that slides in, a big act number, and a lower third that sits on the action.
   2. **Film title** (`film`): letterbox bars, a serif title and a thin accent line over softly graded, grainy footage.
   3. **Compass crest** (`crest`): a round crest with the channel's initials, then the name in a serif, over softly graded footage.
Choose with `"longform_look"` in the cut list (it wins), or `--longform-look` on `make_brand_kit.py` (saved in kit.json), else Broadcast. A video segment can carry `"lower_third": {"text": "NAME", "sub": "optional", "at": 0.5, "dur": 4}`; keep it to one or two per cut, over a moment where nothing important sits at the bottom left. An endscreen segment with `"source"` and `"in"` shows the look's own end card over footage, using the creator's own end-card words from kit.json (blank if they have none). Without `"source"` it shows `brand/endscreen_16x9.png` as before. Preview any look over a real frame with `python3 tools/longform_looks.py --brand brand --still FRAME.png --out preview.jpg`, and look at it zoomed in before you show it. Use a different real moment for the act card, the end card and the lower third; the same beach shot three times looks like a template.

L4. Captions in 16:9: use tools/captions.py with punch 72 px / connectors 44 px, break_lines(max_w=1500), centred x 960, y about 880; this clears the minimap (bottom-left) and the end-screen centre. Pipe frames the same way render_short.py does (one frame in memory at a time).

L5. End screen (10 to 15 s, middle kept clear for YouTube's elements):
```
ffmpeg -loop 1 -t 12 -i brand/endscreen_16x9.png -f lavfi -t 12 -i anullsrc=r=48000:cl=stereo -vf "fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le parts/99_end.mkv
```

L6. Join, add pack sounds, fix loudness, check:
```
ls parts/*.mkv | sed "s/^/file '/;s/$/'/" > parts.txt
ffmpeg -f concat -safe 0 -i parts.txt -c copy master_premix.mkv
python3 tools/loudness_check.py fix master_premix.mkv master.mp4 --target -16
python3 tools/sync_check.py streams master.mp4
python3 tools/sync_check.py ref master.mp4 work/raw.mp4 --final-start T_IN_MASTER --ref-start T_IN_PULL --len 6
python3 tools/flash_check.py master.mp4
```

L7 to L13 apply the edit toolkit (section 6B) by hand. `render_longform.py` does not do these yet: punch-in or push-in zoom, slow motion, freeze frame, instant replay, on-screen labels or arrows, or a silence before the payoff. Cut those pieces with the recipes below, then join with L6 (or the concat line in the recipe) and run the QA checks in section 9. Pack sounds on the cut list still work in the renderer (`sounds: [{"file": "...", "at": ..., "db": ...}]`); use L12 when you need to place a hit or a word from the human's voice yourself. Replace values in CAPS. Run the commands from the pack root so `fonts/` and `sounds/` resolve. The numbers below are for 16:9 (1920x1080). For a vertical Short, use 1080x1920, keep labels out of the top 288 px and the bottom 672 px (Shorts skill, section 5), and see R16 to R22 in that skill's section 14.

L7. Punch-in or push-in zoom. A punch-in is a tight 1.25x crop (1.15x is the soft end; round crop width and height to even numbers). Change the crop `x` and `y` if the subject is not in the centre. A push-in slowly moves from 1.0x to 1.25x over DUR seconds (change the `t/2` to match DUR, in seconds).
```
# Static punch-in, 1.25x, centred (16:9). 1920/1.25=1536, 1080/1.25=864.
ffmpeg -ss IN -t DUR -i work/raw.mp4 \
  -vf "scale=1920:1080:flags=lanczos,crop=1536:864:(1920-1536)/2:(1080-864)/2,scale=1920:1080:flags=lanczos,unsharp=5:5:0.4,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_punch.mkv

# Push-in from 1.0x to 1.25x over 2 seconds (16:9). Change t/2 if DUR is not 2.
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -vf "scale=1920:1080:flags=lanczos,scale=w='trunc(1920*(1+0.25*t/2)/2)*2':h='trunc(1080*(1+0.25*t/2)/2)*2':eval=frame:flags=lanczos,crop=1920:1080,unsharp=5:5:0.4,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_push.mkv
```

L8. Slow motion at 0.5x. A 2-second slice becomes 4 seconds. For 0.5x, `setpts=2.0*PTS` and `atempo=0.5`. `atempo` accepts 0.5 to 2.0; for slower than 0.5x, chain it (0.25x is `atempo=0.5,atempo=0.5`). Try L8b first; if it fails, looks smeary, or takes too long, use L8a. L8b is slower to render (a 2-second 1080p slice took about 30 seconds in testing).
```
# L8a. Basic 0.5x.
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -filter_complex "[0:v]setpts=2.0*PTS,fps=FPS,format=yuv420p[v];[0:a]atempo=0.5[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_slow.mkv

# L8b. Smoother 0.5x (invents in-between frames, then slows).
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -filter_complex "[0:v]minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts=2.0*PTS,fps=FPS,format=yuv420p[v];[0:a]atempo=0.5[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_slow_smooth.mkv
```

L9. Freeze the last frame of a short slice (here 1 second of footage plus a 0.5-second hold). For a 0.3 to 0.8 second hold, change `stop_duration` and `pad_dur`, and set `-t` to slice plus hold. The hold is silent unless you add a sound with L12 afterwards.
```
ffmpeg -ss IN -t 1 -i work/raw.mp4 \
  -filter_complex "[0:v]scale=1920:1080:flags=lanczos,fps=FPS,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.5[v];[0:a]apad=pad_dur=0.5[a]" \
  -map "[v]" -map "[a]" -t 1.5 -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_freeze.mkv
```

L10. Instant replay: real time first, then the key 1.5 seconds at 0.5x from a 1.25x crop, with a REPLAY label. `KEY_IN` is the start of the key slice in the source.
```
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -vf "scale=1920:1080:flags=lanczos,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_live.mkv
ffmpeg -ss KEY_IN -t 1.5 -i work/raw.mp4 \
  -filter_complex "[0:v]scale=1920:1080:flags=lanczos,crop=1536:864:(1920-1536)/2:(1080-864)/2,scale=1920:1080:flags=lanczos,setpts=2.0*PTS,fps=FPS,format=yuv420p,drawtext=fontfile=fonts/Montserrat-Black.ttf:text='REPLAY':fontcolor=white:fontsize=64:borderw=4:bordercolor=black:x=(w-text_w)/2:y=80[v];[0:a]atempo=0.5[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_replay.mkv
printf "file 'parts/NN_live.mkv'\nfile 'parts/NN_replay.mkv'\n" > parts/NN_replay.txt
ffmpeg -f concat -safe 0 -i parts/NN_replay.txt -c copy parts/NN_live_and_replay.mkv
```

L11. On-screen label and arrow. First make a small downward-pointing arrow (once per job). Then overlay a one- or two-word label and the arrow. Loop the arrow so the overlay lasts the whole clip (`-loop 1` and `-t DUR`). In the `overlay` filter, `W` and `w` are ffmpeg's own width variables (output and overlay), not the frame size. Place the label so it doesn't cover the face, the minimap, or the payoff. For a Short, put the label around y=320, not in the top 288 px or the bottom 672 px.
```
ffmpeg -f lavfi -i "color=c=black@0.0:s=80x120:d=1:r=1,format=rgba" -frames:v 1 \
  -vf "geq=r=255:g=200:b=0:a='if(lte(Y\,H-1-(2*H/W)*abs(X-W/2)),255,0)'" work/arrow.png
ffmpeg -ss IN -t DUR -i work/raw.mp4 -loop 1 -i work/arrow.png -filter_complex \
  "[0:v]scale=1920:1080:flags=lanczos,fps=FPS,format=yuv420p,drawtext=fontfile=fonts/Montserrat-Black.ttf:text='LOOK HERE':fontcolor=white:fontsize=56:borderw=4:bordercolor=black:x=(w-text_w)/2:y=120[v1];[v1][1:v]overlay=x=(W-w)/2:y=200:shortest=1[v]" \
  -map "[v]" -map 0:a -t DUR -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_label.mkv
```

L12. Sound-hit placement. Cut a word or shout from the VOD first (times from the transcript, `scan/words.json`), and prefer this over a stock sound. Then place the hit at AT seconds into the clip (here 1.0 s = `adelay=1000`). `HIT.wav` may be `work/word_hit.wav` or a pack sound such as `sounds/wav/PBE_03_slow-mo-sub-drop.wav`. `volume=0.25` on the hit is about -12 dB; start around 0.20 to 0.25 (-14 to -12 dB) and only go louder if it disappears on a phone. Duck the game to 0.6 (about -4 dB) while the hit plays (set the end time to AT plus the hit's length).
```
ffmpeg -ss WORD_IN -t WORD_DUR -i work/raw.mp4 -vn -ac 2 -ar 48000 work/word_hit.wav
ffmpeg -ss IN -t DUR -i work/raw.mp4 -i HIT.wav -filter_complex \
  "[1:a]adelay=1000:all=1,volume=0.25[hit];[0:a]volume=enable='between(t,1.0,2.8)':volume=0.6[game];[game][hit]amix=inputs=2:duration=first:dropout_transition=0[a]" \
  -map 0:v -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_hit.mkv
```

L13. One silence (or a still) for 0.4 seconds just before the payoff, then the payoff. The example uses a payoff at 2 seconds and a 2-second payoff slice. Change `2`, `2.4` (`PAY_IN` + 0.4), and the second `-t` to match your times. The first command holds the last frame of the setup and goes silent for 0.4 seconds.
```
ffmpeg -ss 0 -t 2 -i work/raw.mp4 \
  -filter_complex "[0:v]scale=1920:1080:flags=lanczos,fps=FPS,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.4[v];[0:a]apad=pad_dur=0.4,volume=enable='gte(t,2)':volume=0[a]" \
  -map "[v]" -map "[a]" -t 2.4 -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_pre.mkv
ffmpeg -ss 2 -t 2 -i work/raw.mp4 \
  -vf "scale=1920:1080:flags=lanczos,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_payoff.mkv
printf "file 'parts/NN_pre.mkv'\nfile 'parts/NN_payoff.mkv'\n" > parts/NN_rhythm.txt
ffmpeg -f concat -safe 0 -i parts/NN_rhythm.txt -c copy parts/NN_silence_then_payoff.mkv
```
