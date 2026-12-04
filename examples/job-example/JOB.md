# Job sheet: Slimspen / Slim's Nov 28 stream (save the whale)

Written by tools/job.py from job.json (pack v2.10). Edit job.json, not this file.

**SAMPLE: a real stream (Slim's Nov 28 GTA 6 stream), planned the v2.10 way after the fact, at the 'plan checked, ready to cut' stage. Chapter times are the real ones; S1 is the real shark Short's beats. The real stream also gave more Shorts (whale, KO spree, grandma, gator, lose the cops, deer and grenade, car insurance, two crazy-lady cuts, where's my car); a full sheet would list each with its beats. The spine sentence is the pack's model example. The PBE pack outro stays on because Slim's Shorts already use it (Slim's setup, not a rule for every creator).**

**PLACEHOLDER:** the name Slim / Slimspen here is a filled-in example stand-in for your human. Never leave it in another creator's finished work. This plan is for this one sample stream only — do not reuse its spine, times, or claims on a different job.


**Mode:** quick  |  **Makes:** both  |  **Stage:** plan  |  **Updated:** 2026-12-01 13:15

## Story spine (the gate before cutting)

> Slim tries to do one good deed, and Florida makes him pay for it all night.

A crystal lady talks Slim into breaking an orca out of the oceanarium. He pulls it off, and the whale eats her. After that, Florida pushes back: a deer, a gator, a grandma, a hammerhead that ignores him, the cops. By the end he gives up on being good, starts a no-weapons knockout spree, gets BUSTED, and tells the kids to stay out of trouble.

Decided by: agent

## What this job delivers

| ID | What | Status | File / reason / waiting on |
|---|---|---|---|
| LF | long-form | planned | We Saved a Whale in GTA 6 (It Ate Her) |
| HL | long-form | skipped | this sample is a story-video plan only; the stream's moments need their setup, so none passes the cold-landing test (long-form skill, 3B) |
| S1 | short | planned | I Went Looking for Sharks in GTA 6 |
| COVERS | covers | planned |  |
| PACKAGING | packaging | planned |  |
| TOUCH_UP_LIST | touch_up_list | planned |  |

## Long-form chapters (Shorts come from inside these)

1. **C1 The Crazy Lady** (0:38:11 to 0:45:23): the setup: a stranger asks Slim to do a good deed (free the orca)
1. **C2 The Break-In** (0:46:10 to 0:59:13): the good deed goes wrong: fence, crystals, MISSION FAILED
1. **C3 Save the Whale** (0:59:44 to 1:08:03): he pulls it off, and the whale eats her
1. **C4 Florida Man** (1:11:10 to 1:30:07): the good guy is done; Florida (deer, gator, grandma, sharks, cops) pushes back
1. **C5 No Weapons** (1:30:27 to 1:37:33): he gives up being good: KO spree, BUSTED, 'stay out of trouble'

## Shorts

1. **S1** I Went Looking for Sharks in GTA 6 [single, from C4] beats 1:15:27.0-1:15:32.6, 1:16:29.9-1:16:36.9, 1:16:49.7-1:16:53.7, 1:17:40.2-1:17:48.4, 1:17:51.8-1:17:59.0: right after he saves a whale, the ocean ignores him: a hammerhead swims past like he isn't there

## Outro

on: brand/endscreen_9x16.png (1.5 s). Why: Slim's earlier Shorts already end on the PBE pack outro, so the Quick rule keeps it

## Checkpoints

1. spine: ruled (agent ruling)
1. clips: ruled (agent ruling)
1. look: ruled (agent ruling)
1. outro: ruled (agent ruling)

## Rulings (decided without asking; each can be undone)

1. Ruling: spine: Slim tries to do one good deed, and Florida makes him pay for it all night. | why: the whale mission is the longest stretch with the most talk, and the stream ends on 'stay out of trouble', which answers it | cost if wrong: the long-form tells a 'good deed' story the creator doesn't see; re-plan chapters (about 10 minutes) | undo: job.py spine "..." --by human
1. Ruling: clips: S1 = the shark moment (1:15:27-1:17:59), 5 beats | why: irony a stranger gets in 3 s, the shark is on screen, and it sits inside chapter C4 | cost if wrong: a weaker Short gets posted; swap it for another C4 moment
1. Ruling: look: house look with Slim's existing Look B band | why: it's what his Shorts already use | cost if wrong: a look he didn't pick; switch with --look and re-render
1. Ruling: outro: on (brand/endscreen_9x16.png, 1.5 s) | why: Slim's earlier Shorts already end on the PBE pack outro, so the Quick rule keeps it | cost if wrong: Shorts end differently from the creator's other Shorts; re-render without/with the outro (about 1 minute each) | undo: job.py outro on|off ... --by human, then re-render

## Next

Make LF (long-form): python3 tools/make_cutlist.py --job job/job.json --only LF --dry-run, then render it.

## Log (newest last)

1. 2026-12-01 12:07: job sheet created, mode quick
1. 2026-12-01 12:08: spine set by agent
1. 2026-12-01 12:08: ruling: clips: S1 = the shark moment (1:15:27-1:17:59), 5 beats
1. 2026-12-01 12:08: ruling: look: house look with Slim's existing Look B band
1. 2026-12-01 12:08: outro on (agent): Slim's earlier Shorts already end on the PBE pack outro, so the Quick rule keeps it
