# Embedded in setup. No profile, downloaded scripts, certificate changes or policy changes.
$ErrorActionPreference='Stop'
if ([Environment]::OSVersion.Version.Build -lt 22000) { exit 9 }
$who=[Security.Principal.WindowsIdentity]::GetCurrent()
$admin=([Security.Principal.WindowsPrincipal]::new($who)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$mode=$env:ZEPH_MENU_MODE
if ($mode -eq 'admin' -and (!$admin -or $who.User.Value -ne $env:ZEPH_MENU_SID)) { exit 2 }
Import-Module "$PSHOME\Modules\Appx\Appx.psd1"
$name='ThePick.ZephCompanion.Menu'
function Find-ZephMenuPackage {
    Get-AppxPackage -Name $name | Where-Object {
        $_.Name -eq $name -and $_.Publisher -eq $env:ZEPH_MENU_PUBLISHER -and $_.Architecture -eq 'X64'
    }
}
function Test-ZephMenuPackage {
    $pkg=Find-ZephMenuPackage
    return ($null -ne $pkg -and $pkg.Status -eq 'Ok' -and [version]$pkg.Version -ge [version]$env:ZEPH_MENU_VERSION)
}
if ($mode -eq 'remove') {
    foreach ($pkg in (Find-ZephMenuPackage)) { Remove-AppxPackage -Package $pkg.PackageFullName }
    if (Find-ZephMenuPackage) { exit 3 }
    exit 0
}
if ($mode -eq 'present') {
    if ((Find-ZephMenuPackage).Status -eq 'Ok') { exit 0 }
    exit 8
}
if (Test-ZephMenuPackage) { exit 0 }
$testPackage=$env:ZEPH_MENU_PUBLISHER.Contains('OID.2.25.')
if ($mode -eq 'check') {
    if ($testPackage) { exit 10 }
    exit 11
}
if ($mode -eq 'elevate' -and !$admin) {
    # UAC must elevate this account. Never register in a different admin's profile.
    $request=[Diagnostics.ProcessStartInfo]::new($env:ZEPH_MENU_SETUP,('--menu-admin '+$who.User.Value))
    $request.UseShellExecute=$true
    $request.Verb='runas'
    $child=[Diagnostics.Process]::Start($request)
    $child.WaitForExit()
    if ($child.ExitCode -ne 0 -or !(Test-ZephMenuPackage)) { exit 4 }
    exit 0
}
if ($mode -eq 'elevate') { exit 12 }
if ($mode -notin @('add','admin') -or ($testPackage -and !$admin)) { exit 5 }
$file=$env:ZEPH_MENU_PATH
$stream=[IO.File]::Open($file,'Open','Read','Read')
try {
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $digest=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
    finally { $sha.Dispose() }
    if ($digest -ne $env:ZEPH_MENU_HASH) { exit 6 }
    Add-AppxPackage -Path $file -AllowUnsigned:$testPackage
} finally {
    $stream.Dispose()
}
if (!(Test-ZephMenuPackage)) { exit 7 }
exit 0
