param([switch]$Live)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$vc=(Get-ChildItem "$([Environment]::GetFolderPath('ProgramFilesX86'))\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*" -Directory|Sort-Object Name -Descending|Select-Object -First 1).FullName
$sdk="$([Environment]::GetFolderPath('ProgramFilesX86'))\Windows Kits\10"
$v=(Get-ChildItem "$sdk\Include" -Directory |Sort-Object Name -Descending|Select-Object -First 1).Name
$tools="$vc\bin\Hostx64\x64"
$env:INCLUDE="$vc\include;$sdk\Include\$v\ucrt;$sdk\Include\$v\um;$sdk\Include\$v\shared;$sdk\Include\$v\winrt"
$env:LIB="$vc\lib\x64;$sdk\Lib\$v\ucrt\x64;$sdk\Lib\$v\um\x64"
$env:ZEPH_VERSION=(Get-Item -LiteralPath (Get-Content release-name.txt -Raw).Trim()).VersionInfo.FileVersion
& "$tools\cl.exe" /nologo /c /EHsc /utf-8 /O1 /MT /DUNICODE /D_UNICODE /std:c++17 updates.cpp
if($LASTEXITCODE){throw 'Update adapter build failed'}
& rustc --edition=2021 -C opt-level=s -C target-feature=+crt-static -C "linker=$tools\link.exe" -C link-arg=updates.obj -l libcpmt test-update.rs -o test-update.exe
if($LASTEXITCODE){throw 'Verification build failed'}
if($Live){& .\test-update.exe --live}else{& .\test-update.exe}
if($LASTEXITCODE){throw 'Update verification failed'}
