# GhostyFlix RPC 2.0.17

This release refreshes the desktop layout, repairs Discord Phoenix connectivity, and includes the optional browser companion as separate downloads.

## Changes

- Reorganizes the app into a sidebar with dedicated Overview, Connection, Artwork & details, and Preferences pages.
- Shows Jellyfin sign-in and Discord Rich Presence connection status separately.
- Fixes Windows named-pipe discovery. Discord's pipe is not a normal filesystem path, so GhostyFlix now attempts the RPC handshake directly. This supports both the classic desktop client and Phoenix.
- Keeps Quick Connect code requests responsive while Jellyfin playback polling continues; temporary approval-check failures retry without replacing the displayed code.
- Adds browser companion 0.3.0 for Chromium/Opera and Firefox. The extension is optional, installed separately, and does not read browser history.
- Refreshes the setup guide, privacy notes, project overview, and screenshots.

## Install

Download `GhostyFlix.RPC.exe` for the desktop app. Optional companion packages are listed separately: use the standard ZIP for Chrome, Brave, and Opera, or the Firefox package for temporary installation. The unsigned XPI is provided for Mozilla signing workflows.

The browser companion is an early feature. Its support for Jellyfin Web pages can vary by Jellyfin and browser version. It is not installed by the in-app updater.

`SHA256SUMS.txt` lists integrity hashes for the release files. See the [user guide](https://github.com/GhostyGang/ghostyflix-rpc/blob/main/docs/USER_GUIDE.md) and [browser companion guide](https://github.com/GhostyGang/ghostyflix-rpc/blob/main/docs/BROWSER_COMPANION.md) for setup.
