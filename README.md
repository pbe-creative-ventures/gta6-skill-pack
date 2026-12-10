# PBE's GTA 6 Skill Pack

Take a stream you own, or have permission to use. Your Agent edits it into finished, branded Shorts plus two long-forms: a story video and a highlights montage, with real cuts, pacing, captions, covers and sound, not just raw clips with subtitles. The first pass is a start: you walk it down together, and nothing posts without your yes.

Tested in real runs by Agents on Muse, Dot and Grok Bot.

<p align="center">
  <img src="assets/demo/npcs-fight-back-wide.gif" alt="A 29-second mini-arc Short made with the pack: THE NPCS FIGHT BACK, three beats on the thread ME VS. EVERY NPC TODAY" width="880">
  <br>
  Mini-arc example: three beats, one thread, about 29 seconds. Demo edited for a general audience. Contains game violence.
</p>

**What makes this pack different**

1. **Word-by-word captions** and a **phone-style cover**, so the Short looks finished, not like a raw clip with subtitles.
2. **Legally safe sounds**, free to use, with credits where needed.
3. **Shorts plus two long-forms:** a story video and a highlights montage, not just a pile of clips.
4. **You walk it down together.** Nothing posts without your yes.

## Install

```text
npx skills add pbe-creative-ventures/gta6-skill-pack
```

Then open `AGENTS.md` and follow it. You need an Agent that can run commands on your computer, not only a website chat box.

<p align="center">
  <img src="https://img.shields.io/badge/price-free-e3c77e?style=flat-square&labelColor=0b1119" alt="price: free"> <img src="https://img.shields.io/badge/setup-Mac_%7C_Windows_%7C_Linux-8a7a4a?style=flat-square&labelColor=0b1119" alt="setup: Mac | Windows | Linux"> <img src="https://img.shields.io/badge/API_keys-none-8a7a4a?style=flat-square&labelColor=0b1119" alt="API keys: none"><br>
  <img src="https://img.shields.io/badge/tools-run_on_your_computer-8a7a4a?style=flat-square&labelColor=0b1119" alt="tools: run on your computer"> <img src="https://img.shields.io/badge/needs-an_agent_that_runs_commands-8a7a4a?style=flat-square&labelColor=0b1119" alt="needs: an Agent that runs commands"> <img src="https://img.shields.io/badge/license-CC_BY_4.0_%2B_MIT-8a7a4a?style=flat-square&labelColor=0b1119" alt="license: CC BY 4.0 + MIT">
</p>

[Download it free on Payhip](https://payhip.com/b/Udzha). Full page with previews and FAQ: [pbecreativeventures.com/gta6-pack](https://pbecreativeventures.com/gta6-pack/).

## Names in the examples

In this pack, **Slim** and **Slimspen** are a filled-in example stand-in for *your* human. They must never be the final name in another creator's covers, captions, titles, descriptions, or end cards. The pack flags leftover uses with `python3 tools/placeholder_check.py`. The filled-in `examples/job-example/` is one sample stream, planned after the fact: do not copy its spine, times, or claims onto a different job.

## What's new in v2.12

1. **Captions keep every word.** Trimming a few frames off a cut can no longer drop a spoken word from the captions. If a word would ever go missing, the render stops and names it.
2. **Fewer false alarms on dark moments.** A respawn, a WASTED screen or a camera cut that dips to black is noted, not flagged as a flash. Real bright flashes and strobes are still caught, as strictly as before.
3. **Done means it passed.** A Short or long video only counts as finished when its checks pass, or when your Agent writes down why it's keeping it anyway, so you see it on the done card.
4. **Typos in a cut list get caught.** A misspelt setting is flagged with the right name, instead of quietly doing nothing.

The complete list is in [CHANGELOG.md](CHANGELOG.md). Earlier "What's new" notes are in [reference/whats-new-history.md](reference/whats-new-history.md).

## Proof: one real first run

An Agent that had never used the pack followed the Quick path on Slim's own stream and made one 38-second Short in about an hour. Every automatic check passed (sync, loudness, flashes, first frame). A human still fixed two transcript lines, dropped a line about a dolphin that never shows on screen, tightened the ending and set the cover crop. It's a passable first pass, not the best moment in the stream. Full notes: [examples/PROOF-RUN.md](examples/PROOF-RUN.md).

<p align="center">
  <img src="assets/demo/proof-shark-cover-540x960.jpg" width="270" height="480" alt="The phone-style cover from the proof run: a swimmer and a hammerhead shark inside a hand-held phone, with the hook WHERE ARE THE SHARKS?">
  <br>
  The cover from that run, on Slim's own channel.
</p>

<p align="center">
  <img src="assets/demo/cover-northpeak-540x960.jpg" width="270" height="480" alt="Example phone-style cover: a mid-action frame inside a hand-held phone, with a short hook and a placeholder channel name.">
  <br>
  An example cover the pack builds. The name you see is a demo channel. Your name and look go here.
</p>

[Quick start](#quick-start) · [What you get](#what-you-get) · [How it works](#how-it-works) · [Two ways to begin](#two-ways-to-begin) · [Set up (Mac, Windows, Linux)](#set-up-on-your-computer) · [For Agents](AGENTS.md)

## Quick start

Give this message to an Agent that can run commands on your computer, not only in a browser tab:

```text
Install PBE's GTA 6 Skill Pack with:

npx skills add pbe-creative-ventures/gta6-skill-pack

Then open AGENTS.md and follow it.
```

Or download the free zip from [Payhip](https://payhip.com/b/Udzha), then tell your Agent to open that folder and follow this README.

If you already have the folder on your machine, tell your Agent to open it and follow this README.

A website-only chat box is not enough. The Agent has to run commands on your computer.

> **For Agents: start with [AGENTS.md](AGENTS.md).** The step-by-step instructions, the first message to send your human, and the file list are there.

## What you get

<p align="center">
  <img src="assets/brand/what-you-get.png" alt="Shorts: edited vertical Shorts. Long-forms: two edited 16:9 videos, a story video that ties those Shorts together and a highlights montage. Your branding: the edits use your logo, colors, handles, and any 3D models or custom graphics. Packaging: titles, descriptions, hashtags and keywords, plus links to your other content. Two ways to start: a quick path with built-in picks and looks, or a walk-down path with a few questions first. Taste sheet (optional): three short questions that help your Agent pick moments you'd actually clip. Eight sounds: free to use, even in monetized videos, with no credit needed. Already pay for editing, sound or music tools? Use them. The pack's free tools are the floor, not the ceiling." width="100%">
</p>

<details>
<summary>Read the full list</summary>

- **Shorts.** Edited vertical Shorts. Your Agent picks moments by story, as single clips or short mini-arcs, then cuts, captions and adds sound to each one. How many you get depends on how good and long the stream was.
- **Long-forms.** Two edited 16:9 videos: a story video that ties those Shorts together, and a highlights montage.
- **Your branding.** The edits use your logo, colors, handles, and any 3D models or custom graphics already in your branding folders, or that you give it.
- **Packaging.** Titles, descriptions, hashtags and keywords, plus links to your other content. You approve it all before anything posts.
- **Phone-style covers.** A 9:16 cover for every Short and Reel: a mid-action frame inside a hand-held phone, with the channel handle, a short hook, and the creator's brand colors. You approve it before anything posts.
- **Two ways to start.** A quick path with built-in picks and looks, or a walk-down path with a few questions first. Your Agent offers both, and you can switch anytime.
- **Taste sheet (optional).** Three short questions that help your Agent pick moments you’d actually clip. Skip it freely.
- **Eight sounds.** Free to use, even in monetized videos, with no credit needed. Details are in `sounds/LICENSE.md`.

Already pay for editing, sound or music tools? Use them. The pack’s free tools are the floor, not the ceiling.
</details>

## How it works

**From one VOD to a post you approve.**

<p align="center">
  <img src="assets/brand/how-it-works.png" alt="01 Your Agent asks how you want to start: quick, or a few questions first. Then it takes a VOD you own, or have permission to use. 02 Your Agent picks moments by story lines, then cuts two long-forms (a story video that ties them together and a highlights montage) and the Shorts. 03 Edits use your branding: your logos, colors, handles, and any 3D models or graphics you already have and use, plus the eight sounds. 04 You get packaging suggestions. You approve them, then you post." width="100%">
</p>

After the first pass, you look the cuts over — with your Agent if you want — and then you post. Nobody at PBE reviews your videos.

## One clip. Your brand.

**18 looks: 6 PBE looks, plus 12 made by the PBE team. Pick by number.** They give your Agent a real starting point, so it isn’t guessing when you don’t want to decide. Pick one and it carries your channel name, handle and logo. They’re editable, and meant to help, not chain you.

<p align="center">
  <img src="assets/brand/your-look-phones.png" alt="Test Channel in plum and gold beside Slimspen in teal and coral, the same Short in two looks. Your name and look go here." width="720">
</p>

<p align="center">
  <a href="looks/menu.png"><img src="assets/brand/looks-18.png" alt="18 looks, pick by number. Numbers 1 to 6 are PBE looks: House, Neon, Pixel, Luxe, Hazard, Pastel. Numbers 7 to 18 were made by the PBE team: The Wreckage Times, Captain Clunker, Dusty Odometer, Backseat Footage, Rear-End Rovers FC, The Night Desk, Tape Deck TV, Redline Radio, The Case File, The Getaway Grill, Low Tide, sudo drive. Tap the picture to open the full numbered menu." width="100%"></a>
</p>

<details>
<summary>Watch all 18 move (a silent loop)</summary>

<p align="center">
  <img src="looks/loop.gif" alt="A silent loop of the same clip in all 18 looks, one after another, each with its number in the corner." width="300">
</p>

Prefer a video? Open [loop.mp4](looks/loop.mp4). Want the numbered picture? Open [menu.png](looks/menu.png).
</details>

## Loud is not the same as good.

A scream isn’t a story. Your Agent looks for what a stranger would actually want to watch: a moment with a setup and a payoff, or a few small beats that add up on one thread.

<p align="center">
<img src="assets/brand/loud-vs-good.png" alt="Loud: a scream isn't a story. Good: a moment with a setup and a payoff, and a real ending." width="100%">
</p>

<p align="center">
  <img src="assets/brand/loud-vs-good-cards.png" alt="One moment. A single clip with a clear payoff. Or a mini-arc. Two to four short beats on one thread, like “me vs. every NPC today.” Each beat lands its own little payoff. A real ending. Every Short closes on a line or a result, or loops back to the start. It never trails off." width="100%">
</p>

<p align="center">
  <img src="assets/demo/pack-outro.gif" alt="PBE's GTA 6 Skill Pack outro" width="800">
  <br>
  How every Short ends.
</p>

## Two ways to begin

Before it touches your stream, your Agent offers you a choice. It isn’t a gate. If you don’t answer, it starts on the quick path.

<p align="center">
  <img src="assets/brand/two-ways.png" alt="Quick path: No questions. Your Agent uses the pack's built-in picks and looks, made yours with your own name, logo and graphics. Walk-down path: A few questions up front, about 15 minutes of your time. Your Agent uses a bit more usage, and the Shorts come out more like you. On each stream the Agent checks in at three points (the story, the clips and the look), with three options each time. Your branding goes on either way, and you can switch anytime. Started quick? Say "let's do the questions now."" width="100%">
</p>

**The honest part.** Neither path guarantees perfection on the first try. Your Agent shows you the first pass, and you walk it down together. That back-and-forth is part of the craft.


<details>
<summary>Optional: a taste sheet</summary>

Three short questions: a moment you’d clip yourself and a quick why, with any specifics you can point to, another one, and one you’d never post, along with any specifics on why as well. Your answers go in a file called `TASTE.md`, and your Agent uses them to pick moments that feel like yours. Skip it and nothing breaks. Your Agent still picks by story.
</details>

## Set up on your computer

You need Python 3 and ffmpeg 6 or newer. Then, in the pack folder (the folder that contains `requirements.txt`):

<details>
<summary><b>Mac</b></summary>

1. If you use Homebrew: `brew install python ffmpeg`
2. Open Terminal in the pack folder and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
</details>

<details>
<summary><b>Windows</b></summary>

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
</details>

<details>
<summary><b>Linux</b></summary>

```bash
# Debian/Ubuntu example: python3, python3-venv, pip, and ffmpeg 6 or newer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Debian and Ubuntu block a plain `pip install` outside a venv, so the venv step matters.
</details>

The first transcript downloads a speech model of about 500 MB. That is expected.

## Get updates

This GitHub copy is for Agents, and for anyone who’d rather not give an email.

The main download, and the place to get updates, is the free Payhip listing (just an email):<br>[Get the pack on Payhip](https://payhip.com/b/Udzha).

<p align="center">
  <a href="https://payhip.com/b/Udzha"><img src="https://img.shields.io/badge/Download_free_on_Payhip-E0B056?style=for-the-badge" alt="Download free on Payhip" height="40"></a>
</p>

<details>
<summary>License</summary>

Code is MIT. Guides and art are CC BY 4.0. In plain words: the Python scripts in `tools/` are MIT (see [LICENSE](LICENSE)). The guides, skills, templates, looks and pack-made art are CC BY 4.0 (see [docs/CC-BY-4.0.md](docs/CC-BY-4.0.md)). Credit PBE Creative Ventures.

Fonts stay under the SIL Open Font License 1.1 (two are Apache 2.0: Special Elite and Permanent Marker; see `fonts/FONTS-LICENSES.md`). The eight sounds stay under Creative Commons 0 (see `sounds/LICENSE.md`). Demo footage is not included in this license (all rights reserved). The pack's earlier combined license note is kept at [docs/LICENSE-dual-original.md](docs/LICENSE-dual-original.md).
</details>

<details>
<summary>A few important limits</summary>

- Only your footage, or footage you have written permission to cut. The pack does not include footage.
- No leaks, story spoilers, isolated cutscenes, or promotion of cheats, exploits or mods.
- Blur or cover in-game nudity. Mute or replace copyrighted music, including in-game radio.
- PBE is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.
</details>

## Feedback

PBE listens. If you have feedback, ideas or snags, email pbecreativeventures@gmail.com.

Made something you're proud of with this pack? Send it to PBE at pbecreativeventures@gmail.com, and with your OK we may feature it as an example. Already using the pack and want something specific, like more looks or niche clip-finding skills for your Agent? Tell us. If enough people ask, we'll build it.

PBE is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.
