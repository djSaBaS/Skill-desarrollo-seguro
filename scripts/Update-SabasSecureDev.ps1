# Declara el actualizador remoto de Sabas Secure Development.
param(
    # Selecciona el agente que se quiere actualizar; si se omite se delega el selector al setup descargado.
    [ValidateSet('Codex', 'Hermes', 'Antigravity', 'All')]
    [string]$Target,
    # Permite actualizar únicamente Seguridad, Eficiencia o Lanzamiento.
    [ValidateSet('Security', 'Efficiency', 'Release', 'ModelAdvisor', 'All')]
    [string[]]$Components,
    # Selecciona la rama o referencia pública que se descargará.
    [string]$Ref = 'main',
    # Modo auditable: solo acepta un SHA completo y requiere un digest de confianza.
    [ValidatePattern('^[0-9a-fA-F]{40}$')]
    [string]$Commit,
    # Verifica los bytes exactos del ZIP antes de extraerlo o ejecutar código.
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedSha256,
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
if ($HasCommit -and $PSBoundParameters.ContainsKey('Ref')) {
    throw 'Choose either -Commit or -Ref, not both.'
}
if ($HasCommit -and (-not $HasDigest)) {
    throw '-Commit requires -ExpectedSha256 from an independent trusted record.'
}
# No se confunde una rama, tag o commit con la autenticidad del ZIP descargado.
$RequestedRef = if ($HasCommit) { $Commit.ToLowerInvariant() } else { $Ref }
if ([string]::IsNullOrWhiteSpace($RequestedRef)) { throw 'The update reference cannot be empty.' }
if (-not $HasDigest) {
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
    # Codifica la referencia para incorporarla de forma segura a la URL.
    $EscapedRef = [Uri]::EscapeDataString($RequestedRef)
    # Construye la URL de archivo soportada por GitHub para ramas, tags y commits.
    $ArchiveUrl = "https://github.com/$Repository/archive/$EscapedRef.zip"
    # Informa del origen sin mostrar credenciales porque la actualización usa únicamente HTTPS público.
    Write-Host "Downloading Sabas bundle: $Repository@$RequestedRef"
    # Descarga el bundle público.
    Invoke-WebRequest -Uri $ArchiveUrl -OutFile $ArchivePath -UseBasicParsing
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
