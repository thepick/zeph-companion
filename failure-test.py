from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0])
run('--trial-install')
asset=root/'Zeph-Companion.xpi'
asset.unlink()
asset.mkdir()
try:
 p=sp.run([qa,'--trial-install'],timeout=12)
 assert p.returncode!=0 and not (root/'stop').exists()
 assert 'Windows could not finish setup' in Path('trial-error.txt').read_text()
 print('Setup error propagates and stop marker clears.')
finally:asset.rmdir()
run('--trial-install')
assert asset.is_file()
for k,n in [(host,''),(runkey,name)]:
 with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key+'\\'+k) as r:winreg.SetValueEx(r,n,0,winreg.REG_SZ,'other-owner')
run('--trial-remove')
for k,n in [(host,''),(runkey,name)]:
 assert reg(k,n)=='other-owner'
 with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key+'\\'+k,0,winreg.KEY_WRITE) as r:winreg.DeleteValue(r,n)
assert not root.exists()
print('Repair retry succeeded and unrelated registry settings survived removal.')
