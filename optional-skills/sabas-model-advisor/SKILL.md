---
name: sabas-model-advisor
description: Asesor opcional y sin red para comparar configuraciones de modelos cuando el usuario pide una recomendación explícita. No inicia sesiones, no sustituye controles ni cambia el modelo.
license: MIT
compatibility: Agent Skills standard for GitHub Copilot, Claude Code, OpenAI Codex, Hermes Agent and Google Antigravity IDE. No network or model switching required.
metadata:
  version: "0.1.0"
---

# Sabas Model Advisor (experimental)

Usar solo por petición explícita. Sigue el [contrato y ejemplo](README.md).
Clasifica la tarea y su riesgo antes de comparar configuraciones; nunca rebajes
una exigencia de seguridad para ahorrar. Trata los catálogos como referencias,
no como un inventario real: solicita o utiliza datos comprobados del entorno
actual. Si faltan datos, comunica incertidumbre y sigue con el flujo normal
sin fingir ahorros, precios ni estados de cuota. Si propone un cambio, el
usuario decide; no pauses ni cambies de modelo por tu cuenta.
Para presupuestos de CI o ventanas de uso, aplica la guía de continuidad de
Sabas Efficient Development, si está instalada.
