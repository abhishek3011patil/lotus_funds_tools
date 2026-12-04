"""Install the pinned, CPU-only Indian English ONNX speech model."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / '.runtime' / 'voices' / 'indic-tiny-english'
REPO = 'sulabhkatiyar/indic-tiny-tts-english'
REVISION = 'bc79a9779ec01a1679e9245cf59296a4630dfcdd'
API = f'https://huggingface.co/api/models/{REPO}/tree/{REVISION}?recursive=true'
BASE = f'https://huggingface.co/{REPO}/resolve/{REVISION}/'
MODEL_FILES = ('config.json', 'onnx/onnx_manifest.json', 'onnx/text_encoder.onnx',
               'onnx/flow_decoder.onnx', 'onnx/vocoder.onnx')


class HTTPSOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        if urllib.parse.urlsplit(new_url).scheme != 'https':
            raise RuntimeError('Voice download redirected outside HTTPS.')
        return super().redirect_request(request, response, code, message, headers, new_url)


def wanted(path):
    return (path in MODEL_FILES or path in ('LICENSE.md', 'indic_tiny_tts/__init__.py',
                                            'indic_tiny_tts/constants.py',
                                            'indic_tiny_tts/export/__init__.py',
                                            'indic_tiny_tts/export/onnx_infer.py') or
            path.startswith(('indic_tiny_tts/frontend/', 'indic_tiny_tts/textnorm/')))


def inventory():
    opener = urllib.request.build_opener(HTTPSOnly())
    with opener.open(API, timeout=60) as response:
        entries = json.load(response)
    files = {entry['path']: entry for entry in entries
             if entry.get('type') == 'file' and wanted(entry['path'])}
    if any(path not in files for path in MODEL_FILES):
        raise RuntimeError('The pinned Indian voice model is incomplete.')
    return files


def valid(path, entry):
    if not path.is_file() or path.stat().st_size != entry['size']:
        return False
    expected = (entry.get('lfs') or {}).get('oid')
    if expected:
        sha = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                sha.update(block)
        return sha.hexdigest() == expected
    return True


def install():
    files = inventory()
    opener = urllib.request.build_opener(HTTPSOnly())
    for name, entry in files.items():
        destination = MODEL_DIR / name
        if valid(destination, entry):
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        print(f'Installing Indian voice: {name}', flush=True)
        temporary = None
        try:
            request = urllib.request.Request(BASE + urllib.parse.quote(name),
                                             headers={'User-Agent': 'Tarkash-Video-Studio/1.0'})
            with opener.open(request, timeout=120) as response, tempfile.NamedTemporaryFile(
                    dir=destination.parent, suffix='.part', delete=False) as output:
                temporary = Path(output.name)
                for block in iter(lambda: response.read(1024 * 1024), b''):
                    output.write(block)
            if not valid(temporary, entry):
                raise RuntimeError(f'Indian voice file failed integrity check: {name}')
            os.replace(temporary, destination)
            temporary = None
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
    (MODEL_DIR / 'source.json').write_text(json.dumps({'repo': REPO, 'revision': REVISION}, indent=2), encoding='utf-8')
    print('Indian English female and male voices are ready.', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        if args.check:
            files = inventory()
            missing = [name for name, entry in files.items() if not valid(MODEL_DIR / name, entry)]
            if missing:
                raise RuntimeError('Missing Indian voice files: ' + ', '.join(missing[:5]))
            print('Indian English voice files verified.')
        else:
            install()
        return 0
    except Exception as error:
        print('Indian English voice setup failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
