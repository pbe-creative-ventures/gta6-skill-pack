# Examples

These files are here so an agent can try the phone-cover tool and show a human what a finished cover looks like.

**Placeholder names:** "Slim" and "Slimspen" in these examples are a stand-in for *your* human. Never leave that name in another creator's finished covers, captions, titles, descriptions, or end cards. The job-example is one sample stream, planned after the fact, so you can see the shape of a sheet. Do not copy its spine, chapter times, or claims (including the whale beat) onto a different job.


1. `sample-frame.jpg` — a pack-made still, not stream footage. Use it to try `tools/make_phone_cover.py`. It has no on-screen type. For a real Short, use a mid-action frame from a VOD the creator owns or has permission to cut.

2. `cover-northpeak-1080x1920.jpg` and `cover-northpeak-540x960.jpg` — an example cover the pack builds. The name you see is a demo channel (NORTHPEAK), not a real creator. Your name and look go here.

3. `PROOF-RUN.md` and `proof-run-cover-sharks-540x960.jpg` — honest notes from a real first run of the pack (one Short, on Slim's own stream), and the phone-style cover it made. Use them to see what a first pass looks like and what a human still touches up.

4. `job-example/` — a filled-in job sheet (`JOB.md` to read, `job.json` to copy the shape from). It's Slim's real Nov 28 stream planned the v2.10 way: the story spine ("Slim tries to do one good deed, and Florida makes him pay for it all night." — the pack's model example), five long-form chapters with their real VOD times, the shark Short placed inside chapter C4 with its beats, and the Quick-path rulings (spine, clips, look, outro). Slim's setup keeps the PBE pack outro because his Shorts already use it; that's his config, not a rule for every creator. Read it before you fill in your own (`python3 tools/job.py init`).

Try the tool from the pack root, with the creator's handle (this is only a demo handle):

```text
python3 tools/make_phone_cover.py --still examples/sample-frame.jpg --hook "cut the engine" --highlight engine --handle @yourhandle --name "Your Name" --out work/cover-test
```

Show the 1080x1920 and 540x960 files to your human before anything is posted.
