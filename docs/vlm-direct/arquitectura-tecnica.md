# Arquitectura técnica — cliente VLM directo (VLM-003)

**Rama:** experimental/vlm-direct · **Versión ejecutable:** 0.1.0 · **Documentación:** VLM-003A (2026-12-14).
**Destinatario:** desarrollador que recibe el proyecto sin conocimiento previo.
Guía de operación y protocolo de comparación: [P02](p02.md). Marco de la alternativa: [README](README.md). Estándar: [CODING_STANDARDS.md](../../CODING_STANDARDS.md).

Esta guía describe el **cliente de inferencia VLM-003**, conservado en VLM-004. Para la preparación automática de PDF y el flujo integrado P03, consultar [P03 — preparación PDF](p03.md). Los diagramas de esta guía corresponden al cliente, no al nuevo módulo.

## 1. Alcance y responsabilidades

El cliente es un instrumento de diagnóstico, no un pipeline de expedientes. Realiza una inferencia independiente por ejecución. Python valida configuración y archivos ya preparados, compone una solicitud, consulta la identidad del modelo local, transporta los datos y registra la evidencia. Ollama ejecuta el VLM; este genera texto a partir de la instrucción y las entradas. El especialista coteja filas, campos, totales, moneda y omisiones fuera del código. No hay cálculo o validación aritmética de la tabla en esta iteración; un total generado por el VLM es texto extraído o generado, no un cálculo verificado.

| Estado | Componente |
|---|---|
| Implementado | Cliente TXT, PNG/JPEG o ambos; prompt común; API loopback; verificación previa; F5/CLI; resultados privados. |
| Probado en CI (VLM-003) | Seis pruebas con API simulada y archivos temporales; no inferencia, decodificación de imagen ni F5 real en CI. |
| Auditado | [Dictamen VLM-003](../../agents/tasks/VLM-003/audit-response.md): conformidad técnica del instrumento bajo precondiciones, no certificación de calidad documental. |
| Experimentación real previa registrada | [P02-B4](../../agents/tasks/VLM-003/p02-b4-results.md), [P02-A-API](../../agents/tasks/VLM-003/p02-a-api-results.md) y [P02-C-API](../../agents/tasks/VLM-003/p02-c-api-results.md): consultar esos registros para el cotejo y límites de evidencia. VLM-003A no repite las corridas ni modifica sus datos. |
| Incorporado en VLM-004 (separado del cliente) | Preparación PDF por página, cobertura mecánica y enlace opcional a una consulta: [P03](p03.md). |
| Propuesto, no implementado | Inventario de expedientes, clasificación/segmentación, extracción a contrato, contraste y aritmética verificada, revisión por expediente. |

## 2. Mapa de archivos y dependencias

Las rutas versionadas son relativas a la raíz del checkout. Los documentos, la configuración de trabajo y los artefactos de inferencia son privados. RAIZ se calcula desde __file__, no desde el directorio corriente.

| Archivo o componente | Responsabilidad / punto de mantenimiento |
|---|---|
| [scripts/vlm_prueba.py](../../scripts/vlm_prueba.py) | Punto de entrada, transporte HTTP, preparación, preflight y persistencia. Un solo módulo; no importa ingesta ni cola. |
| [.vscode/launch.json](../../.vscode/launch.json) | Perfil debugpy «VLM-003 — prueba local»; program y cwd en workspace, consola integrada, sin args. Usa el intérprete seleccionado. |
| [configs/vlm.example.json](../../configs/vlm.example.json) | Ejemplo público y valores iniciales P02-B4. Copiar una sola vez a local/vlm.json y editar rutas autorizadas. |
| local/vlm.json (no versionado) | CONFIG por defecto; selección de representación, entradas, modelo, etiqueta, timeout, opciones, raíz de resultados. |
| [p02-prompt.txt](../../agents/tasks/VLM-003/p02-prompt.txt) | Instrucción común literal; conservar misma huella en comparaciones. |
| [tests/test_vlm_prueba.py](../../tests/test_vlm_prueba.py) | Pruebas unitarias/funcionales simuladas, no dataset experimental. |
| [scripts/check_documentation.py](../../scripts/check_documentation.py) | Verifica formalmente encabezado, asignación y docstrings AST. No demuestra suficiencia semántica. |
| [.github/workflows/vlm-003.yml](../../.github/workflows/vlm-003.yml) | CI focalizada previa en Windows/Python 3.11, no instala modelos. |
| [p02.md](p02.md) | Procedimiento operativo, parámetros iniciales, comparación y seguridad. |
| [VLM-003/response.md](../../agents/tasks/VLM-003/response.md), [VLM-003A/response.md](../../agents/tasks/VLM-003A/response.md) | Evidencias de implementación y actualización documental, SHA, controles y límites. |
| Ollama / Qwen3-VL | Servicio local en 127.0.0.1:11434 y modelo instalado. No lo arranca ni lo descarga el cliente. |
| Carpeta externa de resultados | Subcarpeta exclusiva por corrida; respuesta.txt y resultado.json, si la escritura correspondiente tiene éxito. No publicar. |

Dependencias de Python: biblioteca estándar 3.11. argparse gestiona CLI; pathlib, datetime y uuid generan rutas/nombres; hashlib identifica bytes; base64 prepara imagen; http.client realiza transporte directo; json serializa/deserializa; math/re validan opciones y etiquetas; time mide duración monotónica; sys comunica códigos. debugpy solo se necesita para F5; CLI no lo requiere. No se requiere instalar el paquete ni modificar uv.lock.

## 3. Pipeline implementado y flujo de llamadas

El primer diagrama muestra los datos y ramas de decisión. Las etiquetas "2" y "1" se refieren al código de salida esperado; excepciones no contempladas, interrupciones y fallos de recursos pueden propagarse. El registro de fallo es un intento, no una garantía de persistencia.

```mermaid
flowchart TD
    F5["VS Code F5 / CLI"] --> M["main: leer JSON privado"]
    M --> C{"JSON y argumentos válidos"}
    C -->|No| E2["Código 2: sin inferencia"]
    C -->|Sí| P["ejecutar → preparar: opciones, rutas y prompt UTF-8"]
    P --> D{"Modo"}
    D -->|texto| T["Leer TXT UTF-8; concatenar con dos saltos"]
    D -->|imagen| I["Leer PNG/JPEG por firma; base64"]
    D -->|ambos| B["Concatenar TXT y codificar una imagen"]
    T --> H["Construir solicitud y registro inicial; huellas"]
    I --> H
    B --> H
    P -. "Error previsto" .-> E2
    T -. "Error previsto" .-> E2
    I -. "Error previsto" .-> E2
    B -. "Error previsto" .-> E2
    H --> R{"mkdir exclusivo externo"}
    R -->|Fallo| E2
    R -->|OK| V["comprobar_modelo: version, tags, show"]
    V --> L{"Evidencia local suficiente"}
    L -->|No / fallo| X["Registrar error y etapa"]
    L -->|Sí| G["api: POST /api/generate a loopback"]
    G --> O["Ollama / VLM: inferencia"]
    O --> A["api: getresponse, status 200, read acotado, JSON"]
    G -. "Fallo previsto" .-> X
    A -->|Objeto válido| S["Guardar respuesta_api y métricas"]
    A -. "Error previsto" .-> X
    S --> Q{"response es str"}
    Q -->|No| X
    Q -->|Sí| W["escribir respuesta.txt"]
    W -->|Fallo previsto| X
    W -->|OK| J["escribir resultado.json"]
    X --> J
    J -->|Fallo| E1["Código 1"]
    J -->|OK con error previo| E1
    J -->|OK con respuesta| E0["Código 0: registro, no exactitud"]
    E0 --> U["Cotejo humano de filas y campos"]
```

El segundo diagrama identifica invocadores reales, efectos y retorno. Las consultas version/tags/show no contienen documentos; el único envío documental es generate. Cada invocación de api crea y cierra su propia conexión. No se devuelve el contexto a una consulta posterior.

```mermaid
sequenceDiagram
    participant F as F5 / CLI
    participant M as main
    participant E as ejecutar
    participant P as preparar
    participant D as Disco local
    participant V as comprobar_modelo
    participant A as api
    participant O as Ollama / VLM
    F->>M: argv o sin argumentos
    M->>D: leer local/vlm.json o --config
    D-->>M: JSON
    M->>E: config
    E->>P: config
    P->>D: ruta_local + leer prompt/TXT/imagen según modo
    D-->>P: bytes
    Note over P: huella, UTF-8, concatenación, base64
    P-->>E: solicitud, registro, raíz
    E->>D: nueva_corrida + mkdir
    E->>V: registro mutable
    V->>A: /api/version (GET)
    A->>O: HTTP GET
    O-->>A: JSON versión
    A-->>V: dict
    V->>A: /api/tags (GET)
    A->>O: HTTP GET
    O-->>A: inventario
    A-->>V: dict
    Note over V: coincidencia, tamaño, remoto
    V->>A: /api/show (POST modelo)
    A->>O: HTTP POST
    O-->>A: model_info y otros campos
    A-->>V: dict
    V-->>E: None; registro actualizado
    E->>A: /api/generate (solicitud)
    A->>O: conexion.request POST JSON
    O-->>A: getresponse; read de cuerpo
    A-->>E: dict respuesta
    E->>D: escribir respuesta.txt
    E->>D: escribir resultado.json
    E-->>M: código 0/1/2
    M-->>F: código de proceso
```

El diagrama de secuencia representa el camino exitoso. En el camino de error, las llamadas posteriores al fallo no se hacen, excepto el intento de resultado.json una vez creada la corrida. Un error de preflight nunca debe conducir a generate. El flujo de archivos, memoria y servicio es:

```mermaid
flowchart LR
    subgraph DISCO["Disco autorizado: fuentes"]
        K["local/vlm.json"]
        P["prompt UTF-8"]
        T["TXT opcional"]
        I["PNG/JPEG opcional"]
    end
    subgraph PY["Python: memoria"]
        C["config dict"]
        S["solicitud dict"]
        R["registro dict"]
        A["api: JSON UTF-8"]
    end
    subgraph SERV["Servicio local"]
        O["Ollama"]
        V["VLM"]
    end
    subgraph OUT["Disco externo: corrida"]
        RT["respuesta.txt"]
        RJ["resultado.json"]
    end
    K --> C
    C --> S
    C --> R
    P -->|instrucción| S
    T -->|texto compuesto| S
    I -->|base64| S
    P -->|SHA-256| R
    T -->|SHA-256 si procede| R
    I -->|SHA-256 si procede| R
    S -->|POST generate| A
    A <-->|HTTP loopback| O
    O <--> V
    A -->|objeto respuesta| R
    R -->|response| RT
    R -->|objeto completo y metadatos| RJ
```

No se comparte memoria o transporte con experimental/mvp. Los campos de respuesta no son ejecutados como instrucciones por Python.

## 4. Mapa de funciones (orden de lectura recomendado)

Todas las funciones están en [vlm_prueba.py](../../scripts/vlm_prueba.py). Los nombres son anclas de búsqueda en el editor, más estables que números de línea. Las anotaciones Python no sustituyen el contrato de esta sección.

| Función / clase | Invocador principal | Entrada y retorno | Efecto y punto de extensión |
|---|---|---|---|
| main | bloque __main__; perfil F5; prueba de configuración | argv list[str] o None → int | Lee config JSON; despacha ejecutar; no inferencia directa. |
| ParserSeguro.error | argparse en main | message str → no retorno (SystemExit 2) | Evita reproducir argumentos privados; --help normal. |
| ejecutar | main | config dict → int | Orquestación; crea corrida, preflight, inferencia, registro y códigos. |
| preparar | ejecutar | config dict → (solicitud dict, registro dict, resultados Path) | Validación, lectura y composición; sin red/escritura. |
| ruta_local | preparar | valor str, relativa bool → Path | Resuelve existente; solo prompt puede ser relativo a RAIZ. No autoriza rutas por sí misma. |
| leer | preparar | ruta Path → bytes | Lee archivo regular no vacío, máx. 32 MiB por entrada. |
| huella | preparar | datos bytes → str SHA-256 hex | Identidad de bytes; sin I/O. |
| nueva_corrida | ejecutar | etiqueta str validada → str | Nombre UTC y UUID; no crea carpeta. |
| comprobar_modelo | ejecutar | registro dict mutable → None | Preflight; actualiza identidad observada; falla antes de enviar documentos. |
| remoto | comprobar_modelo | objeto dict → bool | Indica remote_model/remote_host truthy. No comprueba red. |
| api | comprobar_modelo, ejecutar | ruta str, datos dict/None, segundos int → dict | GET/POST directo; serializa, envía, recibe/parsea y cierra. |
| ErrorPrueba | api, comprobar_modelo; capturada por ejecutar | causa controlada | Diagnóstico sin cuerpo HTTP ni texto de documento. |
| escribir | ejecutar | ruta Path, texto str → None | Crea UTF-8 exclusivo, newline vacío; no garantiza escritura atómica. |

### Operaciones críticas que debe localizar un mantenedor

1. **Lectura del prompt:** en preparar, "prompt = leer(ruta_local(config.get(\"prompt\", PROMPT), relativa=True))" y "instruccion = prompt.decode(\"utf-8-sig\")". Se conserva huella de bytes; solo se quita BOM al decodificar.
2. **Composición:** en preparar, "solicitud[\"prompt\"] += \"\\n\\n\" + contenido" en texto/ambos. "solicitud[\"images\"] = [base64.b64encode(imagen).decode(\"ascii\")]" en imagen/ambos. Una cadena y una imagen como máximo; no se ejecuta OCR.
3. **Preflight:** comprobar_modelo llama a api para version, tags y show; verifica tamaño entero positivo y metadatos. El archivo de resultados ya tiene carpeta reservada, pero no se ha enviado contenido al VLM.
4. **Invocación de inferencia:** en ejecutar, "respuesta = api(\"/api/generate\", solicitud, segundos=registro[\"segundos_timeout_socket\"])". En api, "cuerpo = ... json.dumps(...).encode(\"utf-8\")" y **"conexion.request(..., ruta, body=cuerpo, ...)"** es la instrucción que transmite el POST. No basta localizar el nombre del modelo.
5. **Recepción:** "respuesta = conexion.getresponse()" obtiene estado/cabeceras; "bruto = respuesta.read(MAX_RESPUESTA + 1)" lee cuerpo de éxito y "resultado = json.loads(bruto)" lo deserializa. api retorna dict, ejecutar lo conserva como respuesta_api. No se lee cuerpo HTTP de estado distinto de 200.
6. **Persistencia:** ejecutar invoca escribir primero sobre respuesta.txt y después sobre resultado.json. escribir usa ruta.open("x", encoding="utf-8", newline=""). El JSON es el objeto reserializado, no un volcado byte por byte del HTTP.

## 5. Contratos JSON

Estos contratos describen el comportamiento actual, no nuevos validadores ni esquemas normativos. Los ejemplos son esquemáticos/ficticios; las rutas ilustrativas no deben copiarse sin adaptarlas al entorno autorizado. No se añaden campos al código por aparecer en esta guía.

### 5.1 Configuración de entrada (config)

Objeto JSON leído en main. Campos desconocidos se rechazan en preparar. El JSON se lee UTF-8-sig; rutas de entrada/respuesta son cadenas, no URL. La clave modo gobierna qué archivo se abre.

| Campo | Tipo | Obligatorio / valor por defecto | Semántica y restricciones |
|---|---|---|---|
| modo | string | Sí | texto, imagen o ambos. |
| texto | string | Sí en texto/ambos | Ruta absoluta existente de TXT; UTF-8-sig, no vacío/solo blancos ni NUL, hasta 32 MiB; no se lee en imagen. |
| imagen | string | Sí en imagen/ambos | Ruta absoluta existente; firma PNG/JPEG, hasta 32 MiB; no se lee en texto. Extensión no es el criterio. |
| prompt | string | No; agents/tasks/VLM-003/p02-prompt.txt | Absoluta o relativa a RAIZ; archivo no vacío/solo blancos, UTF-8-sig, hasta 32 MiB. |
| resultados | string | Sí | Ruta absoluta a directorio existente, resuelto fuera de RAIZ y de repositorios detectados por .git en ancestros. |
| etiqueta | string | No; P02 | 1–40 caracteres ASCII A-Z, a-z, 0-9, guion o guion bajo. El ejemplo P02-B4 elige otra etiqueta. |
| modelo | string | No; qwen3-vl:8b-instruct-q4_K_M | nombre:tag explícito, caracteres alfanuméricos ASCII, punto, guion y guion bajo; sin subcadena cloud (insensible a caja). |
| segundos | integer | No; 900 | Timeout de socket en segundos, 1–3600; no un SLA ni un plazo total. |
| opciones | object | No; {} sobre defaults | Solo cuatro campos abajo. Se combinan defaults y ajustes sin cambiar según modo. |

| Campo de opciones | Tipo | Default | Restricción / unidad |
|---|---|---|---|
| temperature | number | 0 | Finito, 0–2; sin unidad; no garantiza determinismo. |
| seed | integer | 42 | ≥ 0; semilla solicitada. |
| num_ctx | integer | 8192 | > 0; tokens de contexto solicitados. |
| num_predict | integer | 4096 | > 0; máximo de tokens de generación solicitado. |

Los booleanos no son números admitidos en estas validaciones. Los enteros no tienen máximo explícito salvo segundos; el servidor puede rechazar opciones. Para una comparación controlada, la misma instrucción y opciones deben mantenerse entre modalidades. Ejemplo mínimo de configuración:

```json
{
  "modo": "ambos",
  "texto": "C:/Ejemplo/entrada.txt",
  "imagen": "C:/Ejemplo/entrada.png",
  "resultados": "C:/Ejemplo/resultados"
}
```

Los otros campos usan defaults. El ejemplo completo y comandos operativos se mantienen en [p02.md](p02.md), no duplicarlos aquí. CLI --config permite otra ruta de JSON; una ruta CLI relativa se interpreta desde el cwd. La preparación no crea el directorio raíz ni lo mueve. Las rutas relativas solo están admitidas para prompt dentro de config (se resuelve desde RAIZ, no desde el directorio del config; la implementación no exige que el prompt final quede dentro de RAIZ).

### 5.2 Payload /api/generate (solicitud)

| Campo | Tipo | Presencia | Significado |
|---|---|---|---|
| model | string | Siempre | Etiqueta solicitada, previamente cotejada con tags/show. |
| prompt | string | Siempre | Instrucción decodificada; en texto/ambos, dos saltos de línea adicionales y texto decodificado completo. |
| stream | boolean | Siempre false | Solicita un único objeto JSON, no un flujo de fragmentos. |
| options | object | Siempre | temperature, seed, num_ctx, num_predict; solicitados, no acreditados efectivos. |
| images | array[string] | Solo imagen/ambos | Exactamente una cadena base64 ASCII de bytes de imagen, sin prefijo data URL. |

| Modo | prompt | images |
|---|---|---|
| texto | Instrucción + dos saltos + TXT | Clave ausente |
| imagen | Instrucción | Lista con imagen |
| ambos | Instrucción + dos saltos + TXT | Lista con imagen |

Ejemplo esquemático en modo ambos (la cadena de imagen es un marcador, **no** un PNG/JPEG ejecutable):

```json
{
  "model": "qwen3-vl:8b-instruct-q4_K_M",
  "prompt": "INSTRUCCION P02\n\nTEXTO FICTICIO",
  "stream": false,
  "options": {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 4096},
  "images": ["BASE64_DE_IMAGEN"]
}
```

No hay context, messages ni tools en el payload; no se reutilizan context/thinking devueltos. El cliente no configura raw, format, keep_alive u otras opciones de Ollama. El preflight usa GET /api/version, GET /api/tags y POST /api/show con {"model": "..."}; no usa esta solicitud ni envía texto o imagen. api toma datos=None como GET y dict como POST, codifica JSON UTF-8 con allow_nan=False; no acepta URL de usuario ni redirige. Solo los llamadores del módulo eligen endpoints fijos; api por sí sola no valida una lista blanca de rutas.

### 5.3 Resultado privado (registro)

El registro se inicia en preparar y se completa por mutación en comprobar_modelo y ejecutar. Los campos de preflight y generación no disponibles se distinguen de cero; la respuesta original del modelo no se transforma en un esquema tabular. La escritura final usa ensure_ascii=True, indent=2, allow_nan=False. No almacena el payload completo en un campo separado ni guarda rutas de entrada, aunque la respuesta podría reproducir datos; todos los resultados son privados.

| Campo | Tipo nominal | Presencia / significado |
|---|---|---|
| esquema | integer | Siempre 1; esquema de registro, no versionado de paquete. |
| version_script | string | Siempre 0.1.0; versión instrumental. |
| fecha_utc | string ISO 8601 | Siempre; fecha UTC de preparación del registro. |
| etiqueta, modo, modelo | string | Siempre; selección administrativa/representación/etiqueta solicitada. |
| ollama, digest_modelo | string o null | Inicialmente null; version y digest tal como los informa el servidor durante preflight, no identidad criptográfica verificada. |
| opciones_solicitadas | object | Siempre; cuatro parámetros combinados. |
| segundos_timeout_socket | integer | Siempre; timeout en segundos. |
| sha256_prompt | string | Siempre; SHA-256 hexadecimal de bytes originales del prompt. |
| sha256_texto, sha256_imagen | string o null | Siempre; SHA-256 de bytes originales leídos, null si modalidad no usada. |
| sha256_prompt_enviado | string | Siempre; SHA-256 del string compuesto, recodificado UTF-8 antes de preflight; acredita contenido preparado, no transmisión por sí solo (existe aunque no se llegue a generate). No es huella del cuerpo JSON ni de la imagen. |
| stream | boolean | Siempre false. |
| verificacion_modelo | string | Solo si preflight supera comprobaciones; valor tags_size_positivo_y_show_model_info_sin_indicadores_remotos. |
| capabilities | array[string] o null nominal | Se añade tras preflight exitoso, si no está disponible queda null. No es un validador de capacidades. |
| respuesta_api | object | Solo si api(generate) devolvió dict; íntegro, puede incluir campos adicionales como context, thinking, etc. |
| metadatos | object | Siempre, con ocho claves de la tabla siguiente; null inicial/ausente. |
| metadatos_no_disponibles | array[string] | Siempre; nombres de las ocho claves ausentes o null. |
| estado | string | Al registrar éxito/error previsto: respuesta_registrada o error. No es un estado de evaluación aduanera. |
| error | object | Solo error previsto tras mkdir: etapa, tipo, causa opcional (ErrorPrueba). |
| segundos_cliente | number | Segundos monotónicos desde después de mkdir hasta antes de escritura JSON final; incluye preflight, generación, intento de escritura del texto; excluye preparación y escritura JSON final. |

Metadatos copiados del objeto API, **sin validación exhaustiva de sus tipos**. Los tipos son los nominales esperados de Ollama, no un esquema impuesto. La consola filtra a int/bool y razones stop/length; no filtra el JSON privado.

| Campo en metadatos | Tipo nominal (o null) | Unidad / interpretación |
|---|---|---|
| done | boolean | Estado de finalización informado, no cobertura. |
| done_reason | string | Motivo informado, p. ej. stop o length; no prueba causa raíz. |
| prompt_eval_count | integer | Tokens de entrada evaluados, según servidor. |
| eval_count | integer | Tokens generados, según servidor. |
| total_duration | integer | Nanosegundos, total informado por servidor. |
| load_duration | integer | Nanosegundos, carga del modelo. |
| prompt_eval_duration | integer | Nanosegundos, evaluación de prompt. |
| eval_duration | integer | Nanosegundos, generación. |

Conversión de unidades para análisis externo: ns / 1 000 000 000 = segundos. No sumar ni derivar automáticamente conteos en el cliente. Para comparar filas/campos utilizar cotejo humano; los tokens no son filas.

Ejemplo de **registro completo esquemático** de éxito, usando marcadores de hash deliberadamente no válidos (no son datos ni huellas de documentos):

```json
{
  "esquema": 1,
  "version_script": "0.1.0",
  "fecha_utc": "2026-01-01T00:00:00+00:00",
  "etiqueta": "EJEMPLO",
  "modo": "texto",
  "ollama": "VERSION_EJEMPLO",
  "modelo": "qwen3-vl:8b-instruct-q4_K_M",
  "digest_modelo": null,
  "opciones_solicitadas": {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 4096},
  "segundos_timeout_socket": 900,
  "sha256_prompt": "HASH_EJEMPLO_PROMPT",
  "sha256_texto": "HASH_EJEMPLO_TEXTO",
  "sha256_imagen": null,
  "sha256_prompt_enviado": "HASH_EJEMPLO_COMPUESTO",
  "stream": false,
  "verificacion_modelo": "tags_size_positivo_y_show_model_info_sin_indicadores_remotos",
  "capabilities": ["completion", "vision"],
  "respuesta_api": {"response": "RESPUESTA FICTICIA", "done": true, "done_reason": "stop", "eval_count": 10},
  "metadatos": {
    "done": true, "done_reason": "stop", "prompt_eval_count": null,
    "eval_count": 10, "total_duration": null, "load_duration": null,
    "prompt_eval_duration": null, "eval_duration": null
  },
  "metadatos_no_disponibles": [
    "prompt_eval_count", "total_duration", "load_duration",
    "prompt_eval_duration", "eval_duration"
  ],
  "estado": "respuesta_registrada",
  "segundos_cliente": 1.25
}
```

La vista error puede contener metadatos parciales del preflight y no contener respuesta_api, verificacion_modelo o capabilities. Ejemplo de **fragmento** de error, no registro completo:

```json
{
  "estado": "error",
  "error": {"etapa": "generar", "tipo": "ErrorPrueba", "causa": "HTTP_503"}
}
```

Un resultado con response válido puede retornar 0 aunque done=false o done ausente/null; independientemente, done_reason=length indica parada por límite informado. Si response no es str, se conserva objeto API y se registra error; no se escribe respuesta.txt. Si falla JSON después del texto, queda posible archivo parcial o texto sin registro, código 1. No inventar ausencia de campo como cero o cadena vacía. El programa no verifica semántica de los valores arbitrarios devueltos por el servidor.

## 6. Ejecución y depuración por condición

### Arranque

Seguir los pasos de [p02.md](p02.md): rama correcta, Python 3.11, perfil F5 «VLM-003 — prueba local», copiar configuración solo si no existe, editar rutas locales absolutas y carpeta de resultados existente fuera de Git. Ollama previamente instalado y ejecutándose con el modelo local, funciones cloud desactivadas y desconexión física antes de usar datos reales, todo en entorno autorizado. No instalar nada para depurar. CLI equivalente:

```powershell
python scripts/vlm_prueba.py
python scripts/vlm_prueba.py --config local/vlm.json
```

El perfil ejecuta el mismo main sin argumentos ni preguntas. Para reproducir un fallo, utilizar únicamente fixtures ficticios en el entorno de desarrollo; no compartir Variables, Watch, terminal o capturas con datos reales. El depurador permite inspeccionar contenido privado localmente, pero no es un mecanismo de anonimización. La operación experimental real requiere autorización.

### Puntos de interrupción útiles en VS Code

Colocar breakpoint en la instrucción indicada (buscar texto exacto). Si se requiere, clic derecho → Agregar punto de interrupción condicional; usar expresiones sin modificar variables. F10 para avanzar por bloque, F11 para entrar en una función, F5 para continuar. No forzar valores ni saltarse comprobaciones.

| Situación | Punto / condición de breakpoint | Variables a revisar localmente |
|---|---|---|
| No inicia F5 o código 2 | main, "config = json.loads(...)"; preparar, al leer config["modo"] | args.config, tipo y claves del JSON; intérprete/perfil. No exponer rutas. |
| Diferenciar ramas | preparar, "if modo in (\"texto\", \"ambos\"):"; condición modo == "ambos" | modo, claves de solicitud, longitud de bytes; verificar que ruta no usada no se lee. |
| Preflight no acredita modelo | comprobar_modelo, "if len(candidatos) != 1:"; condición len(candidatos) != 1 | modelo, candidatos; ficha size y remoto; detalle model_info. |
| Inspeccionar envío | api, "conexion.request(...)" con condición ruta == "/api/generate" | ruta, tipo de datos, options, presencia images; no imprimir prompt/body. Detener antes del envío si no se autoriza. |
| HTTP no 200 | api, "if respuesta.status != 200:" con condición respuesta.status != 200 | status; no leer cuerpo ni seguir redirecciones. |
| Analizar parada | ejecutar, "registro[\"respuesta_api\"] = respuesta", condición respuesta.get("done_reason") == "length" | done, done_reason, eval_count, prompt_eval_count; no confundir límite con calidad. |
| Salida faltante | escribir, "with ruta.open(...)" o except de JSON final | permisos y existencia del destino; etapa/error; no sobrescribir corrida. |

No hay reintento automático. Cambiar configuración o modo solo entre corridas. Si se está depurando con un servidor local real, respetar precondiciones de seguridad y detener si no se cumplen.

### Diagnóstico por códigos de salida

| Código | Punto posible | Qué revisar |
|---|---|---|
| 0 | Texto y JSON escritos (o --help sin corrida) | estado, respuesta_api, métricas y cotejo manual; --help no ejecuta. |
| 1 | Error esperado de modelo/API/escritura tras mkdir | resultado.json si existe: error.etapa (verificar_modelo/generar/guardar_texto), error.tipo y causa opcional. Si JSON falló, revisar consola y carpeta sin suponer registro completo. |
| 2 | CLI/config/entrada/destino inválido | Argumentos y archivo JSON, claves obligatorias, modo, rutas, permisos, límites, colisión; no hubo inferencia. |
| Otro o excepción | No contemplado por bloques except, cancelación, agotamiento | Revisar localmente pila sin publicar datos; no asegurar JSON diagnóstico ni reintentar a ciegas. |

## 7. Invariantes, seguridad y limitaciones de diseño

- Loopback fijo: no proxies, redirecciones ni llamadas externas implementadas por el cliente. El servidor es confiable bajo control de operador; no autentica al daemon, verifica pesos criptográficamente ni desconexión física. Etiqueta/tags/show son evidencia de preflight; el modelo podría cambiar entre verificación y generación. Mantener servidor/modelo estables.
- Resuelve rutas y rechaza UNC explícitas o resueltas, pero no garantiza que unidades mapeadas, enlaces o sincronizaciones sean seguras. Mantener fuentes y directorio externo locales, autorizados, estables, sin escritores concurrentes y con ACL adecuadas. mkdir exclusivo no equivale a aislamiento total. 0o700 es solicitud al SO; no certifica ACL Windows.
- Solo firma PNG/JPEG, no decodificación; solo TXT UTF-8 y un documento preparado por representación. Límites de lectura 32 MiB/entrada y 64 MiB/cuerpo HTTP no son un límite total de memoria (base64, UTF-8 y JSON añaden copias). El archivo JSON de configuración no usa ese límite.
- Timeout de socket, no plazo total. No hay streaming, recuperación, atomicidad de par de archivos, ni reintentos automáticos. No promete captura de toda excepción. El registro JSON es reserializado, no evidencia forense de bytes HTTP.
- La consola normal no incluye rutas, hashes, texto ni cuerpo de error; no publicar capturas de depuración, respuesta, configuración o huellas reales. Git ignore es defensa adicional, no barrera de confidencialidad. No usar expedientes reales en CI. Los originales se abren en lectura.
- Los defaults son solicitados y no certifican parámetros efectivos, determinismo o exactitud. El VLM puede omitir o alterar campos; done_reason=stop no garantiza completitud y length solo identifica una parada informada. Cotejar original y salida; no tomar decisiones aduaneras del código 0.

## 8. Pruebas y transferencia de conocimiento

[tests/test_vlm_prueba.py](../../tests/test_vlm_prueba.py) contiene seis pruebas ya acreditadas en [CI VLM-003](https://github.com/elVladdi/duda_razonble/actions/runs/49399372521) sobre el candidato auditado. El fixture es mínimo y ficticio; api se sustituye por simular salvo prueba de transporte donde HTTPConnection es un Mock. correr captura consola y ejecuta persistencia real temporal; setUp registra limpieza. ultimo lee el nombre de corrida mayor en orden léxico para la misma etiqueta; no sirve como buscador general de corridas.

| Prueba | Garantía en el escenario simulado |
|---|---|
| test_tres_modos_y_metricas | Contratos por modo, opciones, huellas de entradas, metadatos, objeto íntegro, exclusividad y fuente intacta; no aserción independiente de hash compuesto. |
| test_opcionales_ausentes | Digest y métricas ausentes sin invención. |
| test_modelo_ausente_y_remoto | Rechazo de preflight sin generate, etiqueta cloud sin API. |
| test_http_loopback_y_fallo | Constructor loopback, 302 sin lectura, cierre, 503 y JSON error. |
| test_rutas_y_entradas_invalidas | Destino inseguro o colisión/entrada inválida, sin envío ni sobrescritura del testigo. |
| test_configuracion_f5_y_prompt | Perfil/ejemplo/encargo coherentes, main sin args con ejecutar simulado; no VS Code real. |

Comando focalizado (para cambios funcionales futuros autorizados): "py -3.11 -m unittest discover -s tests -p test_vlm_prueba.py -v". VLM-003A es documental; su evidencia debe comprobar AST sin docstrings y control formal focalizado, no reproducir inferencias ni suites históricas. Los docstrings e información de --help cambian por diseño; no afirmar identidad binaria/introspectiva. El verificador formal comprueba estructura, no la coherencia semántica de esta guía.

## 9. Evolución propuesta del pipeline de expedientes (no implementado)

Este diagrama es una **propuesta conceptual de expediente**, no el flujo actual. La preparación PDF individual ya dispone de módulo VLM-004; los demás componentes requieren encargos específicos. Los contratos, herramientas y criterios se definirán en sus encargos y auditorías. Mantener la Alternativa A independiente del MVP y la decisión final humana.

```mermaid
flowchart TD
    A["Propuesta: originales autorizados"] --> B["Inventario y hashes por archivo"]
    B --> C["Preparación PDF: representación por página"]
    C --> D["Control de cobertura y procedencia"]
    D --> E["VLM: clasificación / segmentación"]
    E --> F["VLM: extracción a contrato de evidencia"]
    F --> G["Contraste DAM - factura - otros comerciales"]
    G --> H["Python: verificaciones y aritmética determinista"]
    H --> I["Revisión humana / decisión especialista"]
```

Puntos de extensión, **solo cuando se autoricen**:

- Preparación de representaciones: VLM-004 implementa módulo separado con contratos de página/archivo y huellas ([P03](p03.md)); futuras ampliaciones no deben cargar PDF en el cliente ni alterar originales.
- Transporte/modelo: api y comprobar_modelo son fronteras naturales de adaptación; conservar verificación local, no introducir endpoints remotos sin decisión de seguridad.
- Modo/configuración: preparar es el lugar de validación y composición; versionar cambios del contrato y preservar comparabilidad de P02.
- Registro: ejecutar y escribir separan persistencia de inferencia; cualquier nuevo esquema debe preservar evidencia previa y distinguir datos extraídos de cálculos. No reinterpretar corridas históricas.
- Evaluación documental: módulo separado consume registros y evidencia, no confundir response con verdad. Requiere referencia experta y cobertura verificable. No mezclar sin autorización la rama experimental/mvp.

Para incorporar a un desarrollador: leer esta guía, localizar main y ejecutar, recorrer preparar y api con el mapa, comprender ejemplos/ausencias y revisar las seis pruebas; solo después plantear cambios focalizados y actualizar código, contratos, diagramas y evidencia conjuntamente.
