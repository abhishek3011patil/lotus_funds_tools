"""Open the local studio in a dedicated Windows desktop window."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
URL = 'http://127.0.0.1:8765/'


def wait_for_studio(timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urlopen(URL + 'api/health', timeout=2) as response:
                if json.load(response).get('app') == 'tarkash-video-studio':
                    return
        except (OSError, ValueError):
            time.sleep(.25)
    raise RuntimeError('Video Studio did not start. Run Install.cmd or check logs/launch-*-error.log.')


def open_edge_app():
    """Keep the desktop launch usable if WebView2 is missing on a PC."""
    locations = [
        shutil.which('msedge'),
        Path(os.environ.get('PROGRAMFILES(X86)', '')) / 'Microsoft/Edge/Application/msedge.exe',
        Path(os.environ.get('PROGRAMFILES', '')) / 'Microsoft/Edge/Application/msedge.exe',
        Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft/Edge/Application/msedge.exe',
    ]
    edge = next((str(path) for path in locations if path and Path(path).is_file()), None)
    if not edge:
        raise RuntimeError('Microsoft Edge or WebView2 is needed for the desktop window.')
    subprocess.Popen([edge, '--app=' + URL, '--new-window',
                      '--user-data-dir=' + str(ROOT / '.runtime' / 'edge-app')],
                     creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def main():
    wait_for_studio()
    import webview
    icon = ROOT / 'assets' / 'tarkash-studio.ico'
    try:
        webview.create_window('Tarkash Video Studio', URL, width=1440, height=900,
                              min_size=(980, 640), background_color='#172b3a')
        webview.start(gui='edgechromium', private_mode=False,
                      storage_path=str(ROOT / '.runtime' / 'webview'),
                      icon=str(icon) if icon.is_file() else None)
    except Exception as error:
        print(f'Desktop WebView unavailable: {error}', file=sys.stderr)
        open_edge_app()


if __name__ == '__main__':
    main()
