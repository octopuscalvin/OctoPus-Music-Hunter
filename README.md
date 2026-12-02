# OctoPus Music Hunter

A Windows desktop app for tidying game-music and BEMANI album folders. Point it at an album folder, it reads every track's tags, covers and notes, then hunts fan wikis, Discogs, Apple Music and Spotify for the real credits. Every change is shown cell by cell for review before anything is written. It also has a built-in player with cross-album playlists.

[中文（廣東話）說明](README.zh-HK.md)

## Features

- **Album view**: tags, covers (folder image or embedded), side files such as `.txt` / `.cue` notes, and multi-copy folders (e.g. FLAC + MP3) in one table.
- **Hunt online**, in order of trust:
  1. [RemyWiki](https://remywiki.com) and [SilentBlue](https://silentblue.remywiki.com) via the MediaWiki API: album header (date, catalogue number, label, cover), per-disc tracklists, then each song page for artist / composer / original game.
  2. [BEMANIWiki 2nd](https://bemaniwiki.com): album pages and game song lists for Japanese credits.
  3. [Discogs](https://www.discogs.com) when the wikis aren't conclusive.
  4. A web search that follows RemyWiki / Discogs / VGMdb links.
- **Compare with streaming services**: Apple Music (public iTunes Search API, no login) and Spotify (official Web API with your own free developer keys).
- **Review before write**: candidates are ranked by how well their tracklist fits your files. Differences show as pink cells with the old value struck through. Accept or skip per column, per row, per cell (Shift-click for ranges), then Save with a two-step confirm.
- **File-name fixes**: missing titles and track numbers are filled from file names (`01-Vivid Theory.aiff` → *Vivid Theory*), and ID3v1-truncated titles are completed.
- **Manual Update mode**: spreadsheet-style editing with drag-select, Ctrl+A / C / V, paste from Excel, find & replace, number 1…n, title from file name and undo.
- **Player**: ▶ on any row plays it next; + adds to the playlist. Playlists mix albums (they store paths), can be saved, and import / export `.m3u8`. Shuffle, repeat and Windows media keys are supported. AIFF is converted to WAV on the fly for playback.
- **Library mode** (whole collection, indexed once into SQLite, then refreshed incrementally):
  - **Composer search**: type a composer or any alias (e.g. *dj TAKA*). The app reads the composer's RemyWiki page, collects every alias (Takayuki Ishikawa has 40+: D.J.SETUP, D.J.Amuro, Lion MUSASHI, iconoclasm, …) and their BEMANI song list, then finds every matching file. Each match is rated *Sure* / *Likely* / *Check*. Short aliases such as "TAKA" or "M" only count when the song title also matches.
  - Matches are graded **Sure** (composed it, exact title), **Arrangement** (arranged only), **Likely** (alias in the credit, or a remix of their song) and **Check**.
  - **Boss songs of every series**, from all ~280 RemyWiki version pages plus song trivia: IIDX (EXTRA / ONE MORE EXTRA STAGE), DDR (EXTRA, ENCORE EXTRA, EXTRA EXCLUSIVE), GITADORA / GF & DM (ENCORE, PREMIUM ENCORE), pop'n music (FINAL / HIDDEN FINAL STAGE), REFLEC BEAT and DANCERUSH. For SOUND VOLTEX, jubeat and NOSTALGIA, which have no EXTRA STAGE, the **event final unlocks** that BEMANIWiki's song notes name (「暁光の翼篇」最終解禁曲, LIGHT CHAT, Mission DELTA, …) count as bosses; those notes only cover some events. Filter by series, version and role, and edit the list (add IIDX 1st–6th style, DANCE aROUND or Polaris Chord bosses yourself).
  - **Song series** (DDR MAX, PARANOiA, TRIP MACHINE, Yvya's Constellation of Orion, …) from RemyWiki series boxes and "part of … song series" notes.
  - **Deep check** reads each result's RemyWiki page (40 at a time, cached) and adds a Series column and filter.
  - **Results sheet**: export to Excel (it asks where to save straight away), add to the playlist, or **copy to another drive**. The copy shows a size and free-space check first, can keep one file per song (lossless first), offers three folder layouts, writes a `.m3u8`, and never moves or deletes originals.
- Tag read/write: FLAC, MP3, M4A/AAC, OGG/Opus, APE, WavPack, WAV/AIFF (ID3). WMA is read-only.

## Run

Download or build `OctoPus Music Hunter.exe` and double-click it. No Python needed. It requires the Microsoft Edge WebView2 runtime, which ships with Windows 10/11.

You can also drag a folder onto the window, or pass one on the command line:

```powershell
& ".\OctoPus Music Hunter.exe" "E:\Music\dj TAKA~~milestone"
```

Shortcuts: `Ctrl+O` open, `Ctrl+S` save, `Ctrl+E` Manual Update, `F5` reload, `Space` play/pause, `Ctrl+←/→` previous/next.

### Spotify setup (optional)

Spotify only shares catalogue data with registered apps, and registering one is free:

1. Open the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) → **Create app**. Use any name, set the Redirect URI to `http://127.0.0.1`, and tick **Web API**.
2. Copy the **Client ID** and **Client Secret** into the key button next to **Spotify**.

The keys are stored only in `%LOCALAPPDATA%\OctoPusMusicHunter\settings.json` on your PC.

## Build from source

```powershell
python -m pip install -r requirements.txt
.\build.bat
```

The output is `dist\OctoPus Music Hunter.exe`. To run from source instead: `python octopus_music_hunter.py`. Set `$env:OBH_DEBUG=1` first to get DevTools.

## Project layout

```
octopus_music_hunter.py   window + Python ⇄ JS API
hunter/library.py         folder scan, tags, covers, notes, file-name suggestions
hunter/tags.py            unified tag read/write (mutagen)
hunter/hunt.py            search pipeline, scoring, track matching, proposals
hunter/player.py          local audio server (127.0.0.1 + session token, Range, AIFF→WAV)
hunter/sources/           mediawiki (RemyWiki/SilentBlue), bemaniwiki, discogs, websearch, apple, spotify
ui/                       index.html, app.css, app.js
assets/                   app icon (tools/make_icon.py regenerates it)
```

## Notes

- Web results are cached for 7 days in `%LOCALAPPDATA%\OctoPusMusicHunter\cache`.
- The app sends polite, rate-limited requests and uses only public APIs and pages. Please respect each site's terms.
- Wiki and store data belong to their respective sites and contributors.

## License

[MIT](LICENSE)
