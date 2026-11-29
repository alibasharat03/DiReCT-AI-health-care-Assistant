"""Local CPU transcription; model downloads on first use. No audio retained."""
from functools import lru_cache
from pathlib import Path
import tempfile

@lru_cache(maxsize=2)
def get_model(size='base.en'):
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise RuntimeError('Voice requires: pip install -r requirements-voice.txt') from e
    return WhisperModel(size,device='cpu',compute_type='int8')

def transcribe(audio_bytes, size='base.en'):
    path=None
    try:
        with tempfile.NamedTemporaryFile(suffix='.wav',delete=False) as f:
            f.write(audio_bytes);path=Path(f.name)
        segments,_=get_model(size).transcribe(str(path),language='en',vad_filter=True)
        return ' '.join(s.text.strip() for s in segments).strip()
    finally:
        if path:
            path.unlink(missing_ok=True)
