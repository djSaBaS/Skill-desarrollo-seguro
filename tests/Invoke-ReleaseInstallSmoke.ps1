# Declara el destino de agente que se quiere probar.
param(
    # Exige uno de los destinos portables o nativos cubiertos por CI.
    [Parameter(Mandatory = $true)]
    # Limita el destino a las rutas que el smoke test conoce.
    [ValidateSet('Codex', 'Antigravity')]
    # Conserva el destino seleccionado.
    [string]$Target
)

# Activa comprobaciones estrictas para evitar variables implícitas.
Set-StrictMode -Version Latest
# Convierte cualquier error del flujo en un fallo terminante.
$ErrorActionPreference = 'Stop'

# Limita la prueba a runners efímeros de GitHub Actions.
if ($env:GITHUB_ACTIONS -ne 'true') {
    # Evita tocar instalaciones reales al ejecutar el archivo localmente.
    Write-Host 'RELEASE_INSTALL_SMOKE: SKIP (GitHub Actions only)'
    # Devuelve éxito porque la regresión real se ejecuta en CI.
    exit 0
}

# Resuelve la raíz del bundle desde la ubicación estable del script.
$BundleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
# Resuelve el instalador local que se está validando.
$Setup = Join-Path $BundleRoot 'scripts\Setup-SabasSecureDev.ps1'
# Resuelve el desinstalador local usado para limpiar el fixture.
$Uninstaller = Join-Path $BundleRoot 'scripts\Uninstall-SabasSecureDev.ps1'
# Inicializa el indicador de instalación iniciada.
$InstallStarted = $false

# Selecciona la raíz de skills nativa del destino solicitado.
if ($Target -eq 'Codex') {
    # Usa la ubicación de skills administradas por Codex.
    $SkillsRoot = Join-Path $HOME '.agents\skills'
    # Define la instalación inicial selectiva de Codex mediante parámetros con nombre.
    $SetupArguments = @{
        # Selecciona la operación de instalación inicial.
        Action = 'Install'
        # Selecciona el destino Codex.
        Target = 'Codex'
        # Limita la instalación al componente Release.
        Components = @('Release')
    }
    # Define la retirada selectiva de Codex mediante parámetros con nombre.
    $UninstallArguments = @{
        # Selecciona el destino Codex.
        Target = 'Codex'
        # Limita la retirada al componente Release.
        Components = @('Release')
    }
} else {
    # Usa la ubicación oficial de skills de Antigravity.
    $SkillsRoot = Join-Path $HOME '.gemini\config\skills'
    # Define la instalación inicial selectiva de Antigravity mediante parámetros con nombre.
    $SetupArguments = @{
        # Selecciona la operación de instalación inicial.
        Action = 'Install'
        # Selecciona el destino Antigravity.
        Target = 'Antigravity'
        # Limita la instalación al componente Release.
        Components = @('Release')
    }
    # Define la retirada selectiva de Antigravity mediante parámetros con nombre.
    $UninstallArguments = @{
        # Selecciona el destino Antigravity.
        Target = 'Antigravity'
        # Limita la retirada al componente Release.
        Components = @('Release')
    }
}

# Define la skill que debe aparecer únicamente durante la prueba.
$ReleaseSkill = Join-Path $SkillsRoot 'sabas-release-compliance'
# Define la skill de seguridad que no debe instalarse en un flujo release-only.
$SecuritySkill = Join-Path $SkillsRoot 'sabas-secure-qa'

# Falla antes de escribir si el runner no está limpio.
if (Test-Path -LiteralPath $ReleaseSkill) {
    # Evita modificar una instalación ajena al fixture.
    throw "Release smoke requires a clean runner; found: $ReleaseSkill"
}
# Falla si existe la skill que el componente selectivo no debe tocar.
if (Test-Path -LiteralPath $SecuritySkill) {
    # Evita ocultar una instalación de seguridad previa.
    throw "Release smoke requires no Security skill; found: $SecuritySkill"
}

# Garantiza la retirada del componente si la instalación llegó a iniciarse.
try {
    # Ejecuta el instalador con argumentos tokenizados y sin shell intermedio.
    & $Setup @SetupArguments
    # Registra que el instalador ya pudo crear artefactos.
    $InstallStarted = $true
    # Exige que el módulo solicitado exista después de instalarlo.
    if (-not (Test-Path -LiteralPath (Join-Path $ReleaseSkill 'SKILL.md'))) {
        # Detiene el smoke test ante una instalación incompleta.
        throw "Release skill missing after install: $Target"
    }
    # Exige que el componente de seguridad no se haya instalado por accidente.
    if (Test-Path -LiteralPath $SecuritySkill) {
        # Detiene el smoke test ante una selección de componentes incorrecta.
        throw "Unexpected Security skill after release install: $Target"
    }
    # Ejecuta el desinstalador con el mismo alcance selectivo.
    & $Uninstaller @UninstallArguments
    # Exige que el módulo seleccionado desaparezca tras retirarlo.
    if (Test-Path -LiteralPath $ReleaseSkill) {
        # Detiene el smoke test si quedan residuos administrados.
        throw "Release skill remained after uninstall: $Target"
    }
    # Emite un marcador estable para CI y para la evidencia de seguridad.
    Write-Host "RELEASE_INSTALL_SMOKE: PASS ($Target)"
} finally {
    # Limpia una instalación parcial sin ampliar el destino del fixture.
    if ($InstallStarted -and (Test-Path -LiteralPath $ReleaseSkill)) {
        # Retira únicamente el componente release del destino seleccionado.
        & $Uninstaller @UninstallArguments
    }
}
