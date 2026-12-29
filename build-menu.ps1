# Run from build.ps1 after its SDK and MSVC environment is set.
$bin="$sdk\bin\$v\x64"
$stage=Join-Path $PSScriptRoot ('menu-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    & "$bin\rc.exe" /nologo /fo menu.res menu.rc
    if($LASTEXITCODE){throw 'Menu icon error'}
    & "$bin\rc.exe" /nologo /d MENU_DLL /fo menu-dll.res menu.rc
    if($LASTEXITCODE){throw 'Menu DLL resource error'}
    $flags=@('/nologo','/W4','/EHsc','/utf-8','/O1','/MT','/DUNICODE','/D_UNICODE','/std:c++17')
    & "$tools\cl.exe" @flags /LD menu.cpp menu-dll.res "/Fe:$stage\ZephMenu.dll" /link /DEF:menu.def /IMPLIB:menu.lib ole32.lib shlwapi.lib uuid.lib advapi32.lib runtimeobject.lib shell32.lib
    if($LASTEXITCODE){throw 'Menu DLL error'}
    & "$tools\cl.exe" @flags menu-host.cpp menu.res "/Fe:$stage\Menu.exe" /link /SUBSYSTEM:WINDOWS user32.lib
    if($LASTEXITCODE){throw 'Menu host error'}
    foreach($pe in 'Menu.exe','ZephMenu.dll'){
        $info=(Get-Item -LiteralPath "$stage\$pe").VersionInfo
        if($info.ProductName -cne 'Zeph Companion' -or $info.ProductVersion -cne $env:ZEPH_VERSION){ throw "Wrong menu metadata for $pe" }
    }
    # The add-on PNG is the 256 px ICO frame. Drawing.Icon can select 64 px instead.
    Copy-Item -LiteralPath "$PSScriptRoot\addon\icon.png" -Destination "$stage\Logo.png"
    [xml]$manifest=Get-Content -LiteralPath menu.xml -Raw
    $manifest.Package.Identity.Version=([version]$env:ZEPH_VERSION).ToString()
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
