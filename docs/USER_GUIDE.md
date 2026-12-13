# GhostyFlix RPC 4.0 · Setup and user guide

## Requirements

- Windows 10 or 11.
- A Jellyfin server reachable from this PC.
- Discord desktop open on the same PC, with activity sharing enabled in Discord's privacy settings.

## Connect to Jellyfin

1. Open **Connect** in GhostyFlix.
2. Enter your Jellyfin server's base address, for example `http://192.168.1.20:8096`. Do not add `/web` or a page hash.
3. Choose **Get a Quick Connect code**.
4. On a device already signed in to Jellyfin, open your user menu → **Quick Connect**, enter the displayed code, and approve it.

Keep GhostyFlix and Discord desktop running, then play media using the connected Jellyfin account. GhostyFlix polls Jellyfin for playback; the **Settings** page lets you adjust the playback check interval and seek sensitivity.

Quick Connect must be enabled on the server. If the code request fails, ask the server administrator to check Jellyfin's **Dashboard → General → Enable Quick Connect** setting and the reverse-proxy route. The in-app error message includes the server response when available.

### Connect with an API key

If Quick Connect is unavailable, switch the Connect method to **API key**. Enter your server address, Jellyfin username, and a key created under **Dashboard → API Keys**, then select **Connect with API key**. Use this only on a trusted PC. GhostyFlix saves the Jellyfin session locally so it can reconnect after a restart.

GhostyFlix 4.0 uses the same `%APPDATA%\GhostyFlix RPC\ghostyflix_rpc.ini` settings file as previous Windows releases. Existing sign-in details and preferences are reused; the app may ask you to reconnect if Jellyfin has expired the saved session.

## Choose what appears in Discord

Use **Activity** to enable or hide movies, shows, music, paused playback, progress text, and the optional IMDb/trailer buttons. Choose the server-name display and badge color there as well. Discord's activity privacy setting still decides who can see your status.

Use **Libraries** to include or exclude Jellyfin libraries. The live preview in **Now Playing** shows the layout GhostyFlix sends. Discord controls its own final card design, image rendering, and progress bar, so the preview may not match every Discord client exactly.

When Jellyfin provides a duration, GhostyFlix sends start/end timestamps for Discord's timer. Optional activity text can add percent watched and time remaining. Link buttons are available for supported movie and episode activities; Discord hides buttons from the account viewing its own activity.

## Artwork

In **Artwork**, choose Jellyfin, TMDB, or OMDb for movie and show posters. Jellyfin art needs no extra key. TMDB and OMDb keys are optional; OMDb accepts either a key or the full request URL from its account page. MusicBrainz and Cover Art Archive provide album covers without an API key.

Discord uses a square art tile, so portrait covers may be cropped even when the in-app preview shows the whole poster. **Fit full cover on Discord** is optional and off by default. When enabled, public artwork is padded into a square through wsrv.nl. That service receives the original artwork URL; Discord receives the transformed image URL. URLs with local/private IPs or likely credentials are not sent through the transform. Keep this option off if you do not want the source image URL shared with wsrv.nl.

The play/pause badge can be hidden or set to a different color. Discord may cache artwork for a short time; restarting Discord can help after changing the badge or image.

## Optional browser companion

The browser extension can show the Jellyfin Web section you have open and, on supported detail pages, the selected movie or episode. It is early and optional, so page detection may vary. Playback always takes priority.

Download the Chromium or Firefox package from the release page and follow [Browser companion setup](BROWSER_COMPANION.md). The extension sends a Jellyfin item ID only to GhostyFlix on this PC. The app fetches the title and artwork using its existing Jellyfin connection; the token stays in the app. The companion does not read browsing history.

## Settings, logs, and updates

- **Close to tray** keeps the activity running when the window is closed. Use the tray menu's **Exit** command to stop GhostyFlix completely.
- **Start minimized** and **Open when Windows starts** control startup behavior.
- **Check for updates automatically** checks the stable GitHub release channel. **Check now** is also available in Settings.
- The updater verifies the executable's SHA-256 before installation. **Install & restart** stages the update, closes GhostyFlix, replaces the app, and reopens it.
- **Open settings folder** opens `%APPDATA%\GhostyFlix RPC\`. The INI file contains your Jellyfin token and any artwork keys as plain text. Do not post it publicly.
- **Open activity log** opens the local diagnostic log. Redact server addresses, usernames, tokens, Quick Connect codes, and API keys before sharing it.

## Troubleshooting

### Discord shows no activity

1. Keep Discord desktop open on the same PC; a browser tab alone is not enough.
2. Check Discord's activity privacy settings and ensure activity sharing is enabled.
3. Confirm GhostyFlix is connected to the same Jellyfin account playing the media.
4. Check that the media type is enabled and the library is not excluded.
5. Reconnect Jellyfin if the saved session has expired.

### Activity appears, but the poster or badge does not

Discord has to fetch the poster itself. A private server address may work in GhostyFlix's local preview but be unreachable to Discord. Try a public artwork provider, check the selected poster source, or test the optional full-cover setting with a public image URL. Discord may cache an old badge; restart Discord and allow its activity to refresh.

### Browser activity does not appear

Make sure the extension's options page says the local app is reachable, the configured Jellyfin address matches the app, and the Jellyfin Web tab has been refreshed. Grant the extension access to the correct server origin. This companion is early and its detail detection can change with Jellyfin Web updates.

## More help

Report problems at [GitHub Issues](https://github.com/GhostyGang/ghostyflix-rpc/issues). Include the app version and a short description; redact private server details and credentials from any logs or screenshots.
