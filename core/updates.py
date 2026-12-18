import json
import threading
import time
import urllib.request

from django.conf import settings

from .version import APP_VERSION, GITHUB_REPO

CHECK_EVERY = 6 * 60 * 60   # check again after 6 hours
RETRY_AFTER = 10 * 60       # if the check failed, try again after 10 minutes

_state = {'checked_at': 0.0, 'latest': None, 'url': None, 'page': None, 'running': False}


def _version_tuple(text):
    """'v1.0.2' -> (1, 0, 2)"""
    parts = []
    for piece in str(text).lstrip('vV').split('.'):
        digits = ''.join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def _pick_installer(assets):
    """Find the installer file attached to the release."""
    exe_files = [a for a in assets if str(a.get('name', '')).lower().endswith('.exe')]
    for asset in exe_files:
        if asset['name'].lower() == 'exammarkersetup.exe':
            return asset.get('browser_download_url')
    return exe_files[0].get('browser_download_url') if exe_files else None


def _fetch_latest():
    ok = False
    try:
        request = urllib.request.Request(
            f'https://api.github.com/repos/{GITHUB_REPO}/releases/latest',
            headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'ExamMarker'},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.loads(response.read())
        _state['latest'] = data.get('tag_name')
        _state['page'] = data.get('html_url')
        # The button downloads the installer directly; fall back to the release page.
        _state['url'] = _pick_installer(data.get('assets', [])) or data.get('html_url')
        ok = True
    except Exception:
        pass  # no internet or GitHub unreachable: stay silent
    finally:
        now = time.time()
        _state['checked_at'] = now if ok else now - (CHECK_EVERY - RETRY_AFTER)
        _state['running'] = False


def get_update():
    """Return info about a newer release, or None. Never blocks the page."""
    if not getattr(settings, 'LOCAL_MODE', False):
        return None

    if not _state['running'] and time.time() - _state['checked_at'] > CHECK_EVERY:
        _state['running'] = True
        threading.Thread(target=_fetch_latest, daemon=True).start()

    latest = _state['latest']
    if latest and _version_tuple(latest) > _version_tuple(APP_VERSION):
        return {
            'version': str(latest).lstrip('vV'),
            'current': APP_VERSION,
            'url': _state['url'],
            'page': _state['page'],
        }
    return None