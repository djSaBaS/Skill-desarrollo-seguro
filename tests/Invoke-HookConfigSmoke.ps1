param([string]$BundleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $BundleRoot 'scripts/SabasHookConfig.ps1')
$Root = Join-Path ([IO.Path]::GetTempPath()) ('sabas-hooks-test-' + [Guid]::NewGuid().ToString('N'))
$Hooks = Join-Path $Root 'hooks.json'
$Backup = Join-Path $Root 'backup.json'
$Utf8 = New-Object Text.UTF8Encoding($false, $true)
$Unicode = ([string][char]0x00F3)
$Payload = '{"description":"validaci' + $Unicode + 'n","hooks":{}}'

function Require-Failure {
    param([scriptblock]$Operation)
    try { & $Operation } catch { return }
    throw 'Expected hook operation to fail without rewriting user bytes.'
}

try {
    New-Item -ItemType Directory -Force -Path $Root | Out-Null
    $Original = [byte[]](@(239, 187, 191) + $Utf8.GetBytes($Payload))
    [IO.File]::WriteAllBytes($Hooks, $Original)
    Invoke-SabasHookConfigLocked -Path $Hooks -Operation {
        $Snapshot = Get-SabasHookSnapshot -Path $Hooks
        if (-not $Snapshot.Bom) { throw 'BOM fixture not recognized.' }
        Publish-SabasHookJson -Path $Hooks -Text $Snapshot.Text -Snapshot $Snapshot -BackupPath $Backup
    }
    $Final = Get-SabasHookSnapshot -Path $Hooks
    if ($Final.Bom -or $Final.Text -cne $Payload) { throw 'UTF-8 or Unicode changed.' }
    if ((Get-SabasHookBytesHash ([IO.File]::ReadAllBytes($Backup))) -ne (Get-SabasHookBytesHash $Original)) {
        throw 'Backup did not preserve the exact previous bytes.'
    }

    # Refuse another Sabas writer while the first one owns the lock.
    Invoke-SabasHookConfigLocked -Path $Hooks -Operation {
        Require-Failure { Invoke-SabasHookConfigLocked -Path $Hooks -Operation { [IO.File]::WriteAllText($Hooks, 'should-not-run', $Utf8) } }
    }
    if ((Get-SabasHookSnapshot -Path $Hooks).Text -cne $Payload) { throw 'Concurrent operation entered.' }
    # Detect a new valid configuration that changed after the initial read.
    $Old = Get-SabasHookSnapshot -Path $Hooks
    [IO.File]::WriteAllText($Hooks, '{"description":"external"}', $Utf8)
    $Before = (Get-SabasHookSnapshot -Path $Hooks).Sha
    Require-Failure { Publish-SabasHookJson -Path $Hooks -Text $Payload -Snapshot $Old -BackupPath $Backup }
    if ((Get-SabasHookSnapshot -Path $Hooks).Sha -ne $Before) { throw 'External edit was overwritten.' }

    # Truncated JSON and UTF-16 both remain byte-for-byte unchanged.
    foreach ($Case in @('truncated', 'utf16', 'empty')) {
        [byte[]]$Bad = @()
        if ($Case -eq 'truncated') { $Bad = $Utf8.GetBytes('{"hooks":') }
        if ($Case -eq 'utf16') { $Bad = [byte[]](@(255, 254) + [Text.Encoding]::Unicode.GetBytes($Payload)) }
        [IO.File]::WriteAllBytes($Hooks, $Bad)
        $BadHash = Get-SabasHookBytesHash ([IO.File]::ReadAllBytes($Hooks))
        Require-Failure { Get-SabasHookSnapshot -Path $Hooks }
        if ((Get-SabasHookBytesHash ([IO.File]::ReadAllBytes($Hooks))) -ne $BadHash) { throw 'Invalid data changed.' }
    }
    if (@(Get-ChildItem -LiteralPath $Root -Filter '*.tmp' -Force).Count) { throw 'Temporary file was not cleaned.' }
    Write-Host 'HOOK_CONFIG_SMOKE: PASS'
} finally {
    if (Test-Path -LiteralPath $Root) { Remove-Item -LiteralPath $Root -Recurse -Force }
}
