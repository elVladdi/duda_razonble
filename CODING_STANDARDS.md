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
