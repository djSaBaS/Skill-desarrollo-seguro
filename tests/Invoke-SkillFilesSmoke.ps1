param([string]$BundleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $BundleRoot 'scripts/SabasSkillFiles.ps1')
$Root = Join-Path ([IO.Path]::GetTempPath()) ('sabas-skill-files-' + [Guid]::NewGuid().ToString('N'))
$Source = Join-Path $Root 'source'
$Target = Join-Path $Root 'target'
$Backup1 = Join-Path $Root 'backup-one'
$Backup2 = Join-Path $Root 'backup-two'

# Override only the isolated fixture's move function to emulate an interrupted copy.
function Move-SabasSkillDirectory {
    param([string]$Source, [string]$Destination)
    if ($env:SABAS_TEST_SKILL_MOVE -eq 'fail' -and $Source -like '*.sabas-stage-*') {
        throw 'Simulated promotion failure'
    }
    [IO.Directory]::Move($Source, $Destination)
}

$OldFlag = $env:SABAS_TEST_SKILL_MOVE
try {
    $env:SABAS_TEST_SKILL_MOVE = 'pass'
    New-Item -ItemType Directory -Force -Path $Source | Out-Null
    $Manifest = Join-Path $Source 'SKILL.md'
    $Installed = Join-Path $Target 'SKILL.md'
    [IO.File]::WriteAllText($Manifest, 'previous')
    Install-SabasSkillFiles -Source $Source -Destination $Target -BackupPath $Backup1
    [IO.File]::WriteAllText($Manifest, 'candidate')
    $env:SABAS_TEST_SKILL_MOVE = 'fail'
    $Caught = $false
    try { Install-SabasSkillFiles -Source $Source -Destination $Target -BackupPath $Backup1 }
    catch {
        if ($_.Exception.Message -notlike '*Simulated promotion failure*') { throw }
        $Caught = $true
    }
    if (-not $Caught -or [IO.File]::ReadAllText($Installed) -ne 'previous') {
        throw 'The old installation failed to recover.'
    }
    $env:SABAS_TEST_SKILL_MOVE = 'pass'
    Install-SabasSkillFiles -Source $Source -Destination $Target -BackupPath $Backup2
    if ([IO.File]::ReadAllText($Installed) -ne 'candidate') { throw 'Retry did not install the candidate.' }
    if ([IO.File]::ReadAllText((Join-Path $Backup2 'SKILL.md')) -ne 'previous') { throw 'Backup changed.' }
    if (@(Get-ChildItem -LiteralPath $Root -Filter 'target.sabas-*' | Where-Object PSIsContainer).Count) {
        throw 'Staging residue found after rollback.'
    }
    Write-Host 'SKILL_FILES_SMOKE: PASS'
} finally {
    if ($null -eq $OldFlag) { Remove-Item Env:SABAS_TEST_SKILL_MOVE -ErrorAction SilentlyContinue }
    else { $env:SABAS_TEST_SKILL_MOVE = $OldFlag }
    if (Test-Path -LiteralPath $Root) { Remove-Item -LiteralPath $Root -Recurse -Force }
}
