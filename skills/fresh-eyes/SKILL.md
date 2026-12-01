---
name: fresh-eyes
description: >-
  Use after the done card passes, and only if you did not make the clips. A second
  agent reviews the Shorts and long-form before the human sees them, and writes
  down what it finds. This is not a substitute for the human walk-down.
---
# Fresh eyes (a second agent, after the work is made)

Pack v2.10. This is a review, not a remake. The agent that cut the stream should not do this step on its own work. A new agent, reading only the job sheet, the done card, the files and this page, is the point: it catches what the first agent got used to seeing.

## Why this exists

The first agent has already lived with these cuts. It knows what it meant to do, so it can miss a typo it introduced, a quiet skip, or a spine that the clips don't actually serve. A second pair of eyes, with no memory of the making, is closer to how a stranger will watch.

This review does not replace the human walk-down. It happens before the human sees the first pass, so what they get is cleaner.

## Before you start

1. Read `job/JOB.md` and `job/DONE.md` (or run `python3 tools/done_card.py`). If the done card failed, stop and send it back. Do not review a job that still has unaccounted-for items.
2. Do not reopen the first agent's chat to "see how they did it." Watch the files.
3. If you were the one who made the clips, stop and ask a different agent to run this, or hand the files to your human with a note that a fresh-eyes review has not happened.

## What to check (watch, don't just read)

For each Short and the long-form that the job sheet marks as made:

1. **The story.** Does this clip serve the spine written on the job sheet, or is it a leftover moment with a story tacked on? For the long-form: do the chapters move that spine forward, or is it a list of clips?
2. **The first two seconds, and the ending.** Is the hook visible on frame one? Does the last beat close the thread, loop, or just fade? An outro should match the job sheet (on, off, or their card).
3. **Captions.** Play with sound off, then with sound on. Words should be what was said, in the creator's casing and spelling (check `brand/word_fixes.json` if they have one). A missing-captions Short is only fine if the report says captions were turned off on purpose.
4. **The look.** Name, tagline, logo or mascot, and colours should be theirs. A tagline must be exactly as written in the kit, not forced into capitals. Initials instead of a mascot or avatar is a miss unless the job says they had none.
5. **Sound and picture.** Listen once: voice clear, no surprise music or clipped punchlines, no flash that hurts. The render report must be a PASS, not only a finished file.
6. **Covers and packaging.** The phone cover should show a mid-action frame and a clean hook. Titles should not invent a story the clip doesn't tell.

## How to report

Write a short note (a page is plenty) next to the job sheet, for example `job/FRESH-EYES.md`:

1. What you watched, and that you were not the agent who made it.
2. For each file: approve, or a specific fix (what's wrong, where in the clip, and how to fix it).
3. Anything you could not check (for example you couldn't listen on a phone). Those stay on the human touch-up list.

Do not silently recut. Send the note back to the first agent, or to the human if the first agent is gone. Fixes get a new version; the old file stays.

If everything looks sound, say so in one paragraph and stop. Your job is to be a careful stranger, not to add a second style.
