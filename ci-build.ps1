# GitHub-hosted and local Windows rehearsal. No publisher, release or signing access.
# Requires PowerShell 7.4+ for strict native command failure handling.
#Requires -Version 7.4
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location -LiteralPath $PSScriptRoot
if (Test-Path -LiteralPath package) { throw 'Use a clean checkout. The package directory already exists.' }
$commit = git rev-parse HEAD
if ($env:GITHUB_SHA -and $commit -cne $env:GITHUB_SHA) { throw 'Checkout changed.' }
if (git status --porcelain --untracked-files=normal) { throw 'Build requires a clean checkout.' }
node --test watch.test.cjs addon-test.cjs
& "$PSScriptRoot\menu-test.ps1"
. "$PSScriptRoot\build.ps1"
$name = (Get-Content -LiteralPath release-name.txt -Raw).Trim()
$installer = Get-Item -LiteralPath $name
$version = $installer.VersionInfo.ProductVersion
if ($installer.VersionInfo.ProductName -cne 'Zeph Companion' -or $installer.VersionInfo.FileVersion -cne $version) {
    throw 'Invalid desktop product information.'
}
python -X utf8 verify-package.py $version
if (git status --porcelain --untracked-files=normal) { throw 'Unexpected changes during build.' }
$hash = (Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
$record = [ordered]@{
    commit = $commit
    version = $version
    installer = $name
    sha256 = $hash
    rust = (rustc --version)
    msvc = (Split-Path $vc -Leaf)
    sdk = $v
    image = $env:ImageVersion
    workflowRun = $env:GITHUB_RUN_ID
    runAttempt = $env:GITHUB_RUN_ATTEMPT
}
New-Item -ItemType Directory -Path package | Out-Null
Copy-Item -LiteralPath $installer.FullName,release-name.txt -Destination package
"$hash  $name" | Set-Content -LiteralPath package/SHA256.txt -Encoding ascii
$record | ConvertTo-Json | Set-Content -LiteralPath package/build.json -Encoding utf8NoBOM
Get-Content -LiteralPath package/build.json
