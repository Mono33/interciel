"""Download one pinned public French Piper voice into ignored local data. No credentials."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent / 'data' / 'voices'
REVISION = '613b6e5ad36ddca4e70e171957291483dc244d9f'
BASE = f'https://huggingface.co/rhasspy/piper-voices/resolve/{REVISION}/fr/fr_FR/siwis/medium/'
FILES = {'fr_FR-siwis-medium.onnx': 'bb8456dcd54ce8143ee62c19bf2d4b41',
         'fr_FR-siwis-medium.onnx.json': '9b6d1fac88510aa90c0cfc5a74e224fe',
         'MODEL_CARD': 'e91cf50daa58d5ef95d1c8fe3caf2099'}

if __name__ == '__main__':
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest = {'repository': 'rhasspy/piper-voices', 'revision': REVISION, 'files': {}}
    for name, expected in FILES.items():
        target = ROOT / name
        if not target.exists():
            temporary = target.with_suffix(target.suffix + '.download')
            subprocess.run(['curl', '-fL', '--connect-timeout', '15', '--max-time', '180', BASE + name, '-o', str(temporary)], check=True)
            if hashlib.md5(temporary.read_bytes()).hexdigest() != expected:
                temporary.unlink()
                raise SystemExit('Voice checksum mismatch; download discarded.')
            temporary.replace(target)
        raw = target.read_bytes()
        if hashlib.md5(raw).hexdigest() != expected:
            raise SystemExit('Existing voice checksum mismatch; no file overwritten.')
        manifest['files'][name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
    (ROOT / 'provenance.json').write_text(json.dumps(manifest, indent=2))
    print('French Piper voice downloaded and verified. Synthesis is local; no recording is sent to Hugging Face.')
