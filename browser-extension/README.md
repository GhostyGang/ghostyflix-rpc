# GhostyFlix RPC Browser Companion

This optional extension reports the current Jellyfin Web section to GhostyFlix on the same PC. On a details page, it also sends the selected Jellyfin item ID so GhostyFlix can retrieve the item's title, year, genres, and cover using its existing Jellyfin connection. Playback takes priority. Supported sections include Home, Movies, Shows, Music, Search, Playlists, and Collections/Box Sets.

The extension does not read browser history or contact a cloud service. The item ID travels only to the local GhostyFlix app; the Jellyfin token stays inside the app and is never sent to the extension. In the extension settings, the local connection indicator confirms whether GhostyFlix is open and reachable.

## Chrome, Brave, and Opera GX

1. Open the browser’s extension manager: `chrome://extensions`, `brave://extensions`, or `opera://extensions`.
2. Turn on **Developer mode**.
3. Choose **Load unpacked** and select this `Browser Activity Extension` folder.
4. Open the extension’s options, enter the Jellyfin Web address, and approve access to that site.
5. Keep GhostyFlix open and connected to the same Jellyfin server, then refresh the Jellyfin tab.

## Firefox

The source manifest targets Chromium. To package Firefox files from a source checkout, run `browser-extension/package.ps1` and extract the generated `GhostyFlix-Browser-Companion-<version>-Firefox.zip`. Users of a release should download the prebuilt Firefox ZIP from GitHub Releases instead. Open `about:debugging#/runtime/this-firefox`, choose **Load Temporary Add-on**, and select the extracted folder’s `manifest.json`. Open the extension’s options and connect the Jellyfin Web address. A temporary add-on is removed when Firefox closes.

For a persistent Firefox install, the add-on must be signed by Mozilla. The Firefox package generated above includes an add-on ID and can be submitted to [addons.mozilla.org](https://addons.mozilla.org/developers/) for signing. A signed XPI can then be offered as an install link; Firefox will still ask the user to confirm.

## Why there is no silent one-click install

Browsers deliberately require approval before adding extensions. For Chrome and Brave, a Chrome Web Store listing gives users a direct install page; Opera can use an Opera Add-ons listing; Firefox can use a signed AMO listing or signed XPI. Until those listings are approved, loading the local folder is a short manual step. GhostyFlix can open this guide and the extension folder from Settings.

The extension follows Jellyfin’s hash routes and rendered detail heading, including pages where the title appears after the route changes. It sends a small heartbeat over the app’s loopback-only bridge; GhostyFlix checks the selected item against the Jellyfin account already connected in the app and gets its metadata and artwork itself. The Jellyfin token never leaves the app. Activity expires automatically when the browser stops sending updates.

The bridge is loopback-only and accepts activity from browser-extension origins. It validates the Jellyfin origin against the server configured in GhostyFlix. The extension and app can be updated independently: the app still accepts the previous companion payload while the companion is upgraded.
