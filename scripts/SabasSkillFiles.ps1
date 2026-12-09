# Stage a complete bundled skill before replacing any installed directory.
function Move-SabasSkillDirectory {
    param([string]$Source, [string]$Destination)
    [IO.Directory]::Move($Source, $Destination)
}

function Install-SabasSkillFiles {
    param([string]$Source, [string]$Destination, [string]$BackupPath)

    if (-not (Test-Path -LiteralPath (Join-Path $Source 'SKILL.md') -PathType Leaf)) {
        throw 'Missing SKILL.md; the installed skill was not changed.'
    }
    $Parent = Split-Path -Parent $Destination
    New-Item -ItemType Directory -Force -Path $Parent | Out-Null
    $Suffix = [Guid]::NewGuid().ToString('N')
    $Stage = $Destination + '.sabas-stage-' + $Suffix
    $Previous = $Destination + '.sabas-previous-' + $Suffix
    # Keep the lock inode in place so every cooperating installer locks the same path.
    try {
        $Lock = [IO.File]::Open($Destination + '.sabas.lock', [IO.FileMode]::OpenOrCreate,
                               [IO.FileAccess]::Write, [IO.FileShare]::None)
    } catch { throw 'Another skill installation is using this destination; retry after it finishes.' }

    $OldMoved = $false
    try {
        # Copies and snapshots cannot affect the live destination before promotion.
        Copy-Item -LiteralPath $Source -Destination $Stage -Recurse -Force
        if (-not (Test-Path -LiteralPath (Join-Path $Stage 'SKILL.md') -PathType Leaf)) {
            throw 'The staged skill is incomplete; the installed skill was not changed.'
        }
        if (Test-Path -LiteralPath $Destination) {
            $Current = Get-Item -LiteralPath $Destination -Force
            if (-not $Current.PSIsContainer -or ($Current.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw 'Refusing to replace a skill destination that is not a regular directory.'
            }
            if (Test-Path -LiteralPath $BackupPath) {
                throw 'Refusing to overwrite an existing backup.'
            }
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $BackupPath) | Out-Null
            Copy-Item -LiteralPath $Destination -Destination $BackupPath -Recurse -Force
            Move-SabasSkillDirectory -Source $Destination -Destination $Previous
            $OldMoved = $true
        }

        try { Move-SabasSkillDirectory -Source $Stage -Destination $Destination }
        catch {
            if ($OldMoved) {
                # Never delete a replacement created by a non-cooperating process.
                if (Test-Path -LiteralPath $Destination) {
                    throw "Promotion failed; previous skill preserved at $Previous. Backup: $BackupPath"
                }
                try { Move-SabasSkillDirectory -Source $Previous -Destination $Destination }
                catch { throw "Restore failed; previous skill preserved at $Previous. Backup: $BackupPath" }
            }
            throw
        }
        # The installed directory and durable backup are both present before cleanup.
        if ($OldMoved) { Remove-Item -LiteralPath $Previous -Recurse -Force }
    } finally {
        try {
            if (Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage -Recurse -Force }
        } finally { $Lock.Dispose() }
    }
}

# Capture literal relative paths, including hidden files and empty directories.
# Refuse links before descending: a backup must not follow data outside its tree.
function Get-SabasBackupSnapshot {
    param([string]$Path)
    $Root = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    $Pending = New-Object 'System.Collections.Generic.Stack[System.IO.FileSystemInfo]'
    $Rows = New-Object 'System.Collections.Generic.List[string]'
    $Pending.Push($Root)
    while ($Pending.Count -gt 0) {
        $Item = $Pending.Pop()
        if ($Item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw "Verified backup does not support links or reparse points: $($Item.FullName)"
        }
        $Relative = if ($Item.FullName -ceq $Root.FullName) { '' } else {
            $Item.FullName.Substring($Root.FullName.Length + 1)
        }
        if ($Item -is [System.IO.DirectoryInfo]) {
            $Rows.Add("D:$Relative")
            foreach ($Child in (Get-ChildItem -LiteralPath $Item.FullName -Force -ErrorAction Stop)) {
                $Pending.Push($Child)
            }
        }
        else {
            $Hash = (Get-FileHash -LiteralPath $Item.FullName -Algorithm SHA256 -ErrorAction Stop).Hash
            $Rows.Add("F:${Hash}:$Relative")
        }
    }
    $Rows.Sort([System.StringComparer]::Ordinal)
    $Rows.ToArray()
}

function Assert-SabasBackupMatch {
    param([string[]]$Expected, [string[]]$Actual, [string]$Path)
    if ($Expected.Count -ne $Actual.Count) { throw "Verified backup mismatch: $Path" }
    for ($Index = 0; $Index -lt $Expected.Count; $Index++) {
        if (-not [string]::Equals($Expected[$Index], $Actual[$Index], [System.StringComparison]::Ordinal)) {
            throw "Verified backup mismatch: $Path"
        }
    }
}

# Keep the copy separate from the published backup until the complete tree matches.
function Copy-SabasBackupData {
    param([string]$Source, [string]$Destination)
    Copy-Item -LiteralPath $Source -Destination $Destination -Recurse -Force -ErrorAction Stop
}

function Remove-SabasItemWithVerifiedBackup {
    param([string]$Source, [string]$BackupPath)
    $Before = @(Get-SabasBackupSnapshot -Path $Source)
    $Staged = "$BackupPath.partial-$([Guid]::NewGuid().ToString('N'))"
    Copy-SabasBackupData -Source $Source -Destination $Staged
    Assert-SabasBackupMatch -Expected $Before -Actual @(Get-SabasBackupSnapshot -Path $Staged) -Path $Staged

    # Rename without replacing an existing backup; a failure leaves the source intact.
    if ((Get-Item -LiteralPath $Staged -Force -ErrorAction Stop).PSIsContainer) {
        [System.IO.Directory]::Move($Staged, $BackupPath)
    }
    else {
        [System.IO.File]::Move($Staged, $BackupPath)
    }
    # Recheck the live source to detect edits during the copy. This does not lock external editors.
    Assert-SabasBackupMatch -Expected $Before -Actual @(Get-SabasBackupSnapshot -Path $Source) -Path $Source
    Remove-Item -LiteralPath $Source -Recurse -Force -ErrorAction Stop
}
