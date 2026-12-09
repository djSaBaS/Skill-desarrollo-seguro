# Sabas Model Advisor 0.1.0 (experimental)

Módulo opcional, sin red ni dependencias externas. No se instala por defecto ni
con una selección de componentes `All` sin `ModelAdvisor`. No activa ganchos,
no descarga modelos ni lee cuentas, precios o cuotas. No cambia el modelo, no
hace llamadas de pago ni interrumpe el trabajo automáticamente.

```powershell
./scripts/Setup-SabasSecureDev.ps1 -Target Codex -Components ModelAdvisor
./scripts/Setup-SabasSecureDev.ps1 -Target Codex -Components All,ModelAdvisor
./scripts/Update-SabasSecureDev.ps1 -Target Codex -Components ModelAdvisor
./scripts/Uninstall-SabasSecureDev.ps1 -Target Codex -Components ModelAdvisor
```

El selector admite también Hermes y Antigravity. Repite la selección expresa al
actualizar. La desinstalación completa (`-Components All`) lo retira si estaba
instalado.

## Usarlo

```bash
python optional-skills/sabas-model-advisor/scripts/advisor.py --inventory codex
python optional-skills/sabas-model-advisor/scripts/advisor.py < inventory.json
```

En PowerShell usa `Get-Content -Raw inventory.json | python ruta/al/advisor.py`.
El primer comando muestra referencias históricas, no disponibilidad real. El
segundo lee una captura verificada. Ejemplo ficticio; sustituye la fecha por
aquella en que comprobaste el selector, las capacidades y el entorno local:

```json
{
  "reviewed": "2026-12-01",
  "policy": "BALANCED",
  "task": {"level": 1, "category": "documentation", "capabilities": []},
  "current": {"assistant": "ejemplo", "name": "A", "effort": "alto",
    "capacity": 4, "cost": 5, "available": true, "fits": true, "capabilities": []},
  "candidates": [{"assistant": "ejemplo", "name": "B", "effort": "normal",
    "capacity": 2, "cost": 1, "available": true, "fits": true, "capabilities": []}]
}
```

- Nivel y capacidad: enteros de 1 a 5. Las categorías opcionales aplican su
  mínimo; `critical: true` fija un mínimo de 4. Coste: entero de 0 a 100 en una
  escala ordinal propia y común para esa captura. **No son precios ni tokens.**
- Usa el mismo asistente. Confirma los requisitos, el ajuste al equipo y la
  disponibilidad para cada configuración. Si falta un dato, déjalo en
  `null` o ausente. El asesor ignora candidatos incompletos; si la configuración
  actual o la fecha no están verificadas devuelve `uncertain`.
- ECO acepta ahorros menores; BALANCED exige el umbral configurado; PERFORMANCE
  compara capacidad; DISABLED y `override: true` desactivan solo la sugerencia.
  Ninguno desactiva controles de seguridad. Las acciones posibles son
  `continue`, `uncertain` y `suggest_switch`. JSON inválido sale con código 2.
- Para ventanas de Codex/Claude o gasto real de CI, usa la
  [guía de cuotas y continuidad](../../skills/sabas-efficient-development/references/budgets-and-continuity.md).
  No hay una medición de tokens ahorrados, inventario en directo ni calibración
  universal de los catálogos.
