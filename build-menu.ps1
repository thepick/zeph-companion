# Run from build.ps1 after its SDK and MSVC environment is set.
$bin="$sdk\bin\$v\x64"
$stage=Join-Path $PSScriptRoot ('menu-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    & "$bin\rc.exe" /nologo /fo menu.res menu.rc
    if($LASTEXITCODE){throw 'Menu icon error'}
    $flags=@('/nologo','/W4','/EHsc','/utf-8','/O1','/MT','/DUNICODE','/D_UNICODE','/std:c++17')
    & "$tools\cl.exe" @flags /LD menu.cpp menu.res "/Fe:$stage\ZephMenu.dll" /link /DEF:menu.def /IMPLIB:menu.lib ole32.lib shlwapi.lib uuid.lib advapi32.lib runtimeobject.lib
    if($LASTEXITCODE){throw 'Menu DLL error'}
    & "$tools\cl.exe" @flags menu-host.cpp menu.res "/Fe:$stage\Menu.exe" /link /SUBSYSTEM:WINDOWS user32.lib
    if($LASTEXITCODE){throw 'Menu host error'}
    Add-Type -AssemblyName System.Drawing
    $icon=[Drawing.Icon]::new("$PSScriptRoot\Zeph.ico",256,256)
    $bitmap=$icon.ToBitmap()
    try {$bitmap.Save("$stage\Logo.png",[Drawing.Imaging.ImageFormat]::Png)} finally {$bitmap.Dispose();$icon.Dispose()}
    [xml]$manifest=Get-Content -LiteralPath menu.xml -Raw
    if($MenuSigner){
        $cert=Get-Item -LiteralPath "Cert:\CurrentUser\My\$MenuSigner"
        $manifest.Package.Identity.Publisher=$cert.Subject
    }
    $manifest.Save("$stage\AppxManifest.xml")
    $result="$PSScriptRoot\ZephMenu.msix"
    & "$bin\makeappx.exe" pack /o /d $stage /p $result
    if($LASTEXITCODE){throw 'Menu packaging error'}
    if($MenuSigner){
        & "$bin\signtool.exe" sign /fd SHA256 /sha1 $MenuSigner $result
        if($LASTEXITCODE){throw 'Menu signing error'}
        & "$bin\signtool.exe" verify /pa $result
        if($LASTEXITCODE){throw 'Untrusted menu signature'}
    }
    $env:ZEPH_MENU_VERSION=$manifest.Package.Identity.Version
    $env:ZEPH_MENU_PUBLISHER=$manifest.Package.Identity.Publisher
    $env:ZEPH_MENU_HASH=(Get-FileHash -LiteralPath $result).Hash
} finally {
    if((Split-Path $stage -Parent) -eq $PSScriptRoot -and (Split-Path $stage -Leaf) -match '^menu-[0-9a-f]{32}$'){
        Remove-Item -Recurse -LiteralPath $stage -Force
    }
}
