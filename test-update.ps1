param([switch]$Live)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
. "$PSScriptRoot\windows-tools.ps1"
$env:ZEPH_VERSION=(Get-Item -LiteralPath (Get-Content release-name.txt -Raw).Trim()).VersionInfo.FileVersion
& "$tools\cl.exe" /nologo /c /EHsc /utf-8 /O1 /MT /DUNICODE /D_UNICODE /std:c++17 updates.cpp
if($LASTEXITCODE){throw 'Update adapter build failed'}
& rustc --edition=2021 -C opt-level=s -C target-feature=+crt-static -C "linker=$tools\link.exe" -C link-arg=updates.obj -l libcpmt test-update.rs -o test-update.exe
if($LASTEXITCODE){throw 'Verification build failed'}
if($Live){& .\test-update.exe --live}else{& .\test-update.exe}
if($LASTEXITCODE){throw 'Update verification failed'}
