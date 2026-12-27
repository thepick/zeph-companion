"""Prepare a Firefox / Zen submission or copy its matching Mozilla-signed download."""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import zipfile
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'addon'
FILES = ('manifest.json', 'background.js', 'icon.svg')
BANGKOK = timezone(timedelta(hours=7))
CHANNEL = 'https://raw.githubusercontent.com/thepick/zeph-companion'
ADDON_ID = 'zeph-companion@thepick.local'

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

def feed():
    """Pin the signed XPI by commit, independently of the latest Windows release."""
    xpi = ROOT / 'Zeph-Companion.xpi'
    data = xpi.read_bytes()
    with zipfile.ZipFile(xpi) as package:
        names = package.namelist()
        if ('META-INF/mozilla.rsa' not in names or len(names) != len(set(names))
            or any(n not in FILES and not n.startswith('META-INF/') for n in names)):
            raise SystemExit('Missing Mozilla signature files or unexpected archive entries.')
        manifest = json.loads(package.read(FILES[0]))
        if (manifest != json.loads((SOURCE/FILES[0]).read_bytes()) or
            any(package.read(n) != (SOURCE/n).read_bytes() for n in FILES[1:])):
            raise SystemExit('Source and signed package differ.')
    sha = hashlib.sha256(data).hexdigest()
    if f"Get-FileHash Zeph-Companion.xpi).Hash -ne '{sha.upper()}'" not in (ROOT/'build.ps1').read_text(encoding='utf-8-sig'):
        raise SystemExit('Signed package differs from the pinned Windows build hash.')
    gecko = manifest['browser_specific_settings']['gecko']
    if gecko['id'] != ADDON_ID or gecko.get('update_url') != CHANNEL + '/main/updates.json':
        raise SystemExit('Wrong extension ID or update URL.')
    commit = subprocess.check_output(
        ['git','log','-1','--format=%H','HEAD','--',xpi.name],cwd=ROOT,text=True).strip()
    if not commit or subprocess.check_output(['git','show',commit+':'+xpi.name],cwd=ROOT) != data:
        raise SystemExit('Commit the verified signed XPI before generating the feed.')
    entry = {
        'version': manifest['version'],
        'update_link': f'{CHANNEL}/{commit}/{xpi.name}',
        'update_hash': 'sha256:' + sha,
        'applications': {'gecko': {'strict_min_version': gecko['strict_min_version']}},
    }
    target = ROOT/'updates.json'
    if target.exists():
        entries = json.loads(target.read_bytes())['addons'][ADDON_ID]['updates']
        if any(version_in(e) > version_in(entry) or
               (version_in(e) == version_in(entry) and e != entry) for e in entries):
            raise SystemExit('Do not downgrade or republish an existing version.')
    obj = {'addons': {ADDON_ID: {'updates': [entry]}}}
    target.write_bytes((json.dumps(obj, indent=2)+'\n').encode())
    print(entry['version'], entry['update_link'], entry['update_hash'])

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--feed', action='store_true', help='Generate updates.json from the committed signed XPI')
    mode.add_argument('--collect', type=Path, nargs=2, metavar=('SUBMISSION_ZIP','MOZILLA_XPI'))
    args = cli.parse_args()
    if args.feed:
        feed()
    elif args.collect:
        collect(*args.collect)
    else:
        prepare()

