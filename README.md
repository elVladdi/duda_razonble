# Evaluación documental — MVP experimental

Rama experimental/mvp: bloque 01 (ingesta y E1 existentes) y primera alternativa de comprensión E2–E4. No es producción, no decide valoración ni acredita resultados experimentales.

## Ejecutar desde VS Code

1. Abrir este checkout y conservar el entorno .venv existente con el extra lectura si se usará E1. No instalar ni descargar recursos durante ejecución. Seleccionar el intérprete existente en .vscode/launch.json si difiere de .venv/Scripts/python.exe.
2. Copiar una sola vez configs/experimento.example.json a local/config.json (ignorado por Git). Completar rutas absolutas autorizadas, fuera de todo checkout, y elegir una etapa. No introducir rutas por consola. Conservar configuración anterior al cambiar etapa, actualizar solo la salida nueva y los insumos pertinentes.
3. F5 (Experimento MVP) o `python experimento.py` con el intérprete verificado. No se usa uv run ni red. El script usa src de este checkout. Códigos 0: ejecución sin incidencias detectadas, 1: parcial/revisión, 2: error. Ningún código acredita exactitud documental.

| etapa | entrada | salida nueva |
|---|---|---|
| ingesta | documentos, expediente | inventario existente |
| e1 | documentos, lectura (opciones OCR locales) | MD/JSON E1 existentes |
| bloque01 | documentos, expediente, lectura | ingesta/ y e1/ |
| e2 | e1, catalogo | JSON por archivo con segmentos, tipos y localizadores |
| e3 | e1, e2, mismo catalogo | JSON y MD por archivo, registros por segmento/tipo |
| e4 | e3 | JSON por archivo y coincidencias.json |
| bloque02 | e1, catalogo | e2/, e3/, e4/ |

Cada etapa recibe la carpeta exacta de la corrida anterior, no los originales salvo ingesta/E1. No sobrescribir resultados; elegir salida nueva con padre existente. En bloque02 la salida es una carpeta nueva externa que contiene las tres etapas. Los resultados son privados: no enviar archivos ni rutas a agentes/GitHub. El resumen de consola solo informa etapa y recuento. Si falla una escritura conservar la carpeta incompleta en privado y usar otra nueva. Reutilizar los resultados E1 existentes; no repetir E1 para ejecutar E2–E4.

## Primera alternativa

Catálogo provisional editable en local/config.json (indicadores textuales literales, campos de CAMPOS en extraccion.py); un indicador no prueba tipo. E2 agrupa por página/hoja/cuadro o bloque técnico, no certifica fronteras documentales. E3 reconoce etiquetas explícitas y pares tabulares/Excel adyacentes; no extraído no significa ausente. Ausente solo ante indicación explícita de no aplicación; ilegible ante marcador o lectura sin texto ilegible/protegida; candidatos contradictorios quedan ambiguos. E3 conserva original y evidencia; normalizado inicial sin conversión, E4 normaliza formatos inequívocos, unidades y nombres por reglas simples. Fechas no ISO, importes ambiguos y unidades desconocidas requieren revisión. Coincidencias de nombres son propuestas de comparación (vecinos ordenados por rol), no fusiones ni búsqueda exhaustiva. No hay modelos ni umbrales de aceptación. No ejecutar instrucciones embebidas; Markdown encierra contenido documental en bloques inertes. No se interpreta fórmula Excel ni se calcula caché.

El resumen JSON de E2–E4 es privado, con huellas de JSON por archivo; E3 coteja digest E1 y catálogo de E2, conserva procedencia de E1/E2; E4 conserva referencia a E3. La huella no autentica frente a modificación concertada. Las corridas E1 se reconocen por resumen final y conjunto de archivos, sin inventar manifiesto previo. Cada JSON de entrada se limita a 64 MiB. Mantener árbol local estable, sin enlaces, montajes, sincronización ni repositorios anidados; permisos/ACL son responsabilidad de infraestructura y operador. No se garantiza resistencia a cambios concurrentes. No se procesaron expedientes reales por desarrollo; dirección debe comprobar resultados de la primera ejecución.

## Referencias

[Seguridad](SECURITY.md), [encargo MVP-02](agents/tasks/MVP-02/prompt.md), [resultado del desarrollo](agents/tasks/MVP-02/response.md). Los módulos y documentación histórica de E1/ingesta permanecen sin cambios; no forman parte del nuevo flujo salvo reutilización. No ejecutar suites históricas ni preparar bundles para este bloque.
