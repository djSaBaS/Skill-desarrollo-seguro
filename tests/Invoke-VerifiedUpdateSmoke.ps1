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

# Intercept the one native lookup in this fixture; the updater still builds the real
# command line and refuses both predicate failures before touching the payload.
function Get-Command {
    param([string]$Name, $CommandType, $ErrorAction)
    if ($Name -ceq 'gh' -and $CommandType -ceq 'Application') {
        return [pscustomobject]@{ Source = (Join-Path (Split-Path -Parent $env:SABAS_VERIFIED_TEST_MARKER) 'gh-fixture.ps1') }
    }
    Microsoft.PowerShell.Core\Get-Command @PSBoundParameters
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
    # Define un self-test controlado para demostrar que el actualizador lo ejecuta antes del setup.
    $BundleSelfTest = Join-Path $Scripts 'Test-SabasSecureDev.ps1'
    # Mantiene el fixture aislado de Python, red y agentes reales.
    @'
param($BundleRoot)
Write-Output "FIXTURE_BUNDLE_SELF_TEST: PASS"
'@ | Set-Content -LiteralPath $BundleSelfTest -Encoding ascii
    @'
param($Action, $ExternalProfile, $Target, $Components, [switch]$PrevalidatedBundle)
$Existing = if (Test-Path -LiteralPath $env:SABAS_VERIFIED_TEST_MARKER) { [IO.File]::ReadAllText($env:SABAS_VERIFIED_TEST_MARKER) } else { '' }
$Line = "$Action|$Target|$Components|Prevalidated=$PrevalidatedBundle"
if ([string]::IsNullOrWhiteSpace($Existing)) { [IO.File]::WriteAllText($env:SABAS_VERIFIED_TEST_MARKER, $Line) }
else { [IO.File]::AppendAllText($env:SABAS_VERIFIED_TEST_MARKER, "`n$Line") }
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
    if ([IO.File]::ReadAllText($env:SABAS_VERIFIED_TEST_MARKER) -ne 'Update|Codex|ModelAdvisor|Prevalidated=True') { throw 'Setup or arguments not verified.' }
    # Verifica que varios destinos reutilicen la misma descarga y validación del bundle.
    [IO.File]::WriteAllText($env:SABAS_VERIFIED_TEST_MARKER, '')
    & $Updater -Commit $Commit -ExpectedSha256 $SHA.ToLowerInvariant() -Target @('Copilot', 'Claude') -Components ModelAdvisor
    $BatchLines = @([IO.File]::ReadAllLines($env:SABAS_VERIFIED_TEST_MARKER) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
    if ($BatchLines.Count -ne 2) { throw 'Batch update did not invoke exactly two planned targets.' }
    if ($BatchLines -notcontains 'Update|Copilot|ModelAdvisor|Prevalidated=True') { throw 'Batch update missed Copilot.' }
    if ($BatchLines -notcontains 'Update|Claude|ModelAdvisor|Prevalidated=True') { throw 'Batch update missed Claude.' }
    # No extraction or fallback should occur on either signature failure.
    @'
$Root = Split-Path -Parent $env:SABAS_VERIFIED_TEST_MARKER
$Mode = [IO.File]::ReadAllText((Join-Path $Root 'gh-mode'))
$Archive = $args[2]
$Predicate = $args[-1]
$Expected = @(
    'attestation', 'verify', $Archive,
    '--repo', 'djSaBaS/Skill-desarrollo-seguro',
    '--signer-workflow', 'djSaBaS/Skill-desarrollo-seguro/.github/workflows/attest-candidate.yml',
    '--source-ref', 'refs/heads/main',
    '--source-digest', ('a' * 40),
    '--deny-self-hosted-runners',
    '--hostname', 'github.com',
    '--predicate-type', $Predicate
)
if (($args -join '|') -cne ($Expected -join '|')) { throw 'Unexpected signer constraints.' }
if ($Archive -ceq (Join-Path $Root 'fixture.zip')) { throw 'Expected a separate staged copy.' }
if (Test-Path -LiteralPath (Join-Path (Split-Path -Parent $Archive) 'extracted')) { throw 'Early extraction.' }
[IO.File]::AppendAllText((Join-Path $Root 'gh-log'), "$Predicate`n")
if ($Mode -ceq 'mutate' -and $Predicate -like '*cyclonedx*') { [IO.File]::AppendAllText($Archive, 'changed') }
if (($Mode -ceq 'provenance' -and $Predicate -like '*slsa*') -or
    ($Mode -ceq 'sbom' -and $Predicate -like '*cyclonedx*')) { exit 1 }
exit 0
'@ | Set-Content -LiteralPath (Join-Path $TempRoot 'gh-fixture.ps1') -Encoding ascii
    Remove-Item -LiteralPath $RequestLog, $env:SABAS_VERIFIED_TEST_MARKER
    Expect-Error { & $Updater -SignedCandidatePath $FixtureZip } 'requires -Commit'
    Expect-Error { & $Updater -SignedCandidatePath $FixtureZip -Commit $Commit -Ref main } 'cannot be combined'
    Expect-Error { & $Updater -SignedCandidatePath $FixtureZip -Commit $Commit -ExpectedSha256 $SHA } 'cannot be combined'
    $ModePath = Join-Path $TempRoot 'gh-mode'
    $LogPath = Join-Path $TempRoot 'gh-log'
    foreach ($Case in @('provenance', 'sbom', 'mutate', 'success')) {
        [IO.File]::WriteAllText($ModePath, $Case)
        [IO.File]::WriteAllText($LogPath, '')
        if ($Case -ceq 'success') {
            & $Updater -SignedCandidatePath $FixtureZip -Commit $Commit -Target Codex -Components ModelAdvisor
            if ([IO.File]::ReadAllText($env:SABAS_VERIFIED_TEST_MARKER) -cne 'Update|Codex|ModelAdvisor|Prevalidated=True') {
                throw 'Signed setup or arguments not verified.'
            }
        }
        else {
            Expect-Error { & $Updater -SignedCandidatePath $FixtureZip -Commit $Commit } 'was not extracted or executed'
            if (Test-Path -LiteralPath $env:SABAS_VERIFIED_TEST_MARKER) { throw 'Unverified signed setup ran.' }
        }
        $Predicates = @('https://slsa.dev/provenance/v1')
        if ($Case -cne 'provenance') { $Predicates += 'https://cyclonedx.org/bom' }
        if (([IO.File]::ReadAllLines($LogPath) -join '|') -cne ($Predicates -join '|')) {
            throw "Unexpected predicates for $Case."
        }
        if (Test-Path -LiteralPath $RequestLog) { throw 'Signed update fell back to download.' }
    }
    Write-Host 'VERIFIED_UPDATE_SMOKE: PASS'
}
finally {
    if ($null -eq $PreviousMarker) { Remove-Item Env:SABAS_VERIFIED_TEST_MARKER -ErrorAction SilentlyContinue }
    else { $env:SABAS_VERIFIED_TEST_MARKER = $PreviousMarker }
    if (Test-Path -LiteralPath $TempRoot) { Remove-Item -Recurse -Force -LiteralPath $TempRoot }
}
