---
name: stream-job
description: >-
  Use first, whenever you turn a creator's gaming stream VOD into Shorts and two long-forms
  with PBE's GTA 6 Skill Pack. It sets the finish line, the story-first order, the Quick and
  Walk-down paths, and the job sheet you fill in and read back. The craft lives in the Shorts
  and long-form skills; this skill decides what gets made and when you're done.
---
# The stream job (start here)

Reading order: AGENTS.md, then this file, then the skill for the step you're on. `reference/` and CHANGELOG.md are look-up only. Don't compare with an older version or work from a list of changes: this folder is the one version that counts.

Pack v2.12. This is the short front page. It tells you what the job is, in what order, and when it's finished. The how-to for each piece lives in deeper files (the table at the end).

## Why this page exists

An Agent on an earlier version cut two good Shorts from a stream and stopped. It had read the long-form step. It even noticed both clips came from the same story. But nothing in front of it said the job wasn't finished, so the Shorts looked like the finish line. Its own suggestion was to name the story before cutting anything. That's what this page does, and the job sheet holds you to it on disk so you don't have to remember.

## The job, in one line

**One stream in → Shorts plus two long-forms (a story video that ties them together and a highlights video), each with a cover and packaging, plus a touch-up list for your human.** There are two long-form slots, both optional: **LF**, the story video (planned from chapters), and **HL**, the highlights video (planned from moments that land with no setup; long-form skill, sections 3A and 3B). A stream may give one, both or neither. Any piece you don't make is skipped *with a written reason* or *waiting on your human*. Nothing just goes missing.

## The order

1. **Send the first message** (AGENTS.md, "First message to your human"): Quick or Walk-down. No answer means Quick, and you keep going.
2. **Open the job sheet.** `python3 tools/job.py init --mode quick --vod URL` (or `walkdown`; `custom` still works). It writes `job/job.json`, a readable `job/JOB.md`, `job/checklist.md` (named moments) and `job/saved_moments.md` (saved for later). When your human names moments, write every one into the checklist before you cut, and mark each used (which cut), saved, or dropped with a reason. Branding and VOICE.md (AGENTS.md, Steps 1 and 2) happen once per creator, before this if they're new. The outro and the one-time "what to make" choice (Shorts only, long-forms only, or both) are decided there too, and copied onto this job sheet (`python3 tools/job.py make both|shorts|longforms`).
3. **Scan the whole stream.** `python3 tools/scan_stream.py vod/audio.m4a --out scan`. It works in chunks and saves as it goes, so a 6-hour stream can stop and pick up where it left off. Watch the top candidates; loud isn't the same as good. **Also run the wide visual pass next to the transcript, every job** (one frame every 10 s across the VOD, about 500 frames at most; then you must look closer, about one frame per second or tighter, around any laugh, yell, loud spike, sudden silence or exclamation, because a short beat can be over in 2 or 3 seconds; Shorts skill, section 3C). Quiet and visual moments never show up in the audio.
4. **Name the story spine. This is the gate before cutting a story video.** (If you skip the story video, LF, with a reason, the spine isn't needed.) One sentence: the goal, complaint or running problem the stream keeps coming back to. Then a short paragraph: how it starts, what keeps getting in the way, how it ends. `python3 tools/job.py spine "..." --story "..."`. If the paragraph reads like a list of clips, keep looking. A model sentence, from a real stream, is in `examples/job-example/`. On Walk-down, offer three spine options when you can. (Long-form skill, section 3.)
5. **Plan the long-form first, as 3 to 5 chapters with VOD times**, each one moving the spine forward. Then pick the Shorts **from inside the chapters**: each Short gets `from_chapter` and a `serves_spine` line. The long-form is the trunk; the Shorts are its best branches. This order is why the long-form doesn't get forgotten. The same order applies when you *make* things: the long-form(s) are finished and exported first, then the Shorts are cut from them.
   - Shorts only is allowed when there's truly no story (a 20-minute stream of one moment, say). Write that down: `python3 tools/job.py mark LF skipped --reason "..."`.
   - The highlights video has its own slot, **HL**, next to LF. Plan it with `moments` (each has `vod_in`, `vod_out` and a short `why`), or skip it with a reason: `python3 tools/job.py mark HL skipped --reason "..."`. "Two Shorts is enough" is not a reason by itself. Old job sheets with no `highlights` key get a planned HL slot when the tools read them, so `check` will ask you to plan it or skip it.
6. **Check the plan:** `python3 tools/job.py check --stage cut`. It fails, with the fix, until the spine, chapters and Shorts are there.
7. **Pull, write cut lists, render: long-form first, then Shorts.** Pull each window with `tools/pull_window.py`; `python3 tools/make_cutlist.py --dry-run` shows every beat with what's said in it and tells you which windows still need a pull; then run it without `--dry-run`. First render and export the long-form(s) with `render_longform.py` (LF, and HL if you make one) and record each one (`python3 tools/job.py mark LF made --file PATH`). Only then render the Shorts with `render_short.py`. Both renderers run `tools/preflight.py` first and refuse to render a broken cut list, and `render_short.py` also refuses while a long-form this job makes isn't exported yet. It lets a Shorts-only job through (`job.py make shorts`, or LF and HL both skipped with a reason) and any Short marked `"standalone": true`.
8. **Covers, packaging, touch-up list** (AGENTS.md, Step 4 and the Shorts skill, section 10).
9. **Close every item:** `python3 tools/job.py mark ID made --file PATH` (or `skipped --reason`, or `waiting --on`). `mark ID made` works only when that file's render report is a PASS. A WARN or FAIL is refused: fix the cut and render again. If your human accepts the file as it is, add `--override "why"`; it is logged as a ruling and shown on the done card. Then `python3 tools/done_card.py` (it fails if anything is unaccounted for). Before your human sees anything, you run the self-check on your own work (AGENTS.md, Step 4, item 8: watch the export at phone size, find where the punchline lands, verify what happens in the game against the footage, play the payoff caption with sound on); the done card lists it as boxes. A second Agent that did not make the clips should then review them (`skills/fresh-eyes/SKILL.md`) before your human sees them. Only a PASS on the done card with nothing still waiting, plus that review, means the job is ready to hand over. If anything is waiting, the card says accounted for, not ready to post.

## Quick and Walk-down: where your human weighs in

The path changes **where your human weighs in**, not how much work you do. A Quick run is not a smaller job. What gets made is set once in setup by the "what to make" choice (below), on both paths.

**Quick (no questions).** You decide everything yourself and keep going. Each decision a human might want to change is written as a **ruling**: what you decided, why, and what it costs if you're wrong.
```
python3 tools/job.py spine "..." --story "..." --by agent --why "..." --cost "..."
python3 tools/job.py ruling --checkpoint clips --what "S1 = ..., S2 = ..." --why "..." --cost "..."
python3 tools/job.py ruling --checkpoint look --what "house look in their colours" --why "..." --cost "..."
python3 tools/job.py outro off --why "they don't end Shorts on one"
# already have one:  python3 tools/job.py outro on --source existing --file brand/endscreen_9x16.png --why "from VOICE.md"
```
Your human reads the rulings at the end and can undo any of them. A default they never hear about is one they can't reject, so the rulings go in your hand-off message too. Self-check before you show anything (you do it; your human shouldn't have to ask): watch the export at phone size, find where the punchline lands, check what actually happens in the game against the footage, and play the payoff caption with the sound on.

**Walk-down.** Same steps, with a short stop at three checkpoints on each stream: the **spine**, the **clips**, and the **look**. At each one, offer **three options** when you can (three spines, three looks, three other ideas), show them plainly, and ask one question. At the clips check-in, also offer pack sounds (`sounds/wav/`) and slow motion (`speed: 0.5`) when a stare or punch-in should be held, and say if the ~60 s Short limit is fighting a moment that needs its full scene. At the look (and when you set up the brand kit), offer three clearly different directions, and tell them they can mix parts from each. If you only have two good ones, say so and offer those. Record the answer: `python3 tools/job.py checkpoint spine approved --note "they said ..."`. If your human goes quiet at a checkpoint, rule it yourself, mark it `ruled`, and keep going; show them when they're back. Your human gives direction and points to moments at the checkpoints. Self-check before you show anything (you do it; your human shouldn't have to ask): watch the export at phone size, find where the punchline lands, check what actually happens in the game against the footage, and play the payoff caption with the sound on.

**What to make (decided once, in setup).** Not a per-stream checkpoint either. Saved in VOICE.md (item 13) and copied onto every job sheet with `python3 tools/job.py make both|shorts|longforms`. Quick: no answer means both; run `job.py make both --why "default: no answer, both"` and keep going. Walk-down: ask once and explain the three options briefly (Shorts only, long-forms only, both, which is the default if they aren't sure). `shorts` skips LF and HL, and `longforms` skips the Shorts, each with the reason "human setup choice"; items already made or waiting are left alone. Changing the choice later reopens only the slots skipped for that setup reason, so a skip for "this stream has no story" is never undone. Old job sheets with no `make` field mean both. The stand-alone Short exception stays when Shorts are in the choice.

**Outro (decided once, in setup).** This is not a per-stream checkpoint. You set it once while doing branding and VOICE.md (AGENTS.md, "Outro setup"), save it in VOICE.md, and copy it onto every job sheet (`job.py outro ...`). Don't ask again. Quick: if you two already end Shorts on one, keep that one (about 1.5 s); otherwise it's off. Walk-down: first ask whether they have an outro they want as the default. If not, ask whether they want to take time to set one up. If no, suggest a simple final frame (channel name, logo, tags). If yes, offer three ideas based on what you know about them, then walk it down. Length defaults to about 1.5 s; don't ask how long unless they bring it up. The cut lists follow the job sheet; preflight stops a cut list that disagrees.

## The only reasons to stop

Stop and ask your human only for these:
1. Footage you don't have the right to cut, or something the pack's limits rule out (AGENTS.md, "A few important limits").
2. Anything that posts, sends, shares or spends. That always waits for your human's yes.
3. A tool keeps failing after you've followed its FIX line, and there's no other way through (say what you tried).
4. A Walk-down checkpoint, when your human is there to answer.

Everything else is a ruling: decide, write it down, keep going.

## When you feel like stopping early

| What it sounds like | The answer |
|---|---|
| "Two Shorts is enough." | The job is Shorts plus the long-forms (LF and HL), or a written reason for each one that isn't made. |
| "The long-form is optional." | It's skippable, with a reason on the job sheet. It isn't forgettable. |
| "I'll find the story after I cut the Shorts." | Story first. The Shorts come from inside the chapters. |
| "There isn't a story in this stream." | Look for the complaint or goal your creator keeps coming back to. If there truly isn't one, write that down as the reason. |
| "My human didn't answer, so I'll wait." | No answer means Quick: rule it, log it, keep going. |
| "The render finished, so it's done." | Done is a PASS report and a `made` line with the file. A finished render with a WARN isn't done. |
| "Captions are missing, but it rendered." | It won't render now. Fix the words file, or say `--no-captions` on purpose. |
| "I lost track of where I was." | `python3 tools/job.py status` and `scan/progress.json`. Trust the files over your memory. |

## If you lose your place

Read `job/JOB.md` (or run `python3 tools/job.py status`). It lists what's made, what's left, every ruling, and the next action. A long scan keeps its own place in `scan/progress.json`; run the same scan command again to continue.

## A human walk-down is part of the craft

The first pass is a first pass. When you hand it over, include the rulings and a short "still needs a human touch" list (anything you couldn't check yourself: listening on a phone, words you fixed by hand, a crop that needs their eye). Your human's notes make the second pass. That's the normal shape of the work, not a sign the first pass failed.

Before you show anything, do the self-check in AGENTS.md, Step 4 (Self-check before you show anything): watch the export at phone size, find where the punchline lands, check what actually happens in the game against the footage, play the payoff caption with the sound on, and view your work over real footage, zoomed in, asking whether a human would call it premium. For the long-form, `python3 tools/longform_looks.py --brand brand --still FRAME.png --out preview.jpg` draws it over a real frame.

## Where things are

| You need | Read or run |
|---|---|
| The first message, branding, voice, outro setup, "what to make" setup, looks, install | AGENTS.md, Steps 1 to 3, "Outro setup" and "What to make" |
| Finding moments, cutting Shorts, captions, covers | skills/gaming-stream-shorts/SKILL.md |
| The spine, chapters, long-form structure | skills/gaming-stream-longform/SKILL.md, sections 3 and 4 |
| What counts as a moment, your human's live reactions, the activity scan, the moment checklist | skills/gaming-stream-shorts/SKILL.md, sections 3A to 3D (each has a Quick and a Walk-down path) |
| Story video vs highlights video, the cold-landing test, edit style by video type, length and the final say | skills/gaming-stream-longform/SKILL.md, sections 3A, 3B, 6A and 2A |
| How to apply zooms, slow-mo, freezes, replays, labels and sound hits; where to find licensed sounds | skills/gaming-stream-longform/SKILL.md, sections 6B, 6C and 11 (L7 to L13); skills/gaming-stream-shorts/SKILL.md, sections 7A, 7B and 14 (R16 to R22) |
| A filled-in job sheet from a real stream | examples/job-example/ (JOB.md and job.json) |
| Job sheet commands | `python3 tools/job.py --help` |
| Whole-stream scan that can resume | `python3 tools/scan_stream.py --help` |
| Cut lists from the job sheet | `python3 tools/make_cutlist.py --help` |
| Checks before any render | `python3 tools/preflight.py --help` |
| Channel word fixes for captions | `python3 tools/wordfix.py --help` (brand/word_fixes.json) |
| Named-moments checklist and the saved-for-later list | `job/checklist.md` and `job/saved_moments.md` (created by `job.py init`; Shorts skill, 3D) |
| The done card | `python3 tools/done_card.py` |
| A second Agent reviews the clips | skills/fresh-eyes/SKILL.md |
