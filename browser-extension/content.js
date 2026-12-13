(() => {
  const KEY = '__ghostyflixBrowserActivity';
  if (window[KEY]) return;
  window[KEY] = true;

  const ITEM_ID = /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i;

  function routeParts() {
    // Jellyfin Web is an SPA. Depending on its version, routes live in a hash
    // (#!/details?id=…) or in the regular path/query string.
    const source = location.hash.replace(/^#?!?/, '') || `${location.pathname}${location.search}`;
    const [route = '', query = ''] = source.split('?');
    return { route: route.toLowerCase(), params: new URLSearchParams(query) };
  }

  function classify() {
    const { route, params } = routeParts();
    const routeName = route.split('/').pop() || '';
    const page = `${routeName} ${params.get('tab') || ''} ${params.get('collectionType') || ''}`.toLowerCase();
    const itemId = params.get('id') || params.get('itemId') || '';

    if (/^(details|item)(?:\.html)?$/.test(routeName) && ITEM_ID.test(itemId)) return 'details';
    if (/search/.test(page)) return 'search';
    if (/playlist/.test(page)) return 'playlists';
    if (/collection|boxset/.test(page)) return 'collections';
    if (/music|album|artist|audio/.test(page)) return 'music';
    if (/movie/.test(page)) return 'movies';
    if (/tv|series|show|episode/.test(page)) return 'shows';
    if (/home|index|main/.test(page) || !routeName) return 'home';
    return 'home';
  }

  function selectedItemId() {
    const { params } = routeParts();
    const value = params.get('id') || params.get('itemId') || '';
    return ITEM_ID.test(value) ? value : '';
  }

  function visibleTitle() {
    // Prefer Jellyfin's rendered detail heading; document.title is often just
    // "Jellyfin" until a lazy-loaded detail view finishes rendering.
    const candidates = [
      document.querySelector('.detailPagePrimaryContainer h1'),
      document.querySelector('.itemName'),
      document.querySelector('[data-testid="item-title"]'),
      document.querySelector('main h1'),
      document.querySelector('h1'),
    ];
    for (const node of candidates) {
      const title = node?.textContent?.replace(/\s+/g, ' ').trim();
      if (title && !/^jellyfin$/i.test(title)) return title.slice(0, 100);
    }
    const title = (document.title || '').replace(/\s*[-|·]\s*jellyfin.*$/i, '').trim();
    return title && !/^jellyfin$/i.test(title) ? title.slice(0, 100) : '';
  }

  let lastPayload = '';
  let lastSentAt = 0;
  let mutationTimer = 0;
  function report() {
    if (document.visibilityState !== 'visible') {
      send({ page: 'idle', title: '', itemId: '' });
      return;
    }
    const page = classify();
    const itemId = page === 'details' ? selectedItemId() : '';
    const title = page === 'details' || page === 'playlists' || page === 'collections'
      ? visibleTitle() : '';
    send({ page, title, itemId });
  }

  function send({ page, title, itemId }) {
    const payload = { page, title, itemId, server: location.origin, href: location.href };
    const serialized = JSON.stringify(payload);
    // Keep a heartbeat for the desktop app's lease, but send route/title changes
    // immediately so a SPA navigation never waits for the next polling tick.
    if (serialized === lastPayload && Date.now() - lastSentAt < 3000) return;
    lastPayload = serialized;
    lastSentAt = Date.now();
    chrome.runtime.sendMessage({ type: 'jellyfin-activity', ...payload }).catch(() => {});
  }

  report();
  setInterval(report, 1200);
  window.addEventListener('hashchange', report);
  window.addEventListener('popstate', report);
  document.addEventListener('visibilitychange', report);
  window.addEventListener('pageshow', report);
  const observer = new MutationObserver(() => {
    clearTimeout(mutationTimer);
    mutationTimer = setTimeout(report, 180);
  });
  observer.observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  window.addEventListener('pagehide', () => send({ page: 'idle', title: '', itemId: '' }));
})();
