# Declara el punto de entrada portable para instalar o actualizar el bundle Sabas.
param(
    # Selecciona si se trata de una instalación inicial o de una actualización idempotente.
    [ValidateSet('Install', 'Update')]
    [string]$Action = 'Install',
    # Selecciona el agente de destino; si se omite se muestra un menú.
    [ValidateSet('Codex', 'Hermes', 'Antigravity', 'All')]
    [string]$Target,
    # Selecciona grupos independientes; si se omite con menú interactivo se pregunta al usuario.
    [ValidateSet('Security', 'Efficiency', 'Release', 'ModelAdvisor', 'All')]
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
    [switch]$Force
)

# Activa comprobaciones estrictas para detectar variables incorrectas.
Set-StrictMode -Version Latest
# Convierte errores no terminantes en excepciones para evitar estados parciales.
$ErrorActionPreference = 'Stop'
# Resuelve la raíz del paquete desde la carpeta scripts.
$PackageRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
# Genera una marca temporal para backups propios de este wrapper.
$Timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
# Define la carpeta de backup compartida por las integraciones portables.
$BackupRoot = Join-Path $HOME ".sabas-secure-development\backups\portable-$Timestamp"
# Define la fuente de las skills propias.
$SkillsSource = Join-Path $PackageRoot 'skills'
# Define la fuente de usuario-torpe-qa incluida como soporte.
$TorpeSource = Join-Path $PackageRoot 'support-skills\usuario-torpe-qa'
# Define el instalador probado de Codex/Hermes.
$CoreInstaller = Join-Path $PSScriptRoot 'Install-SabasSecureDev.ps1'
# Define la batería de autopruebas del bundle.
$SelfTest = Join-Path $PSScriptRoot 'Test-SabasSecureDev.ps1'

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
    Write-Host '  4) Todos'
    # Lee la opción del usuario.
    $Choice = Read-Host 'Opción [1-4]'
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
        Write-Host '  5) Personalizado (ej.: All,ModelAdvisor)'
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
    if ($ComponentName -notin @('Security', 'Efficiency', 'Release', 'ModelAdvisor', 'All')) { throw "Invalid component: $ComponentName" }
}
# All conserva el paquete estable; el asesor experimental requiere selección explícita.
if ($Components -contains 'All') { $Components = @('Security', 'Efficiency', 'Release') + @($Components | Where-Object { $_ -eq 'ModelAdvisor' }) }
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
# Impide instalar integraciones de seguridad si no se seleccionó su módulo.
if ((-not $HasSecurity) -and ($InstallExternalSkills -or $UpdateGlobalAgents -or $InstallCompletionHook)) {
    # Evita una configuración engañosa o incompleta.
    throw 'Security integration flags require -Components Security.'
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
    $SourceRoot = if ($SkillName -eq 'sabas-model-advisor') { Join-Path $PackageRoot 'optional-skills' } else { $SkillsSource }
    $Source = Join-Path $SourceRoot $SkillName
    # Exige el SKILL.md obligatorio antes de tocar el destino.
    if (-not (Test-Path (Join-Path $Source 'SKILL.md'))) { throw "Missing SKILL.md for $SkillName." }
    # Crea la carpeta raíz de skills cuando no existe.
    New-Item -ItemType Directory -Force -Path $SkillsTarget | Out-Null
    # Construye el destino final de la skill.
    $Destination = Join-Path $SkillsTarget $SkillName
    # Conserva la versión anterior cuando existe.
    if (Test-Path $Destination) {
        # Define el backup específico de la plataforma.
        $PlatformBackup = Join-Path $BackupRoot $PlatformName
        # Crea el directorio de backup.
        New-Item -ItemType Directory -Force -Path $PlatformBackup | Out-Null
        # Elimina un backup homónimo imposible de mezclar con la nueva copia.
        if (Test-Path (Join-Path $PlatformBackup $SkillName)) { Remove-Item -Recurse -Force -Path (Join-Path $PlatformBackup $SkillName) }
        # Copia la versión instalada antes de reemplazarla.
        Copy-Item -Recurse -Force -Path $Destination -Destination (Join-Path $PlatformBackup $SkillName)
        # Elimina la versión antigua para evitar archivos obsoletos.
        Remove-Item -Recurse -Force -Path $Destination
    }
    # Copia la versión incluida en el bundle.
    Copy-Item -Recurse -Force -Path $Source -Destination $Destination
    # Informa de la operación realizada.
    Write-Host "$Action [$PlatformName]: $SkillName"
}

# Instala usuario-torpe-qa sin sobrescribir una versión ajena ya existente.
function Install-SabasPortableTorpe {
    # Declara los parámetros de instalación.
    param(
        # Recibe la carpeta raíz de skills.
        [Parameter(Mandatory = $true)][string]$SkillsTarget,
        # Recibe la etiqueta de plataforma.
        [Parameter(Mandatory = $true)][string]$PlatformName
    )
    # Construye el destino de la skill.
    $Destination = Join-Path $SkillsTarget 'usuario-torpe-qa'
    # Preserva una instalación existente del usuario.
    if (Test-Path (Join-Path $Destination 'SKILL.md')) {
        # Informa de que no se sobrescribe una procedencia no demostrada.
        Write-Host "Existing usuario-torpe-qa preserved [$PlatformName]."
        # Sale sin modificarla.
        return
    }
    # Crea la carpeta raíz de skills.
    New-Item -ItemType Directory -Force -Path $SkillsTarget | Out-Null
    # Copia el soporte completo cuando no existía.
    Copy-Item -Recurse -Force -Path $TorpeSource -Destination $Destination
    # Informa de la instalación.
    Write-Host "$Action [$PlatformName]: usuario-torpe-qa"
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
            $ConfigOutput = @(& hermes config path 2>&1)
            # Conserva el código de salida real.
            $ConfigExitCode = $LASTEXITCODE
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
            $DiscoveryOutput = @(& hermes plugins list 2>&1)
            # Conserva el exit code real.
            $DiscoveryExitCode = $LASTEXITCODE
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
    # Lee los bytes originales para no depender de la code page activa de Windows PowerShell 5.1.
    $SourceBytes = [System.IO.File]::ReadAllBytes($HooksFile)
    # Detecta si el archivo empieza por la firma UTF-8 BOM que Codex no acepta.
    $HadUtf8Bom = ($SourceBytes.Length -ge 3) -and ($SourceBytes[0] -eq 0xEF) -and ($SourceBytes[1] -eq 0xBB) -and ($SourceBytes[2] -eq 0xBF)
    # Calcula el offset de decodificación para retirar únicamente la firma BOM cuando exista.
    $Utf8Offset = if ($HadUtf8Bom) { 3 } else { 0 }
    # Calcula el número de bytes de contenido real.
    $Utf8Count = $SourceBytes.Length - $Utf8Offset
    # Crea un decodificador UTF-8 estricto, sin BOM y con excepción ante bytes inválidos.
    $Utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)
    # Decodifica explícitamente como UTF-8 para preservar correctamente cualquier carácter no ASCII.
    try { $RawHooks = $Utf8Strict.GetString($SourceBytes, $Utf8Offset, $Utf8Count) }
    catch { throw 'Codex hooks.json is not valid UTF-8; refusing to rewrite user hook configuration.' }
    # Valida que el archivo siga siendo JSON antes de cualquier posible reescritura.
    if (-not [string]::IsNullOrWhiteSpace($RawHooks)) { $null = $RawHooks | ConvertFrom-Json }
    # Si ya era UTF-8 sin BOM no modifica una configuración de usuario que ya está correcta.
    if (-not $HadUtf8Bom) {
        # Confirma que el archivo ya cumple el formato esperado.
        Write-Host 'Codex hooks.json encoding: UTF-8 without BOM (PASS)'
        # Finaliza sin crear una reescritura innecesaria.
        return
    }
    # Conserva una copia previa específica del wrapper antes de retirar el BOM.
    Copy-Item -Force -Path $HooksFile -Destination (Join-Path $BackupRoot 'codex-hooks-before-utf8-repair.json')
    # Crea una codificación UTF-8 explícitamente sin BOM para la escritura final.
    $Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    # Reescribe exactamente el mismo JSON evitando el BOM que Codex rechaza.
    [System.IO.File]::WriteAllText($HooksFile, $RawHooks, $Utf8NoBom)
    # Lee los bytes resultantes para comprobar que no quede la firma UTF-8 BOM.
    $Bytes = [System.IO.File]::ReadAllBytes($HooksFile)
    # Detecta exactamente EF BB BF sin exigir que un JSON válido empiece por llave y sin romper archivos con espacios iniciales.
    $HasUtf8Bom = ($Bytes.Length -ge 3) -and ($Bytes[0] -eq 0xEF) -and ($Bytes[1] -eq 0xBB) -and ($Bytes[2] -eq 0xBF)
    # Detiene si la escritura .NET no eliminó la firma BOM.
    if ($HasUtf8Bom) { throw 'Codex hooks.json still contains an UTF-8 BOM after repair.' }
    # Informa de la reparación verificada.
    Write-Host 'Codex hooks.json encoding: UTF-8 without BOM (PASS)'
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
    if (-not (Test-Path $SelfTest)) { throw 'Missing Test-SabasSecureDev.ps1.' }
    # Valida el bundle completo antes de copiarlo.
    & $SelfTest -BundleRoot $PackageRoot
    # Detiene si la batería devolvió un código de error.
    if (-not $?) { throw 'Bundle self-test failed before Antigravity installation.' }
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
if (-not $NeedsCoreInstaller) {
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
    # Ejecuta el instalador principal con sus protecciones y backups existentes.
    & $CoreInstaller @CoreArguments
    # Detiene si el instalador principal falló.
    if (-not $?) { throw 'Core Codex/Hermes installation failed.' }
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
    # Conserva las comprobaciones del hook solo cuando se instaló el grupo Seguridad.
    if ($HasSecurity) {
        # Repara la codificación del JSON de hooks de Codex.
        Repair-SabasCodexHooksEncoding
        # Verifica la integridad del hook cuando existe.
        Test-SabasCodexHookIntegrity
    }
}

# Completa los módulos independientes en el home efectivo de Hermes.
if (($Target -eq 'Hermes') -or ($Target -eq 'All')) {
    # Evita discovery y creación de carpetas si no hay módulos adicionales.
    if ($HasEfficiency -or $HasRelease -or $HasAdvisor) {
        # Localiza el árbol que realmente usa Hermes, dando prioridad a discovery confirmado.
        $HermesSkillsTarget = Resolve-SabasHermesSkillsTarget
        # Instala eficiencia cuando se solicitó.
        if ($HasEfficiency) { Install-SabasPortableSkill -SkillName 'sabas-efficient-development' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
        # Instala prepublicación cuando se solicitó.
        if ($HasRelease) { Install-SabasPortableSkill -SkillName 'sabas-release-compliance' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
        # Copia el asesor solo cuando se solicitó explícitamente.
        if ($HasAdvisor) { Install-SabasPortableSkill -SkillName 'sabas-model-advisor' -SkillsTarget $HermesSkillsTarget -PlatformName 'Hermes' }
    }
}

# Instala Antigravity cuando fue seleccionado explícitamente o mediante All.
if (($Target -eq 'Antigravity') -or ($Target -eq 'All')) {
    # Ejecuta la integración basada únicamente en Agent Skills.
    Install-SabasAntigravity
}

# Informa de la operación completada.
Write-Host "Sabas portable setup completed: Action=$Action Target=$Target"
# Informa de la ubicación de backups creada por el wrapper.
Write-Host "Portable backup directory: $BackupRoot"
