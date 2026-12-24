# Convierte un argumento en una representación segura para la línea de comandos de Windows.
function ConvertTo-SabasWindowsProcessArgument {
    # Declara el argumento que debe escaparse.
    param([AllowNull()][string]$Value)
    # Representa un argumento nulo o vacío con comillas explícitas.
    if ($null -eq $Value -or $Value.Length -eq 0) { return '""' }
    # Duplica las barras invertidas que preceden a una comilla según la regla de CommandLineToArgvW.
    $Escaped = $Value -replace '(\\*)"', '$1$1\"'
    # Duplica las barras invertidas finales porque quedarán antes de la comilla de cierre.
    $Escaped = $Escaped -replace '(\\+)$', '$1$1'
    # Devuelve el argumento entre comillas para conservar espacios y caracteres Unicode.
    return '"' + $Escaped + '"'
}

# Ejecuta un proceso nativo con captura UTF-8 y un límite de tiempo determinista.
function Invoke-SabasTimedNativeCapture {
    # Declara el comando, argumentos, variables de entorno y timeout permitido.
    param(
        # Recibe un nombre resoluble por PATH o una ruta de ejecutable.
        [Parameter(Mandatory = $true)][string]$Command,
        # Recibe argumentos separados y nunca una cadena construida por shell.
        [string[]]$Arguments = @(),
        # Permite variables temporales para los diagnósticos de Hermes.
        [hashtable]$EnvironmentVariables = @{},
        # Limita la espera para impedir bloqueos indefinidos del instalador.
        [ValidateRange(1, 300)][int]$TimeoutSeconds = 30
    )
    # Inicializa el proceso para que el bloque de limpieza sea seguro aunque falle el arranque.
    $Process = $null
    # Inicializa el estado de timeout antes de iniciar el proceso.
    $TimedOut = $false
    # Resuelve el ejecutable mediante PATH sin invocar un shell intermedio.
    try { $ResolvedCommand = Get-Command $Command -ErrorAction Stop | Select-Object -First 1 }
    catch {
        # Devuelve un resultado estructurado cuando el comando no está instalado.
        $FailureText = [string]$_.Exception.Message
        return [PSCustomObject]@{ ExitCode = 127; Lines = @($FailureText); Text = $FailureText; TimedOut = $false }
    }
    # Usa la ruta física cuando el proveedor la expone y conserva el nombre como fallback.
    $ResolvedPath = if (-not [string]::IsNullOrWhiteSpace([string]$ResolvedCommand.Source)) { [string]$ResolvedCommand.Source } else { [string]$ResolvedCommand.Path }
    # Crea la configuración de proceso sin activar la interpretación de comandos de PowerShell.
    $ProcessInfo = New-Object System.Diagnostics.ProcessStartInfo
    # Desactiva el shell para mantener separados los argumentos y el destino.
    $ProcessInfo.UseShellExecute = $false
    # Evita abrir ventanas visibles durante una actualización.
    $ProcessInfo.CreateNoWindow = $true
    # Redirige stdout para capturar diagnósticos sin bloquear el pipe.
    $ProcessInfo.RedirectStandardOutput = $true
    # Redirige stderr para tratar avisos como datos y no como errores de PowerShell 5.1.
    $ProcessInfo.RedirectStandardError = $true
    # Construye la línea de argumentos con quoting compatible con Windows y POSIX.
    $QuotedArguments = @($Arguments | ForEach-Object { ConvertTo-SabasWindowsProcessArgument -Value ([string]$_) })
    # Detecta wrappers Windows .cmd/.bat que requieren cmd.exe para poder iniciarse sin ShellExecute.
    $IsWindowsBatch = ($env:OS -eq 'Windows_NT') -and ($ResolvedPath -match '(?i)\.(cmd|bat)$')
    # Configura el ejecutable y la línea final según el tipo de archivo localizado.
    if ($IsWindowsBatch) {
        # Usa el cmd.exe del sistema, no uno suministrado por PATH o por el bundle.
        $ProcessInfo.FileName = Join-Path $env:SystemRoot 'System32\cmd.exe'
        # Agrupa la llamada completa para que cmd.exe ejecute exactamente el wrapper seleccionado.
        $CommandLine = (ConvertTo-SabasWindowsProcessArgument -Value $ResolvedPath) + $(if ($QuotedArguments.Count -gt 0) { ' ' + ($QuotedArguments -join ' ') } else { '' })
        # Añade /d para impedir AutoRun y /s /c para ejecutar solo la línea construida.
        $ProcessInfo.Arguments = '/d /s /c "' + $CommandLine + '"'
    }
    else {
        # Ejecuta directamente el binario real cuando Hermes expone un .exe o un ejecutable POSIX.
        $ProcessInfo.FileName = $ResolvedPath
        # Une únicamente argumentos ya escapados, sin permitir expansión de variables o redirecciones.
        $ProcessInfo.Arguments = ($QuotedArguments -join ' ')
    }
    # Solicita UTF-8 cuando la versión de .NET expone la propiedad de los streams nativos.
    try {
        # Construye UTF-8 sin BOM para leer salidas modernas de Hermes.
        $Utf8Encoding = New-Object System.Text.UTF8Encoding($false)
        # Configura la decodificación de stdout.
        $ProcessInfo.StandardOutputEncoding = $Utf8Encoding
        # Configura la decodificación de stderr.
        $ProcessInfo.StandardErrorEncoding = $Utf8Encoding
    }
    catch {
        # Conserva la codificación predeterminada en runtimes que no permiten fijarla.
    }
    # Añade las variables temporales al entorno hijo sin modificar la sesión del instalador.
    foreach ($EnvironmentName in $EnvironmentVariables.Keys) {
        # Asigna siempre texto para que el contrato de ProcessStartInfo sea estable.
        $ProcessInfo.EnvironmentVariables[[string]$EnvironmentName] = [string]$EnvironmentVariables[$EnvironmentName]
    }
    # Construye el objeto de proceso con la configuración ya validada.
    $Process = New-Object System.Diagnostics.Process
    # Asocia la configuración al proceso.
    $Process.StartInfo = $ProcessInfo
    try {
        # Inicia el proceso y falla de forma controlada si Windows no puede ejecutarlo.
        if (-not $Process.Start()) { throw "Unable to start native command: $Command" }
        # Empieza a leer ambos streams de forma asíncrona para evitar deadlocks por buffers llenos.
        $StdoutTask = $Process.StandardOutput.ReadToEndAsync()
        # Empieza a leer stderr en paralelo para conservar avisos y diagnósticos.
        $StderrTask = $Process.StandardError.ReadToEndAsync()
        # Espera como máximo el tiempo acordado para esta llamada.
        $Completed = $Process.WaitForExit($TimeoutSeconds * 1000)
        # Termina el proceso y sus descendientes cuando supera el límite.
        if (-not $Completed) {
            # Marca la evidencia de timeout para que el instalador pueda degradar la integración.
            $TimedOut = $true
            # En Windows termina primero el árbol para no dejar vivo al Python/CLI hijo de un wrapper .cmd.
            if ($env:OS -eq 'Windows_NT') {
                # Resuelve taskkill desde el directorio del sistema para no depender de PATH.
                $TaskKillPath = Join-Path $env:SystemRoot 'System32\taskkill.exe'
                # Comprueba que la herramienta del sistema exista antes de usarla.
                if (Test-Path -LiteralPath $TaskKillPath) {
                    # Finaliza únicamente el PID que este helper acaba de iniciar y sus hijos.
                    try { & $TaskKillPath /PID ([string]$Process.Id) /T /F 2>$null | Out-Null } catch { }
                }
            }
            # Intenta terminar el proceso principal también en runtimes donde taskkill no está disponible.
            try { $Process.Kill() } catch { }
            # Espera un máximo adicional para que el proceso principal cierre los streams redirigidos.
            try { [void]$Process.WaitForExit(2000) } catch { }
        }
        # Completa las lecturas asíncronas sin volver a bloquear indefinidamente tras un timeout.
        if ($TimedOut) {
            # Da un margen corto a stdout para cerrar después de terminar el árbol.
            [void]$StdoutTask.Wait(1000)
            # Da el mismo margen corto a stderr.
            [void]$StderrTask.Wait(1000)
        }
        else {
            # Espera completamente ambas corrientes cuando el proceso terminó normalmente.
            $StdoutTask.Wait()
            # Completa la lectura de stderr antes de construir el resultado.
            $StderrTask.Wait()
        }
        # Recupera stdout ya decodificado.
        $StdoutText = if ($StdoutTask.IsCompleted) { [string]$StdoutTask.Result } else { '' }
        # Recupera stderr ya decodificado.
        $StderrText = if ($StderrTask.IsCompleted) { [string]$StderrTask.Result } else { '' }
        # Une las dos corrientes para conservar toda la evidencia disponible.
        $CombinedText = (($StdoutText.TrimEnd(), $StderrText.TrimEnd() | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join [Environment]::NewLine).Trim()
        # Divide la salida en líneas estables incluso si el proceso usó saltos POSIX en Windows.
        $Lines = if ([string]::IsNullOrWhiteSpace($CombinedText)) { @() } else { @($CombinedText -split "`r?`n") }
        # Usa 124 como código convencional de timeout y conserva el código real en el resto de casos.
        $ExitCode = if ($TimedOut) { 124 } else { [int]$Process.ExitCode }
        # Añade una explicación accionable cuando el límite fue alcanzado.
        if ($TimedOut) { $Lines = @("Command timed out after $TimeoutSeconds seconds: $Command $($Arguments -join ' ')") + $Lines }
        # Devuelve el contrato que consumen los instaladores y diagnósticos.
        return [PSCustomObject]@{ ExitCode = $ExitCode; Lines = $Lines; Text = ($Lines -join [Environment]::NewLine); TimedOut = $TimedOut }
    }
    catch {
        # Convierte un fallo de lanzamiento o captura en un resultado no verificado sin ocultar la causa.
        $FailureText = [string]$_.Exception.Message
        # Devuelve código 127 para diferenciar el fallo del proceso de un timeout observado.
        return [PSCustomObject]@{ ExitCode = 127; Lines = @($FailureText); Text = $FailureText; TimedOut = $false }
    }
    finally {
        # Libera handles nativos aunque Hermes falle o exceda el tiempo.
        if ($null -ne $Process) { $Process.Dispose() }
    }
}
