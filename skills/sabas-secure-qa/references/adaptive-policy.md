# Política adaptable de Sabas

Antes de revisar código, consulta `scripts/security_policy.py --repo <raíz>` (ruta relativa a sabas-secure-qa). No ejecutes este inventario para preguntas informativas sin código.

Si el estado es missing o legacy, pregunta en español:
1. ¿Desarrollo personal, interno o público/en producción?
2. ¿SonarQube/SonarCloud, Codex Security, ninguna u otras herramientas (nombres)?

Resume las opciones y pide autorización antes de escribir. Usa `python <ruta>/security_policy.py --repo <raíz> --configure personal --confirmed` y añade únicamente los argumentos confirmados: `--strict`, `--sonar`, `--codex-security`, `--other NOMBRE` (repetible). Para «cambia mi perfil», muestra primero la política actual y advierte si se reducen controles. No instales nada, no envíes código a servicios externos ni guardes credenciales.

El archivo existente se conserva en sus valores de gobierno al migrar; se serializa como JSON, subconjunto de YAML 1.2. El lector admite JSON y mapas YAML simples con listas JSON. Rechaza sintaxis ambigua, enlaces y configuraciones inválidas. No reemplaces un archivo que no se pueda interpretar. Haz copia antes de migrar si necesitas conservar comentarios o formato. Un esquema v1 mantiene el comportamiento de riesgo reforzado hasta la configuración explícita; no presupone herramientas desactivadas.

Personal: mínimos de secretos, entradas, inyecciones, errores y dependencias; pruebas dirigidas y escalado por riesgo. Interno: añade pruebas funcionales y revisión de permisos e integraciones aplicables. Público: añade evidencia de límites de confianza, controles negativos, modelo de amenazas y seguridad de publicación aplicable. Estricto: mantiene la profundidad de seguridad heredada, sin adelantar Sonar ni Codex Security. Ningún perfil autoriza eludir controles críticos ni rebajar R3/R4.

Recomienda herramientas según el stack (Sonar para calidad, Codex Security desde un entorno compatible, Semgrep/Bandit/Trivy según el caso); explica instalación/configuración oficial y pide confirmación independiente. No ejecutes nombres como comandos. Otras herramientas necesitan un procedimiento de evidencia explícito.
