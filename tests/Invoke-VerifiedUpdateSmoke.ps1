# Usa un ZIP inocuo y un transporte simulado; no descarga ni instala nada.
param([string]$BundleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Updater = Join-Path $BundleRoot 'scripts/Update-SabasSecureDev.ps1'
$TempRoot = Join-Path ([IO.Path]::GetTempPath()) ('sabas-verified-update-test-' + [Guid]::NewGuid().ToString('N'))
$FixtureZip = Join-Path $TempRoot 'fixture.zip'
$RequestLog = Join-Path $TempRoot 'request-uri'
$PreviousMarker = $env:SABAS_VERIFIED_TEST_MARKER
$Commit = 'a' * 40

# El wrapper usa esta función en la misma sesión, sin red ni credenciales.
function Invoke-WebRequest {
    param([string]$Uri, [string]$OutFile, [switch]$UseBasicParsing)
    $TestRoot = Split-Path -Parent $env:SABAS_VERIFIED_TEST_MARKER
    [IO.File]::WriteAllText((Join-Path $TestRoot 'request-uri'), $Uri)
    Copy-Item -LiteralPath (Join-Path $TestRoot 'fixture.zip') -Destination $OutFile
}

function Expect-Error {
    param([scriptblock]$Run, [string]$Message)
    try { & $Run } catch {
        if ($_.Exception.Message -like "*$Message*") { return }
        throw
    }
    throw "Expected error: $Message"
}

try {
    $Source = Join-Path $TempRoot 'fixture'
    $Scripts = Join-Path $Source 'scripts'
    New-Item -ItemType Directory -Force -Path $Scripts | Out-Null
    $env:SABAS_VERIFIED_TEST_MARKER = Join-Path $TempRoot 'executed'
    $Setup = Join-Path $Scripts 'Setup-SabasSecureDev.ps1'
    @'
param($Action, $ExternalProfile, $Target, $Components)
[IO.File]::WriteAllText($env:SABAS_VERIFIED_TEST_MARKER, "$Action|$Target|$Components")
'@ | Set-Content -LiteralPath $Setup -Encoding ascii
    Compress-Archive -LiteralPath $Source -DestinationPath $FixtureZip
    $SHA = (Get-FileHash -LiteralPath $FixtureZip -Algorithm SHA256).Hash

    Expect-Error { & $Updater -Commit $Commit } 'requires -ExpectedSha256'
    Expect-Error { & $Updater -Commit $Commit -Ref main -ExpectedSha256 $SHA } 'not both'
    if (Test-Path -LiteralPath $RequestLog) { throw 'Invalid options triggered download.' }
    $Mismatch = if ($SHA -eq ('0' * 64)) { '1' * 64 } else { '0' * 64 }
    Expect-Error { & $Updater -Commit $Commit -ExpectedSha256 $Mismatch } 'was not extracted or executed'
    if (Test-Path -LiteralPath $env:SABAS_VERIFIED_TEST_MARKER) { throw 'Unverified setup ran.' }

    & $Updater -Commit $Commit -ExpectedSha256 $SHA.ToLowerInvariant() -Target Codex -Components ModelAdvisor
    if ([IO.File]::ReadAllText($RequestLog) -ne "https://github.com/djSaBaS/Skill-desarrollo-seguro/archive/$Commit.zip") { throw 'Unexpected pinned download URL.' }
    if ([IO.File]::ReadAllText($env:SABAS_VERIFIED_TEST_MARKER) -ne 'Update|Codex|ModelAdvisor') { throw 'Setup or arguments not verified.' }
    Write-Host 'VERIFIED_UPDATE_SMOKE: PASS'
}
finally {
    if ($null -eq $PreviousMarker) { Remove-Item Env:SABAS_VERIFIED_TEST_MARKER -ErrorAction SilentlyContinue }
    else { $env:SABAS_VERIFIED_TEST_MARKER = $PreviousMarker }
    if (Test-Path -LiteralPath $TempRoot) { Remove-Item -Recurse -Force -LiteralPath $TempRoot }
}
