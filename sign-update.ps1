# Only the release maintainer runs this. No private key is included in the project.
param([switch]$Initialize)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$name = 'ZephCompanion.Release.v1'
$pub = Join-Path $PSScriptRoot 'update-key.blob'
if ($Initialize) {
    if ((Test-Path -LiteralPath $pub) -or [Security.Cryptography.CngKey]::Exists($name)) {
        throw 'A release identity already exists. Do not replace an existing update key.'
    }
    $options = [Security.Cryptography.CngKeyCreationParameters]::new()
    $options.KeyUsage = [Security.Cryptography.CngKeyUsages]::Signing
    $options.ExportPolicy = [Security.Cryptography.CngExportPolicies]::None
    $options.Parameters.Add([Security.Cryptography.CngProperty]::new('Length',[BitConverter]::GetBytes([int]3072),0))
    $key = [Security.Cryptography.CngKey]::Create([Security.Cryptography.CngAlgorithm]::Rsa,$name,$options)
    try {
        [IO.File]::WriteAllBytes($pub,$key.Export([Security.Cryptography.CngKeyBlobFormat]::GenericPublicBlob))
    } finally { $key.Dispose() }
    return
}
$key = [Security.Cryptography.CngKey]::Open($name)
$rsa = [Security.Cryptography.RSACng]::new($key)
try {
    $actual = $key.Export([Security.Cryptography.CngKeyBlobFormat]::GenericPublicBlob)
    if ($rsa.KeySize -ne 3072 -or [Convert]::ToBase64String($actual) -cne [Convert]::ToBase64String([IO.File]::ReadAllBytes($pub))) {
        throw 'The signing key does not match this channel.'
    }
    $exe = (Get-Content release-name.txt -Raw).Trim()
    if ($exe -cnotmatch '^Zeph-Companion-Setup-(\d{4})-(\d\d)-(\d\d)_(\d\d)-(\d\d)\.exe$') { throw 'Bad filename' }
    $version = "$($Matches[1]).$($Matches[2]).$($Matches[3]).$($Matches[4])$($Matches[5])"
    $file = Get-Item -LiteralPath $exe
    if ($file.VersionInfo.FileVersion -ne $version -or $file.Length -gt 32MB) { throw 'Invalid release version or size' }
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $exe).Hash
    $body = [Text.Encoding]::ASCII.GetBytes("ZephCompanion-v1 $version $hash")
    $algo = [Security.Cryptography.HashAlgorithmName]::SHA256
    $pad = [Security.Cryptography.RSASignaturePadding]::Pkcs1
    $sig = $rsa.SignData($body,$algo,$pad)
    if (!$rsa.VerifyData($body,$sig,$algo,$pad)) { throw 'Signature check failed' }
    [IO.File]::WriteAllBytes((Join-Path $PSScriptRoot 'zeph-update-v1.bin'),[byte[]]($body+$sig))
    $lines = [IO.File]::ReadAllLines((Join-Path $PSScriptRoot 'whats-new.txt'))
    $utf8 = [Text.Encoding]::UTF8
    if ($lines.Length -lt 1 -or $lines.Length -gt 3) { throw 'Use one to three lines in whats-new.txt' }
    foreach ($line in $lines) {
        if (!$line.Trim() -or $line -match '\p{Cc}' -or $utf8.GetByteCount($line) -gt 160) { throw 'Invalid update note' }
    }
    $body = $utf8.GetBytes("ZephNotes-v1 $version $hash`n" + ($lines -join "`n"))
    $sig = $rsa.SignData($body,$algo,$pad)
    if (!$rsa.VerifyData($body,$sig,$algo,$pad)) { throw 'Notes signature check failed' }
    [IO.File]::WriteAllBytes((Join-Path $PSScriptRoot 'zeph-notes-v1.bin'),[byte[]]($body+$sig))
    Write-Output "Verified update and notes signatures for $exe"
} finally {
    $rsa.Dispose()
    $key.Dispose()
}
