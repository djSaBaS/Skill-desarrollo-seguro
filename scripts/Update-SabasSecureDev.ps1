# Declara el actualizador remoto de Sabas Secure Development.
param(
    # Selecciona uno o varios agentes que se quieren actualizar; si se omite se delega el selector al setup descargado.
    [ValidateSet('Codex', 'Hermes', 'Antigravity', 'Copilot', 'Claude', 'All')]
    [string[]]$Target,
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
# Permite que el self-test silencie las ejecuciones simuladas del actualizador.
$TimingSuppressed = $env:SABAS_SUPPRESS_TIMING -eq '1'
# Escribe el inicio de una fase con una marca temporal local de milisegundos.
function Write-SabasTimingStart {
    # Declara el nombre visible de la fase que empieza.
    param([Parameter(Mandatory = $true)][string]$Phase)
    # Evita contaminar la salida principal con las ejecuciones internas del self-test.
    if ($TimingSuppressed) { return }
    # Obtiene la hora local en un formato ordenable y preciso.
    $Timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'
    # Informa del inicio sin interferir con la salida funcional del actualizador.
    Write-Host (('[TIMING] {0} | INICIO | {1}') -f $Timestamp, $Phase)
}
# Escribe el final de una fase y detiene su cronómetro asociado.
function Write-SabasTimingEnd {
    # Declara el nombre visible de la fase y su cronómetro.
    param(
        # Declara el nombre visible de la fase medida.
        [Parameter(Mandatory = $true)][string]$Phase,
        # Declara el cronómetro que contiene la duración observada.
        [Parameter(Mandatory = $true)][System.Diagnostics.Stopwatch]$Stopwatch
    )
    # Evita contaminar la salida principal con las ejecuciones internas del self-test.
    if ($TimingSuppressed) { return }
    # Detiene el cronómetro cuando la fase ha terminado.
    $Stopwatch.Stop()
    # Obtiene la hora local exacta del final de la fase.
    $Timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'
    # Formatea la duración para que sea legible en PowerShell 5.1.
    $Duration = $Stopwatch.Elapsed.ToString('hh\:mm\:ss\.fff')
    # Informa del final y de la duración observada.
    Write-Host (('[TIMING] {0} | FIN | {1} | duración {2}') -f $Timestamp, $Phase, $Duration)
}
# Inicia el cronómetro global antes de crear la carpeta temporal.
$TotalStopwatch = [System.Diagnostics.Stopwatch]::StartNew()
# Informa de la hora exacta en que empieza la actualización completa.
Write-SabasTimingStart -Phase 'Actualización total'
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
    # Inicia el cronómetro de obtención y verificación del bundle.
    $BundleAcquisitionStopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    # Informa de la fase que incluye descarga, copia o verificación independiente.
    Write-SabasTimingStart -Phase 'Obtención y verificación del bundle'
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
    # Informa de la duración de la obtención antes de comenzar la extracción.
    Write-SabasTimingEnd -Phase 'Obtención y verificación del bundle' -Stopwatch $BundleAcquisitionStopwatch
    # Exige la estructura normal de un archivo fuente de GitHub, no nombres coincidentes en subdirectorios.
    $ExtractRoot = Join-Path $TempRoot 'extracted'
    # Inicia el cronómetro de extracción, self-test y validación previa.
    $BundleValidationStopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    # Informa de la fase de preparación segura del bundle.
    Write-SabasTimingStart -Phase 'Extracción y validación previa del bundle'
    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractRoot
    $TopEntries = @(Get-ChildItem -LiteralPath $ExtractRoot -Force)
    if ($TopEntries.Count -ne 1 -or -not $TopEntries[0].PSIsContainer) {
        throw 'Expected a single top-level bundle directory.'
    }
    $SetupScript = Join-Path $TopEntries[0].FullName 'scripts/Setup-SabasSecureDev.ps1'
    if (-not (Test-Path -LiteralPath $SetupScript -PathType Leaf)) {
        throw 'Missing scripts/Setup-SabasSecureDev.ps1 in the bundle root.'
    }
    # Define la raíz exacta del bundle que se va a instalar después de validarlo.
    $BundleRoot = $TopEntries[0].FullName
    # Localiza el self-test distribuido dentro del bundle ya extraído.
    $BundleSelfTest = Join-Path $BundleRoot 'scripts/Test-SabasSecureDev.ps1'
    # Exige el self-test antes de ejecutar cualquier setup para un destino.
    if (-not (Test-Path -LiteralPath $BundleSelfTest -PathType Leaf)) { throw 'Missing scripts/Test-SabasSecureDev.ps1 in the bundle root.' }
    # Valida una sola vez el bundle completo y sus flujos portables antes de instalar varios destinos.
    & $BundleSelfTest -BundleRoot $BundleRoot
    # Detiene la actualización si la validación única del bundle falla.
    if (-not $?) { throw 'Sabas Secure Development bundle self-test failed before installation.' }
    # Informa de la duración de la extracción y validación previa.
    Write-SabasTimingEnd -Phase 'Extracción y validación previa del bundle' -Stopwatch $BundleValidationStopwatch
    # Normaliza los destinos recibidos y elimina entradas vacías sin alterar el comportamiento interactivo heredado.
    $RequestedTargets = @($Target | Where-Object { -not [string]::IsNullOrWhiteSpace([string]$_) })
    # Crea el plan de setup que reutilizará la misma descarga y validación.
    $TargetPlan = New-Object System.Collections.Generic.List[string]
    # Conserva el selector interactivo cuando no se especificó ningún destino.
    if ($RequestedTargets.Count -eq 0) {
        # Añade una entrada vacía que hace que el setup descargado muestre su menú.
        $TargetPlan.Add('')
    }
    else {
        # Recorre los destinos en el orden solicitado.
        foreach ($RequestedTarget in $RequestedTargets) {
            # Evita ejecutar un destino repetido cuando el usuario combina argumentos o usa All varias veces.
            if (-not $TargetPlan.Contains([string]$RequestedTarget)) { $TargetPlan.Add([string]$RequestedTarget) }
        }
        # All ya cubre Codex, Hermes y Antigravity en una sola ejecución del setup.
        if ($TargetPlan.Contains('All')) {
            # Elimina únicamente los destinos que All instala internamente.
            foreach ($CoveredTarget in @('Codex', 'Hermes', 'Antigravity')) { [void]$TargetPlan.Remove($CoveredTarget) }
        }
    }
    # Ejecuta una vez cada destino del plan reutilizando el bundle prevalidado.
    foreach ($PlannedTarget in $TargetPlan) {
        # Inicia el cronómetro independiente del destino actual.
        $TargetStopwatch = [System.Diagnostics.Stopwatch]::StartNew()
        # Informa de la hora en que empieza el destino actual.
        Write-SabasTimingStart -Phase (('Destino {0}') -f $PlannedTarget)
        # Prepara argumentos independientes para que cada setup reciba un único destino válido.
        $SetupArguments = @{
            # Fuerza el modo idempotente de actualización.
            Action = 'Update'
            # Transfiere el perfil externo.
            ExternalProfile = $ExternalProfile
            # Indica que el actualizador ya ejecutó la validación completa del bundle.
            PrevalidatedBundle = $true
        }
        # Transfiere el destino cuando el plan contiene una selección explícita.
        if (-not [string]::IsNullOrWhiteSpace($PlannedTarget)) { $SetupArguments['Target'] = $PlannedTarget }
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
        try {
            # Ejecuta el setup descargado sin repetir el self-test ya completado por este actualizador.
            & $SetupScript @SetupArguments
            # Detiene si un destino concreto devolvió un fallo.
            if (-not $?) { throw "Sabas update failed for target '$PlannedTarget'." }
        }
        finally {
            # Informa de la duración aunque el destino haya terminado con error.
            Write-SabasTimingEnd -Phase (('Destino {0}') -f $PlannedTarget) -Stopwatch $TargetStopwatch
        }
    }
}
finally {
    try {
        # Elimina siempre la carpeta temporal para no dejar copias del bundle.
        if (Test-Path $TempRoot) { Remove-Item -Recurse -Force -LiteralPath $TempRoot }
    }
    finally {
        # Localiza el cronómetro de obtención si esa fase terminó por una excepción.
        $AcquisitionVariable = Get-Variable -Name 'BundleAcquisitionStopwatch' -ErrorAction SilentlyContinue
        # Cierra la fase de obtención para conservar su duración también en error.
        if (($null -ne $AcquisitionVariable) -and $AcquisitionVariable.Value.IsRunning) {
            Write-SabasTimingEnd -Phase 'Obtención y verificación del bundle' -Stopwatch $AcquisitionVariable.Value
        }
        # Localiza el cronómetro de validación si la extracción terminó por una excepción.
        $ValidationVariable = Get-Variable -Name 'BundleValidationStopwatch' -ErrorAction SilentlyContinue
        # Cierra la fase de validación para conservar su duración también en error.
        if (($null -ne $ValidationVariable) -and $ValidationVariable.Value.IsRunning) {
            Write-SabasTimingEnd -Phase 'Extracción y validación previa del bundle' -Stopwatch $ValidationVariable.Value
        }
        # Informa de la duración total incluso si una fase ha fallado.
        Write-SabasTimingEnd -Phase 'Actualización total' -Stopwatch $TotalStopwatch
    }
}
