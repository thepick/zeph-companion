# Shared x64 MSVC and Windows SDK discovery for release, QA and verifier builds.
$pf86 = [Environment]::GetFolderPath('ProgramFilesX86')
$find = "$pf86\Microsoft Visual Studio\Installer\vswhere.exe"
if (!(Test-Path -LiteralPath $find)) { throw 'Install Visual Studio Build Tools with Desktop development with C++.' }
$vs = & $find -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw 'No Visual Studio installation with the x64 C++ tools.' }
$vc = Get-ChildItem "$vs\VC\Tools\MSVC" -Directory |
    Where-Object { Test-Path "$($_.FullName)\bin\Hostx64\x64\cl.exe" } |
    Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1 -ExpandProperty FullName
$tools = "$vc\bin\Hostx64\x64"
$sdk = "$pf86\Windows Kits\10"
$v = Get-ChildItem "$sdk\Include" -Directory |
    Where-Object { $_.Name -match '^10\.\d+\.\d+\.\d+$' -and
        (Test-Path "$($_.FullName)\um\Windows.h") -and
        (Test-Path "$sdk\Lib\$($_.Name)\um\x64\kernel32.lib") -and
        (Test-Path "$sdk\bin\$($_.Name)\x64\rc.exe") -and
        (Test-Path "$sdk\bin\$($_.Name)\x64\makeappx.exe") } |
    Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1 -ExpandProperty Name
if (!$vc -or !$v) { throw 'Missing x64 MSVC or Windows SDK with MakeAppx.' }
$env:INCLUDE="$vc\include;$sdk\Include\$v\ucrt;$sdk\Include\$v\um;$sdk\Include\$v\shared;$sdk\Include\$v\winrt"
$env:LIB="$vc\lib\x64;$sdk\Lib\$v\ucrt\x64;$sdk\Lib\$v\um\x64"
Write-Host "MSVC $(Split-Path $vc -Leaf), Windows SDK $v"
