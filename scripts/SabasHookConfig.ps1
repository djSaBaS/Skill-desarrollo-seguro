# Shared only by the bundled install, repair and removal commands.
function Invoke-SabasHookConfigLocked {
    param([string]$Path, [scriptblock]$Operation)
    # All cooperating writers keep the same exclusive handle until they finish.
    # Do not unlink the lock file: another writer could acquire an unrelated inode.
    $LockPath = $Path + '.sabas.lock'
    try {
        $Lock = [IO.File]::Open($LockPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::Write, [IO.FileShare]::None)
    } catch {
        throw 'Cannot lock hooks.json for a Sabas change. Close concurrent installers and retry.'
    }
    try { & $Operation } finally { $Lock.Dispose() }
}

function Get-SabasHookSnapshot {
    param([string]$Path)
    if (-not [IO.File]::Exists($Path)) {
        return @{ Exists = $false; Bytes = [byte[]]@(); Text = '{}'; Bom = $false; Sha = '' }
    }
    $Bytes = [IO.File]::ReadAllBytes($Path)
    $Bom = $Bytes.Length -ge 3 -and $Bytes[0] -eq 239 -and $Bytes[1] -eq 187 -and $Bytes[2] -eq 191
    $Offset = if ($Bom) { 3 } else { 0 }
    $Utf8 = New-Object System.Text.UTF8Encoding($false, $true)
    try { $Text = $Utf8.GetString($Bytes, $Offset, $Bytes.Length - $Offset) }
    catch { throw 'hooks.json is not valid UTF-8. Existing configuration was preserved.' }
    # Empty, truncated, non-object and non-UTF-8 files are never repaired silently.
    if (-not $Text.TrimStart().StartsWith('{') -or -not $Text.TrimEnd().EndsWith('}')) {
        throw 'hooks.json must contain a complete JSON object. Existing configuration was preserved.'
    }
    $null = $Text | ConvertFrom-Json -ErrorAction Stop
    return @{ Exists = $true; Bytes = $Bytes; Text = $Text; Bom = $Bom; Sha = (Get-SabasHookBytesHash $Bytes) }
}

function Get-SabasHookBytesHash {
    param([byte[]]$Bytes)
    $Sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($Sha.ComputeHash($Bytes)).Replace('-', '') }
    finally { $Sha.Dispose() }
}

function Publish-SabasHookJson {
    param([string]$Path, [string]$Text, [hashtable]$Snapshot, [string]$BackupPath)
    # Reject writer-side corruption before creating the temporary file.
    $null = $Text | ConvertFrom-Json -ErrorAction Stop
    if (-not $Text.TrimStart().StartsWith('{')) { throw 'Refusing to publish non-object hooks.json.' }
    $Temp = $Path + '.sabas-' + [Guid]::NewGuid().ToString('N') + '.tmp'
    $ReplaceBackup = $Temp + '.previous'
    try {
        # Same-volume staging makes Replace/Move atomic on a supported filesystem.
        $Utf8 = New-Object System.Text.UTF8Encoding($false, $true)
        [IO.File]::WriteAllText($Temp, $Text, $Utf8)
        $Current = Get-SabasHookSnapshot -Path $Path
        if ($Snapshot.Exists -ne $Current.Exists -or $Snapshot.Sha -ne $Current.Sha) {
            throw 'hooks.json changed during the operation. Existing configuration was preserved.'
        }
        if ($Snapshot.Exists) {
            # Save the exact previous bytes, including any BOM, before publishing.
            [IO.File]::WriteAllBytes($BackupPath, $Snapshot.Bytes)
            # Replace atomically rather than truncating the user's file or falling back to Copy-Item.
            [IO.File]::Replace($Temp, $Path, $ReplaceBackup)
        } else {
            # Move never overwrites a new file created by another writer.
            [IO.File]::Move($Temp, $Path)
        }
    } finally {
        if ([IO.File]::Exists($Temp)) { [IO.File]::Delete($Temp) }
        if ([IO.File]::Exists($ReplaceBackup)) { [IO.File]::Delete($ReplaceBackup) }
    }
}

# Remove only the Sabas handler, not other handlers sharing its event group.
function Remove-SabasManagedHookEntries {
    param([object[]]$Groups)
    $Kept = @()
    $Removed = $false
    foreach ($Group in $Groups) {
        if (-not ($Group -is [System.Collections.IDictionary]) -or -not $Group.Contains('hooks')) {
            $Kept += ,$Group
            continue
        }
        $Handlers = @()
        $Changed = $false
        foreach ($Handler in @($Group['hooks'])) {
            $Own = $false
            if ($Handler -is [System.Collections.IDictionary] -and $Handler['type'] -eq 'command') {
                foreach ($Key in @('command', 'commandWindows')) {
                    $Command = [string]$Handler[$Key]
                    if ($Command.TrimEnd('"', "'") -match '[/\\]sabas_secure_stop\.py$') { $Own = $true }
                }
            }
            if ($Own) { $Changed = $true; $Removed = $true }
            else { $Handlers += ,$Handler }
        }
        if ($Changed) { $Group['hooks'] = $Handlers }
        if (-not $Changed -or $Handlers.Count -gt 0) { $Kept += ,$Group }
    }
    return @{ Groups = $Kept; Removed = $Removed }
}
