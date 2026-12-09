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
