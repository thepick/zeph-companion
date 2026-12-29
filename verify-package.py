"""Check an unsigned Windows build without installing or launching its payload."""
from datetime import datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

def require(ok, label):
    if not ok:
        raise ValueError(label)

def verify(version):
    instant = datetime.strptime(version, '%Y.%m.%d.%H%M')
    require(instant.strftime('%Y.%m.%d.%H%M') == version, 'Noncanonical version')
    name = instant.strftime('Zeph-Companion-Setup-%Y-%m-%d_%H-%M.exe')
    require(Path('release-name.txt').read_text('ascii').strip() == name, 'Filename mismatch')
    exe = Path(name).read_bytes()
    require(exe.startswith(b'MZ') and len(exe) <= 32 * 1024 * 1024, 'Invalid installer or updater size')
    for item in ('LICENSE','WebView2Loader.dll','WebView2-License.txt','WebView2-Notice.txt',
                 'Zeph-Companion.xpi','DESKTOP-PRIVACY.txt'):
        data = Path(item).read_bytes()
        require(data and data in exe, 'Missing or altered payload: ' + item)
    require('ZephCompanion.QA2'.encode('utf-16-le') not in exe and b'--trial-install' not in exe,
            'Unexpected test build')

    # Inspect the exact menu bytes embedded in the EXE, including the deployment hash.
    menu = Path('ZephMenu.msix').read_bytes()
    require(menu in exe and sha256(menu).hexdigest().upper().encode() in exe, 'Menu binding mismatch')
    with ZipFile(BytesIO(menu)) as package:
        expected = {'AppxManifest.xml','AppxBlockMap.xml','[Content_Types].xml',
                    'ZephMenu.dll','Menu.exe','Logo.png'}
        require(set(package.namelist()) == expected and len(package.namelist()) == len(expected)
                and package.testzip() is None, 'Unexpected unsigned menu contents')
        identity = ElementTree.fromstring(package.read('AppxManifest.xml')).find('{*}Identity')
        template = ElementTree.parse('menu.xml').find('{*}Identity')
        expected_identity = dict(template.attrib, Version='.'.join(str(int(x)) for x in version.split('.')))
        require(identity.attrib == expected_identity, 'Menu identity mismatch')
        require(package.read('Logo.png') == Path('addon/icon.png').read_bytes(), 'Menu icon mismatch')
        for path in ('Menu.exe','ZephMenu.dll'):
            data = package.read(path)
            require(data.startswith(b'MZ') and all((field+'\0').encode('utf-16-le') in data
                    for field in ('Zeph Companion',version)), 'Invalid menu metadata: ' + path)
    print('Verified installer payloads, desktop policy, license, menu, version and updater size:', name)

if __name__ == '__main__':
    verify(sys.argv[1])
