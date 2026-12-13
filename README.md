<p align="center">
  <img src="assets/icon.png" alt="GhostyFlix RPC logo" width="112">
</p>

<h1 align="center">GhostyFlix RPC</h1>

<p align="center"><strong>Jellyfin playback on your Discord profile.</strong></p>

<p align="center">
  <a href="https://github.com/GhostyGang/ghostyflix-rpc/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/GhostyGang/ghostyflix-rpc?color=ff7628"></a>
  <a href="https://github.com/GhostyGang/ghostyflix-rpc/actions/workflows/windows-release.yml"><img alt="Windows release build" src="https://github.com/GhostyGang/ghostyflix-rpc/actions/workflows/windows-release.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-17191E.svg"></a>
</p>

GhostyFlix is a Windows desktop app that reads playback from your Jellyfin account and publishes a Rich Presence through Discord's local desktop connection. Your Jellyfin token and artwork keys stay on your PC.

[Download](https://github.com/GhostyGang/ghostyflix-rpc/releases/latest) · [Quick setup](docs/USER_GUIDE.md) · [Browser companion](docs/BROWSER_COMPANION.md) · [Changelog](CHANGELOG.md)

## Screenshots

The example title below is sample data. GhostyFlix does not send preview data to Discord unless it comes from Jellyfin playback.

![GhostyFlix overview with a sample activity preview](docs/screenshots/overview.png)

![Jellyfin Quick Connect screen](docs/screenshots/connection.png)

## What it does

- Connects to Jellyfin with Quick Connect or an API key.
- Shares movies, episodes, and music with artwork, timestamps, playback state, and progress.
- Shows year, genre, percent watched, time remaining, and optional IMDb or trailer buttons.
- Lets you choose Jellyfin, TMDB, or OMDb poster art, and MusicBrainz/Cover Art Archive album art.
- Previews the activity in the app and lets you filter media types and libraries.
- Connects to the classic Discord desktop client and Discord Phoenix over local Rich Presence IPC.
- Checks GitHub Releases for verified in-app updates.

Discord controls the final activity card layout and who can see it. Activity sharing must be enabled in Discord's activity settings.

## Get started

1. Download and open the latest Windows build from [Releases](https://github.com/GhostyGang/ghostyflix-rpc/releases/latest).
2. Enter your Jellyfin server address, such as `http://192.168.1.20:8096`. Leave off `/web`.
3. Select **Get a Quick Connect code**.
4. On a device already signed into Jellyfin, open the user menu, choose **Quick Connect**, enter the code, and approve it.
5. Leave GhostyFlix and Discord desktop open, then play something in Jellyfin.

Quick Connect needs to be enabled on the server. If it is unavailable, create a key under Jellyfin **Dashboard → API Keys** and use the API key sign-in option. See the [full setup and troubleshooting guide](docs/USER_GUIDE.md).

## Optional browser companion

The extension can share which Jellyfin Web area is open and show selected movie or episode details while playback is idle. It is an **early, optional feature**; Jellyfin pages and browser extension rules can change, so detection may vary. Playback always takes priority.

The companion is included as separate browser packages in the latest release. Install it manually and grant access only to your Jellyfin site. Chrome, Brave, and Opera use an unpacked extension; Firefox's package is unsigned and temporary unless Mozilla signs it. Read the [browser companion guide](docs/BROWSER_COMPANION.md) before installing.

The extension reads only the Jellyfin site you approve. It sends an item ID to the desktop app over a local connection; the app looks up details using its existing Jellyfin login. It does not read browsing history, and the Jellyfin token never leaves GhostyFlix.

## Artwork setup

Jellyfin artwork works without an extra key. TMDB and OMDb keys are optional. For OMDb, enter the key or a full API request URL, such as `https://www.omdbapi.com/?i=tt3896198&apikey=YOUR_KEY`. Album art from MusicBrainz and Cover Art Archive does not need a key.

- [TMDB API settings](https://www.themoviedb.org/settings/api)
- [OMDb API key page](https://www.omdbapi.com/apikey.aspx)

GhostyFlix includes TMDB's approved logo and attribution. This product uses the TMDB API but is not endorsed or certified by TMDB. See [TMDB attribution requirements](https://www.themoviedb.org/about/logos-attribution).

## Updates and releases

The in-app updater checks stable GitHub Releases, verifies the Windows executable's SHA-256, and stages an update for restart. Optional browser companion packages are listed as separate assets and are never installed by the app updater.

## Privacy

- Settings are stored in `%APPDATA%\GhostyFlix RPC\ghostyflix_rpc.ini`. The file contains the Jellyfin address and saved session token; it is plain text.
- Playback details go from Jellyfin to the local Discord desktop client. Discord's privacy settings determine visibility.
- Logs can contain connection details. Redact them before sharing.
- Discord must be able to reach the selected poster URL. Private network artwork may appear in the local preview but fail to load on Discord.

## Build from source

On Windows with Python 3.12 or newer:

```powershell
uv sync --locked --extra gui --no-dev
uv run pyinstaller --noconfirm main.spec
```

Run the app from source with `uv run python -m ghostyflix_rpc`. The executable is written to `dist/GhostyFlix RPC.exe`.

Bug reports and focused contributions are welcome. Remove server addresses, usernames, tokens, Quick Connect codes, and API keys from logs or screenshots before posting. See [CONTRIBUTING.md](CONTRIBUTING.md).
