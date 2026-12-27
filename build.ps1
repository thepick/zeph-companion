param([switch]$QA,[switch]$ObjectsOnly,[string]$MenuSigner)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$vc=(Get-ChildItem "$([Environment]::GetFolderPath('ProgramFilesX86'))\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*" -Directory|Sort-Object Name -Descending|Select-Object -First 1).FullName
$sdk="$([Environment]::GetFolderPath('ProgramFilesX86'))\Windows Kits\10"
$v=(Get-ChildItem "$sdk\Include" -Directory |Sort-Object Name -Descending|Select-Object -First 1).Name
$tools="$vc\bin\Hostx64\x64"
$env:INCLUDE="$vc\include;$sdk\Include\$v\ucrt;$sdk\Include\$v\um;$sdk\Include\$v\shared;$sdk\Include\$v\winrt"
$env:LIB="$vc\lib\x64;$sdk\Lib\$v\ucrt\x64;$sdk\Lib\$v\um\x64"
if((Get-FileHash WebView2Loader.dll).Hash -ne '4CD3FFD5F52122432B6537B360C2317F96650928C927BB3CAA59D5807DA573A9' -or (Get-AuthenticodeSignature WebView2Loader.dll).Status -ne 'Valid'){throw 'Wrong Microsoft WebView2 loader'}
if((Get-FileHash WebView2.h).Hash -ne '387A0524C1A4498DB32756A6D3B1F4D43A90AC80CB921527F15D3DBF4A857459'){throw 'Wrong header'}
if((Get-FileHash Zeph-Companion.xpi).Hash -ne 'A51EC61C74F60BC7BDE909D6442CF930448539F08EE276D19BC2E554D851B4A6'){throw 'Wrong Mozilla extension'}
# Stamp every representation from the same instant in Bangkok, including on other PCs.
$instant=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow,'SE Asia Standard Time')
$culture=[Globalization.CultureInfo]::InvariantCulture
$env:ZEPH_VERSION=$instant.ToString('yyyy.MM.dd.HHmm',$culture)
$stamp=$instant.ToString('yyyy-MM-dd_HH-mm',$culture)
$parts=($env:ZEPH_VERSION.Split('.') | ForEach-Object {[int]$_}) -join ','
@("#define BUILD_NUMBERS $parts",('#define BUILD_VERSION "'+$env:ZEPH_VERSION+'"')) | Set-Content version.h -Encoding ascii
$cpp=@();$rs=@();$out="Zeph-Companion-Setup-$stamp.exe"
if($QA){$cpp+='/DQA';$rs+=@('--cfg','qa');$out='QA.exe'}
& "$sdk\bin\$v\x64\rc.exe" /nologo /fo app.res app.rc
if($LASTEXITCODE){throw 'Resource error'}
& "$tools\cl.exe" /nologo /W3 /c /EHsc /utf-8 /O1 /MT /DUNICODE /D_UNICODE /std:c++17 @cpp bridge.cpp shell.cpp selection.cpp updates.cpp
if($LASTEXITCODE){throw 'COM adapter error'}
& "$PSScriptRoot\build-menu.ps1"
if($ObjectsOnly){return}
if($QA){
 & "$tools\cl.exe" /nologo /EHsc /utf-8 /O1 /MT /DUNICODE /D_UNICODE /std:c++17 notice-probe.cpp /link ole32.lib oleaut32.lib uuid.lib user32.lib
 if($LASTEXITCODE){throw 'Notification accessibility test build failed'}
}
& rustc --edition=2021 -C opt-level=s -C panic=abort -C target-feature=+crt-static -C "linker=$tools\link.exe" -C link-arg=app.res -C link-arg=bridge.obj -C link-arg=shell.obj -C link-arg=selection.obj -C link-arg=updates.obj -C link-arg=/MANIFEST:NO -C link-arg=/DYNAMICBASE -C link-arg=/NXCOMPAT -l shell32 -l shlwapi -l ole32 -l oleaut32 -l comctl32 -l user32 -l gdi32 -l advapi32 -l uuid -l libcpmt @rs main.rs -o $out
if($LASTEXITCODE){throw 'Rust build failed'}
$info=(Get-Item -LiteralPath $out).VersionInfo
if($info.FileVersion -ne $env:ZEPH_VERSION -or $info.ProductVersion -ne $env:ZEPH_VERSION){throw 'Version resource mismatch'}
if(!$QA){Set-Content -LiteralPath 'release-name.txt' -Value $out -Encoding ascii}
Get-FileHash $out | Format-List Hash,Path

