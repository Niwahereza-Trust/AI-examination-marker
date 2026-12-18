import os
import secrets
import socket
import sys
import threading
import traceback
import webbrowser
from pathlib import Path

SETTINGS_TEMPLATE = """# Exam Marker settings. Edit with Notepad, save, then restart the app.
# AI_PROVIDER: demo (fake results) or claude (real marking)
AI_PROVIDER=demo
# Your Anthropic API key, needed when AI_PROVIDER=claude
ANTHROPIC_API_KEY=
"""


def data_dir():
    base = os.environ.get('LOCALAPPDATA') or str(Path.home())
    folder = Path(base) / 'ExamMarker'
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def load_settings_file(path):
    """Copy KEY=value lines from settings.env into the environment."""
    if not path.exists():
        path.write_text(SETTINGS_TEMPLATE, encoding='utf-8')
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ[key.strip()] = value


def get_secret_key(folder):
    key_file = folder / 'secret.key'
    if not key_file.exists():
        key_file.write_text(secrets.token_urlsafe(64), encoding='utf-8')
    return key_file.read_text(encoding='utf-8').strip()


def free_port(start=8000, end=8100):
    for port in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('127.0.0.1', port)) != 0:
                return port
    raise RuntimeError('No free port found between 8000 and 8100.')


def main():
    folder = data_dir()

    os.environ['EXAM_MARKER_LOCAL'] = '1'
    os.environ['EXAM_MARKER_DATA'] = str(folder)
    os.environ['DEBUG'] = 'False'
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    os.environ['SECRET_KEY'] = get_secret_key(folder)
    load_settings_file(folder / 'settings.env')

    import django
    django.setup()

    from django.core.management import call_command
    call_command('migrate', interactive=False, verbosity=0)

    from config.wsgi import application
    from waitress import serve

    port = free_port()
    url = f'http://127.0.0.1:{port}/'

    print('=' * 52)
    print('  Exam Marker is running')
    print(f'  Address:  {url}')
    print(f'  Settings: {folder / "settings.env"}')
    print('  Close this window to quit.')
    print('=' * 52)

    threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    serve(application, host='127.0.0.1', port=port, threads=4, channel_timeout=300)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        input('\nSomething went wrong. Press Enter to close this window...')
        sys.exit(1)