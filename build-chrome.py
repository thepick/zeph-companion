"""Build a local unpacked extension. No network access or store submission."""
import base64, hashlib, json, shutil, sys
from pathlib import Path

here = Path(__file__).resolve().parent
out = Path(sys.argv[1] if len(sys.argv)>1 else here/'Chrome-unpacked')
manifest = here/'chrome-manifest.json'
key = base64.b64decode(json.loads(manifest.read_bytes())['key'], validate=True)
extension_id = ''.join(chr(97+int(c,16)) for c in hashlib.sha256(key).hexdigest()[:32])
if f'"chrome-extension://{extension_id}/"' not in (here/'main.rs').read_text('utf8'):
    raise SystemExit('Chrome ID and desktop allowlist disagree')
out.mkdir(exist_ok=True)
files = {'manifest.json':manifest, **{n:here/'addon'/n for n in ('background.js','icon.png')}}
if any(p.name not in files or not p.is_file() or p.is_symlink() for p in out.iterdir()):
    raise SystemExit('Choose a dedicated output folder')
for name,src in files.items():
    shutil.copyfile(src,out/name)
print('Local Chrome build',extension_id,out.resolve())
