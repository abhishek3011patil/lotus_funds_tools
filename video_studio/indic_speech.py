"""Offline Indian English narration from the pinned Indic Tiny TTS ONNX model."""

import importlib.util
import os
import sys
import threading
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / '.runtime' / 'voices' / 'indic-tiny-english'
CACHE_VERSION = 'indic-tiny-english-bc79a977-v1'
VOICE_NAMES = {'female': 'Indian English · female (Indic Tiny)',
               'male': 'Indian English · male (Indic Tiny)'}
_lock = threading.RLock()
_model = None


def status():
    ready = (MODEL.joinpath('config.json').is_file() and
             all(MODEL.joinpath('onnx', name + '.onnx').is_file()
                 for name in ('text_encoder', 'flow_decoder', 'vocoder')) and
             MODEL.joinpath('indic_tiny_tts', 'export', 'onnx_infer.py').is_file() and
             importlib.util.find_spec('onnxruntime') is not None)
    return {'available': ready, 'message': ('Indian English voices are ready offline.' if ready else
            'Run Install.cmd to add the Indian English voice model, then reopen the studio.')}


def catalog():
    available = status()['available']
    return [{'id': 'indic-tiny:' + key, 'name': name,
             'engine': 'indic-tiny', 'available': available}
            for key, name in VOICE_NAMES.items()]


def create_wav(text, voice_id, rate, destination):
    global _model
    voice = voice_id.removeprefix('indic-tiny:')
    if voice not in VOICE_NAMES:
        raise ValueError('Choose a listed Indian English voice.')
    if not status()['available']:
        raise RuntimeError(status()['message'])
    import numpy as np
    with _lock:
        if _model is None:
            sys.path.insert(0, str(MODEL))
            from indic_tiny_tts import TinyTTSOnnx
            _model = TinyTTSOnnx.from_pretrained(str(MODEL),
                                                  threads=min(8, max(1, (os.cpu_count() or 2) // 2)))
            _model.pause_s = 0.42
        speed = round(1 + max(-5, min(5, rate)) * .06, 2)
        samples = np.asarray(_model.synthesize(text, voice=voice, speed=speed), dtype=np.float32)
        if not samples.size or not np.isfinite(samples).all() or np.max(np.abs(samples)) < .001:
            raise RuntimeError('The Indian voice produced empty audio. Try another voice or shorten the script.')
        with wave.open(str(destination), 'wb') as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(_model.sample_rate)
            stream.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
