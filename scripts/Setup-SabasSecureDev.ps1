# Declara el punto de entrada portable para instalar o actualizar el bundle Sabas.
param(
    # Selecciona si se trata de una instalación inicial o de una actualización idempotente.
    [ValidateSet('Install', 'Update')]
    [string]$Action = 'Install',
    # Selecciona el agente de destino; si se omite se muestra un menú.
    [ValidateSet('Codex', 'Hermes', 'Antigravity', 'Copilot', 'Claude', 'All')]
    [string]$Target,
    # Selecciona grupos independientes; si se omite con menú interactivo se pregunta al usuario.
    [ValidateSet('Security', 'Efficiency', 'Release', 'ModelAdvisor', 'AiThreatModel', 'All')]
    [string[]]$Components,
    # Solicita las skills defensivas externas para Codex/Hermes.
    [switch]$InstallExternalSkills,
    # Selecciona el perfil de skills defensivas externas.
    [ValidateSet('web', 'api', 'devsecops', 'all')]
    [string]$ExternalProfile = 'all',
    # Actualiza el bloque global AGENTS de Codex.
    [switch]$UpdateGlobalAgents,
    # Instala el Stop Hook de Codex.
    [switch]$InstallCompletionHook,
    # Permite reemplazos explícitos que el instalador principal protege por defecto.
    [switch]$Force,
    # Marca interna usada por Update-SabasSecureDev después de validar el bundle una sola vez.
    [switch]$PrevalidatedBundle
)

# Activa comprobaciones estrictas para detectar variables incorrectas.
Set-StrictMode -Version Latest
# Convierte errores no terminantes en excepciones para evitar estados parciales.
$ErrorActionPreference = 'Stop'
# Comparte la validacion y escritura de hooks entre todas las operaciones.
. (Join-Path $PSScriptRoot 'SabasHookConfig.ps1')
. (Join-Path $PSScriptRoot 'SabasSkillFiles.ps1')
# Carga el ejecutor nativo con timeout para que el discovery de Hermes no bloquee el setup.
. (Join-Path $PSScriptRoot 'SabasNativeProcess.ps1')
# Resuelve la raíz del paquete desde la carpeta scripts.
$PackageRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
# Genera una marca temporal para backups propios de este wrapper.
$Timestamp = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0, 8)
# Permite aislar backups en pruebas sin cambiar los destinos de skills de usuario.
$BackupBase = if ([string]::IsNullOrWhiteSpace($env:SABAS_SECURE_BACKUP_ROOT)) { Join-Path $HOME '.sabas-secure-development\backups' } else { $env:SABAS_SECURE_BACKUP_ROOT }
# Define la carpeta de backup compartida por las integraciones portables.
$BackupRoot = Join-Path $BackupBase "portable-$Timestamp"
# Define la fuente de las skills propias.
$SkillsSource = Join-Path $PackageRoot 'skills'
# Define la fuente de usuario-torpe-qa incluida como soporte.
$TorpeSource = Join-Path $PackageRoot 'support-skills\usuario-torpe-qa'
# Define el instalador probado de Codex/Hermes.
$CoreInstaller = Join-Path $PSScriptRoot 'Install-SabasSecureDev.ps1'
# Define la batería de autopruebas del bundle.
$SelfTest = Join-Path $PSScriptRoot 'Test-SabasSecureDev.ps1'
# Define el timeout por defecto de las consultas Hermes del setup.
$HermesCommandTimeoutSeconds = 30
# Lee el timeout opcional del entorno sin permitir valores ilimitados o inválidos.
$HermesTimeoutOverride = $env:SABAS_HERMES_COMMAND_TIMEOUT_SECONDS
# Convierte el override a entero solo cuando el usuario lo ha proporcionado correctamente.
$ParsedHermesTimeout = 0
# Acepta únicamente un valor entre un segundo y cinco minutos.
if ([int]::TryParse([string]$HermesTimeoutOverride, [ref]$ParsedHermesTimeout) -and ($ParsedHermesTimeout -ge 1) -and ($ParsedHermesTimeout -le 300)) { $HermesCommandTimeoutSeconds = $ParsedHermesTimeout }

# Recuerda si el usuario debe elegir también qué componentes instalar.
$InteractiveSetup = [string]::IsNullOrWhiteSpace($Target)

# Solicita un destino cuando no se indicó por parámetro.
if ([string]::IsNullOrWhiteSpace($Target)) {
    # Muestra la cabecera del selector.
    Write-Host 'Selecciona dónde aplicar Sabas Secure Development:'
    # Ofrece Codex.
    Write-Host '  1) Codex'
    # Ofrece Hermes Agent.
    Write-Host '  2) Hermes Agent'
    # Ofrece Google Antigravity IDE.
    Write-Host '  3) Google Antigravity IDE'
    # Ofrece todos los destinos.
    Write-Host '  4) Todos los destinos anteriores (compatibilidad)'
    # Ofrece GitHub Copilot como destino independiente.
    Write-Host '  5) GitHub Copilot'
    # Ofrece Claude Code como destino independiente.
    Write-Host '  6) Claude Code'
    # Lee la opción del usuario.
    $Choice = Read-Host 'Opción [1-6]'
    # Convierte la opción en el nombre estable del destino.
    switch ($Choice) {
        # Selecciona Codex.
        '1' { $Target = 'Codex' }
        # Selecciona Hermes.
        '2' { $Target = 'Hermes' }
        # Selecciona Antigravity.
        '3' { $Target = 'Antigravity' }
        # Selecciona todos.
        '4' { $Target = 'All' }
        # Selecciona la ruta de skills personales de Copilot.
        '5' { $Target = 'Copilot' }
        # Selecciona la ruta de skills personales de Claude Code.
        '6' { $Target = 'Claude' }
        # Rechaza cualquier otra opción.
        default { throw 'Invalid target selection.' }
    }
}

# Pregunta por la selección funcional después de elegir la IA de destino.
if (-not $PSBoundParameters.ContainsKey('Components')) {
    # El menú interactivo ofrece la configuración completa y selecciones parciales.
    if ($InteractiveSetup) {
        # Presenta una única selección funcional, independiente del agente.
        Write-Host 'Selecciona qué skills instalar:'
        # Ofrece el conjunto completo como opción recomendada.
        Write-Host '  1) Completo: Seguridad + Eficiencia + Lanzamiento'
        # Permite mantener solo los controles de seguridad.
        Write-Host '  2) Seguridad (incluye usuario-torpe-qa)'
        # Permite instalar únicamente la skill de eficiencia.
        Write-Host '  3) Eficiencia'
        # Permite instalar únicamente prepublicación y cumplimiento.
        Write-Host '  4) Lanzamiento / cumplimiento legal y técnico'
        # Permite escoger varios grupos sin duplicarlos.
        Write-Host '  5) Personalizado (ej.: All,AiThreatModel)'
        # Solicita la opción al usuario.
        $ComponentChoice = Read-Host 'Opción [1-5]'
        # Traduce el menú a nombres de módulos estables.
        switch ($ComponentChoice) {
            # Selecciona todo el catálogo propio.
            '1' { $Components = @('All') }
            # Selecciona solo seguridad.
            '2' { $Components = @('Security') }
            # Selecciona solo eficiencia.
            '3' { $Components = @('Efficiency') }
            # Selecciona solo lanzamiento.
            '4' { $Components = @('Release') }
            # Lee una selección expresada por nombres de módulo.
            '5' { $Components = @((Read-Host 'Componentes separados por coma').Split(',') | ForEach-Object { $_.Trim() }) }
            # Rechaza una selección desconocida.
            default { throw 'Invalid component selection.' }
        }
    }
    else {
        # Preserva los componentes anteriores para llamadas existentes con -Target.
        $Components = @('Security', 'Efficiency')
    }
}
# Rechaza la instalación vacía y cualquier nombre no permitido, incluido el modo personalizado.
if (@($Components).Count -eq 0) { throw 'Choose at least one component.' }
# Valida también entradas del menú personalizado, que no pasan por el binder de parámetros.
foreach ($ComponentName in $Components) {
    # Exige nombres explícitos de la allowlist.
    if ($ComponentName -notin @('Security', 'Efficiency', 'Release', 'ModelAdvisor', 'AiThreatModel', 'All')) { throw "Invalid component: $ComponentName" }
}
# All instala el paquete estable; los extras requieren selección explícita.
if ($Components -contains 'All') { $Components = @('Security', 'Efficiency', 'Release') + @($Components | Where-Object { $_ -in @('ModelAdvisor', 'AiThreatModel') }) }
# Evita procesar un módulo dos veces.
$Components = @($Components | Select-Object -Unique)
# Resuelve controles sin depender de la selección de plataforma.
$HasSecurity = $Components -contains 'Security'
# Resuelve el módulo de eficiencia.
$HasEfficiency = $Components -contains 'Efficiency'
# Resuelve el módulo de prepublicación.
$HasRelease = $Components -contains 'Release'
# El asesor no modifica hooks ni configuraciones de los agentes.
$HasAdvisor = $Components -contains 'ModelAdvisor'
$HasAiThreatModel = $Components -contains 'AiThreatModel'
# Impide instalar integraciones de seguridad si no se seleccionó su módulo.
if ((-not $HasSecurity) -and ($InstallExternalSkills -or $UpdateGlobalAgents -or $InstallCompletionHook)) {
    # Evita una configuración engañosa o incompleta.
    throw 'Security integration flags require -Components Security.'
}
# Rechaza opciones de hooks ajenos para estos destinos.
if (($Target -in @('Copilot', 'Claude')) -and ($InstallExternalSkills -or $UpdateGlobalAgents -or $InstallCompletionHook)) {
    # Evita aceptar parámetros que no se aplicarían.
    throw 'Copilot y Claude instalan Agent Skills; no admiten los hooks ni flags de Codex/Hermes.'
}
# Define únicamente las skills incluidas en los componentes solicitados.
$SelectedSkillNames = @()
# Agrupa las tres skills principales de seguridad.
if ($HasSecurity) { $SelectedSkillNames += @('sabas-secure-qa', 'sabas-threat-model', 'sabas-security-bootstrap') }
# Añade la skill de eficiencia sin forzar seguridad.
if ($HasEfficiency) { $SelectedSkillNames += 'sabas-efficient-development' }
# Añade la skill de revisión legal/técnica de prepublicación.
if ($HasRelease) { $SelectedSkillNames += 'sabas-release-compliance' }

# Crea la carpeta de backup solo cuando vaya a ser necesaria.
New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null

if ($HasAdvisor) { $SelectedSkillNames += 'sabas-model-advisor' }
if ($HasAiThreatModel) { $SelectedSkillNames += 'sabas-ai-threat-model' }

# Copia una skill completa de forma idempotente y conserva la versión anterior.
function Install-SabasPortableSkill {
    # Declara los parámetros de copia.
    param(
        # Recibe el nombre exacto de la skill.
        [Parameter(Mandatory = $true)][string]$SkillName,
        # Recibe la carpeta raíz de skills del agente.
        [Parameter(Mandatory = $true)][string]$SkillsTarget,
        # Recibe la etiqueta de plataforma usada en mensajes y backups.
        [Parameter(Mandatory = $true)][string]$PlatformName
    )
    # Construye la ruta fuente de la skill.
    $SourceRoot = if ($SkillName -in @('sabas-model-advisor', 'sabas-ai-threat-model')) { Join-Path $PackageRoot 'optional-skills' } else { $SkillsSource }
    $Source = Join-Path $SourceRoot $SkillName
    # Stage and roll back the bundled skill without deleting the previous copy first.
    $Destination = Join-Path $SkillsTarget $SkillName
    $PlatformBackup = Join-Path $BackupRoot $PlatformName
    $PreviousBackup = Join-Path $PlatformBackup $SkillName
    Install-SabasSkillFiles -Source $Source -Destination $Destination -BackupPath $PreviousBackup
    Write-Host "$Action [$PlatformName]: $SkillName"
}

# Share the support ownership and preservation policy across agent entry points.
function Install-SabasPortableTorpe {
    param([string]$SkillsTarget, [string]$PlatformName)
    $Destination = Join-Path $SkillsTarget 'usuario-torpe-qa'
    $SupportBackup = Join-Path (Join-Path $BackupRoot $PlatformName) 'usuario-torpe-qa'
    $Result = Install-SabasManagedSupport -Source $TorpeSource -Destination $Destination -BackupPath $SupportBackup
    Write-Host "usuario-torpe-qa [$PlatformName]: $Result"
}


# Localiza el árbol de skills de Hermes realmente utilizado por la instalación y confirmado por discovery cuando sea posible.
function Resolve-SabasHermesSkillsTarget {
    # Inicializa candidatos ordenados por confianza teórica.
    $Candidates = New-Object System.Collections.Generic.List[object]
    # Define un helper local para añadir homes sin duplicados.
    function Add-SabasHermesCandidate {
        # Recibe home y fuente de evidencia.
        param([string]$HomePath, [string]$Source)
        # Ignora rutas vacías.
        if ([string]::IsNullOrWhiteSpace($HomePath)) { return }
        # Normaliza separadores finales sin exigir que el directorio exista todavía.
        $NormalizedHome = ([string]$HomePath).TrimEnd([char]92, [char]47)
        # Evita duplicados sin distinguir mayúsculas/minúsculas.
        foreach ($Existing in $Candidates) {
            # Sale si el home ya estaba registrado.
            if ([string]::Equals([string]$Existing.Home, $NormalizedHome, [System.StringComparison]::OrdinalIgnoreCase)) { return }
        }
        # Añade home, skills target y procedencia.
        $Candidates.Add([PSCustomObject]@{ Home = $NormalizedHome; Skills = (Join-Path $NormalizedHome 'skills'); Source = $Source })
    }
    # Detecta si la CLI Hermes está disponible.
    $HermesAvailable = $null -ne (Get-Command hermes -ErrorAction SilentlyContinue)
    # Pregunta primero a Hermes por su configuración efectiva cuando la CLI está disponible.
    if ($HermesAvailable) {
        # Conserva la política de errores del wrapper.
        $PreviousErrorActionPreference = $ErrorActionPreference
        # Ejecuta la consulta de forma tolerante a stderr informativo.
        try {
            # Evita que Windows PowerShell 5.1 convierta stderr informativo en excepción.
            $ErrorActionPreference = 'Continue'
            # Captura la salida de config path.
            $ConfigResult = Invoke-SabasTimedNativeCapture -Command 'hermes' -Arguments @('config', 'path') -TimeoutSeconds $HermesCommandTimeoutSeconds
            # Expone las líneas devueltas por el helper con timeout.
            $ConfigOutput = @($ConfigResult.Lines)
            # Conserva el código de salida real.
            $ConfigExitCode = [int]$ConfigResult.ExitCode
        }
        finally {
            # Restaura la política original.
            $ErrorActionPreference = $PreviousErrorActionPreference
        }
        # Procesa únicamente una respuesta correcta.
        if ($ConfigExitCode -eq 0) {
            # Recorre las líneas devueltas por Hermes.
            foreach ($Line in $ConfigOutput) {
                # Convierte la línea a texto limpio.
                $Text = ([string]$Line).Trim()
                # Detecta una ruta de configuración existente.
                if ($Text -match '(?i)([A-Z]:[\\/].*config\.ya?ml|/.*config\.ya?ml)\s*$') {
                    # Añade como primer candidato el perfil que declara la CLI.
                    Add-SabasHermesCandidate -HomePath (Split-Path -Parent $Matches[1]) -Source 'hermes config path'
                    # Basta una ruta válida de configuración.
                    break
                }
            }
        }
    }
    # Añade HERMES_HOME como fallback explícito, nunca como evidencia superior a discovery real.
    Add-SabasHermesCandidate -HomePath $env:HERMES_HOME -Source 'HERMES_HOME environment variable'
    # Añade el layout Windows moderno cuando existe LOCALAPPDATA.
    if (($env:OS -eq 'Windows_NT') -and (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA))) {
        # Registra %LOCALAPPDATA%\hermes.
        Add-SabasHermesCandidate -HomePath (Join-Path $env:LOCALAPPDATA 'hermes') -Source 'Windows LOCALAPPDATA default'
    }
    # Añade el layout histórico/portable como último fallback.
    Add-SabasHermesCandidate -HomePath (Join-Path $HOME '.hermes') -Source 'legacy/POSIX ~/.hermes fallback'
    # Exige al menos un candidato razonable.
    if ($Candidates.Count -eq 0) { throw 'Unable to resolve any Hermes home candidate.' }
    # Usa HERMES_PLUGINS_DEBUG para reutilizar la misma evidencia empírica que el instalador core.
    if ($HermesAvailable) {
        # Conserva el estado previo de debug.
        $PreviousPluginsDebug = $env:HERMES_PLUGINS_DEBUG
        # Conserva la política de errores previa.
        $PreviousDiscoveryErrorActionPreference = $ErrorActionPreference
        # Ejecuta discovery sin convertir stderr informativo en fallo.
        try {
            # Trata stderr como datos durante la consulta.
            $ErrorActionPreference = 'Continue'
            # Activa el diagnóstico oficial de discovery.
            $env:HERMES_PLUGINS_DEBUG = '1'
            # Captura la salida de plugins list.
            $DiscoveryResult = Invoke-SabasTimedNativeCapture -Command 'hermes' -Arguments @('plugins', 'list') -EnvironmentVariables @{ HERMES_PLUGINS_DEBUG = '1' } -TimeoutSeconds $HermesCommandTimeoutSeconds
            # Expone las líneas devueltas por el helper con timeout.
            $DiscoveryOutput = @($DiscoveryResult.Lines)
            # Conserva el exit code real.
            $DiscoveryExitCode = [int]$DiscoveryResult.ExitCode
        }
        finally {
            # Restaura la política de errores.
            $ErrorActionPreference = $PreviousDiscoveryErrorActionPreference
            # Restaura exactamente la variable de debug.
            if ($null -eq $PreviousPluginsDebug) { Remove-Item Env:HERMES_PLUGINS_DEBUG -ErrorAction SilentlyContinue }
            else { $env:HERMES_PLUGINS_DEBUG = $PreviousPluginsDebug }
        }
        # Procesa discovery únicamente cuando la CLI terminó correctamente.
        if ($DiscoveryExitCode -eq 0) {
            # Une líneas, elimina secuencias ANSI y normaliza separadores/case.
            $DiscoveryText = (((@($DiscoveryOutput) | ForEach-Object { ([string]$_) -replace '\x1B\[[0-?]*[ -/]*[@-~]', '' }) -join [Environment]::NewLine).Replace([char]92, [char]47)).ToLowerInvariant()
            # Recorre todos los candidatos, incluido config path, sin devolver ninguno antes de discovery.
            foreach ($Candidate in $Candidates) {
                # Construye la ruta de plugins que Hermes debería anunciar para ese home.
                $CandidatePlugins = (([string]$Candidate.Home).Replace([char]92, [char]47).TrimEnd('/') + '/plugins').ToLowerInvariant()
                # Devuelve el árbol de skills del home realmente escaneado por Hermes.
                if ($DiscoveryText.Contains($CandidatePlugins)) { return [string]$Candidate.Skills }
            }
        }
    }
    # Si discovery no pudo decidir, prefiere el árbol donde el core ya instaló sabas-secure-qa.
    foreach ($Candidate in $Candidates) {
        # Devuelve el primer árbol confirmado por una skill instalada.
        if (Test-Path (Join-Path ([string]$Candidate.Skills) 'sabas-secure-qa\SKILL.md')) { return [string]$Candidate.Skills }
    }
    # Devuelve el candidato teórico de mayor confianza como último fallback.
    return [string]$Candidates[0].Skills
}

# Reescribe hooks.json de Codex en UTF-8 sin BOM y verifica que siga siendo JSON válido.
function Repair-SabasCodexHooksEncoding {
    # Respeta CODEX_HOME cuando está personalizado.
    $CodexHome = if ([string]::IsNullOrWhiteSpace($env:CODEX_HOME)) { Join-Path $HOME '.codex' } else { $env:CODEX_HOME }
    # Construye la ruta del JSON de hooks.
    $HooksFile = Join-Path $CodexHome 'hooks.json'
    # Sale cuando no existe ningún archivo que reparar.
    if (-not (Test-Path $HooksFile)) { return }
    Invoke-SabasHookConfigLocked -Path $HooksFile -Operation {
        $Snapshot = Get-SabasHookSnapshot -Path $HooksFile
        if ($Snapshot.Bom) {
            $Backup = Join-Path $BackupRoot 'codex-hooks-before-utf8-repair.json'
            Publish-SabasHookJson -Path $HooksFile -Text $Snapshot.Text -Snapshot $Snapshot -BackupPath $Backup
        }
        Write-Host 'Codex hooks.json encoding: UTF-8 without BOM (PASS)'
    }
}

# Verifica que el hook runtime de Codex coincide byte a byte con el hook auditado del bundle.
function Test-SabasCodexHookIntegrity {
    # Respeta CODEX_HOME cuando está personalizado.
    $CodexHome = if ([string]::IsNullOrWhiteSpace($env:CODEX_HOME)) { Join-Path $HOME '.codex' } else { $env:CODEX_HOME }
    # Define el hook instalado.
    $InstalledHook = Join-Path $CodexHome 'hooks\sabas_secure_stop.py'
    # Define el hook auditado dentro del bundle.
    $BundledHook = Join-Path $PackageRoot 'scripts\SabasSecureStopHook.py'
    # Sale si el hook no fue instalado en esta configuración.
    if (-not (Test-Path $InstalledHook)) { return }
    # Calcula la huella de la copia instalada.
    $InstalledHash = (Get-FileHash -Algorithm SHA256 -Path $InstalledHook).Hash
    # Calcula la huella de la fuente auditada.
    $BundledHash = (Get-FileHash -Algorithm SHA256 -Path $BundledHook).Hash
    # Detiene si las dos copias no son idénticas.
    if ($InstalledHash -ne $BundledHash) { throw 'Installed Codex hook differs from the audited bundle copy.' }
    # Informa de la verificación y facilita revisar la confianza en /hooks.
    Write-Host "Codex Stop Hook SHA256: $InstalledHash (PASS)"
}

# Instala las skills Sabas en la ruta global oficial de Google Antigravity IDE.
function Install-SabasAntigravity {
    # Define la ruta global documentada por Antigravity para Agent Skills.
    $AntigravitySkillsTarget = Join-Path $HOME '.gemini\config\skills'
    # Ejecuta las autopruebas antes de una instalación exclusiva de Antigravity.
    if (-not $PrevalidatedBundle) {
        # Exige el runner cuando este setup se ejecuta directamente sin prevalidación externa.
        if (-not (Test-Path $SelfTest)) { throw 'Missing Test-SabasSecureDev.ps1.' }
        # Valida el bundle completo antes de copiarlo.
        & $SelfTest -BundleRoot $PackageRoot
        # Detiene si la batería devolvió un código de error.
        if (-not $?) { throw 'Bundle self-test failed before Antigravity installation.' }
    }
    # Recorre únicamente los módulos solicitados y validados por el menú.
    foreach ($SkillName in $SelectedSkillNames) {
        # Copia la skill al árbol global oficial de Antigravity.
        Install-SabasPortableSkill -SkillName $SkillName -SkillsTarget $AntigravitySkillsTarget -PlatformName 'Antigravity'
    }
    # El soporte de usuario-torpe se instala únicamente con el grupo Seguridad.
    if ($HasSecurity) { Install-SabasPortableTorpe -SkillsTarget $AntigravitySkillsTarget -PlatformName 'Antigravity' }
    # Informa de la ruta efectiva para facilitar la verificación manual.
    Write-Host "Antigravity skills path: $AntigravitySkillsTarget"
    # Aclara que esta integración no instala hooks externos al sandbox.
    Write-Host 'Antigravity integration installs Agent Skills only; it does not install the Codex Stop Hook or Hermes plugin.'
}

# Determina si hay que ejecutar el instalador principal de Codex/Hermes.
$NeedsCoreInstaller = $HasSecurity -and (($Target -eq 'Codex') -or ($Target -eq 'Hermes') -or ($Target -eq 'All'))

# Valida el bundle antes de copiar módulos aislados que no requieren el instalador principal.
if ((-not $NeedsCoreInstaller) -and (-not $PrevalidatedBundle)) {
    # Exige el runner de comprobaciones.
    if (-not (Test-Path $SelfTest)) { throw 'Missing Test-SabasSecureDev.ps1.' }
    # Verifica el manifiesto y los componentes sin ejecutar integraciones no elegidas.
    & $SelfTest -BundleRoot $PackageRoot
    # Detiene la operación si falla la validación.
    if (-not $?) { throw 'Bundle self-test failed before standalone module installation.' }
}

# Ejecuta el instalador principal cuando corresponde.
if ($NeedsCoreInstaller) {
    # Exige que el instalador principal forme parte del bundle.
    if (-not (Test-Path $CoreInstaller)) { throw 'Missing Install-SabasSecureDev.ps1.' }
    # Traduce All a Both porque el instalador principal gestiona Codex+Hermes.
    $CoreTarget = if ($Target -eq 'All') { 'Both' } else { $Target }
    # Prepara parámetros compatibles con el instalador principal.
    $CoreArguments = @{
        # Transfiere el destino.
        Target = $CoreTarget
        # Transfiere el perfil externo aunque no se solicite su instalación.
        ExternalProfile = $ExternalProfile
    }
    # Añade la solicitud de skills externas cuando corresponde.
    if ($InstallExternalSkills) { $CoreArguments['InstallExternalSkills'] = $true }
    # Añade la actualización de AGENTS de Codex cuando corresponde.
    if ($UpdateGlobalAgents) { $CoreArguments['UpdateGlobalAgents'] = $true }
    # Añade el Stop Hook de Codex cuando corresponde.
    if ($InstallCompletionHook) { $CoreArguments['InstallCompletionHook'] = $true }
    # Añade Force únicamente cuando el usuario lo solicitó.
    if ($Force) { $CoreArguments['Force'] = $true }
    # Evita repetir el self-test cuando el actualizador ya validó el bundle completo.
    if ($PrevalidatedBundle) { $CoreArguments['PrevalidatedBundle'] = $true }
    # Ejecuta el instalador principal con sus protecciones y backups existentes.
    & $CoreInstaller @CoreArguments
    # Detiene si el instalador principal falló.
    if (-not $?) { throw 'Core Codex/Hermes installation failed.' }
}

# Registra un recibo del bundle por destino; no habilita avisos ni usa la red.
function Register-SabasUpdateReceipt {
    param([string]$PlatformName, [string]$SkillsTarget)
    # La metadata auxiliar es de mejor esfuerzo y no invalida una instalación correcta.
    try {
        # Utiliza el comprobador del bundle que acaba de superar el self-test.
        $NoticeScript = Join-Path $PSScriptRoot 'sabas_update_notice.py'
        # Selecciona Python igual que el runner del bundle.
        if (Get-Command py -ErrorAction SilentlyContinue) {
            & py -3 -B $NoticeScript --home $HOME record $PlatformName --root $SkillsTarget --bundle $PackageRoot
        }
        else {
            & python -B $NoticeScript --home $HOME record $PlatformName --root $SkillsTarget --bundle $PackageRoot
        }
        # No acredita la versión si no se pudo guardar el recibo.
        if ($LASTEXITCODE -ne 0) { Write-Warning 'Sabas update receipt NOT_VERIFIED.' }
    }
    catch {
        # Un error de metadata nunca activa una consulta ni altera otras skills.
        Write-Warning 'Sabas update receipt NOT_VERIFIED.'
    }
}

# Completa los módulos independientes en Codex.
if (($Target -eq 'Codex') -or ($Target -eq 'All')) {
    # Define el árbol estándar compartido por Codex CLI/IDE.
    $CodexSkillsTarget = Join-Path $HOME '.agents\skills'
    # Añade eficiencia solo cuando está seleccionada.
    if ($HasEfficiency) { Install-SabasPortableSkill -SkillName 'sabas-efficient-development' -SkillsTarget $CodexSkillsTarget -PlatformName 'Codex' }
    # Añade prepublicación de manera independiente.
    if ($HasRelease) { Install-SabasPortableSkill -SkillName 'sabas-release-compliance' -SkillsTarget $CodexSkillsTarget -PlatformName 'Codex' }
    # Copia el asesor solo cuando se solicitó explícitamente.
    if ($HasAdvisor) { Install-SabasPortableSkill -SkillName 'sabas-model-advisor' -SkillsTarget $CodexSkillsTarget -PlatformName 'Codex' }
    if ($HasAiThreatModel) { Install-SabasPortableSkill -SkillName 'sabas-ai-threat-model' -SkillsTarget $CodexSkillsTarget -PlatformName 'Codex' }
    # Conserva las comprobaciones del hook solo cuando se instaló el grupo Seguridad.
    if ($HasSecurity) {
        # Repara la codificación del JSON de hooks de Codex.
        Repair-SabasCodexHooksEncoding
        # Verifica la integridad del hook cuando existe.
        Test-SabasCodexHookIntegrity
    }
    # Registra el bundle tras finalizar el destino Codex.
    Register-SabasUpdateReceipt -PlatformName 'Codex' -SkillsTarget $CodexSkillsTarget
}

# Completa los módulos independientes en el home efectivo de Hermes.
if (($Target -eq 'Hermes') -or ($Target -eq 'All')) {
    # Evita discovery y creación de carpetas si no hay módulos adicionales.
    if ($HasEfficiency -or $HasRelease -or $HasAdvisor -or $HasAiThreatModel) {
        # Localiza el árbol que realmente usa Hermes, dando prioridad a discovery confirmado.
        $HermesSkillsTarget = Resolve-SabasHermesSkillsTarget
        # Instala eficiencia cuando se solicitó.
        if ($HasEfficiency) { Install-SabasPortableSkill -SkillName 'sabas-efficient-development' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
        # Instala prepublicación cuando se solicitó.
        if ($HasRelease) { Install-SabasPortableSkill -SkillName 'sabas-release-compliance' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
        # Copia el asesor solo cuando se solicitó explícitamente.
        if ($HasAdvisor) { Install-SabasPortableSkill -SkillName 'sabas-model-advisor' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
        if ($HasAiThreatModel) { Install-SabasPortableSkill -SkillName 'sabas-ai-threat-model' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
    }
    else {
        # Resuelve el destino efectivo también para el grupo Seguridad sin extras.
        $HermesSkillsTarget = Resolve-SabasHermesSkillsTarget
    }
    # Registra el bundle tras finalizar el destino Hermes.
    Register-SabasUpdateReceipt -PlatformName 'Hermes' -SkillsTarget $HermesSkillsTarget
}

# Instala Antigravity cuando fue seleccionado explícitamente o mediante All.
if (($Target -eq 'Antigravity') -or ($Target -eq 'All')) {
    # Ejecuta la integración basada únicamente en Agent Skills.
    Install-SabasAntigravity
    # Registra el bundle tras finalizar el destino Antigravity.
    Register-SabasUpdateReceipt -PlatformName 'Antigravity' -SkillsTarget (Join-Path $HOME '.gemini\config\skills')
}

# Instala exclusivamente skills portables en el destino solicitado.
if ($Target -in @('Copilot', 'Claude')) {
    # Resuelve el directorio personal oficial sin tocar otros agentes.
    $PortableSkillsTarget = if ($Target -eq 'Copilot') { Join-Path $HOME '.copilot\skills' } else { Join-Path $HOME '.claude\skills' }
    # Reutiliza el flujo con backup y validación previa.
    foreach ($SkillName in $SelectedSkillNames) {
        # Instala solo los módulos elegidos.
        Install-SabasPortableSkill -SkillName $SkillName -SkillsTarget $PortableSkillsTarget -PlatformName $Target
    }
    # Respeta la protección de la skill de soporte.
    if ($HasSecurity) { Install-SabasPortableTorpe -SkillsTarget $PortableSkillsTarget -PlatformName $Target }
    # Registra el recibo de actualización sin consultar la red.
    Register-SabasUpdateReceipt -PlatformName $Target -SkillsTarget $PortableSkillsTarget
    # Explica el límite de esta integración.
    Write-Host "Skills [$Target]: $PortableSkillsTarget (sin hooks de Codex/Hermes)."
}

# Informa de la operación completada.
Write-Host "Sabas portable setup completed: Action=$Action Target=$Target"
# Informa de la ubicación de backups creada por el wrapper.
Write-Host "Portable backup directory: $BackupRoot"
