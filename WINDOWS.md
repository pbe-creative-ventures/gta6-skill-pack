# Short setup for Windows

This is a short setup guide for the PBE GTA 6 Skill Pack. Keep Windows security on, including Smart App Control. You should not need to turn it off, and this pack never asks you to.

The pack’s tools are Python scripts plus ffmpeg. The release was tested on Linux. These steps are the standard way to install the same tools on Windows. If something on your PC is blocked, don’t turn security off — email pbecreativeventures@gmail.com.

You still need an Agent that can run commands on your computer, not only in a browser tab.

## 1. Install Python and ffmpeg

1. Install Python 3 from the official site, [python.org/downloads](https://www.python.org/downloads/). In the installer, tick **Add python.exe to PATH**.
2. Open Terminal or PowerShell and install ffmpeg:

```powershell
winget install Gyan.FFmpeg
```

Close and reopen the terminal after both installs, then check:

```powershell
py --version
ffmpeg -version
```

You want Python 3, and ffmpeg 6 or newer.

## 2. Install the pack’s Python tools

In the pack folder (the folder that contains `requirements.txt`):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

The first time your Agent transcribes a stream, it downloads a speech model of about 500 MB. That is expected.

## 3. If Windows blocks a file

Don’t turn Smart App Control off. A reliable option is Windows Subsystem for Linux (WSL), a free Microsoft feature that runs a small Linux environment on your PC:

1. Right-click **Start**, open **Terminal (Admin)**, and run `wsl --install -d Ubuntu`. Restart if it asks.
2. In the Ubuntu window, run `sudo apt update` and `sudo apt install -y python3 python3-venv python3-pip ffmpeg`.
3. Open the pack folder from Ubuntu (you can type `explorer.exe .` to see it in File Explorer) and use the same venv steps as in the pack README, with `python3` instead of `py`.

## 4. Hand it to your Agent

Once the tools are in, give your Agent this message (or tell it the pack is already in this folder and to follow the README):

> Install the PBE GTA 6 skill pack from https://github.com/pbe-creative-ventures/gta6-skill-pack and follow its README.

Nothing gets posted until you approve the files and the text.
