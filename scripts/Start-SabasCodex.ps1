# Ejecuta el aviso voluntario fuera del asistente y de los hooks de seguridad.
$NoticeScript = Join-Path $PSScriptRoot 'sabas_update_notice.py'
# Conserva los argumentos del usuario para el CLI real.
$CodexArguments = @($args)
# El aviso es de mejor esfuerzo; cualquier fallo deja continuar Codex.
try {
    # Usa Python 3 con el mismo criterio que el instalador.
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -B $NoticeScript --home $HOME startup Codex
    }
    elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python -B $NoticeScript --home $HOME startup Codex
    }
}
catch {
    # Nunca impide iniciar el agente por un error del aviso.
    Write-Warning 'Sabas: update notice unavailable; continuing.'
}
# Invoca Codex normalmente, sin usar el modelo para comprobar versiones.
& codex @CodexArguments
