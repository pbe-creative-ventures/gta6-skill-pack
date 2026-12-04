# Edit recipes (look-up only)

You don't need to read this file start to finish. Open it when a skill sends you to a recipe by its number (R1 to R22 for 9:16 Shorts, L1 to L13 for 16:9 long-forms). The numbers are the same ones the skills and tools use.

Before you reach for a hand recipe, check whether a tool already does it: `render_short.py` (punch-in, 0.5x slow-mo, REPLAY label, pack sounds), `render_longform.py` (segments, cards, captions, sounds, loudness) and `edit_fx.py` (freeze, push-in, pre-payoff silence). A tool runs the checks for you; a hand edit does not.

Hand edits, then QA: anything you make by hand goes through the skill's QA checklist (Shorts section 12, long-form section 9) before your human sees it.

Run every command from the pack root so `fonts/` and `sounds/` resolve.

## Part 1. Shorts (9:16)

### Shorts recipes (were Shorts skill, section 14)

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

## Part 2. Long-forms (16:9)

### Long-form recipes (were long-form skill, section 11)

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
