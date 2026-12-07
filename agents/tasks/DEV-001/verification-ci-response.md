# DEV-001 · Verificación integral mediante GitHub Actions

2026-12-07 · Desarrollo (CODEX) · Actividad 1.2 · RF y experimento: No aplica.

**Resultado de la ejecución 1: `success`.** GitHub ejecutó el código del head `df2a5bc698c1cea412dcdbb10b2046f3667411e2` en una máquina Windows x64 alojada. El paquete se importó como `0.1.0`, Ruff pasó, pytest aprobó las 47 pruebas y el verificador aceptó seis archivos. El control integrado reprodujo los tres resultados. La rama es `dev/DEV-001-bootstrap`. La evidencia está disponible para que coordinación y auditoría evalúen el cierre de AUD-03. [PR #2](https://github.com/elVladdi/duda_razonble/pull/2) · [Ejecución 1](https://github.com/elVladdi/duda_razonble/actions/runs/47859224753) · [Job y logs](https://github.com/elVladdi/duda_razonble/actions/runs/47859224753/job/146768468154)

## Autorización y alcance

> Continúa desempeñando el rol de agente de desarrollo del proyecto Evaluación Documental en Duda Razonable.
>
> Autorizo la implementación y ejecución de la verificación integral mediante GitHub Actions para resolver el hallazgo AUD-03.
>
> Repositorio: [https://github.com/elVladdi/duda_razonble.git](https://github.com/elVladdi/duda_razonble.git)
>
> Rama: dev/DEV-001-bootstrap
>
> Lee y ejecuta las instrucciones contenidas en:
>
> agents/tasks/DEV-001/verification-ci-prompt.md
>
> Cumple estrictamente el protocolo y los estándares de documentación del proyecto.
>
> No modifiques el código previamente auditado, no fusiones la PR #2 ni inicies DEV-001A.

La revisión focalizada 03 aceptó el candidato `923e14388789c43466935d019d4d5dca01a8aedf`. Se verificó su ascendencia y se compararon el informe y la respuesta de auditoría con el commit auditor `868680c7de6a1e59d70e45e951830c3e13ba3626`. El head recibido de coordinación fue `e81470fb4093f7bdac20adc02b9a1849b4826ae0`. Su diferencia respecto del candidato consistía en siete archivos Markdown de seguimiento y auditoría. El commit de CI añadió exclusivamente `.github/workflows/ci.yml`. La otra ruta de esta entrega es `agents/tasks/DEV-001/verification-ci-response.md`. [Encargo](verification-ci-prompt.md) · [Resolución](coordinator-review-06.md) · [Revalidación focalizada](../../../audits/DEV-001/revalidation-03.md) · [Comparación candidato–CI](https://github.com/elVladdi/duda_razonble/compare/923e14388789c43466935d019d4d5dca01a8aedf..df2a5bc698c1cea412dcdbb10b2046f3667411e2)

## Identidad de la ejecución

| Referencia | Valor comprobado |
| --- | --- |
| Evento e imagen | `pull_request` de la PR #2 hacia `main`. Etiqueta `windows-2025`, Windows X64, imagen `win25-vs2026 20261129.326.1`. |
| Git del runner | `2.56.1.windows.1` |
| SHA del código ejecutado | `df2a5bc698c1cea412dcdbb10b2046f3667411e2`, devuelto por `git rev-parse HEAD` y cotejado con `github.event.pull_request.head.sha`. |
| SHA de la definición usada por Actions | `bf4f0ce1656e373bdb40e8be3bf986ecbc0c4f51`, según `GITHUB_WORKFLOW_SHA`. |
| Contenido de la definición | El blob `68f86607db82142f10f2d07773db41fd20e4beb4` del workflow en el head coincide con el obtenido al consultar el archivo en el SHA de la definición efectiva. |
| Equivalencia con el código auditado | `git merge-base --is-ancestor` y `git diff --exit-code` pasaron en el runner. La lista completa de diferencias muestra el workflow y los siete registros de coordinación. |
| Run y job | Run `47859224753`, job `146768468154`, ambos `completed / success`. |

El workflow se dispara una vez por evento de PR interna hacia `main`. El checkout usa el head exacto, desactiva la persistencia de credenciales y el job recibe únicamente permiso `contents: read`. Se fijó un límite de 15 minutos. La primera comprobación exige que estén ausentes la venv, la caché de uv y el directorio de instalación de Python. El resultado se conserva en los logs del job. [Definición ejecutada](https://github.com/elVladdi/duda_razonble/blob/bf4f0ce1656e373bdb40e8be3bf986ecbc0c4f51/.github/workflows/ci.yml) · [Imágenes oficiales de GitHub](https://github.com/actions/runner-images#available-images)

## Dependencias y comprobaciones

Se contrastaron las referencias con `git ls-remote` en los repositorios de los publicadores y se leyeron sus archivos `action.yml` por SHA. El registro del runner confirma que GitHub cargó ambos commits.

| Dependencia | Referencia fijada |
| --- | --- |
| Checkout oficial de GitHub | v6.0.2 · `de0fac2e4500dabe0009e67214ff5f5447ce83dd`. [Acción](https://github.com/actions/checkout/tree/de0fac2e4500dabe0009e67214ff5f5447ce83dd) |
| setup-uv oficial de Astral | v7.6.0 · `37802adc94f370d6bfd71619e3f0bf239e1f3b78` · caché desactivada. [Acción](https://github.com/astral-sh/setup-uv/tree/37802adc94f370d6bfd71619e3f0bf239e1f3b78) |
| uv para Windows x86-64 | `0.13.13` · SHA-256 del ZIP `b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a`, cotejado con el digest de GitHub y el archivo de checksum de Astral. [Publicación oficial](https://github.com/astral-sh/uv/releases/tag/0.13.13) |
| CPython | `3.11.18` · intérprete gestionado instalado por uv desde la distribución `cpython-3.11.18-windows-x86_64-none` de Astral. [Distribución](https://github.com/astral-sh/python-build-standalone/releases/tag/20261201) |

| Comando o control del runner | Salida observada en la ejecución 1 |
| --- | --- |
| `uv --version` y `uv python install 3.11.18 --no-bin --no-registry` | `uv 0.13.13` e `Installed Python 3.11.18`. |
| `uv sync --locked --python 3.11.18` | Creó `.venv` y resolvió e instaló ocho paquetes. |
| Plataforma, versiones e importación mediante `uv run --locked python` | `Windows AMD64 CPython 3.11.18`, `Ruff 0.17.6 / pytest 9.2.0`, `duda_razonable 0.1.0`. Se comprobó la igualdad con cada valor esperado. |
| `uv run --locked python -m ruff check .` | `All checks passed!` |
| `uv run --locked python -m pytest -q` | `47 passed in 0.30s` |
| `uv run --locked python scripts/check_documentation.py` | `Documentación verificada en 6 archivos.` |
| `uv run --locked python scripts/check.py` | `All checks passed!`, `47 passed in 0.26s`, `Documentación verificada en 6 archivos.` |
| Integridad y Git | SHA-256 coincidentes antes y después, `git diff --check` satisfactorio y `git status --porcelain=v1` vacío. |

| Archivo | SHA-256 antes y después en el runner |
| --- | --- |
| `pyproject.toml` | `B58FE8761CF5C4C33740169ED2A81A49C92D4ED9F4B627641D748FB1F4C5BEEF` |
| `uv.lock` | `1BB8529CBBF7CC45C92423023E0B32FF477E24783209A9DAA14C1EE70411B1D6` |

GitHub marcó todos los pasos como satisfactorios. Los pasos PowerShell de varios comandos propagan los errores de los programas nativos. La PR #2 exige además el recuento de 47 pruebas y el inventario de seis archivos correspondientes al código auditado. En la revisión local previa, `actionlint .github/workflows/ci.yml` devolvió 0 con actionlint 1.7.9. Se revisaron el diff preparado, el encabezado, los permisos y los patrones de secretos y rutas personales. La prueba integral se realizó en el runner de GitHub.

## Revisión y repetición

1. Abrir el job enlazado y examinar **Verificar identidad y registrar hashes iniciales**. Comparar el SHA del código, el SHA del workflow, el blob y el inventario de diferencias con las referencias anteriores.
2. Revisar **Crear el entorno desde el lock y verificar versiones**, **Ruff**, **pytest y documentación**, **Control integrado** y **Comprobar hashes finales y estado de Git**. La API de Actions también permite recuperar los jobs y logs por los identificadores registrados.
3. Para repetir el mismo SHA, una persona con permisos de ejecución puede usar **Re-run all jobs** en esa ejecución. Un nuevo intento conserva la referencia original. Para revisar el commit que contiene este reporte, usar el run asociado a ese head en la PR y comprobar que el único cambio frente a `df2a5bc698c1cea412dcdbb10b2046f3667411e2` es este archivo.

La reproducción integral en GitHub aporta la evidencia que faltaba para AUD-03. Corresponde a coordinación y auditoría revisar la definición, la identidad del código y los logs antes de resolver el hallazgo. La aprobación de gobierno, código y fusión corresponde a dirección. AUD-05 continúa diferido a DEV-001A.
