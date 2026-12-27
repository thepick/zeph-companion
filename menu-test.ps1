$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$vc=(Get-ChildItem "$([Environment]::GetFolderPath('ProgramFilesX86'))\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*" -Directory|Sort-Object Name -Descending|Select-Object -First 1).FullName
$sdk="$([Environment]::GetFolderPath('ProgramFilesX86'))\Windows Kits\10"
$v=(Get-ChildItem "$sdk\Include" -Directory |Sort-Object Name -Descending|Select-Object -First 1).Name
$env:INCLUDE="$vc\include;$sdk\Include\$v\ucrt;$sdk\Include\$v\um;$sdk\Include\$v\shared;$sdk\Include\$v\winrt"
$env:LIB="$vc\lib\x64;$sdk\Lib\$v\ucrt\x64;$sdk\Lib\$v\um\x64"
& "$vc\bin\Hostx64\x64\cl.exe" /nologo /W4 /EHsc /utf-8 /MT /DUNICODE /D_UNICODE /std:c++17 menu-test.cpp /link ole32.lib shlwapi.lib uuid.lib advapi32.lib runtimeobject.lib shell32.lib user32.lib
if($LASTEXITCODE){throw 'test build'}
$tmp=Join-Path $PSScriptRoot ('test-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tmp|Out-Null
try{
 $samples=foreach ($leaf in @('A & B.txt',([char]0x0e01+'.txt'),'50%.txt','(test).md','five #5.csv','extra.png')){
    (New-Item -ItemType File -Path (Join-Path $tmp $leaf)).FullName
 }
 & .\menu-test.exe @samples
 if($LASTEXITCODE){throw 'selection test'}
} finally {
 if((Split-Path $tmp -Parent) -eq $PSScriptRoot -and (Split-Path $tmp -Leaf) -match '^test-[0-9a-f]{32}$'){
    Remove-Item -LiteralPath $tmp -Recurse -Force
 }
}
