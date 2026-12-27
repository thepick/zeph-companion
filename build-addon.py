"""Prepare a Firefox / Zen submission or copy its matching Mozilla-signed download."""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'addon'
FILES = ('manifest.json', 'background.js', 'icon.svg')
BANGKOK = timezone(timedelta(hours=7))

def version_at(when):
    local = when.astimezone(BANGKOK)
    # Mozilla requires numeric components without leading zeroes.
    return local.year, local.month, local.day, local.hour * 100 + local.minute

def version_in(manifest):
    return tuple(map(int, manifest['version'].split('.')))

def prepare():
    now = datetime.now(BANGKOK)
    version = version_at(now)
    with zipfile.ZipFile(ROOT/'Zeph-Companion.xpi') as current:
        old = json.loads(current.read('manifest.json'))
    manifest = json.loads((SOURCE/'manifest.json').read_bytes())
    if version <= max(version_in(old), version_in(manifest)):
        raise SystemExit('Choose a later build minute. Check the computer clock.')
    manifest['version'] = '.'.join(map(str, version))
    dest = ROOT / now.strftime('Zeph-Companion-%Y-%m-%d_%H-%M.zip')
    with zipfile.ZipFile(dest, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
        for name in FILES[1:]:
            archive.write(SOURCE/name, name)
    print(manifest['version'], dest)

def collect(archive, download):
    # Check payload parity. Signature trust is verified by the browser.
    with zipfile.ZipFile(archive) as submission, zipfile.ZipFile(download) as package:
        names = package.namelist()
        if (sorted(submission.namelist()) != sorted(FILES) or len(set(names)) != len(names)
            or 'META-INF/mozilla.rsa' not in names or any(n not in FILES and not n.startswith('META-INF/') for n in names)):
            raise SystemExit('Unexpected add-on contents or missing Mozilla signature.')
        manifest = json.loads(submission.read(FILES[0]))
        dt = datetime.strptime(archive.stem, 'Zeph-Companion-%Y-%m-%d_%H-%M').replace(tzinfo=BANGKOK)
        if (version_at(dt) != version_in(manifest) or manifest != json.loads(package.read(FILES[0]))
            or any(submission.read(n) != package.read(n) for n in FILES[1:])):
            raise SystemExit('The downloaded add-on differs from this submission.')
    dest = archive.with_suffix('.xpi')
    data = download.read_bytes()
    with dest.open('xb') as f:
        f.write(data)
    print(dest, hashlib.sha256(data).hexdigest().upper())

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect', type=Path, nargs=2, metavar=('SUBMISSION_ZIP','MOZILLA_XPI'))
    args = cli.parse_args()
    if args.collect:
        collect(*args.collect)
    else:
        prepare()

