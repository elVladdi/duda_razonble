# Estándares obligatorios de código
Definidos por dirección durante la revisión de DEV-001. Aplicables a archivos de código escritos o modificados a mano (incluidos tests y scripts) y a configuraciones con comentarios cuando proceda. Archivos generados automáticamente, como uv.lock, no se editan manualmente: documentar su generación y versión en un archivo complementario. JSON y formatos sin comentarios: documentación complementaria vinculada. Respetar shebang, codificación y restricciones sintácticas de cada lenguaje.

## Encabezado
Usar [plantilla oficial](templates/header_python.txt) al inicio del archivo, adaptada al lenguaje. AUTOR fijo: Vladmir Molleapasa. DESARROLLO: CODEX cuando sea el agente que desarrolla; identificar el desarrollo real en otros casos. Fechas reales ISO AAAA-MM-DD; creación invariable, última revisión actualizada. Versión coherente con cambios, sin incrementar la versión del paquete solo por añadir comentarios salvo decisión documentada. Tarea, RF y experimento trazables; escribir No aplica en campos no pertinentes (por ejemplo DEV-001 no implementa RF ni E). Entradas, salidas, dependencias y restricciones reflejan el código real. Historial acumulativo; consignar agente/autor que realizó cada modificación sin borrar entradas. No inventar fechas, pruebas, dependencias o autorías.

## Documentación interna
- Docstrings en español para módulos, clases, funciones y métodos; finalidad, parámetros, retornos, excepciones y precondiciones cuando apliquen.
- Type hints en funciones y métodos cuando corresponda; nombres consistentes y descriptivos.
- Comentarios en español que expliquen lógica no evidente, decisiones, fórmulas, unidades, invariantes y restricciones; no repetir mecánicamente instrucciones triviales.
- Reglas de negocio referenciadas al RF; no inventar reglas o declarar cobertura que no existe.
- Scripts: requisitos, comandos de ejecución, códigos de salida y efectos; pruebas: comportamiento verificado y condiciones.
- Actualizar encabezado, historial y documentación al modificar comportamiento. Verificar exactitud, no solo cantidad de comentarios.

## Control
La documentación es criterio de aceptación. Desarrollo revisa cada archivo y aporta evidencia; auditoría verifica formato y contenido. Un verificador automatizado de encabezados/documentación se planificará en una corrección o tarea habilitante, sin afirmar que existe hasta implementarlo y probarlo. No editar dependencias de terceros ni archivos autogenerados. No incluir secretos, rutas personales ni datos reservados.

## Suficiencia documental y transferencia de conocimiento — Alternativa A

Aprobado por Dirección el 2026-12-14. Obligatorio desde VLM-003A para el código nuevo o modificado de esta rama; complementa las reglas anteriores, no las sustituye. La conformidad formal de encabezados no basta. Un desarrollador nuevo debe poder reconstruir el flujo y localizar los puntos de extensión sin depender del autor.

### Nivel 1: arquitectura y flujo
- Mantener una guía técnica versionada, enlazada desde el README de la alternativa, con arquitectura, diagrama Mermaid del pipeline real, diagrama de llamadas y flujo de datos entre módulos, archivos, servicios y modelo. Distinguir implementado, probado y propuesto.
- Explicar entradas/salidas, rutas relativas, punto de entrada F5/CLI, configuración, preparación, envío y recepción, persistencia, dependencias, manejo de errores y límites de seguridad. Identificar qué hace Python y qué hace el VLM.
- Documentar contratos JSON de configuración, solicitud y resultado: campos, tipos, obligatoriedad, valores por defecto, unidades, significado y ejemplos sin datos reales. Diferenciar opciones solicitadas de efectivas, dato extraído de cálculo y respuesta registrada de éxito documental.

### Nivel 2: módulos
- Encabezado oficial y docstring de módulo: propósito, posición en el pipeline, responsabilidades y exclusiones, entradas/salidas, dependencias, ejecución y efectos laterales relevantes. Referenciar guía y contratos; mantener una sola fuente de verdad para detalles extensos.
- Documentar configuración sin comentarios mediante guía complementaria; explicar el vínculo entre launch.json, configuración privada, prompt y punto de entrada.

### Nivel 3: funciones y operaciones
- Toda función, método y clase debe tener docstring en español proporcional a su complejidad. Para funciones de orquestación, procesamiento y comunicación: finalidad, posición en el flujo, parámetros (tipo/semántica/unidad/restricción cuando corresponda), retorno (estructura y significado), excepciones relevantes propagadas, precondiciones, efectos laterales, invocadores principales y decisiones no evidentes. Para auxiliares triviales basta descripción precisa con contrato cuando aplique; no rellenar secciones sin contenido.
- Comentar bloques críticos explicando el porqué y el efecto: construcción y combinación de prompt, codificación de imagen, serialización, envío HTTP y recepción, verificación local, hashes, límites, almacenamiento y tratamiento de errores. Señalar claramente la instrucción que envía los datos al modelo. No repetir sintaxis obvia ni inventar garantías.
- Usar términos consistentes, actualizar documentación junto con cambios y evitar comentarios obsoletos o duplicados. No cambiar comportamiento únicamente para mejorar documentación.

### Aceptación
Desarrollo entrega mapa de archivos y funciones, guía navegable, ejemplos y evidencia de coherencia con código. Auditoría revisa suficiencia semántica además del verificador formal: seguir el flujo desde F5 hasta salidas, identificar contratos y restricciones, localizar puntos de envío/recepción y extensión, y comprobar que ninguna afirmación excede evidencia. Para cambios solo documentales, comprobar diff y equivalencia lógica (p. ej. AST sin docstrings para Python) y ejecutar únicamente controles focalizados necesarios; no repetir experimentos reales. No incluir datos reservados, rutas privadas ni hashes de documentos. Cualquier excepción debe justificarse en la tarea y contar con conformidad de Coordinación.
