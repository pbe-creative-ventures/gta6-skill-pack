---
name: gaming-stream-shorts
description: >-
  Use when cutting a moment from an owned or permitted gaming stream VOD into a
  high-quality YouTube Short or Reel, from finding the moment through framing,
  word-by-word house captions, audio, channel plug, title, QA, version
  comparison, and posting or cross-linking it to the long-form cut from the same
  VOD.
---
# Gaming Stream to Shorts

Pack v2.10 (Dec 2026). Start with `skills/stream-job/SKILL.md`: it sets the job (Shorts plus a long-form that ties them together), the story-first order, and the job sheet you fill in and read back. The Shorts in this skill come from inside the long-form's chapters, after the story spine is named. First, send your human the two-path choice in AGENTS.md, "First message to your human" (Walk-down or Quick path; not a gate: no answer means Quick). Before your first cut, do AGENTS.md, Steps 1 and 2 once: set up the creator's branding (brand/ folder) and write their VOICE.md. The Taste setup (AGENTS.md, Step 2b, TASTE.md) is optional; nothing below breaks if it's skipped. If your human has no direction yet, use the fallback in AGENTS.md, Step 2 and VOICE.md. If your human can't answer right now, proceed with that fallback, log the branding and voice gates as skipped, and show your human the results before anything is posted. Every choice below follows VOICE.md. The heavy lifting is done by the scripts in tools/: pull_window.py, render_short.py, render_longform.py, sync_check.py, loudness_check.py, flash_check.py, make_phone_cover.py, blur_privates.py, and since v2.10 job.py, scan_stream.py, make_cutlist.py, preflight.py and wordfix.py. Use them; do not rewrite them.

If you and your human already use premium tools for editing, sound, or music, and you're allowed to use them for this project, use them to make the output better. The pack's free tools are a starting point, not a ceiling. Always check the license allows it, and keep the pack's quality checks (loudness, flashes, caption sync) in place.

Caption style (section 6) is the PBE word-by-word metallic style, updated Nov 25, 2026. Platform specs, link rules and the trend notes in section 15 change fast; re-check them before relying on them.

## 0. Ground rules (read first)

1. Only clip footage the channel owns or has written permission to cut. A creator's own stream VOD is fine. Other streamers' streams are not, even if a clipping app makes it easy.
2. Work in the house style: pause, research, then walk the cut down to high quality. Confirm the moment, then the rough cut, then the final before moving on.
3. Edit in the creator's voice (VOICE.md, AGENTS.md, Step 2), not in a default comedy voice. If the moment shows skill, the hook, captions, replay, plug and title credit the skill (the read, the timing, the control) as well as the chaos. If the channel is chaos or comedy, sell the chaos. Never make a skilled player look only lucky, and never make a calm creator sound hyped.
4. Nothing is posted, sent or shared, and no one is contacted, without the creator's explicit approval of the final file and all of its text (section 16).
5. Never alter or delete an approved or delivered file. Every new version is a copy in its own folder (section 11).
6. Quality over volume for a test cut. Volume finds outliers, but every post still needs real editing to stay clear of YouTube's "inauthentic content" rule.

## 1. Specs and safe zones

1. Canvas 1080x1920 (9:16), 30 or 60 fps (match the source). Shorts can run up to 3 minutes. Max upload resolution for Shorts is 1080p. (YouTube Help 15424877, 10059070, 12779649.)
2. Any Short over 1 minute with an active Content ID claim is blocked globally. Keep licensed music out unless it comes from the YouTube Audio Library or Shorts library. (YouTube Help 15424877.)
3. Safe box: keep text, faces and key action inside x 48 to 888, y 288 to 1248 on a 1080x1920 frame (Google vertical-ad template: 288 top, 672 bottom, 48 left, 192 right). Verify on a real phone.
4. The right edge holds like/comment/share buttons; the bottom 672 px holds the channel name, title, subscribe button and sound. Never put captions, a facecam bubble, the subject or the payoff there.
5. Export: H.264 High, yuv420p, AAC-LC stereo 48 kHz, MP4 with faststart.

## 2. Pull the footage and check sync (do this before any cutting)

1. Scan first, then pull. To find moments you need the WHOLE stream's audio: download the audio-only track once (`yt-dlp -N 8 -f Audio_Only`, or bestaudio) and run the loudness and transcript scans on it: `python3 tools/scan_stream.py vod/audio.m4a --out scan` does both (recipes R2 and R3) in chunks, saves each chunk as it finishes, and resumes from `scan/progress.json` if it stops, so a 6-hour stream doesn't start over. Pull video windows only after you know where to cut. A full-stream transcript is slow on a CPU (in testing, about 70 minutes for a 1 h 38 min stream with `small.en`). To save time, run the loudness scan first, then transcribe only the candidate stretches, or use the faster `base.en` model for the scan and re-check the key lines with a bigger model (section 6.1).
2. Pull each video window with the self-checking tool (recipe R1): `python3 tools/pull_window.py VOD_URL --start S --dur D --out work/raw.mp4`. Take 60 to 120 s either side of the moment. Since v2.9.2 it downloads only the small stream pieces (about 10 s each) around the window, several at once, each with its own timeout and retries (a stalled piece picks up where it stopped), then cuts locally; if that fails it tries the direct stream pull, then a yt-dlp section download. It never downloads the whole VOD unless you add `--allow-full-download` (a 2-hour stream is about 2.4 GB). In the Nov 30 test on a flaky link, the old stream pull took about 30 minutes and then crashed; the pieces method pulled a 30 s window from the same Twitch VOD in 11 s. If a planned ending window can't be pulled (the tool refuses a broken file, and every method fails): don't use a partial file. Cut the story to the last complete, pulled moment, say so in the packaging notes, and try a shorter window around the payoff if you still need that ending.
3. Why: over a flaky connection, a plain ffmpeg pull can lose 6 to 10 s of footage and still exit "success" (seen twice in a row on Nov 27, 2026: holes of 9.7 s and 8.0 s). The tool checks frame count against the nominal frame rate, audio length, timestamp holes and stream sync, and moves to the next method when one fails. A half-written file ("moov atom not found") counts as a failed try; it does not crash the tool. It never reports success on a broken file. If it fails, do not cut from a partial file.
4. Sync warning: never pull an HLS window with an input seek plus stream copy (ffmpeg -ss with -c copy) and never trust a section download blindly. Video can start on a later keyframe than audio and both reset to zero, which puts the sound seconds out of sync (seen in practice: 3.5 s).
5. Listen for radio before you render. In-game radio or licensed music under the payoff can get the Short claimed or blocked (section 8.3). Listen to every pulled window once; if music is under the moment, pick a different window, mute it, or cut around it.
6. render_short.py measures sync again on the finished cut (sync_check.py, recipe R11) against the pull; the report must say PASS. A skipped content-sync (no fixed-x normal-speed segment of at least 4 s) is a WARN, not a PASS. If your transcript is in VOD seconds, set `"pull_start"` on the cut list to the VOD start of this pull.

## 3. Find the moment

**Judge first, then scan.** Read 3A (what counts as a moment) before you run any scan below; it is the yardstick for everything the scan turns up. Loud is not the same as good: the scan signals help you FIND candidates fast, but they don't decide what's worth a stranger's time. Story does. Sections 3A to 3D, right after this list, cover what counts as a moment, how to read your human's live reactions, a scan by activity, and a checklist for every moment you find. Each has a Quick path and a Walk-down path, and no answer from your human means the Quick path.

Before you pick: the story spine is named and the long-form chapters are planned (stream-job steps 4 and 5). Pick each Short from inside a chapter and give it a `serves_spine` line on the job sheet. A moment that serves no chapter can still be a Short; mark it `"standalone": true` and say why it's worth a stranger's time.

Order of making: when the job includes a long-form (LF or HL), cut and export it first, then cut the Shorts from it. `render_short.py` refuses to start until that export exists. A Shorts-only job (`job.py make shorts`, or LF and HL both skipped with a reason) and a `"standalone": true` Short are not held up.

1. Start from a hint if there is one (a timestamp, a clip the streamer liked, a chat clip, a "clip that"). If your human did the optional Taste setup (AGENTS.md, Step 2b), read TASTE.md first and let it weight everything below, including any on/off settings in it (they are off unless your human turned them on). If there is no TASTE.md, use this section as written. Nothing is missing.
2. Find candidates, judged by 3A. Scan these signals and note where they cluster. They are ways to find moments, not the definition of a good one:
   1. Loudness spikes in the audio (recipe R2): screams, laughs, cheers, gasps, sudden game impacts.
   2. Transcript with word timestamps (recipe R3): exclamations, "no way", "did you see that", callouts, and also the quiet setup lines ("I have a plan", "watch this", "this'll be easy").
   3. Repeats in the transcript: the same plan, place, word or complaint coming back across the stream. That is where callbacks, running gags or themes (a running joke is one example) and mini-arcs hide.
   4. Chat velocity (recipe R4, optional): messages per 10 s; emote or "CLIP IT" spikes lag the moment by about 3 to 10 s. Chat is a bonus, not a requirement; skip it if the download fails.
   5. **A wide visual pass, next to the transcript, on every job (section 3C).** Quiet and visual moments never show up in the audio or the words. One frame every 10 s across the whole VOD, about 500 frames at most. Keep the 10 s overview. Then you must look closer, about one frame per second or tighter, around any reaction in the transcript or the audio: laughter, a yell or loud spike, a sudden silence, or an exclamation. A punch, a fall, or a similar short beat often lasts only 2 or 3 seconds, and a 10 s gap can step right over it. Also look closer anywhere the overview found something.
3. Watch it, don't just read it. The transcript mixes in NPC and cutscene dialogue with the streamer's voice. Check every candidate by watching it (a frame every 1 to 2 s, and 1 fps around the payoff) before you score it. Check the auto transcript on the key lines too: in testing, it missed or garbled the two lines the Short depended on. Listen to the setup line, the payoff line and the punchline, and fix the words by hand (or re-run that stretch with a bigger model) before you write captions.
4. Score each candidate for story value. Each of these that is true makes it stronger, and the ones that fit VOICE.md (and TASTE.md, if there is one) count most:
   1. A setup with a payoff: we see or hear the plan, then the result.
   2. A plan going wrong: confidence, then disaster.
   3. Fail, then redemption (or a win, then an instant fail).
   4. A callback or running gag: something from earlier comes back (a running joke is one example; a repeated plan, rivalry or goal counts too).
   5. The creator's reaction to their own plan or their own words. The line right after the fail is often the clip.
   6. An in-character reaction or skit: the creator talks to the game, an NPC or the situation in character and turns it into a bit, a drama or a roleplay (one example among others: dodging an NPC who's fighting them while asking her if she had a father).
   7. Irony: the result is the opposite of what they said or wanted ("I did all that for 84 bucks").
   8. A payoff a stranger gets: no stream history needed, under about 5 s of context.
   9. The absurd clip. GTA 6's viral clips are the absurd ones: weird NPCs, broken physics, things that would be alarming in real life. Once the firsts and tips are covered, lean in instead of playing it safe, when it fits your human's goal. Real examples from a creator's stream: a cop who watched Slim get hit by a car and drove past, a grandma running Slim over, a gator eating a grenade, a whale. When one shows up, give it a hard look as a Short (it often needs no stream history). The nudity blur (section 5, item 10) and the creator's never-post list (TASTE.md, or the Walk-down answer on the job sheet) still apply, so lean in only on what they would actually post.
   Then check the basics: one clear event per beat, readable on a phone, a visible or audible reaction, and a fit with VOICE.md.
5. Penalize "loud but nothing visible." A great line over a menu, a loading or black screen, or footage where the thing being talked about never shows (the robbery happens off screen, the arrest is never seen) makes a weak Short, however loud it is. Save the line for the long-form, or find a beat where the picture carries it. The same goes for single lines inside a Short: cut a line about something that never shows on screen (in testing, "ooh, a dolphin" with no dolphin in the picture), even if it's a good line.
6. Pick the Short type.
   1. **Single moment** (the default): one event, from setup to payoff. Use it when one moment is strong enough on its own. It usually lands at 15 to 40 s.
   2. **Mini-arc**: 2 to 4 short beats, each about 3 to 10 s, on ONE clear thread a stranger can name in one line. Examples: "every bank job tonight paid almost nothing," "every NPC picked a fight with me today," or a "what just happened?" one-liner montage, where quick lines and reactions, each a tiny payoff, leave the viewer surprised and curious in the best way. Use a mini-arc when the stream has several small beats that are weak alone but strong together, or a running joke that pays off more than once. Don't use it to glue unrelated loud bits together. If you can't write the thread in one line, it's a compilation, not a mini-arc: make single Shorts, or skip.
   3. Mini-arc rules:
      1. Each beat ends on its own mini-payoff (a line, a reaction, a result). Cut in late and cut out right after the payoff. No dead air, walking or menus between beats.
      2. Order the beats so they build, with the strongest or most absurd beat last. Stream order is fine only if it builds.
      3. The last beat must close the thread. End on one of three things: a payoff beat (a punchline is one kind; a big result or a final reaction are others), a line or result that wraps the thread ("I was trying to save that man," then the last NPC goes down), or a loop back to the first frame. Never end flat: not on a loss with no button, a fade to black, a beat that just stops, or a line that opens a new thought. If no beat closes, re-order (the beat that resolves the thread goes last), trim the last beat to end right on its payoff, or add a short closer beat of 1 to 4 s on the same thread. If nothing closes it, make single Shorts instead.
      4. Put a 1-line thread label on screen ("thread" in the cut list) so a stranger knows what ties the beats together. The hook names the stakes on frame one; the thread label keeps them in view after it.
      5. Keep the total to about 45 to 60 s at most. Shorter is fine. Hard cuts between beats are fine; the label carries the thread.
      6. Every beat still passes the watch test (3.3) and the "loud but nothing visible" check (3.5).
      7. render_short.py renders it: one segment per beat, `"type": "mini_arc"`, a `"thread"` label, and a per-beat `"source"` when beats come from different pulls (see `templates/cutlist_miniarc_example.json`). The thread label and the handle tag go in the top strip, above the gameplay (section 5.5.4).
      8. Self-check before you render: "Does the last beat close the thread, or loop?" Watch the last 3 s. If the answer is no, fix the order or the closer first (rule 3).
7. Before cutting, list your top 5 picks. Give one line each: the VOD time, the type (single or mini-arc), and the reason in story terms (for example: "plan goes wrong: says 'easy money', the dye pack explodes, then 'I did all that for 84 bucks'"). If your human is around, offer the list for a quick yes or no ("Any you'd drop?"). If not, go ahead with your top picks, and keep the list in your packaging notes so your human can see why you chose them. It's okay to be honest about doubt: if a pick might not land, say so ("not sure this one lands, the payoff is small"). That honesty makes the walk-down faster and better, and it's part of the craft, not a failure.
8. Two great single moments make two Shorts. Several small beats on one thread can make one mini-arc.

## 3A. What counts as a moment

Which path? Your human's first-message choice decides (AGENTS.md, "First message to your human"). No answer means the Quick path. Each path below stands on its own.

### Quick path

A moment is a payoff that breaks what the viewer expects, and the bigger the break, the stronger the moment. If you don't know your human's goal, look for any strong break: funny, absurd, epic, tense or skillful. Good places to start:

1. A repeat that shouldn't happen.
2. The world acting wrong.
3. Calm when you shouldn't be.
4. A glitch you can read in a single still.
5. Skill that looks impossible.
6. A claim the game instantly proves wrong.

A loud spike or fast action alone is not a moment.

### Walk-down path

A moment is a payoff that breaks what the viewer expects, and the bigger the break, the stronger the moment. A loud spike or fast action alone is not a moment.

Show your human three different moments, picked from different kinds of break (for example, one loud, one quiet and one absurd moment). The kinds of break to pick from:

1. A repeat that shouldn't happen.
2. The world acting wrong.
3. Calm when you shouldn't be.
4. A glitch you can read in a single still.
5. Skill that looks impossible.
6. A claim the game instantly proves wrong.

Ask which one they'd want viewers to feel, and why: a laugh, hype, awe, tension, or something else. Write their goal down and hunt for that. Never assume it's comedy. Check your next picks with them until you agree.

## 3B. Your human's live reactions

Which path? Same rule as 3A: Walk-down if your human chose it, otherwise Quick (no answer means Quick). Both paths read the same here, and each is written out in full.

### Quick path

If your human talks while playing, things like "clip that," "did you see that?" or sudden surprise are the best signs of a moment. Search the transcript for them first. Then check quiet stretches by eye, because transcripts mishear and some of the best moments make no sound.

Also watch for sudden changes in your human's tone: a laugh, a shout, going quiet, or a flat deadpan. These often mark a moment even when no keyword does.

### Walk-down path

If your human talks while playing, things like "clip that," "did you see that?" or sudden surprise are the best signs of a moment. Search the transcript for them first. Then check quiet stretches by eye, because transcripts mishear and some of the best moments make no sound.

Also watch for sudden changes in your human's tone: a laugh, a shout, going quiet, or a flat deadpan. These often mark a moment even when no keyword does.

## 3C. Scan by activity

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Don't rely only on loud spikes. Run this scan on every job, next to the transcript read; it is not optional. First pass: one frame every 10 s across the whole VOD, capped at about 500 frames (for a longer VOD, widen the gap), reviewed as contact sheets beside the transcript. Keep the 10 s overview. Then you must look closer, about one frame per second or tighter, around any reaction in the transcript or the audio: laughter, a yell or loud spike, a sudden silence, or an exclamation. A punch, a fall, or a similar short beat often lasts only 2 or 3 seconds, and a 10 s gap can step right over it. Then break the VOD into activities and scan each one closer. Say which gap you used when you hand back the list. Look for:

1. Fights.
2. Abnormal driving, either really skillful or really awful.
3. Missions that would be absurd if this were real life instead of a game.
4. Abnormal wildlife or exploring moments.
5. Extreme police chases or chase moments.
6. Crashes.
7. Stunts.
8. Death scenes.
9. Elaborate shootouts.
10. Sniper shots.
11. Wild NPC encounters and conversations.
12. Rare moments, like rare car finds or rare animal finds.

For each one, search the transcript for related words and look through sample frames. Quiet moments, like an animal calmly watching chaos, only show up this way.

Practical notes:

1. **No voice or no transcript.** Some humans stream silent or with music only. If there's no voice, rely on the frame scan and the activity list. Don't skip the VOD.
2. **How often to sample.** Around those reactions, about one frame per second or tighter. Inside each activity the wide pass flagged, start at one frame every 2 to 3 seconds, and tighten to about 1 fps around a reaction or a payoff (section 3.3).
3. **Where an activity starts.** Watch for HUD changes, map or vehicle changes, mission text, or scene cuts.
4. **What to hand back.** A list with the timestamp, the activity, why it stands out, and a strength from 1 to 5, so your human can scan it fast.
5. **Long VODs.** For a long stream (3 hours or more), scan the activities your human cares about first, and tell them how far you got if you run out of time. If you don't know what they care about, start with the activities that fill the most of the stream.

### Walk-down path

Don't rely only on loud spikes. Run this scan on every job, next to the transcript read; it is not optional. First pass: one frame every 10 s across the whole VOD, capped at about 500 frames (for a longer VOD, widen the gap), reviewed as contact sheets beside the transcript. Keep the 10 s overview. Then you must look closer, about one frame per second or tighter, around any reaction in the transcript or the audio: laughter, a yell or loud spike, a sudden silence, or an exclamation. A punch, a fall, or a similar short beat often lasts only 2 or 3 seconds, and a 10 s gap can step right over it. Then break the VOD into activities and scan each one closer. Say which gap you used when you hand back the list. Look for:

1. Fights.
2. Abnormal driving, either really skillful or really awful.
3. Missions that would be absurd if this were real life instead of a game.
4. Abnormal wildlife or exploring moments.
5. Extreme police chases or chase moments.
6. Crashes.
7. Stunts.
8. Death scenes.
9. Elaborate shootouts.
10. Sniper shots.
11. Wild NPC encounters and conversations.
12. Rare moments, like rare car finds or rare animal finds.

Show your human the ones you found in this session. Ask which they enjoyed most or want more of on their channel. Scan those first, then the rest. For each one, search the transcript for related words and look through sample frames, because quiet moments, like an animal calmly watching chaos, only show up this way.

Practical notes:

1. **No voice or no transcript.** Some humans stream silent or with music only. If there's no voice, rely on the frame scan and the activity list. Don't skip the VOD.
2. **How often to sample.** Around those reactions, about one frame per second or tighter. Inside each activity the wide pass flagged, start at one frame every 2 to 3 seconds, and tighten to about 1 fps around a reaction or a payoff (section 3.3).
3. **Where an activity starts.** Watch for HUD changes, map or vehicle changes, mission text, or scene cuts.
4. **What to hand back.** A list with the timestamp, the activity, why it stands out, and a strength from 1 to 5, so your human can scan it fast.
5. **Long VODs.** For a long stream (3 hours or more), scan the activities your human cares about first, and tell them how far you got if you run out of time.

## 3D. Keep track of every moment

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

When your human names moments, write every one into `job/checklist.md` before you start cutting, so none slip by. Add the ones you found yourself too. Mark each one **used** (name the cut, for example S1 or LF chapter 2), **saved** for later (also add it to `job/saved_moments.md`), or **dropped** with a reason. Leave dropped rows in place. `job.py init` creates both files. Keep saved moments in one running list across VODs (VOD, timestamp, type, why saved) so a future video can use them.

Practical notes:

1. **Where the lists live.** `job/checklist.md` is the checklist for this stream. `job/saved_moments.md` is this job's saved-for-later list. If you already have a running saved list from earlier jobs, copy it into `job/saved_moments.md` at the start and add to it. When the job is done, keep the updated list in one place your human knows about so the next job can start from it.
2. **A clear format.** Each row has the timestamp, a short description, the type of moment, its status, and the reason.
3. **Check saved moments first.** Before scouting a new VOD, read the saved list. An old moment might pair with a new one or finish a story.
4. **Never delete silently.** Dropped moments stay on the checklist with their reason, so nothing disappears without a trace.
5. **Note your human's calls.** When your human overrules a pick, write down why. Those reasons teach you their taste for next time.

### Walk-down path

When your human names moments, write every one into `job/checklist.md` before you start cutting, so none slip by. Add the ones you found yourself too. Mark each one **used** (name the cut, for example S1 or LF chapter 2), **saved** for later (also add it to `job/saved_moments.md`), or **dropped** with a reason. Leave dropped rows in place. Show your human the dropped ones in a quick list; they may rescue one you misjudged. `job.py init` creates both files. Keep saved moments in one running list across VODs (VOD, timestamp, type, why saved).

Practical notes:

1. **Where the lists live.** `job/checklist.md` is the checklist for this stream. `job/saved_moments.md` is this job's saved-for-later list. If you already have a running saved list from earlier jobs, copy it into `job/saved_moments.md` at the start and add to it. When the job is done, keep the updated list in one place your human knows about so the next job can start from it.
2. **A clear format.** Each row has the timestamp, a short description, the type of moment, its status, and the reason.
3. **Check saved moments first.** Before scouting a new VOD, read the saved list. An old moment might pair with a new one or finish a story.
4. **Never delete silently.** Dropped moments stay on the checklist with their reason, so nothing disappears without a trace.
5. **Note your human's calls.** When your human overrules a pick, write down why. Those reasons teach you their taste for next time.

## 4. Choose the cut points

1. Start later than feels natural. The first frame must already be interesting: the threat, the setup in motion, or the payoff. No menus, loading, walking or greetings.
2. Hook structure:
   1. Build-up open: start 1 to 3 s before the payoff when the setup is tense and readable (for example, an enemy closing in as the player says "wait, I have an idea").
   2. Cold open: show 0.5 to 1.5 s of the payoff first, then cut back, when the setup is slow.
   3. Stakes open: an on-screen line names the stakes in 3 to 5 words over the setup (for example, "3 stars. No weapons.").
3. Keep a half-second breath before the payoff if it builds tension; cut dead air after it.
4. End on a payoff that closes, never mid-sentence. Every Short, single or mini-arc, ends on a payoff (a punchline, a result or a reaction), a line that wraps the thread or point, or a loop back to the first frame. Never end flat. The last thing heard is a complete line or a clear beat: the payoff, the reaction, the result. Self-check: "Does the last beat close the thread, or loop?" If not, re-order, trim to the payoff, or add a short closer beat (section 3.6.3.3). Good endings: the creator's own one-line summary ("I'm flipping every car I get in."), the reaction to the payoff, or a cut on the impact. Hold 0.3 to 0.6 s after the last word, then cut. End on the payoff: in testing, a first cut kept 3 s of diving after the last line and the sad trombone ran past the end; the better cut ended about 1.4 s after the punchline, with the sound under the line, not after it. Bad endings: trailing off into a new thought, a half sentence, ambling footage after the payoff. If the best line comes later in the stream, it is fine to jump to it (a second segment) as long as it is about the same moment. Beats from different moments on one thread are a mini-arc (section 3.6).
5. Length: let the moment decide. Single-moment clips usually land at 15 to 40 s; mini-arcs at most about 45 to 60 s, with beats of about 3 to 10 s. Judge by percentage viewed and the first-3-second drop, not runtime.
6. Plan the loop: end on a frame or line that flows back into the first frame. Shorts count a view on every start and replay.

## 5. Layout and framing

1. Measure where the subject sits in the source before picking a layout. Grid a few frames and note the subject's x and y range through the whole cut.
2. Stacked (default when the facecam reaction matters): facecam band across the top at 30 to 40% of the height (about 1080x670), gameplay cropped below (about 1080x1250).
3. Floating bubble: 250 to 400 px wide, rounded, thin border, away from the action and the right-edge buttons.
4. No camera, action in the middle or upper part of the game picture: full-height 9:16 crop (recipe R6a).
   1. Use a slice about 574 px wide from a 1920x1080 source; start it about 60 px down to drop the top HUD bar.
   2. Keep any punch-in at 1.15x or less, since the picture is already scaled up about 1.9x.
   3. Keyframe a gentle horizontal pan so the subject and target stay in frame.
   4. Move overlay labels (for example a replay tag) to the top so they never sit on the subject.
5. No camera, action low in the game picture (common in third-person driving and vehicle games): use the brand-band layout as the default (recipe R6b; render_short.py does it).
   1. A gameplay window cropped from the source and scaled to 1080x1450, placed at the top edge, with no bar above it. The crop keeps one shape (about 3:4) and is sized from the source: 760x1020 at y=60 for a 1080p source, 506x680 at y=40 for 720p. `make_cutlist.py` and `render_short.py` fit it for you; write a `window` yourself only when you want a different crop.
   2. The bottom 470 px is the creator's brand band (brand/band_frame_1080x1920.png from AGENTS.md, Step 1): logo badge on the seam, channel name, tagline, thin accent border around the gameplay. It sits under YouTube's title and buttons, so no gameplay is lost there, and it makes every Short look finished and recognisably theirs. (v1 used a darkened blur there; testers found it looked empty and unfinished.)
   3. This keeps the subject in the clear zone (about y 770 to 1220), shows a wider slice than a full-height crop so the target stays in frame, and is sharper (about 1.4x upscale).
   4. Top strip (v2.7): when the cut list has a handle tag or a thread label, render_short.py puts them in a solid strip at the top (y 0 to 270 with both, 190 tag only, 150 thread only), in the look's dark colour with an accent rule along the bottom. The gameplay window moves down by the strip height and the source crop gets shorter by the same amount (same zoom and width), so the tag and label never sit on the picture. Text is centred on the safe-box centre and kept within about 700 px, so it stays clear of the phone's back arrow and top-right icons. In the pixel look the header already shows the @handle, so the strip (y 470 to 580) holds only the thread label. Set `"top_strip": false` in the cut list for the old in-picture layout.
6. Panel on blurred background (recipe R6c): the safest framing for very wide action. It keeps the full scene but makes the subject smaller.
7. Subject size: on a phone the player and target must read at a glance. If a panel makes them small, move to the top-three-quarters or full-height layout.
8. Reframe when the action moves; a fixed centre crop that loses the target kills the clip.
9. Keep one layout per channel or series for a consistent look once one is approved.
10. In-game nudity: blur it (v2.9.2). Exposed breasts, genitals and buttocks get an OPAQUE blur that follows them; the rest of the body stays visible. Use `tools/blur_privates.py` (recipe R15): mark a box on the part at a few moments (one key works; add one every 2 to 3 s when things move fast), run the tool, and LOOK at every tile of `work/blur_check.jpg` before you render. Add `"blur": "work/blur.json"` to the cut list; render_short.py burns it in before the crop, so it follows pans, punch-ins, replays and slow-mo. `--auto` (with NudeNet installed) can suggest boxes, but it misses things on game footage, so the sheet check is still yours to do. If you can't cover it cleanly, don't use the shot.

## 6. Captions and on-screen text

1. Caption all speech; many viewers watch muted. Fix names, slang and game terms after auto-transcription, and save each fix once for the channel: `python3 tools/wordfix.py add --brand brand WRONG RIGHT`. Both renderers apply `brand/word_fixes.json` to every Short and long-form on their own (a cut list's own `"word_fixes"` win for that one video) and list what they changed in the report under `word_fixes_applied`. A missing words file is an error since v2.10, not a Short with no captions: if there's no speech on purpose, render with `--no-captions` and say so in the packaging notes.
2. PBE caption style (word-by-word metallic, updated Nov 25, 2026; it replaced black-plate block captions):
   1. Words appear one at a time, timed to the word, never in blocks of several words at once.
   2. No black boxes or plates behind the text. The letters carry their own outline and shadow.
   3. Two weights: Montserrat Black (900) for punch words and the handle tag; Montserrat ExtraBold (800) for connector words (about 60 to 64 px), in white. Punch words are about 100 px, but SIZE TO FIT: everything stays inside the 840 px safe width (x 48 to 888). At 120 px only about 9 characters fit on one line ("FREE CARS" is 758 px; "EVERY CAR FLIPS" is 1175 px and does not fit). Use fit_size() and break_lines() in tools/captions.py; never let text run past the safe box.
   4. One or two punch words per line get the accent fill. The default accent is metallic gold: a vertical gradient #FFEC62 at the top, #FFCE10 in the middle, #EE9800 at the bottom, with a thin brighter bevel along the top inner edge of each letter.
   5. Outline: a crisp rounded dark border (#0B0B0E), about 4 to 4.5 px on punch words and 3.5 to 4 px on connectors at final size.
   6. Shadow: a tight offset drop shadow (about 2.5 px right, 4.5 px down, 2 px blur, about 70% opacity). No wide glow or halo; a muddy halo makes the letters look cheap.
   7. Motion: each word fades in over about 0.08 s; punch words pop from 0.88x to a 1.12x peak and settle to 1.0x within about 0.13 s; words fade out over about 0.14 s. Let energy swell, peak and calm, with quiet gaps, rather than every word blasting the same way.
3. Sharpness rules (these are what make the letters look professional, not cheap):
   1. Render every word at 4x size, build the outline with a distance transform (cv2.distanceTransform) so the border is smooth and rounded, then downsample once to the final size with Lanczos.
   2. Never draw the outline with a 1x Pillow stroke (jagged), never upscale rendered text, and never scale the same image twice; pop animation scales from the 4x master in one step.
   3. Encode at high quality (CRF 12 to 17) so the outline edges survive compression, and judge sharpness on a close-up still at 100% and on a phone.
4. Handle tag: a pill in the accent colour with the platform name in dark letters (for example TWITCH), the handle beside it in white with a dark outline, tilted about -4 degrees, built with the same 4x method. Use a plain platform plug; never claim the creator is live right now in a clip that will be watched later.
5. Placement: inside the safe box, in the upper-middle of the gameplay, never over the face, the key action, the minimap or the bottom 672 px.
6. Hook text: 3 to 5 words, on screen and FULLY VISIBLE on frame one (no fade-in on the hook; previews and covers often use frame one) for 2 to 3.5 s, in the same style. One line if it fits the safe width at 88 px or more, otherwise two balanced lines (make_hook does this). It names the stakes without spoiling the result.
7. Visual, text and sound in the first second all point at the same idea.
8. Censor or mute slurs. Profanity follows VOICE.md; if the creator hasn't said, default to: keep mild swearing in the audio, write it in the captions with a masked middle (s**t), and never put swearing in the hook, title or cover. render_short.py and render_longform.py do this when `mask_captions` is true (the default). `word_fixes` always win over automatic masking. tools/captions.py has `mask_swear_token` if you build captions yourself. Slurs are not masked: mute or cut them in the edit.
9. Brand colours: render_short.py takes the accent gradient from brand/kit.json (built from the creator's accent colour). If a brand has many colours, the accent is the one used for highlights in their logo or thumbnails; the darkest is the band; the lightest is text on the band. For clients or other brands, keep the same build and swap the accent gradient for their brand colours, with a border a little darker than their main colour; a small logo goes on the tag, not inside the captions.
11. Pick a look. A note for the agent reading this: these 18 looks (6 PBE looks plus 12 looks made by the PBE team; see `looks/menu.md`) are examples to inspire edit styles, for when your human doesn't want to decide them with you. They're here so you aren't left guessing with no guidance. Look them over and pick the one that seems to fit your human best, based on whatever you already know about them. Feel free to change any of them to fit your human's style and your own. They're meant to help you, not chain you. The looks are editable starting points, not fixed templates: each one is plain Python in `tools/looks.py`, so you can change its colours, fonts, plate, badge or caption size there, or copy one into a new look. Looks (AGENTS.md, "Pick a look"): 6 PBE looks, house (default), neon, pixel, luxe, hazard, pastel, plus 12 looks made by the PBE team, 18 in all (ids in `looks/menu.md`: newsprint, clunker, odometer, dashcam, rovers, news, vhs, redline, noir, diner, deepsea, terminal). Set `"look"` in the cut list or `--look` on render_short.py. A look changes the band or header, frame, badge, caption font, caption treatment and colours, all from the creator's own name, tagline, handle and logo. Pages, word timing, masking, sounds and loudness are the same in every look. Check `caption_boxes` in the report against faces and the payoff; move a page with `"caption_y": "low"` (or "high", or px from the top of the game window) on the cut list or the segment. Neon, luxe and hazard put captions high, so check close-ups of faces. A human walk-down after the first pass is part of the craft.
   **Walk-down: picking a look with your human**
   Use this when the human wants to pick a look themselves (the "walk it down" path).
   Keep it light. Do not explain fonts, colors, or settings.
   1. **Ask their vibe.** One question, plain words: "What do you want your Shorts to feel like?" (funny, cinematic, retro, serious, cute, loud). Let them answer in their own words.
   2. **Suggest 3 numbers.** Use `looks/menu.md` to match their words to three looks. Say each in one short line: "#4 feels fancy, #10 feels like dashcam footage, #7 feels like a newspaper."
   3. **Show `looks/menu.png`.** Send the picture. Ask: "Which number feels like you?" They can pick one of your three or any other.
   4. **Optional: show `looks/loop.mp4`.** Only if they are torn between two or three. It is a silent clip of all 18 looks. Never send it first. (If video will not play, send `looks/loop.gif`.)
   5. **Render a 5-second sample.** In their pick, with their own channel name and branding, on a real clip of theirs. Send it.
   6. **Confirm before the full edit.** Ask: "Want me to go ahead with this look?" Wait for a yes. If no, go back to step 3 with a new number.
10. The caption builder is tools/captions.py (fonts in fonts/). render_short.py already uses it, so normally you only edit the cut list. If you build captions yourself: make_hook() (auto-fit, 1 to 2 lines), draw_hook() (visible on frame 1), break_lines() (line-break helper), layout_line() (centring), fit_size(), place_word(..., start_visible=True for anything on screen at t=0). Run `python3 tools/captions.py --demo out/` to see a working example.

## 7. Emphasis: punch-in, freeze, replay

1. Punch-in (1.15x to 1.4x, lower end for upscaled crops) on the impact or reaction, held briefly. Check the punch-in does not cut off the subject.
2. Freeze-frame (0.3 to 0.8 s) at impact with a hit sound or a one-word label, only if it adds suspense.
3. Instant replay: repeat the key 1 to 2 s at 0.5x from a tighter crop, once, after the real-time version, with the player's own explanation captioned over it when available. For a skill play it proves the skill; for a chaos or comedy moment it lets the viewer enjoy the disaster again, and for an epic or tense moment it lets the payoff hit twice (label it REPLAY, no "skill" plug unless it is a skill play). Skip it if the moment is a line of dialogue rather than something visual.
4. Sound effects: royalty-free or generated only, kept under the voice. Do not bury the real reaction under meme sounds. How to apply punch-ins, freezes, replays and the rest of the toolkit: section 7A. How to find and log licensed sounds: section 7B.

## 7A. How to apply the edit toolkit

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Treat these recipes as the minimum standard. If you have no better option, use the base example exactly as written. Then add your human's personal touches wherever you can, such as using their own spoken words as a sound hit, matching their channel colors or caption style, or repeating a running joke from their earlier videos.

Every effect must make the payoff hit harder, never cover a weak moment. Don't add effects to hide a weak moment.

The copy-paste commands are in section 14, R16 to R22 (the same steps as the long-form skill, section 11, L7 to L13, with 9:16 sizes). Run them from the pack root so `fonts/` and `sounds/` resolve. `render_short.py` can already do a punch-in (`"punch": true`), a 0.5x slow-mo (`"speed": 0.5`), a REPLAY label (`"label": "REPLAY"`), and pack sounds on the cut list. It cannot do a freeze frame, an arrow, a smoother slow-mo, a push-in zoom, a silence before the payoff, or a word cut from the human's voice as a first-class cut-list field. Do those with the hand-ffmpeg recipes (R16 to R22), then join and run the QA checks in section 12.

Light default: use at most one slow-mo or punch-in and one sound hit on the payoff, plus captions. Skip the freeze, the replay, and extra labels unless a stranger would miss the detail without one.

Concrete recipes (all in section 14):

1. **Punch-in or push-in (R16).** A punch-in is a tight 1.15x to 1.25x crop on the impact or the subject, held under 1 second. A push-in slowly moves from 1.0x to about 1.25x over the beat. Check that the subject is not cut off. For a simple punch-in, `"punch": true` on the cut-list segment is enough; use R16 for a push-in or a custom crop.
2. **Slow motion (R17).** Slow the key 1 to 2 seconds around the payoff to 0.5x. A basic 0.5x can go on the cut list as `"speed": 0.5`. Try the smoother option (R17b) first; if it fails, looks smeary, or takes too long, use the basic option (R17a or the cut-list field).
3. **Freeze frame (R18).** Hold the peak frame for 0.3 to 0.8 seconds, only if it adds a beat of suspense. Add a hit sound or a one-word label if it helps.
4. **Instant replay (R19).** Play the moment in real time first, then repeat the key 1 to 2 seconds at 0.5x from a tighter crop, once, with a REPLAY label. A cut-list `beats[].replay` block does the basic version. Skip this if the payoff is a line of speech rather than something visual.
5. **Label or arrow (R20).** One or two words, placed around y=320 so they don't sit in the top 288 px or the bottom 672 px, and don't cover the face or the payoff. Use an arrow only if a stranger would miss the detail. A REPLAY label can go on the cut list as `"label": "REPLAY"`.
6. **Sound hit (R21).** Use the human's own spoken words first: cut the word or shout from the VOD and place it on the payoff. If you still need a stock sound, use a pack sound (`sounds/wav/`, see section 7B) on the action frame, under the voice, starting around -14 to -16 dB, and duck the game about 3 to 6 dB under the hit. Pack sounds can also go on the cut list as `sounds: [{"file", "at", "db"}]`.
7. **One silence before the payoff (R22).** Hold a still, or dip the audio to silence, for about 0.3 to 0.5 seconds just before the payoff, then cut to the hit. Don't do this on every moment.

If a recipe in section 14 won't run, or you need an effect those recipes don't cover:

1. Name the effect and why it helps the payoff.
2. Search for a current, free, scriptable way to do it (an ffmpeg filter, an open-source editor you can run from the command line, or a tool your human already pays for and has allowed you to use).
3. Tell your human the name, the cost, and the licence BEFORE you use it. On the Quick path, use only free tools unless they already have a paid one you're allowed to use, and say so.
4. Test it on one 5-second clip and watch the result.
5. Keep the pack's QA checks (loudness, flashes, caption sync, section 12). Don't skip a check because a new tool wrote the file.

### Walk-down path

Treat these recipes as the minimum standard. If you have no better option, use the base example exactly as written. Then add your human's personal touches wherever you can, such as using their own spoken words as a sound hit, matching their channel colors or caption style, or repeating a running joke from their earlier videos.

Every effect must make the payoff hit harder, never cover a weak moment. Don't add effects to hide a weak moment.

The copy-paste commands are in section 14, R16 to R22 (the same steps as the long-form skill, section 11, L7 to L13, with 9:16 sizes). Run them from the pack root so `fonts/` and `sounds/` resolve. `render_short.py` can already do a punch-in (`"punch": true`), a 0.5x slow-mo (`"speed": 0.5`), a REPLAY label (`"label": "REPLAY"`), and pack sounds on the cut list. It cannot do a freeze frame, an arrow, a smoother slow-mo, a push-in zoom, a silence before the payoff, or a word cut from the human's voice as a first-class cut-list field. Do those with the hand-ffmpeg recipes (R16 to R22), then join and run the QA checks in section 12.

Pick one strong moment from this stream. Edit it two ways and show both to your human:

1. **Light:** captions, and at most one slow-mo or punch-in and one sound hit on the payoff.
2. **Full:** a slow-mo or punch-in, a freeze or a replay, a label or arrow if a stranger would miss the detail, a sound hit, and one short silence before the payoff.

Ask which fits their channel. Follow that pick for the rest of this video, and write their reasons down for next time.

Concrete recipes (all in section 14):

1. **Punch-in or push-in (R16).** A punch-in is a tight 1.15x to 1.25x crop on the impact or the subject, held under 1 second. A push-in slowly moves from 1.0x to about 1.25x over the beat. Check that the subject is not cut off. For a simple punch-in, `"punch": true` on the cut-list segment is enough; use R16 for a push-in or a custom crop.
2. **Slow motion (R17).** Slow the key 1 to 2 seconds around the payoff to 0.5x. A basic 0.5x can go on the cut list as `"speed": 0.5`. Try the smoother option (R17b) first; if it fails, looks smeary, or takes too long, use the basic option (R17a or the cut-list field).
3. **Freeze frame (R18).** Hold the peak frame for 0.3 to 0.8 seconds, only if it adds a beat of suspense. Add a hit sound or a one-word label if it helps.
4. **Instant replay (R19).** Play the moment in real time first, then repeat the key 1 to 2 seconds at 0.5x from a tighter crop, once, with a REPLAY label. A cut-list `beats[].replay` block does the basic version. Skip this if the payoff is a line of speech rather than something visual.
5. **Label or arrow (R20).** One or two words, placed around y=320 so they don't sit in the top 288 px or the bottom 672 px, and don't cover the face or the payoff. Use an arrow only if a stranger would miss the detail. A REPLAY label can go on the cut list as `"label": "REPLAY"`.
6. **Sound hit (R21).** Use the human's own spoken words first: cut the word or shout from the VOD and place it on the payoff. If you still need a stock sound, use a pack sound (`sounds/wav/`, see section 7B) on the action frame, under the voice, starting around -14 to -16 dB, and duck the game about 3 to 6 dB under the hit. Pack sounds can also go on the cut list as `sounds: [{"file", "at", "db"}]`.
7. **One silence before the payoff (R22).** Hold a still, or dip the audio to silence, for about 0.3 to 0.5 seconds just before the payoff, then cut to the hit. Don't do this on every moment.

If a recipe in section 14 won't run, or you need an effect those recipes don't cover:

1. Name the effect and why it helps the payoff.
2. Search for a current, free, scriptable way to do it (an ffmpeg filter, an open-source editor you can run from the command line, or a tool your human already pays for and has allowed you to use).
3. Tell your human the name, the cost, and the licence, and wait for a yes before you use a paid tool. If they say no, stay on the free recipes in section 14.
4. Test it on one 5-second clip and watch the result together if they want to see it.
5. Keep the pack's QA checks (loudness, flashes, caption sync, section 12). Don't skip a check because a new tool wrote the file.

## 7B. Finding and logging licensed sounds

Which path? Walk-down if your human chose it, otherwise Quick (no answer means Quick). Each path below stands on its own.

### Quick path

Use only sounds licensed for reuse: CC0, CC BY with the credit written down, or public domain. Famous meme sounds (the ones people already know from other videos) are rarely free. Don't grab them from a random video or a "meme sound" pack unless the page for that exact file shows CC0, CC BY, or public domain.

1. **The human's own spoken words first.** If they already said the reaction (a shout, a catchphrase, a short line), cut that word or line from the VOD and use it as the hit (R21) before any stock sound.
2. **Next, the pack's 8 sounds** in `sounds/wav/`. `sounds/README.md` says what each is good for. `sounds/LICENSE.md` has the CC0 sources.
3. **If you still need something the pack doesn't have,** search a library that lets you filter by licence. Freesound and Wikimedia Commons both do. Open the licence page for the exact file before you download it. If it is not CC0, CC BY (you must write the credit line), or public domain, skip it.
4. If you generate a sound with a tool, read that tool's licence, log the tool and settings, and don't use it if the licence forbids this kind of video.
5. A paid sound pack is your human's call, not yours to buy.
6. Listen to every new sound on its own, before you drop it in the cut. If it doesn't read as itself on a phone speaker, skip it.
7. Log every non-pack sound in `job/SOURCES.md` (copy `templates/SOURCES.md`). Preflight fails a non-pack sound that is not listed there, because a sound with an unknown licence can get the video muted or claimed. Pack sounds are already credited in `sounds/LICENSE.md`; still note which ones you used.
8. Mix: under the voice, start around -14 to -16 dB, duck the game 3 to 6 dB under the hit, and put the hit on the action frame (R21). Run `loudness_check`.

SOURCES file format (one block per sound):

```
- File: work/sounds/whoosh.wav
  Title: ...
  Source: https://freesound.org/people/.../sounds/.../
  Licence: CC0 1.0
  Credit line (if CC BY): ...
  Used at: S1, 0:08 (impact)
```

### Walk-down path

Use only sounds licensed for reuse: CC0, CC BY with the credit written down, or public domain. Famous meme sounds (the ones people already know from other videos) are rarely free. Don't grab them from a random video or a "meme sound" pack unless the page for that exact file shows CC0, CC BY, or public domain.

1. **The human's own spoken words first.** If they already said the reaction (a shout, a catchphrase, a short line), cut that word or line from the VOD and use it as the hit (R21) before any stock sound.
2. **Next, the pack's 8 sounds** in `sounds/wav/`. `sounds/README.md` says what each is good for. `sounds/LICENSE.md` has the CC0 sources.
3. **If you still need something the pack doesn't have,** search a library that lets you filter by licence. Freesound and Wikimedia Commons both do. Open the licence page for the exact file before you download it. If it is not CC0, CC BY (you must write the credit line), or public domain, skip it.
4. If you generate a sound with a tool, read that tool's licence, log the tool and settings, and don't use it if the licence forbids this kind of video.
5. A paid sound pack is your human's call, not yours to buy.
6. Listen to every new sound on its own, and play it for your human on its own, before it goes in the cut. If it doesn't read as itself on a phone speaker, skip it. If they want a famous meme sound, tell them it is rarely free, show the licence you found (or that you didn't find one), and don't use it without their clear go-ahead.
7. Log every non-pack sound in `job/SOURCES.md` (copy `templates/SOURCES.md`). Preflight fails a non-pack sound that is not listed there, because a sound with an unknown licence can get the video muted or claimed. Pack sounds are already credited in `sounds/LICENSE.md`; still note which ones you used.
8. Mix: under the voice, start around -14 to -16 dB, duck the game 3 to 6 dB under the hit, and put the hit on the action frame (R21). Run `loudness_check`.

SOURCES file format (one block per sound):

```
- File: work/sounds/whoosh.wav
  Title: ...
  Source: https://freesound.org/people/.../sounds/.../
  Licence: CC0 1.0
  Credit line (if CC BY): ...
  Used at: S1, 0:08 (impact)
```

## 8. Audio mix

1. Voice first. Game audio sits about 6 to 10 dB under speech; duck game or music 10 to 14 dB under speech if the tracks are separate.
2. Stream VODs are usually one mixed track: high-pass about 80 Hz, light compression, and AI stem separation only if needed.
3. Mute or replace any copyrighted music the stream picked up (in-game radio can trigger claims).
4. Loudness (recipe R9, tools/loudness_check.py): -16 LUFS integrated by default, true peak at or below -1.5 dBTP. Do not push to -14 if it sounds harsher; on a phone, -22 and -14 LUFS Shorts sounded about the same to the creator, so extra loudness buys nothing. Always run `loudness_check measure` with `--words`, and give word times in final-file time (seconds from the start of the finished file, not VOD seconds). Without `--words`, the tool can't tell game sound from voice, and a `JUMP_OPENING` fail can be a false fail.
5. Transient guard: loud game sounds (sirens, alarms, crashes, explosions) must never jump out above the voice. loudness_check fix runs a gentle compressor and limiter before normalizing, and render_short.py ducks game audio in the opening until the first spoken word. The check FAILS a cut whose first 2 s have game sound louder than the voice (a siren at full level on frame one feels like an attack and costs swipes). After 2 s, game sound more than 4 LU over the voice is a warning: listen there.
6. Pack sounds sit under the voice: start around -14 to -16 dB and only go louder if they disappear on a phone.

## 9. Where to find the creator (channel plug)

1. Research basis (re-check before use):
   1. URLs in Shorts descriptions and comments are not clickable, and Shorts have no end screens. @mentions and hashtags are clickable. (YouTube Help 13748639.)
   2. The Related video link is the one clickable link in a Short. It shows under the channel handle and can point to a video, Short or live on the same channel. It needs advanced feature access. (YouTube Help 14075157, 9890437.)
   3. Pointing viewers to a creator's profile on another site (such as Twitch) is allowed when the destination follows the Community Guidelines. Content made solely to drive people off YouTube, and repetitive "check out my channel" comments, break the spam policy. (YouTube Help 9054257, 2801973.)
   4. Outro cards and "thanks for watching" lines read as "it's over" and cause swipes; a name on screen through the clip is seen by everyone, while an outro is seen only by the few who finish. (streamer.guide 2026; falconvid.ai; autoaishorts.com.)
2. In the video:
   1. A small handle tag in the top strip above the gameplay (section 5.5.4), appearing just after the hook text clears so frame one stays clean.
   2. A fuller plug stacked on the skill replay, for example "MORE PLAYS LIKE THIS / TWITCH: HANDLE / YouTube: @HANDLE", in the PBE caption style (section 6). Avoid "LIVE right now" wording. The replay is the proof-of-skill moment, so the plug sells the play instead of asking a favour.
   3. Back to the small tag (or nothing) for the last 1 to 2 s so the loop stays clean.
   4. Outro (set once in setup; AGENTS.md, "Outro setup"). Quick path: use an outro only if you and your human already end Shorts on one (their own end card or outro clip). Then keep using it, the same one each time. Otherwise the outro is OFF by default: no outro card, no end slate, no sign-off. Walk-down path: walk the setup questions down once (do they already have one they want as the default? if not, do they want to set one up? if no, a simple final frame with name, logo and tags; if yes, three ideas based on what you know about them). Save the answer in VOICE.md and don't ask again. To add one, put `"outro": {"file": "brand/endscreen_9x16.png", "dur": 1.5}` on the cut list (a card fades in over 0.25 s), or a clip: `"outro": {"file": "brand/outro_9x16.mp4", "dur": 2.0, "db": -4}`. Keep it short (about 1.5 s by default), because an outro reads as "it's over" and costs swipes (9.1.4). The decision also goes on the job sheet (`python3 tools/job.py outro on|off --why "..."`); `make_cutlist.py` copies it into every Short's cut list, and preflight stops a cut list that disagrees with it.
   5. Show each platform's name exactly as spelled on that platform; use mixed case when two handles differ by one letter. Twitch names are shown without "@" (that's how Twitch shows them); the tools do this for you since v2.9.2.
3. On upload (the creator does this; draft it for them). Follow section 16 for the full posting and cross-linking steps:
   1. Related video: the long-form cut from the same VOD, set on the Short's edit page after it is published, if the channel has advanced features. If that long-form is not live yet, use their latest stream VOD or live, then come back and switch it (section 16).
   2. Pinned first comment: the free-stack call to action in section 16. Keep the description and the pinned comment worded differently.
   3. Description: a plug line such as "Streamed live on Twitch: HANDLE", the "Full video:" line from section 16, the free-stack line, and the hashtags.
4. Never ask viewers to type in or copy a URL, and never promise something off-platform that YouTube would not allow.

## 10. Title, description, cover

1. Title pattern: [Who or I] + [strong verb] + [one picturable thing] + "in [Game]". Under about 60 characters; one or two words in caps at most.
2. Firsts and stakes only when true. Never claim a "first" you cannot support.
3. For skill clips, put the skill in the title or hook, not just a vague word like "insane".
4. Offer 3 title options in different styles (plain action, reaction or idea, stakes).
5. Description: the plug line first, one line of context, the "Full video:" line and the free-stack line from section 16, then 2 to 3 hashtags (#Game #Shorts plus one specific).
6. Cover. Always make the in-game phone-style cover by default.

   Default or own cover: the default is the phone cover, built with `tools/make_phone_cover.py` from the creator's brand kit (handle, avatar or logo, colours, short name). Use their own when the creator already has their own cover or thumbnail style; use that instead, and still follow the hook, safe-zone and approval rules below. This choice is only about the cover; it is not the Quick or Walk-down path.

   1. Pick a mid-action frame where the subject reads at phone size: the threat, the move, or the reaction, already in motion. Not a menu, a loading screen, a wide empty shot, or a frame that spoils the payoff when the hook is about stakes.
   2. Hook: 3 to 5 words, no swearing, with one punch word or line highlighted. It can be the same words as the on-screen hook, or a tighter cover line that names the same idea. Never put swearing in the hook, title or cover.
   3. Optional: a second "peek" frame from a different Short (or a later beat) at the bottom of the phone screen. Since v2.9.2 the peek always fills the space down to the nav bar (no empty band under a 2-line hook), cropped to fit, never stretched. With no peek, the tool fills that space with the lower part of the main frame; a different beat usually looks better. Use `--peek-lift` on a dark night frame so the strip still reads at phone size.
   4. Avatar and corner badge: with `--brand brand/` (or a brand/ folder in the folder you run from), the tool uses `brand/logo_circle.png` for both the post avatar and the corner badge, and prints which files it used. Check that line: if it says "initials badge", the brand kit has no logo yet. Leave the badge off with `--no-badge` if your human doesn't want one.
   5. Run, from the pack root (swap in the creator's brand and the moment's frame):
      `python3 tools/make_phone_cover.py --still FRAME.jpg --hook "one life left" --highlight left --brand brand/ --out work/cover`
      Or pull the frame from the cut: `--video final.mp4 --time 8.2`. Add `--peek-video` / `--peek` for a peek, and `--badge` for a corner badge. The tool writes `cover_1080x1920.jpg`, `cover_1080x1920.png` and `cover_540x960.jpg`. If the creator has no avatar yet, it builds an initials badge and says so.
   6. Safe zones: judge the cover at 540x960 (phone-feed size) as well as at 1080x1920. The subject in the phone photo, the hook and the handle must all read at a glance. Keep the top chip and the corner badge clear of each other. The cover is a designed still, not a raw frame.
   7. Show the cover with the cut. A human walk-down after the first pass is part of the craft: take notes, make a new version in a new folder, keep the old one. Get a yes on the cover file before posting (the approval line includes it).
   8. Set it when posting:
      1. Instagram Reels, desktop works: after the Reel is uploaded, open it, go to Cover photo, choose Select from computer, and upload the 1080x1920 cover.
      2. YouTube Shorts: on desktop YouTube Studio, set the phone-style cover as a custom thumbnail. After the Short is uploaded, open it in Studio, go to Thumbnail, and upload the 1080x1920 cover. If that upload option isn't shown, pick the closest mid-action frame, and keep frame one (or a chosen mid-action frame of the Short itself) looking like the cover so the auto-picked thumbnail is close. The YouTube mobile app can also set a thumbnail or cover if it offers an upload.

7. Keywords (beside the hashtags): write the main search phrase people would type into the title and first description line (for example "GTA 6 car flip"), plus a keyword list of 5 to 10 phrases for YouTube tags, Instagram's caption keywords and TikTok search (game, mechanic, location, mission, creator name, angle words such as "funny", "tips", "skill" or "cozy" per VOICE.md). Keywords describe what is really in the clip; no unrelated trending terms.
8. Links to the creator's other content: the "Full video:" line (long-form from the same VOD), the Related video target, and one line pointing to a playlist or series if the creator has one. Suggest which earlier Short or long-form this one pairs with.

## 11. Versions and comparison workflow

1. Keep every delivered version untouched. Put each new variant in its own folder (for example version_c/, version_d/) with copied and renamed scripts, and never overwrite final/ or earlier version folders.
2. When testing style against a reference cut, note its start, end, length, hook, captions, layout, zooms, sounds, title and on-screen text; make your own cut without copying it.
3. Build comparison outputs:
   1. A side-by-side video (2 or 3 up), lined up on the payoff, with labels and one note line (recipe R12).
   2. A key-frame grid: frame one, the idea or setup, the payoff, the replay, one row per version, with the bottom overlay zone tinted.
4. Report honestly in a short numbered list: where the reference is better, where ours is better, and a viewer-experience verdict.
5. If two framings each win on something, offer a middle version instead of forcing a pick.
6. After posting (the creator's call), compare views, engaged views, average percentage viewed, first-3-second drop, replays, shares and subscribers gained.

## 12. QA checklist (all must pass)

This checklist is yours. Run it before your human sees anything; they give direction and point to moments, and shouldn't have to ask you to check.

1. Stranger test: someone who never saw the stream understands what happened and why it is impressive within 3 s and by the end. For a mini-arc, they can say the thread in one line, and every beat lands its own mini-payoff.
2. First frame is action or stakes, not setup.
3. A/V sync: measured error under one frame on a visible and audible moment, compared against an accurate re-encode (recipe R11). Do not treat a skipped content-sync as a pass.
4. Overlay-zone check on frame one and on the payoff frame: draw the zones (recipe R10). Fail the cut if the subject or the payoff sits mostly in the bottom 672 px or the right 192 px.
5. Contact sheet every 0.5 s with zones drawn; nothing important in red, and the subject never cut off by the crop or the punch-in.
6. Subject size on a real phone: the player and target read at a glance.
7. Captions: correct words, names and timing; one word at a time; no black plates; outlines smooth on a 100% close-up still; nothing over faces or the payoff.
8. Handle spelling: every on-screen handle, pinned comment and description line matches the creator's exact spelling on each platform, letter by letter.
9. Levels: loudness_check passes (about -16 LUFS, true peak at or below -1.5 dBTP, no game sound over the voice in the first 2 s), and every output has an audible audio track. Listen on a phone.
10. Spec check: 1080x1920, correct fps, AAC stereo 48 kHz, faststart, under 3 min.
11. No copyrighted music (you listened for radio before rendering, section 2.5), isolated cutscenes, story spoilers, exploit or cheat promotion, or un-blurred in-game nudity (section 5.10: every tile of blur_check.jpg checked, and the finished Short watched at the blurred moments).
12. Loop check: watch the end-to-start transition three times in a row.
13. Voice check: the hook, captions, replay, plug and title match VOICE.md, and respect the player's skill.
14. Creator approval of the final file, title, description, the phone-style cover file (or the creator's own cover), pinned comments, Instagram caption and Related video target before anything is uploaded, sent or shared (section 16).
15. Ending: the last word heard is a complete line or a clear beat, and the last beat closes the thread or loops (sections 3.6.3.3 and 4.4). Answer "Does the last beat close the thread, or loop?" with a yes.
16. Preflight passed (it runs inside render_short.py; `python3 tools/preflight.py cutlists/S1.json` shows every problem at once). Captions are on, or off on purpose with `--no-captions` and noted in the packaging.
17. render_short.py report says PASS (first frame not black, hook visible on frame one, streams in sync, content sync under one frame, loudness, no strobe). A skipped content-sync is a WARN, not a PASS. flash_check.py warnings (a single camera flash) should be cut around for brain-injury-safe channels.
18. Cover: a phone-style cover was built with make_phone_cover.py (or the creator's own style was used), the hook is 3 to 5 words with no swearing, the subject reads at 540x960, and the 1080x1920 plus 540x960 files are ready. The Instagram cover and YouTube Shorts thumbnail steps in section 10 are in the posting plan.
19. Human touch-up list: with the cut, hand your human a short, plain list of what still needs a human touch (for example: "listen once on your phone, I can't hear the swear masking", "I fixed two transcript words by hand, check them", "the blur on the beach shot needs your eye"). The human walk-down after the first pass is part of the craft, not a sign the pass failed.
20. Every added sound is logged in the job's SOURCES file, or is from the pack, and every effect still lets the payoff read (sections 7A and 7B).
21. Self-check before you show it: (a) watch the finished export at phone size, start to finish; (b) find where the punchline lands, and make sure it lands clearly, not cut off or buried; (c) check what actually happens in the game against the footage, so your title, captions and notes claim only what the footage shows; (d) play the payoff caption with the sound on, and the words match what is said and appear on time.
22. Timing: the hook (the first laugh, reaction, or line that makes a stranger stay) lands within about 3 seconds, and the setup reaches the payoff in about 2 to 5 seconds. If it takes longer, trim the setup. Check this before you show the Short.


## 13. Guardrails

1. Own footage is fine to clip and post. YouTube's reused-content rule targets other people's material without significant original changes. (YouTube Help 1311392.)
2. Inauthentic content (renamed from "repetitious content" on July 15, 2025): mass-produced, templated or near-identical videos cannot be monetized. Vary hooks, edits and titles per clip. (YouTube Help 1311392.)
3. AI disclosure is not needed for gameplay, AI captions or AI help with titles and scripts. It is needed for realistic AI-generated or meaningfully altered footage, AI music, or making a real person appear to say or do something they did not. (YouTube Help 14328491.)
4. Game publisher fan policies (for example Rockstar/Take-Two, updated Jan 10, 2025) allow gameplay clips but prohibit leaks, pre-release footage, story spoilers, isolated cutscenes, in-game TV shows, and cheat, exploit or mod promotion. Treat monetization of game footage as at the publisher's discretion; make the editing the value.
5. Emailing a creator a file: Gmail caps attachments at 25 MB total, and base64 makes files about a third bigger. Make a smaller copy (2-pass, about 5 Mbps for a 20 s 1080x1920 clip) or use a Drive link that is shared only with the creator's approval.

## 14. ffmpeg / Python recipes

Replace values in CAPS. Test each filter on a 5 s sample before the full render.

R1. Self-checking window pull (pieces first, re-encoded, checked, with fallbacks):
```
python3 tools/pull_window.py VOD_URL --start START_SECONDS --dur 140 --out work/raw.mp4
# exit 0 + "PASS" = good. The report is work/raw.mp4.pull-report.json.
# It prints progress every few seconds. Order: small pieces around the window, then the direct stream, then a
# yt-dlp section. A stalled or half-written try is a failed try, not a crash. The whole VOD is downloaded only
# with --allow-full-download (about 2.4 GB for a 2-hour stream). --method stream / pieces / section forces one way.
# Audio only for the scan: yt-dlp -N 8 -f Audio_Only (Twitch) or -f bestaudio -o vod/audio.m4a VOD_URL
```

R2 and R3 are what `tools/scan_stream.py` runs for you over the whole stream, in resumable chunks (v2.10). Use them by hand only for a single pulled window.

R2. Per-second loudness to find spikes (asetnsamples=n=48000 is one second only at 48 kHz; check with ffprobe and use the real sample rate):
```
ffmpeg -i raw.mp4 -af "asetnsamples=n=48000,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=rms.txt" -f null -
```

R3. Word-level transcript (pip install "faster-whisper==1.2.1" "av>=11,<19", as in AGENTS.md, Step 3; av 19 breaks faster-whisper 1.2.1 with a TypeError when it opens a file. The first run downloads the ~500 MB small.en model). If it errors opening the file, decode to 16 kHz mono and pass a numpy array: `a = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",PATH,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout, np.float32)`. Save words as [{"start","end","w"}] for render_short.py (dicts, not tuples). If you transcribed a pulled window, add that window's VOD start (`pull_window.py --start`, the same value as `"pull_start"` on the cut list) so the times are in VOD seconds; if you transcribed the full-stream audio, leave the offset at 0:
```
from faster_whisper import WhisperModel
import json
m = WhisperModel("small.en", compute_type="int8")
segs, _ = m.transcribe(AUDIO_PATH_OR_ARRAY, word_timestamps=True, vad_filter=True)
offset = 0  # VOD start of this file, in seconds; 0 if this is the full-stream audio
words = [{"start": w.start + offset, "end": w.end + offset, "w": w.word.strip()} for s in segs for w in s.words]
json.dump(words, open("work/words.json", "w"))
```

R4. Chat replay (optional). As of Nov 27, 2026 chat-downloader 0.2.8 FAILS on Twitch VODs (KeyError 'data', then a crash when run without a terminal). Run it with `</dev/null` and a timeout; if it fails, skip chat and scan with R2 + R3 only (that is enough). It may still work for YouTube VODs:
```
chat_downloader VOD_URL --start_time 3600 --end_time 3780 --output chat.json
```

R5. Stacked layout (facecam at CAMW:CAMH:CAMX:CAMY; GX shifts the game window toward the action):
```
-filter_complex "[0:v]crop=CAMW:CAMH:CAMX:CAMY,scale=1080:670[cam];[0:v]crop=933:1080:GX:0,scale=1080:1250[game];[cam][game]vstack=inputs=2,setsar=1[v]"
```

R6. Keyframed pan: build X as a piecewise-linear expression in t from (time, x) keys, for example
`if(lt(t,B1),X0+(X1-X0)*(t-A0)/(B1-A0),if(lt(t,B2),...,XLAST))`, and use it as the crop x.

R6a. Full-height crop (action mid or high):
```
-vf "crop=574:1020:'X':60,scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0,setsar=1"
```

R6b. Top-three-quarters layout (action low). seam.png is a 1080x140 PNG fading from transparent to about 55% black:
```
-i raw.mp4 -loop 1 -i seam.png -filter_complex "[0:v]split[a][b];[b]crop=760:1020:'X':60,scale=1080:1450,crop=1080:470:0:980,boxblur=30:3,eq=brightness=-0.22:saturation=0.7[bot];[a]crop=760:1020:'X':60,scale=1080:1450:flags=lanczos,unsharp=5:5:0.5:5:5:0[top];color=black:s=1080x1920:r=FPS[bg];[bg][top]overlay=0:0:shortest=1[t1];[t1][bot]overlay=0:1450[t2];[t2][1:v]overlay=0:1310,setsar=1[v]"
```
Punch-in for this layout: crop=660:886:'X+50':127 instead of the top crop (about 1.15x, centred in the 760x1020 window; v1 said X+3, a typo). render_short.py does both the band layout and the punch-in ("punch": true).

R6c. Panel on blurred background:
```
-filter_complex "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]"
```

R7. Assemble: use `python3 tools/render_short.py cutlist.json` (template: templates/cutlist_example.json). It renders one segment at a time (low memory), joins them, captions frame by frame, mixes the pack sounds, fixes loudness and checks everything. Do not render a whole 7-minute window in one filter graph; that ran a tester's 15 GB box out of memory.

R8. Slow replay of a 1.5 s slice:
```
-filter_complex "[0:v]setpts=2.0*PTS[v];[0:a]atempo=0.5[a]"
```

R9. Loudness with the transient guard. Always pass `--words` on measure, with times in final-file seconds (from the start of the finished file, not VOD seconds). Without `--words`, a `JUMP_OPENING` fail can be a false fail, because the tool can't separate game sound from voice:
```
python3 tools/loudness_check.py measure final.mp4 --words words_out.json   # check (exit 1 = flagged)
python3 tools/loudness_check.py fix edit.mov final.mp4 --target -16          # guard + normalize + limit
```

R10. Overlay-zone QA frame and contact sheet:
```
Z="drawbox=x=0:y=0:w=1080:h=288:color=red@0.25:t=fill,drawbox=x=0:y=1248:w=1080:h=672:color=red@0.25:t=fill,drawbox=x=888:y=288:w=192:h=960:color=red@0.25:t=fill,drawbox=x=0:y=288:w=48:h=960:color=red@0.25:t=fill"
ffmpeg -ss T -i final.mp4 -frames:v 1 -vf "$Z" qa_T.png
ffmpeg -i final.mp4 -vf "fps=2,$Z,scale=162:-1,tile=10x5" -frames:v 1 contact.png
```

R11. Sync check (tools/sync_check.py):
```
python3 tools/sync_check.py streams final.mp4      # audio and video start together, same length
python3 tools/sync_check.py ref final.mp4 work/raw.mp4 --final-start 17.6 --ref-start 90.6 --len 6 \
   --final-crop 1080:1450:0:0 --ref-crop 760:1020:560:60   # content check, must be under one frame
```

R12. Side-by-side (labels via textfile= to avoid quoting errors):
```
-filter_complex "[0:v]scale=540:960,setsar=1[a];[1:v]scale=540:960,setsar=1[b];[a][b]hstack,pad=1080:1060:0:70:black,drawtext=fontfile=FONT:textfile=label_a.txt:x=270-tw/2:y=16:fontsize=36:fontcolor=white,drawtext=fontfile=FONT:textfile=label_b.txt:x=810-tw/2:y=16:fontsize=36:fontcolor=white[v]"
```
Use tpad=start_mode=clone:start_duration=S to line versions up on the payoff.

R13. PBE captions: handled by render_short.py. To check the look first: `python3 tools/captions.py --demo caption_demo/ --still frame.png` and look at frame_000.png (hook visible) at 100%.

R14. Phone-style cover (section 10), from a still or a timestamp in the cut:
```
python3 tools/make_phone_cover.py --still FRAME.jpg --hook "one life left" --highlight left --brand brand/ --out work/cover
python3 tools/make_phone_cover.py --video final.mp4 --time 8.2 --peek-video other.mp4 --peek-time 4.0 \
    --hook "he flipped the car" --highlight flipped --brand brand/ --badge brand/logo_circle.png --out work/cover
```
The tool writes `cover_1080x1920.jpg`, `cover_1080x1920.png` and `cover_540x960.jpg`. Hook text must be clean (no swearing). Judge the 540x960 file at phone-feed size. Use `--crop x0,y0,x1` when the auto crop misses the subject.

R15. Opaque tracked blur over in-game nudity (section 5.10). Times are pull seconds; boxes are [time, x, y, w, h] in the pull's full frame:
```
# work/blur_keys.json
[{"part": "breasts", "keys": [[12.0, 880, 300, 160, 110], [14.5, 1010, 320, 160, 110]], "until": 16.0}]

python3 tools/blur_privates.py work/raw.mp4 --keys work/blur_keys.json --out work/blur.json
# optional suggestions: add --auto 10 18 (needs: pip install nudenet). Check them all.
# then LOOK at work/blur_check.jpg (same blur the Short gets, red line = box), and add to the cut list:
"blur": "work/blur.json"
```
Self-test with no nudity involved: `python3 tools/blur_privates.py --selftest work/blurtest` (a moving test pattern, 2 keys; it checks the pattern is hidden on every frame and nothing outside the box changed).



R16 to R22 apply the edit toolkit (section 7A) by hand, with 9:16 sizes (1080x1920). They are the same steps as the long-form skill, section 11, L7 to L13. `render_short.py` can already do a punch-in (`"punch": true`), a basic 0.5x slow-mo (`"speed": 0.5`), a REPLAY label, and pack sounds on the cut list. It cannot do a freeze frame, an arrow, a smoother slow-mo, a push-in zoom, a silence before the payoff, or a word cut from the human's voice as a cut-list field. Do those with the recipes below, then join and run the QA checks in section 12. Replace values in CAPS. Run the commands from the pack root so `fonts/` and `sounds/` resolve. Keep labels out of the top 288 px and the bottom 672 px (section 5).

R16. Punch-in or push-in zoom. A punch-in is a tight 1.25x crop (1.15x is the soft end; 1080/1.25=864, 1920/1.25=1536; round to even numbers). Change the crop `x` and `y` if the subject is not in the centre. For a simple centred punch-in, `"punch": true` on the cut-list segment is enough. A push-in slowly moves from 1.0x to 1.25x over DUR seconds (change the `t/2` to match DUR, in seconds).
```
# Static punch-in, 1.25x, centred (9:16).
ffmpeg -ss IN -t DUR -i work/raw.mp4 \
  -vf "scale=1080:1920:flags=lanczos,crop=864:1536:(1080-864)/2:(1920-1536)/2,scale=1080:1920:flags=lanczos,unsharp=5:5:0.4,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_punch.mkv

# Push-in from 1.0x to 1.25x over 2 seconds (9:16). Change t/2 if DUR is not 2.
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -vf "scale=1080:1920:flags=lanczos,scale=w='trunc(1080*(1+0.25*t/2)/2)*2':h='trunc(1920*(1+0.25*t/2)/2)*2':eval=frame:flags=lanczos,crop=1080:1920,unsharp=5:5:0.4,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_push.mkv
```

R17. Slow motion at 0.5x. A 2-second slice becomes 4 seconds. For 0.5x, `setpts=2.0*PTS` and `atempo=0.5`. A basic 0.5x can also go on the cut list as `"speed": 0.5`. Try R17b first; if it fails, looks smeary, or takes too long, use R17a or the cut-list field. R17b is slower to render (a 2-second 1080p slice took about 30 seconds in testing).
```
# R17a. Basic 0.5x.
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -filter_complex "[0:v]setpts=2.0*PTS,fps=FPS,format=yuv420p[v];[0:a]atempo=0.5[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_slow.mkv

# R17b. Smoother 0.5x (invents in-between frames, then slows).
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -filter_complex "[0:v]minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts=2.0*PTS,fps=FPS,format=yuv420p[v];[0:a]atempo=0.5[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_slow_smooth.mkv
```

R18. Freeze the last frame of a short slice (here 1 second of footage plus a 0.5-second hold). For a 0.3 to 0.8 second hold, change `stop_duration` and `pad_dur`, and set `-t` to slice plus hold. The hold is silent unless you add a sound with R21 afterwards.
```
ffmpeg -ss IN -t 1 -i work/raw.mp4 \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos,fps=FPS,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.5[v];[0:a]apad=pad_dur=0.5[a]" \
  -map "[v]" -map "[a]" -t 1.5 -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_freeze.mkv
```

R19. Instant replay: real time first, then the key 1.5 seconds at 0.5x from a 1.25x crop, with a REPLAY label at y=320. A cut-list `beats[].replay` block does the basic version. `KEY_IN` is the start of the key slice in the source.
```
ffmpeg -ss IN -t 2 -i work/raw.mp4 \
  -vf "scale=1080:1920:flags=lanczos,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_live.mkv
ffmpeg -ss KEY_IN -t 1.5 -i work/raw.mp4 \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos,crop=864:1536:(1080-864)/2:(1920-1536)/2,scale=1080:1920:flags=lanczos,setpts=2.0*PTS,fps=FPS,format=yuv420p,drawtext=fontfile=fonts/Montserrat-Black.ttf:text='REPLAY':fontcolor=white:fontsize=64:borderw=4:bordercolor=black:x=(w-text_w)/2:y=320[v];[0:a]atempo=0.5[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_replay.mkv
printf "file 'parts/NN_live.mkv'\nfile 'parts/NN_replay.mkv'\n" > parts/NN_replay.txt
ffmpeg -f concat -safe 0 -i parts/NN_replay.txt -c copy parts/NN_live_and_replay.mkv
```

R20. On-screen label and arrow. First make a small downward-pointing arrow (once per job). Then overlay a one- or two-word label and the arrow. Loop the arrow so the overlay lasts the whole clip (`-loop 1` and `-t DUR`). In the `overlay` filter, `W` and `w` are ffmpeg's own width variables (output and overlay), not the frame size. Put the label around y=320, not in the top 288 px or the bottom 672 px, and not over the face or the payoff.
```
ffmpeg -f lavfi -i "color=c=black@0.0:s=80x120:d=1:r=1,format=rgba" -frames:v 1 \
  -vf "geq=r=255:g=200:b=0:a='if(lte(Y\,H-1-(2*H/W)*abs(X-W/2)),255,0)'" work/arrow.png
ffmpeg -ss IN -t DUR -i work/raw.mp4 -loop 1 -i work/arrow.png -filter_complex \
  "[0:v]scale=1080:1920:flags=lanczos,fps=FPS,format=yuv420p,drawtext=fontfile=fonts/Montserrat-Black.ttf:text='LOOK HERE':fontcolor=white:fontsize=56:borderw=4:bordercolor=black:x=(w-text_w)/2:y=320[v1];[v1][1:v]overlay=x=(W-w)/2:y=400:shortest=1[v]" \
  -map "[v]" -map 0:a -t DUR -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_label.mkv
```

R21. Sound-hit placement. Cut a word or shout from the VOD first (times from the transcript, `scan/words.json`), and prefer this over a stock sound. Then place the hit at AT seconds into the clip (here 1.0 s = `adelay=1000`). `HIT.wav` may be `work/word_hit.wav` or a pack sound such as `sounds/wav/PBE_03_slow-mo-sub-drop.wav`. Pack sounds can also go on the cut list as `sounds: [{"file", "at", "db"}]`. `volume=0.25` on the hit is about -12 dB; start around 0.20 to 0.25 (-14 to -12 dB) and only go louder if it disappears on a phone. Duck the game to 0.6 (about -4 dB) while the hit plays (set the end time to AT plus the hit's length).
```
ffmpeg -ss WORD_IN -t WORD_DUR -i work/raw.mp4 -vn -ac 2 -ar 48000 work/word_hit.wav
ffmpeg -ss IN -t DUR -i work/raw.mp4 -i HIT.wav -filter_complex \
  "[1:a]adelay=1000:all=1,volume=0.25[hit];[0:a]volume=enable='between(t,1.0,2.8)':volume=0.6[game];[game][hit]amix=inputs=2:duration=first:dropout_transition=0[a]" \
  -map 0:v -map "[a]" -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_hit.mkv
```

R22. One silence (or a still) for 0.4 seconds just before the payoff, then the payoff. The example uses a payoff at 2 seconds and a 2-second payoff slice. Change `2`, `2.4` (`PAY_IN` + 0.4), and the second `-t` to match your times. The first command holds the last frame of the setup and goes silent for 0.4 seconds.
```
ffmpeg -ss 0 -t 2 -i work/raw.mp4 \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos,fps=FPS,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.4[v];[0:a]apad=pad_dur=0.4,volume=enable='gte(t,2)':volume=0[a]" \
  -map "[v]" -map "[a]" -t 2.4 -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_pre.mkv
ffmpeg -ss 2 -t 2 -i work/raw.mp4 \
  -vf "scale=1080:1920:flags=lanczos,fps=FPS,format=yuv420p" \
  -c:v libx264 -crf 16 -preset veryfast -c:a pcm_s16le -ar 48000 -ac 2 parts/NN_payoff.mkv
printf "file 'parts/NN_pre.mkv'\nfile 'parts/NN_payoff.mkv'\n" > parts/NN_rhythm.txt
ffmpeg -f concat -safe 0 -i parts/NN_rhythm.txt -c copy parts/NN_silence_then_payoff.mkv
```
## 15. Trend notes (TIME-SENSITIVE, as of Nov 20, 2026; re-check before use)

1. One big, picturable moment named in the title wins; the format beats the streamer's name. (viralshooter.com, Nov 20, 2026.)
2. Cop chaos, physics launches, visual glitches (not exploits), firsts, and "what happens if" details led the GTA 6 launch week.
3. Speed and volume: clip channels posting the same day beat streamers' own channels; volume finds outliers.
4. No verifiable game-specific trending audio was found; original stream audio dominated the breakouts.

## 16. Posting & cross-linking

1. The skill does the first pass. A human walk-down after that (the creator, and anyone they ask to refine the cut) is part of the craft, not an extra. Nothing is posted, sent or shared without the creator's yes on the final file and all of its text: title, description, pinned comments, caption, cover, and the Related video target.
2. Every Short and Reel links to the long-form made from the same VOD. Never point a clip at a long-form from a different stream.
3. YouTube Shorts:
   1. After the Short is published, open its edit page and set Related video to that long-form. The field is available only after publish. It is the one clickable link on a Short, and it needs advanced feature access (section 9.1).
   2. Add a description line in this form: "Full video: <long-form title>, on my channel".
   3. Example: "Full video: I Couldn't Finish One Heist in GTA 6, on my channel".
   4. Desktop YouTube Studio can set a custom Shorts cover: after the Short is uploaded, open it in Studio, go to Thumbnail, and upload the 1080x1920 cover. If that option isn't shown, pick the closest mid-action frame, and keep frame one (or a chosen frame) looking like the cover so the auto-picked thumbnail is close (section 10).
4. Instagram Reels:
   1. Captions cannot hold clickable links, so do not put a URL in the caption.
   2. Add a caption line in this form: "The full story in the long version 🎬 Watch it on YouTube: <channel> 🔗 Link in bio".
   3. Example: "The full story in the long version 🎬 Watch it on YouTube: CHANNEL 🔗 Link in bio".
   4. Keep the bio link pointing at the YouTube channel. Bio links can only be edited in the Instagram mobile app.
   5. Set the phone-style cover: Cover photo, then Select from computer, and upload the 1080x1920 file. This works on desktop (section 10).
5. Long-form videos go on YouTube only, not Instagram.
6. Free skill-pack call to action, on everything:
   1. A description or caption line: "Comment below for the free AI skill pack to make GTA content like this!"
   2. YouTube, on both the long-form and every Short: post a first comment and pin it. Include the line above. Suggested wording: "Do YOU use AI to make GTA 6 content? 🎮 Comment below for the free AI skill pack to make GTA content like this! PBE Creative Ventures is releasing the entire skill pack for FREE."
   3. Instagram: post a first comment and pin it. Ask a question tied to that clip, then add the call to action. Write a fresh question for each clip; do not reuse one from a different Short. Example: "Would YOU have tried that? 🎮 Comment below for the free AI skill pack!"
7. Long-form YouTube checklist:
   1. Chapters start at 0:00, each is at least 10 seconds, and there are at least 3.
   2. Use a custom thumbnail.
   3. Add a music credit line in the description, with the source and licence, for example: Music: "Track" by Artist (licence, source).
8. Pace releases. Post 2 to 4 Shorts a day, depending on how much content is stored up and the usage you have to make it. Spread them through the day, timed to the slots when the channel gets the most views. Check YouTube Studio Analytics > Audience > "When your viewers are on YouTube", and past post performance. Hold extras for later, and do not lock a release time unless the creator wants a schedule.
9. When a new long-form from a VOD goes up, go back and add the same-VOD links to Shorts and Reels already posted from that VOD (Related video and the "Full video:" line on YouTube; the caption line on Instagram). Those edits are not new posts.
