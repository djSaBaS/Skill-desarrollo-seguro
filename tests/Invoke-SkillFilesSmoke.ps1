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
    # Simulate copies that return normally but are incomplete or corrupted.
    function Copy-SabasBackupData {
        param([string]$Source, [string]$Destination)
        Copy-Item -LiteralPath $Source -Destination $Destination -Recurse -Force -ErrorAction Stop
        if ($script:BackupFault -eq 'missing') { Remove-Item -LiteralPath (Join-Path $Destination '.hidden') -Force }
        if ($script:BackupFault -eq 'corrupt') { [IO.File]::WriteAllText((Join-Path $Destination 'SKILL.md'), 'damaged') }
        if ($script:BackupFault -eq 'changed') { [IO.File]::WriteAllText((Join-Path $Source 'SKILL.md'), 'local edit') }
    }
    [IO.File]::WriteAllText((Join-Path $Target '.hidden'), 'hidden bytes')
    New-Item -ItemType Directory -Path (Join-Path $Target 'empty') | Out-Null
    foreach ($Fault in @('missing', 'corrupt', 'changed')) {
        $script:BackupFault = $Fault
        $RemovalBackup = Join-Path $Root "uninstall-$Fault"
        $Caught = $false
        try { Remove-SabasItemWithVerifiedBackup -Source $Target -BackupPath $RemovalBackup }
        catch {
            if ($_.Exception.Message -notlike '*Verified backup mismatch*') { throw }
            $Caught = $true
        }
        $ExpectedContents = if ($Fault -eq 'changed') { 'local edit' } else { 'candidate' }
        if (-not $Caught -or [IO.File]::ReadAllText($Installed) -cne $ExpectedContents) {
            throw "Uninstall did not preserve the source on $Fault."
        }
        if ($Fault -ne 'changed' -and (Test-Path -LiteralPath $RemovalBackup)) {
            throw 'An incomplete backup was published.'
        }
    }
    $script:BackupFault = 'none'
    $RemovalBackup = Join-Path $Root 'uninstall-verified'
    Remove-SabasItemWithVerifiedBackup -Source $Target -BackupPath $RemovalBackup
    if ((Test-Path -LiteralPath $Target) -or
        [IO.File]::ReadAllText((Join-Path $RemovalBackup 'SKILL.md')) -cne 'local edit' -or
        [IO.File]::ReadAllText((Join-Path $RemovalBackup '.hidden')) -cne 'hidden bytes' -or
        -not (Test-Path -LiteralPath (Join-Path $RemovalBackup 'empty') -PathType Container)) {
        throw 'Verified uninstall did not preserve the complete tree.'
    }
    $SingleFile = Join-Path $Root 'runtime.py'
    $SingleBackup = Join-Path $Root 'runtime.py.bak'
    [IO.File]::WriteAllText($SingleFile, 'runtime')
    Remove-SabasItemWithVerifiedBackup -Source $SingleFile -BackupPath $SingleBackup
    if ((Test-Path -LiteralPath $SingleFile) -or [IO.File]::ReadAllText($SingleBackup) -cne 'runtime') {
        throw 'Verified uninstall did not preserve the standalone file.'
    }
    # Existing unknown trees (even partial or bearing a legacy marker) stay untouched.
    $SupportSource = Join-Path $Root 'support-source'
    $Support = Join-Path $Root 'usuario-torpe-qa'
    $SupportBackup = Join-Path $Root 'support-backup'
    $SupportMarker = '.sabas-bundled-support.json'
    New-Item -ItemType Directory -Path $SupportSource, $Support | Out-Null
    [IO.File]::WriteAllText((Join-Path $SupportSource 'SKILL.md'), 'v1')
    [IO.File]::WriteAllText((Join-Path $SupportSource 'guide.md'), 'guide')
    [IO.File]::WriteAllText((Join-Path $Support $SupportMarker),
        '{"bundle":"sabas-secure-development","support_skill":"usuario-torpe-qa"}')
    if ((Install-SabasManagedSupport -Source $SupportSource -Destination $Support -BackupPath $SupportBackup) -notlike 'preserved*' -or
        (Test-Path -LiteralPath (Join-Path $Support 'SKILL.md'))) {
        throw 'Unknown or incomplete support tree was not preserved.'
    }
    Remove-Item -LiteralPath $Support -Recurse -Force
    if ((Install-SabasManagedSupport -Source $SupportSource -Destination $Support -BackupPath $SupportBackup) -notlike 'installed*' -or
        (Install-SabasManagedSupport -Source $SupportSource -Destination $Support -BackupPath $SupportBackup) -notlike 'already current*') {
        throw 'Managed support fresh install or no-op failed.'
    }
    [IO.File]::WriteAllText((Join-Path $SupportSource 'SKILL.md'), 'v2')
    [IO.File]::WriteAllText((Join-Path $Support 'guide.md'), 'private edit')
    if ((Install-SabasManagedSupport -Source $SupportSource -Destination $Support -BackupPath $SupportBackup) -notlike 'preserved*' -or
        [IO.File]::ReadAllText((Join-Path $Support 'guide.md')) -cne 'private edit' -or
        (Test-Path -LiteralPath $SupportBackup)) {
        throw 'A local support edit was not preserved.'
    }
    [IO.File]::WriteAllText((Join-Path $Support 'guide.md'), 'guide')
    if ((Install-SabasManagedSupport -Source $SupportSource -Destination $Support -BackupPath $SupportBackup) -notlike 'updated*' -or
        [IO.File]::ReadAllText((Join-Path $Support 'SKILL.md')) -cne 'v2' -or
        [IO.File]::ReadAllText((Join-Path $SupportBackup 'SKILL.md')) -cne 'v1') {
        throw 'Pristine managed support update or rollback copy failed.'
    }
    Write-Host 'SKILL_FILES_SMOKE: PASS'
} finally {
    if ($null -eq $OldFlag) { Remove-Item Env:SABAS_TEST_SKILL_MOVE -ErrorAction SilentlyContinue }
    else { $env:SABAS_TEST_SKILL_MOVE = $OldFlag }
    if (Test-Path -LiteralPath $Root) { Remove-Item -LiteralPath $Root -Recurse -Force }
}
