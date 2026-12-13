const BRIDGE_URL = 'http://127.0.0.1:47861/v1/activity';
const HEALTH_URL = 'http://127.0.0.1:47861/v1/health';
const SCRIPT_ID = 'ghostyflix-jellyfin-page-monitor';

async function setBridgeState(connected, detail = '') {
  await chrome.storage.local.set({ bridgeConnected: connected, bridgeDetail: detail, bridgeCheckedAt: Date.now() });
}

async function checkBridge() {
  try {
    const response = await fetch(HEALTH_URL, { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const health = await response.json();
    if (health?.ok !== true || health?.protocol !== 2) throw new Error('Unsupported local bridge version');
    await setBridgeState(true, 'GhostyFlix RPC is open on this PC.');
    return true;
  } catch (error) {
    await setBridgeState(false, 'Open GhostyFlix RPC and connect it to Jellyfin.');
    return false;
  }
}

async function registerForOrigin(origin) {
  try { await chrome.scripting.unregisterContentScripts({ ids: [SCRIPT_ID] }); } catch (_) {}
  if (!origin) return;
  await chrome.scripting.registerContentScripts([{
    id: SCRIPT_ID,
    matches: [`${origin}/*`],
    js: ['content.js'],
    runAt: 'document_idle',
    allFrames: false,
    persistAcrossSessions: true
  }]);
}

chrome.runtime.onInstalled.addListener(async () => {
  const { jellyfinOrigin } = await chrome.storage.local.get('jellyfinOrigin');
  if (jellyfinOrigin) await registerForOrigin(jellyfinOrigin);
  checkBridge();
});

chrome.alarms?.create('ghostyflix-bridge-health', { periodInMinutes: 1 });
chrome.alarms?.onAlarm.addListener((alarm) => {
  if (alarm.name === 'ghostyflix-bridge-health') checkBridge();
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type === 'configure-origin') {
    registerForOrigin(message.origin).then(() => sendResponse({ ok: true }))
      .catch(error => sendResponse({ ok: false, error: String(error) }));
    return true;
  }
  if (message?.type === 'jellyfin-activity') {
    let origin = '';
    try { origin = sender.url ? new URL(sender.url).origin : ''; } catch (_) { return; }
    chrome.storage.local.get('jellyfinOrigin').then(({ jellyfinOrigin }) => {
      const isIdle = message.page === 'idle';
      if ((!sender.tab?.active && !isIdle) || !jellyfinOrigin || origin !== jellyfinOrigin || message.server !== origin) return;
      return fetch(BRIDGE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain;charset=UTF-8' },
        body: JSON.stringify({
          protocol: 2,
          page: message.page,
          title: message.title,
          item_id: message.itemId,
          server: origin,
          observed_at: Date.now()
        }),
        cache: 'no-store'
      }).then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return setBridgeState(true, 'GhostyFlix is receiving Jellyfin page activity.');
      }).catch(() => setBridgeState(false, 'Could not send activity to GhostyFlix. Check that the app is open.'));
    }).catch(() => {});
  }
});
