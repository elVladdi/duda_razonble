# DEV-005 — respuesta CODEX a corrección 01
2026-12-09. Dirección transmite respuesta del desarrollo:

> Publiqué las dos correcciones en `dev/DEV-005-lectura`. Commit `a8ae99c`.
> - AUD005-01: En Windows, cada archivo se procesa bajo una cuota de memoria configurable. Al terminar, el lector verifica que el trabajador y sus descendientes hayan finalizado.
> - AUD005-02: Word conserva el ordinal físico y la columna de cuadrícula de cada celda. Excel distingue una caché ausente del cero y de una cadena vacía explícita.
> Pasaron las cinco pruebas nuevas en Windows. Solo se ejecutaron esas regresiones. Sin bloqueos.

Coordinación verifica publicación del SHA a8ae99c563724d67f2e1c03a16f4e3e5564a0176; delta desde 7e6415e66f51736520c6a7aa2d5df008413fa070: lectura.py, lectura_base.py, lectura_office.py y tests/test_lectura.py. Sin cambios fuera del alcance autorizado. CI [48403704498/job 148660084502](https://github.com/elVladdi/duda_razonble/actions/runs/48403704498/job/148660084502): logs verificados, checkout exacto, versiones 0.11.11/5.15.2/13.0.0, 247 passed +2 subtests en clon (33.35 s), integrado (40.00 s) y restaurado (24.91 s); Ruff, 20 archivos, identidad y Git limpio. Reutilizar evidencia; no equivale a dictamen auditor ni OCR real.
