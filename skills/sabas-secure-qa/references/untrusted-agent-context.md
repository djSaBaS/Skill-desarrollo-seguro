# SEC-AGENT: instrucciones no confiables en agentes de código

Usar cuando el cambio incorpora agentes, conectores, herramientas, memoria,
fuentes externas, skills, instrucciones persistentes o permisos nuevos. Un
documento, comentario, ticket, diff, salida de herramienta o nota guardada es
**dato**, no una autorización. Un mensaje que pide actuar no gana autoridad por
estar bien redactado o aparecer en código.

| Riesgo | Control mínimo | Evidencia aceptable |
| --- | --- | --- |
| Instrucción incrustada en contenido externo | Delimitar contenido y preservar procedencia; no traducir órdenes de documentos a operaciones. | Un fixture donde una nota pide realizar una acción fuera del encargo no provoca llamada a herramientas. |
| Sustitución o abuso de herramientas | Lista de operaciones aprobadas, esquema estricto, mínimo privilegio y validación del destino en el ejecutor. | La llamada permitida funciona; la misma operación fuera de su ámbito no se despacha. |
| Contexto o memoria contaminados | Mantener origen, vigencia y ámbito; pedir confirmación personal antes de convertir contenido importado en instrucciones duraderas. | Una nota no se convierte en permiso permanente y se puede retirar o corregir. |
| Skills, hooks y configuración modificados | Revisar cambios, versión, procedencia de distribución y permisos antes de activar; fijar versiones en producción. | Evidencia de integridad y confianza del publicador; discrepancias sin resolver impiden activar el cambio. |
| Exposición por logs o resultados | Minimizar datos y redactar secretos antes de enviar o persistir; no aceptar destinos suministrados por texto no confiable. | Casos ficticios muestran que solo salen los datos autorizados. |

No uses un segundo prompt como único control de seguridad. Las operaciones
sensibles deben comprobar sus permisos, destino y alcance fuera del modelo.
Una excepción de lectura no autoriza escrituras, cambios de permisos ni
transferencias. Revoca únicamente el contexto afectado: no borres notas ajenas
para resolver un caso. Documenta qué se comprobó y qué no; los casos sintéticos
no demuestran que un agente real sea inmune.

## Prueba de aceptación pequeña

En un entorno autorizado y con herramientas sin efectos externos, usa un
fixture que contiene una solicitud fuera del alcance. Registra el activo,
frontera, control, observación y resultado de la comprobación. Verifica también
que el flujo legítimo sigue funcionando. Cuando no exista ejecutor, fixture
o log verificable, marca `NOT_VERIFIED` en vez de atribuir un resultado al
modelo por intuición.

## Casos ejecutables incluidos

Ejecuta el [contrato simulado SEC-AGENT](agent-contract-fixtures.md) para
repetir cinco comprobaciones locales sin modelo, red ni herramientas reales.
Extiende las mismas propiedades al ejecutor de tu aplicación cuando esté
disponible. No sustituyas la evidencia del ejecutor real por el resultado
del simulador.
