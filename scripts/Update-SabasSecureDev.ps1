# Declara el actualizador remoto de Sabas Secure Development.
param(
    # Selecciona el agente que se quiere actualizar; si se omite se delega el selector al setup descargado.
    [ValidateSet('Codex', 'Hermes', 'Antigravity', 'Copilot', 'Claude', 'All')]
    [string]$Target,
    # Permite actualizar únicamente Seguridad, Eficiencia o Lanzamiento.
    [ValidateSet('Security', 'Efficiency', 'Release', 'ModelAdvisor', 'AiThreatModel', 'All')]
    [string[]]$Components,
    # Selecciona la rama o referencia pública que se descargará.
    [string]$Ref = 'main',
    # Identifica el commit aprobado tanto en modo digest como firmado.
    [ValidatePattern('^[0-9a-fA-F]{40}$')]
    [string]$Commit,
    # Verifica los bytes exactos del ZIP antes de extraerlo o ejecutar código.
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedSha256,
    # Usa el ZIP interior publicado por el flujo de atestacion; no descarga otro archivo.
    [ValidateNotNullOrEmpty()][string]$SignedCandidatePath,
    # Solicita actualizar también las skills defensivas externas de Codex/Hermes.
    [switch]$InstallExternalSkills,
    # Selecciona el perfil defensivo externo.
    [ValidateSet('web', 'api', 'devsecops', 'all')]
    [string]$ExternalProfile = 'all',
    # Actualiza el bloque global AGENTS de Codex.
    [switch]$UpdateGlobalAgents,
    # Instala o refresca el Stop Hook de Codex.
    [switch]$InstallCompletionHook,
    # Permite reemplazos explícitos protegidos por el instalador.
    [switch]$Force
)

# Activa comprobaciones estrictas.
Set-StrictMode -Version Latest
# Convierte errores no terminantes en excepciones.
$ErrorActionPreference = 'Stop'
# Define el repositorio oficial que se usará como origen.
$Repository = 'djSaBaS/Skill-desarrollo-seguro'
$HasCommit = $PSBoundParameters.ContainsKey('Commit')
$HasDigest = $PSBoundParameters.ContainsKey('ExpectedSha256')
$HasSignedCandidate = $PSBoundParameters.ContainsKey('SignedCandidatePath')
if ($HasSignedCandidate -and ((-not $HasCommit) -or $HasDigest -or $PSBoundParameters.ContainsKey('Ref'))) {
    throw '-SignedCandidatePath requires -Commit and cannot be combined with -Ref or -ExpectedSha256.'
}
if ($HasCommit -and $PSBoundParameters.ContainsKey('Ref')) {
    throw 'Choose either -Commit or -Ref, not both.'
}
if ($HasCommit -and (-not $HasDigest) -and (-not $HasSignedCandidate)) {
    throw '-Commit requires -ExpectedSha256 from an independent trusted record.'
}
# No se confunde una rama, tag o commit con la autenticidad del ZIP descargado.
$RequestedRef = if ($HasCommit) { $Commit.ToLowerInvariant() } else { $Ref }
if ([string]::IsNullOrWhiteSpace($RequestedRef)) { throw 'The update reference cannot be empty.' }
if ((-not $HasDigest) -and (-not $HasSignedCandidate)) {
    Write-Warning 'Community mode: HTTPS from GitHub without independent archive verification. Use -Commit with -ExpectedSha256 for a verified update.'
}
# Crea una carpeta temporal aislada para la actualización.
$TempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("sabas-update-" + [Guid]::NewGuid().ToString('N'))
# Define el ZIP temporal descargado.
$ArchivePath = Join-Path $TempRoot 'bundle.zip'
# Crea la carpeta temporal antes de descargar.
New-Item -ItemType Directory -Force -Path $TempRoot | Out-Null

# Garantiza limpieza temporal incluso cuando falle la actualización.
try {
    if ($HasSignedCandidate) {
        # Verify the same staged bytes that we will extract, not the caller's mutable path.
        $CandidateFile = Get-Item -LiteralPath $SignedCandidatePath -Force -ErrorAction Stop
        if (($CandidateFile -isnot [System.IO.FileInfo]) -or
            ($CandidateFile.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
            throw 'The signed candidate must be a regular local ZIP file.'
        }
        Copy-Item -LiteralPath $CandidateFile.FullName -Destination $ArchivePath -ErrorAction Stop
        $GitHubCli = Get-Command gh -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $GitHubCli) { throw 'GitHub CLI (gh) with attestation support is required for signed updates.' }
        $StagedDigest = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash
        $Identity = @(
            'attestation', 'verify', $ArchivePath,
            '--repo', $Repository,
            '--signer-workflow', "$Repository/.github/workflows/attest-candidate.yml",
            '--source-ref', 'refs/heads/main',
            '--source-digest', $RequestedRef,
            '--deny-self-hosted-runners',
            '--hostname', 'github.com'
        )
        foreach ($Predicate in @('https://slsa.dev/provenance/v1', 'https://cyclonedx.org/bom')) {
            # Windows PowerShell may turn native stderr into an error; decide using the exit code.
            $PreviousErrorActionPreference = $ErrorActionPreference
            try {
                $ErrorActionPreference = 'Continue'
                $global:LASTEXITCODE = $null
                & $GitHubCli.Source @Identity '--predicate-type' $Predicate
                $VerificationExitCode = $LASTEXITCODE
            }
            finally {
                $ErrorActionPreference = $PreviousErrorActionPreference
            }
            if ($null -eq $VerificationExitCode -or $VerificationExitCode -ne 0) {
                throw "Signed candidate verification failed for ${Predicate}; the archive was not extracted or executed."
            }
        }
        if ((Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash -cne $StagedDigest) {
            throw 'Signed candidate bytes changed during verification; the archive was not extracted or executed.'
        }
    }
    else {
        # Codifica la referencia para incorporarla de forma segura a la URL.
        $EscapedRef = [Uri]::EscapeDataString($RequestedRef)
        # Construye la URL de archivo soportada por GitHub para ramas, tags y commits.
        $ArchiveUrl = "https://github.com/$Repository/archive/$EscapedRef.zip"
        # Informa del origen sin mostrar credenciales porque la actualización usa únicamente HTTPS público.
        Write-Host "Downloading Sabas bundle: $Repository@$RequestedRef"
        # Descarga el bundle público.
        Invoke-WebRequest -Uri $ArchiveUrl -OutFile $ArchivePath -UseBasicParsing
    }
    # Exige que la descarga haya creado un archivo no vacío.
    if ((-not (Test-Path $ArchivePath)) -or ((Get-Item $ArchivePath).Length -eq 0)) { throw 'Downloaded update archive is empty.' }
    # La digestión ocurre en el actualizador local, no en código procedente del ZIP.
    if ($HasDigest) {
        $ActualSha256 = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash
        if (-not [string]::Equals($ExpectedSha256, $ActualSha256, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Download SHA-256 mismatch; the archive was not extracted or executed.'
        }
    }
    # Exige la estructura normal de un archivo fuente de GitHub, no nombres coincidentes en subdirectorios.
    $ExtractRoot = Join-Path $TempRoot 'extracted'
    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractRoot
    $TopEntries = @(Get-ChildItem -LiteralPath $ExtractRoot -Force)
    if ($TopEntries.Count -ne 1 -or -not $TopEntries[0].PSIsContainer) {
        throw 'Expected a single top-level bundle directory.'
    }
    $SetupScript = Join-Path $TopEntries[0].FullName 'scripts/Setup-SabasSecureDev.ps1'
    if (-not (Test-Path -LiteralPath $SetupScript -PathType Leaf)) {
        throw 'Missing scripts/Setup-SabasSecureDev.ps1 in the bundle root.'
    }
    # Prepara argumentos de actualización.
    $SetupArguments = @{
        # Fuerza el modo idempotente de actualización.
        Action = 'Update'
        # Transfiere el perfil externo.
        ExternalProfile = $ExternalProfile
    }
    # Transfiere el destino únicamente cuando fue indicado.
    if (-not [string]::IsNullOrWhiteSpace($Target)) { $SetupArguments['Target'] = $Target }
    # Preserva la selección funcional y su compatibilidad retroactiva cuando se omite.
    if ($PSBoundParameters.ContainsKey('Components')) { $SetupArguments['Components'] = $Components }
    # Transfiere la solicitud de skills externas.
    if ($InstallExternalSkills) { $SetupArguments['InstallExternalSkills'] = $true }
    # Transfiere la actualización de instrucciones globales.
    if ($UpdateGlobalAgents) { $SetupArguments['UpdateGlobalAgents'] = $true }
    # Transfiere la instalación del hook.
    if ($InstallCompletionHook) { $SetupArguments['InstallCompletionHook'] = $true }
    # Transfiere Force únicamente cuando se solicitó.
    if ($Force) { $SetupArguments['Force'] = $true }
    # Ejecuta el setup descargado; este valida MANIFEST y autopruebas antes de copiar componentes.
    & $SetupScript @SetupArguments
    # Detiene si la actualización devolvió un fallo.
    if (-not $?) { throw 'Sabas update failed.' }
}
finally {
    # Elimina siempre la carpeta temporal para no dejar copias del bundle.
    if (Test-Path $TempRoot) { Remove-Item -Recurse -Force -LiteralPath $TempRoot }
}
