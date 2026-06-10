# VideoGrabber

A simple Windows desktop app: **paste a video link, pick a quality, hit Download.**

Works with YouTube, Twitter/X, Instagram, TikTok, Facebook, Vimeo, Reddit,
Twitch clips and ~1800 other sites, powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Features

- 🔗 Paste any video URL — one click from the clipboard
- 🎚️ Quality selection: Best / 1080p / 720p / 480p / Audio-only (MP3)
- 📊 Live progress bar with download speed and ETA
- 📁 Choose where files are saved (defaults to `Downloads\VideoGrabber`)
- 🌙 Clean dark UI, no console window

## Setup

1. Install [Python 3.12+](https://www.python.org/downloads/) (check *"Add to PATH"* during install)
2. Run `setup.bat` once — it installs the yt-dlp engine and downloads ffmpeg
3. Start the app with `VideoGrabber.bat`

## If downloads stop working

Video sites change their players all the time. Run `setup.bat` again — it
updates yt-dlp to the latest version, which usually fixes it.

## Note

Only download videos you have the right to save: your own content,
public-domain / Creative-Commons material, or where the site permits it.
