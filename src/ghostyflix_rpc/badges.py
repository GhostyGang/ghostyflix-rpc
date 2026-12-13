"""Playback badge presets.

Discord can only show a small image that is either uploaded to the Discord
application or reachable by URL. The badges are pre-rendered PNGs published in
this repository, so they never depend on a third-party image service.
"""
from __future__ import annotations

# Use an immutable, versioned path. Discord caches external activity art by URL,
# including failed lookups; the previous `main` URL was first requested while
# these files were missing and could remain blank after they were published.
BADGE_ASSET_REVISION = 'dda48b0c12f6d016fa56f942e93ba5e2f96cba2e'
BADGE_BASE_URL = (
    'https://raw.githubusercontent.com/GhostyGang/ghostyflix-rpc/'
    f'{BADGE_ASSET_REVISION}/assets/badges/'
)

BADGE_PRESETS: dict[str, str] = {
    'orange': '#FF7628',
    'amber': '#FFB300',
    'red': '#E5372A',
    'pink': '#FF5C9A',
    'purple': '#9B5CFF',
    'blue': '#4C8DFF',
    'green': '#3DDC84',
    'white': '#F2F2F2',
}
DEFAULT_PRESET = 'orange'


def _rgb(value: str) -> tuple[int, int, int] | None:
    candidate = value.strip().lstrip('#')
    if len(candidate) != 6 or any(char not in '0123456789abcdefABCDEF' for char in candidate):
        return None
    return tuple(int(candidate[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def nearest_preset(color: str) -> str:
    """Map any hex colour to the closest shipped preset name."""
    target = _rgb(color)
    if target is None:
        return DEFAULT_PRESET
    best, best_distance = DEFAULT_PRESET, float('inf')
    for name, hex_value in BADGE_PRESETS.items():
        r, g, b = _rgb(hex_value)  # type: ignore[misc]
        distance = (r - target[0]) ** 2 + (g - target[1]) ** 2 + (b - target[2]) ** 2
        if distance < best_distance:
            best, best_distance = name, distance
    return best


def badge_url(paused: bool, color: str) -> str:
    preset = nearest_preset(color)
    return f'{BADGE_BASE_URL}{"pause" if paused else "play"}-{preset}.png'
