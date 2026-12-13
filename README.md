<p align="center">
  <img src="assets/icon.png" alt="GhostyFlix RPC" width="112">
</p>

<h1 align="center">GhostyFlix RPC</h1>

<p align="center"><strong>Your Jellyfin session, on your Discord profile.</strong></p>

<p align="center">
  <a href="https://github.com/GhostyGang/ghostyflix-rpc/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/GhostyGang/ghostyflix-rpc?color=ff7628"></a>
  <a href="https://github.com/GhostyGang/ghostyflix-rpc/actions/workflows/windows-release.yml"><img alt="Windows release" src="https://github.com/GhostyGang/ghostyflix-rpc/actions/workflows/windows-release.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-17191E.svg"></a>
</p>

GhostyFlix RPC is a Windows desktop client that reads your Jellyfin playback and shares it as Discord Rich Presence. Connect once, choose what to show, and keep GhostyFlix and Discord desktop open while you watch or listen.

[Download GhostyFlix](https://github.com/GhostyGang/ghostyflix-rpc/releases/latest) · [Setup guide](docs/USER_GUIDE.md) · [Browser companion](docs/BROWSER_COMPANION.md) · [Changelog](CHANGELOG.md)

## A look inside

![GhostyFlix artwork settings, including poster sources and the optional full-cover setting](assets/screenshots/artwork-settings.png)

![GhostyFlix performance, tray, startup, and update settings](assets/screenshots/app-settings.png)

## What it can show

- Movies, TV episodes, music, and optional Jellyfin Web browsing activity.
- Artwork, year, a chosen number of genres, playback state, progress, and time remaining.
- Optional IMDb and trailer buttons on supported movie and episode activities.
- A live activity preview, library filters, and customizable play/pause badges.
- Poster choices from Jellyfin, TMDB, or OMDb; MusicBrainz and Cover Art Archive album art.
- Stable GitHub release checks and SHA-256 verified in-app updates.

Discord chooses the final card layout, image crop, and who can see the activity. The app cannot force Discord to display an image or progress bar if Discord or the image host declines it.

## Get started

1. Download the latest Windows executable from [Releases](https://github.com/GhostyGang/ghostyflix-rpc/releases/latest) and open it.
2. In **Connect**, enter the Jellyfin server's base address, such as `http://192.168.1.20:8096`. Leave off `/web`.
3. Select **Get a Quick Connect code**. On a device already signed into Jellyfin, open your user menu → **Quick Connect**, enter the code, and approve.
4. Keep GhostyFlix and Discord desktop open, then play something in Jellyfin.

Quick Connect must be enabled by the server administrator. If it is unavailable, connect with an API key from Jellyfin **Dashboard → API Keys**. The [setup guide](docs/USER_GUIDE.md) covers libraries, Discord settings, artwork, updates, and troubleshooting.

## Artwork and the full-cover option

Jellyfin artwork works without an extra key. TMDB and OMDb are optional poster providers; MusicBrainz/Cover Art Archive album art does not need a key. For OMDb, the app accepts a key or a full request URL such as `https://www.omdbapi.com/?i=tt3896198&apikey=YOUR_KEY`.

Discord renders activity art in a square tile, which can crop portrait posters. The app preview fits the whole cover. If you also want Discord to show the whole portrait, enable **Fit full cover on Discord** under **Artwork**. This is off by default: the option uses [wsrv.nl](https://wsrv.nl/docs/) to pad a public image into a square, so wsrv.nl receives the source artwork URL and Discord receives the transformed URL. Private or credential-bearing URLs are left unmodified. If you prefer not to send the image URL to that service, leave the setting off.

## Optional browser companion

The separate extension can share the active Jellyfin Web section and selected movie or episode details when playback is idle. It is an early, optional feature; detection can vary with Jellyfin Web and browser changes. Playback takes priority. The extension does not read browser history or receive your Jellyfin token. See the [companion guide](docs/BROWSER_COMPANION.md) before installing.

## Privacy and local data

- Your Jellyfin sign-in and preferences stay on this PC in `%APPDATA%\GhostyFlix RPC\ghostyflix_rpc.ini`. The file is plain text; protect it like a password.
- Playback goes from Jellyfin to Discord's local desktop connection. Discord's privacy settings control visibility.
- The optional cover-fit service receives a public image URL only when its setting is enabled.
- The browser companion sends a Jellyfin item ID over a loopback-only connection; the app looks up details with its own Jellyfin session.
- Logs can contain server or account details. Redact them before sharing.

## Build from source

Windows, Python 3.12+, and [uv](https://docs.astral.sh/uv/) are required.

```powershell
uv sync --locked --extra gui --extra build --extra test
uv run pytest -q tests
uv run pyinstaller --noconfirm main.spec
```

The executable is written to `dist\GhostyFlix RPC.exe`. See [CONTRIBUTING.md](CONTRIBUTING.md) for project conventions. Bug reports are welcome; remove server addresses, usernames, tokens, Quick Connect codes, and API keys from logs or screenshots before posting.

## Acknowledgements

GhostyFlix RPC preserves the upstream MIT notice for code used in its early versions. See [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) and [LICENSE](LICENSE).
