# =============================================================================
# PROYECTO       : Evaluación Documental en Duda Razonable
# ARCHIVO        : contratos.py
# COMPONENTE     : Contratos documentales
# OBJETIVO       : Definir tipos, esquema y validación de inventario.
# AUTOR          : Vladmir Molleapasa
# DESARROLLO     : CHATGPT
# FECHA CREACIÓN : 2026-12-07
# ÚLTIMA REVISIÓN: 2026-12-07
# VERSIÓN        : 0.3.0
# TAREA          : DEV-002
# REQUERIMIENTOS : RF-01,12–16,21–26,33,47 (contratos)
# EXPERIMENTO    : No aplica
# ENTRADAS       : Objetos JSON versionados.
# SALIDAS        : Contratos y comprobaciones de integridad.
# DEPENDENCIAS   : Biblioteca estándar Python 3.11; pytest para pruebas.
# RESTRICCIONES  : Sin datos reales ni inferencias de negocio.
# HISTORIAL DE MODIFICACIONES
# -----------------------------------------------------------------------------
# Fecha       Versión   Autor     Descripción
# 2026-12-07  0.1.0     CHATGPT   Implementación inicial.
# 2026-12-07  0.1.1     CHATGPT   Separación de identidad lógica y archivo; integridad semántica.
# 2026-12-07  0.2.0     CHATGPT   AUD002-01: restricciones locales compartidas y contrato 2.0.0.
# 2026-12-07  0.2.1     CHATGPT   Precisión de rutas y unicidad de grupos de huellas.
# 2026-12-07  0.3.0     CHATGPT   FUNC004-01: identificadores genéricos y lectura compatible 2.0.0.
# =============================================================================
"""Contratos provisionales, serializables y sin reglas de valoración."""

import hashlib
import re
from pathlib import PurePosixPath
from typing import Literal, TypedDict, cast

VERSION = "2.1.0"

class Localizador(TypedDict):
    """Estructura serializable de localizador en la versión 1."""

    documento_id: str
    version_id: str
    pagina: int | None
    fragmento: str | None


class DAM(TypedDict):
    """Estructura serializable de dam en la versión 1."""

    referencia: str | None


class Campo(TypedDict):
    """Estructura serializable de campo en la versión 1."""

    id: str
    nombre: str
    estado: Literal["presente", "ausente", "no_evaluado", "ambiguo", "ilegible"]
    valor: str | None
    unidad: str | None
    moneda: str | None
    fuentes: list[Localizador]


class Hallazgo(TypedDict):
    """Estructura serializable de hallazgo en la versión 1."""

    id: str
    estado: Literal["no_evaluado", "ambiguo", "presente", "ausente"]
    descripcion: str | None
    fuentes: list[Localizador]


class Pago(TypedDict):
    """Estructura serializable de pago en la versión 1."""

    id: str
    estado: Literal["no_evaluado", "ambiguo", "presente", "ausente"]
    importe: str | None
    moneda: str | None
    fuentes: list[Localizador]


class Documento(TypedDict):
    """Estructura serializable de documento en la versión 1."""

    id: str
    ruta: str
    archivo_id: str
    version_id: str | None
    sha256: str | None
    tamano: int | None
    extension: str
    tipo: Literal["pdf", "txt", "zip", "imagen", "office", "desconocido"]
    estado: Literal["inventariado", "firma_invalida", "no_soportado", "no_legible", "limite", "modificado"]
    motivo: str
    fecha_modificacion_ns: int | None


class Duplicado(TypedDict):
    """Estructura serializable de duplicado en la versión 1."""

    sha256: str
    documentos: list[str]


class Expediente(TypedDict):
    """Estructura serializable de expediente en la versión 1."""

    schema_version: Literal["2.1.0"]
    expediente_id: str
    dam: DAM | None
    documentos: list[Documento]
    duplicados: list[Duplicado]
    campos: list[Campo]
    hallazgos: list[Hallazgo]
    pagos: list[Pago]


# Esquema publicado en schemas/expediente-2.1.0.json; prueba de igualdad obligatoria.
ESQUEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "urn:duda-razonable:expediente:2.1.0",
    "$ref": "#/$defs/Expediente",
    "$defs": {
        "Localizador": {
            "type": "object",
            "properties": {
                "documento_id": {
                    "type": "string",
                    "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                },
                "version_id": {
                    "type": "string",
                    "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                },
                "pagina": {
                    "anyOf": [
                        {
                            "type": "integer",
                            "minimum": 1
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "fragmento": {
                    "anyOf": [
                        {
                            "type": "string"
                        },
                        {
                            "type": "null"
                        }
                    ]
                }
            },
            "required": [
                "documento_id",
                "version_id",
                "pagina",
                "fragmento"
            ],
            "additionalProperties": False
        },
        "DAM": {
            "type": "object",
            "properties": {
                "referencia": {
                    "anyOf": [
                        {
                            "type": "string"
                        },
                        {
                            "type": "null"
                        }
                    ]
                }
            },
            "required": [
                "referencia"
            ],
            "additionalProperties": False
        },
        "Campo": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "minLength": 1
                },
                "nombre": {
                    "type": "string"
                },
                "estado": {
                    "enum": [
                        "presente",
                        "ausente",
                        "no_evaluado",
                        "ambiguo",
                        "ilegible"
                    ]
                },
                "valor": {
                    "anyOf": [
                        {
                            "type": "string",
                            "minLength": 1
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "unidad": {
                    "anyOf": [
                        {
                            "type": "string"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "moneda": {
                    "anyOf": [
                        {
                            "type": "string"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "fuentes": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Localizador"
                    }
                }
            },
            "required": [
                "id",
                "nombre",
                "estado",
                "valor",
                "unidad",
                "moneda",
                "fuentes"
            ],
            "additionalProperties": False,
            "if": {
                "properties": {
                    "estado": {
                        "enum": [
                            "presente"
                        ]
                    }
                }
            },
            "then": {
                "properties": {
                    "valor": {
                        "type": "string",
                        "minLength": 1
                    },
                    "fuentes": {
                        "type": "array",
                        "minItems": 1
                    }
                }
            },
            "else": {
                "properties": {
                    "valor": {
                        "type": "null"
                    }
                }
            }
        },
        "Hallazgo": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "minLength": 1
                },
                "estado": {
                    "enum": [
                        "no_evaluado",
                        "ambiguo",
                        "presente",
                        "ausente"
                    ]
                },
                "descripcion": {
                    "anyOf": [
                        {
                            "type": "string",
                            "minLength": 1
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "fuentes": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Localizador"
                    }
                }
            },
            "required": [
                "id",
                "estado",
                "descripcion",
                "fuentes"
            ],
            "additionalProperties": False,
            "if": {
                "properties": {
                    "estado": {
                        "enum": [
                            "presente"
                        ]
                    }
                }
            },
            "then": {
                "properties": {
                    "descripcion": {
                        "type": "string",
                        "minLength": 1
                    },
                    "fuentes": {
                        "type": "array",
                        "minItems": 1
                    }
                }
            },
            "else": {
                "properties": {
                    "descripcion": {
                        "type": "null"
                    }
                }
            }
        },
        "Pago": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "minLength": 1
                },
                "estado": {
                    "enum": [
                        "no_evaluado",
                        "ambiguo",
                        "presente",
                        "ausente"
                    ]
                },
                "importe": {
                    "anyOf": [
                        {
                            "type": "string",
                            "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "moneda": {
                    "anyOf": [
                        {
                            "type": "string"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "fuentes": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Localizador"
                    }
                }
            },
            "required": [
                "id",
                "estado",
                "importe",
                "moneda",
                "fuentes"
            ],
            "additionalProperties": False,
            "if": {
                "properties": {
                    "estado": {
                        "enum": [
                            "presente"
                        ]
                    }
                }
            },
            "then": {
                "properties": {
                    "importe": {
                        "type": "string",
                        "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])"
                    },
                    "fuentes": {
                        "type": "array",
                        "minItems": 1
                    }
                }
            },
            "else": {
                "properties": {
                    "importe": {
                        "type": "null"
                    }
                }
            }
        },
        "Documento": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                },
                "ruta": {
                    "type": "string",
                    "pattern": "^(?:(?!\\.{1,2}(?:/|$(?![\\s\\S])))[^/\\\\:\\u0000]+/)*(?!\\.{1,2}$(?![\\s\\S]))[^/\\\\:\\u0000]+$(?![\\s\\S])"
                },
                "archivo_id": {
                    "type": "string",
                    "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                },
                "version_id": {
                    "anyOf": [
                        {
                            "type": "string",
                            "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "sha256": {
                    "anyOf": [
                        {
                            "type": "string",
                            "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "tamano": {
                    "anyOf": [
                        {
                            "type": "integer",
                            "minimum": 0
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "extension": {
                    "type": "string"
                },
                "tipo": {
                    "enum": [
                        "pdf",
                        "txt",
                        "zip",
                        "imagen",
                        "office",
                        "desconocido"
                    ]
                },
                "estado": {
                    "enum": [
                        "inventariado",
                        "firma_invalida",
                        "no_soportado",
                        "no_legible",
                        "limite",
                        "modificado"
                    ]
                },
                "motivo": {
                    "type": "string",
                    "minLength": 1
                },
                "fecha_modificacion_ns": {
                    "anyOf": [
                        {
                            "type": "integer",
                            "minimum": 0
                        },
                        {
                            "type": "null"
                        }
                    ]
                }
            },
            "required": [
                "id",
                "ruta",
                "archivo_id",
                "version_id",
                "sha256",
                "tamano",
                "extension",
                "tipo",
                "estado",
                "motivo",
                "fecha_modificacion_ns"
            ],
            "additionalProperties": False,
            "if": {
                "properties": {
                    "estado": {
                        "enum": [
                            "inventariado",
                            "firma_invalida",
                            "no_soportado"
                        ]
                    }
                }
            },
            "then": {
                "properties": {
                    "sha256": {
                        "type": "string",
                        "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                    },
                    "version_id": {
                        "type": "string",
                        "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                    },
                    "tamano": {
                        "type": "integer",
                        "minimum": 0
                    }
                }
            },
            "else": {
                "properties": {
                    "sha256": {
                        "type": "null"
                    },
                    "version_id": {
                        "type": "null"
                    }
                }
            }
        },
        "Duplicado": {
            "type": "object",
            "properties": {
                "sha256": {
                    "type": "string",
                    "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                },
                "documentos": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "pattern": "^[0-9a-f]{64}$(?![\\s\\S])"
                    },
                    "minItems": 2,
                    "uniqueItems": True
                }
            },
            "required": [
                "sha256",
                "documentos"
            ],
            "additionalProperties": False
        },
        "Expediente": {
            "type": "object",
            "properties": {
                "schema_version": {
                    "enum": [
                        "2.1.0"
                    ]
                },
                "expediente_id": {
                    "type": "string",
                    "pattern": "^(?!(?:[Cc][Oo][Nn]|[Pp][Rr][Nn]|[Aa][Uu][Xx]|[Nn][Uu][Ll]|[Cc][Oo][Mm][1-9]|[Ll][Pp][Tt][1-9])$(?![\\s\\S]))[A-Za-z0-9][A-Za-z0-9_-]{0,127}$(?![\\s\\S])"
                },
                "dam": {
                    "anyOf": [
                        {
                            "$ref": "#/$defs/DAM"
                        },
                        {
                            "type": "null"
                        }
                    ]
                },
                "documentos": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Documento"
                    }
                },
                "duplicados": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Duplicado"
                    }
                },
                "campos": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Campo"
                    }
                },
                "hallazgos": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Hallazgo"
                    }
                },
                "pagos": {
                    "type": "array",
                    "items": {
                        "$ref": "#/$defs/Pago"
                    }
                }
            },
            "required": [
                "schema_version",
                "expediente_id",
                "dam",
                "documentos",
                "duplicados",
                "campos",
                "hallazgos",
                "pagos"
            ],
            "additionalProperties": False
        }
    }
}

def identificador(expediente: str, ruta: str) -> str:
    """Identifica una ocurrencia por expediente y ruta relativa, no por contenido."""
    return hashlib.sha256((expediente + "\0" + ruta).encode("utf-8")).hexdigest()


def identificador_archivo(expediente: str, ruta: str) -> str:
    """Identifica el archivo con espacio de nombres distinto del documento lógico."""
    return hashlib.sha256(("archivo\0" + expediente + "\0" + ruta).encode("utf-8")).hexdigest()


def validar_estructura(valor: object, esquema: dict) -> None:
    """Ejecuta las restricciones locales del subconjunto JSON Schema publicado.

    Las condiciones de objeto solo usan propiedades; la identidad calculada y
    referencias entre registros se comprueban aparte.
    """
    if "$ref" in esquema:
        validar_estructura(valor, ESQUEMA["$defs"][esquema["$ref"].split("/")[-1]])
        return
    if "anyOf" in esquema:
        for opcion in esquema["anyOf"]:
            try:
                validar_estructura(valor, opcion)
                return
            except ValueError:
                continue
        raise ValueError("tipo opcional inválido")
    if "enum" in esquema and valor not in esquema["enum"]:
        raise ValueError("estado o versión inválidos")
    tipo = esquema.get("type")
    if tipo == "object":
        if not isinstance(valor, dict) or set(valor) != set(esquema["required"]):
            raise ValueError("estructura de objeto inválida")
    if "properties" in esquema:
        if not isinstance(valor, dict):
            raise ValueError("objeto inválido")
        for clave, regla in esquema["properties"].items():
            if clave in valor:
                validar_estructura(valor[clave], regla)
    if tipo == "array":
        if not isinstance(valor, list) or len(valor) < esquema.get("minItems", 0):
            raise ValueError("lista inválida")
        if "items" in esquema:
            for elemento in valor:
                validar_estructura(elemento, esquema["items"])
        # En este contrato uniqueItems se usa solo en listas de huellas string.
        if esquema.get("uniqueItems") and len(valor) != len(set(valor)):
            raise ValueError("lista con elementos repetidos")
    elif tipo == "integer":
        if type(valor) is not int or valor < esquema["minimum"]:
            raise ValueError("entero inválido")
    elif tipo == "string":
        if not isinstance(valor, str) or len(valor) < esquema.get("minLength", 0):
            raise ValueError("texto inválido")
        if "pattern" in esquema and not re.search(esquema["pattern"], valor):
            raise ValueError("patrón inválido")
    elif tipo == "null" and valor is not None:
        raise ValueError("se esperaba nulo")
    if "if" in esquema:
        try:
            validar_estructura(valor, esquema["if"])
        except ValueError:
            validar_estructura(valor, esquema["else"])
        else:
            validar_estructura(valor, esquema["then"])


def validar_id_expediente(valor: object) -> None:
    """Aplica la regla de ID publicada también en la CLI, sin inferir una DAM."""
    validar_estructura(valor, ESQUEMA["$defs"]["Expediente"]["properties"]["expediente_id"])


def validar_expediente(valor: object) -> Expediente:
    """Comprueba estructura, identidad, rutas, hashes y referencias; devuelve el contrato."""
    validar_estructura(valor, ESQUEMA)
    exp = cast(Expediente, valor)
    validar_id_expediente(exp["expediente_id"])
    docs = {}
    hashes = {}
    rutas = set()
    for doc in exp["documentos"]:
        ruta = doc["ruta"]
        p = PurePosixPath(ruta)
        if (not ruta or p.is_absolute() or p.as_posix() != ruta
                or any(x in ("", ".", "..") for x in ruta.split("/"))
                or "\\" in ruta or ":" in ruta or "\0" in ruta):
            raise ValueError("ruta relativa inválida")
        esperado = identificador(exp["expediente_id"], ruta)
        if (doc["id"] != esperado
                or doc["archivo_id"] != identificador_archivo(exp["expediente_id"], ruta)
                or ruta in rutas):
            raise ValueError("identidad de archivo inválida o repetida")
        rutas.add(ruta)
        docs[doc["id"]] = doc
        h = doc["sha256"]
        if h is not None:
            if not re.fullmatch(r"[0-9a-f]{64}", h) or doc["version_id"] != h:
                raise ValueError("huella o versión inválida")
            if doc["tamano"] is None:
                raise ValueError("tamaño ausente para huella calculada")
            hashes.setdefault(h, []).append(doc["id"])
        elif doc["version_id"] is not None:
            raise ValueError("versión sin huella")
        if doc["estado"] in ("inventariado", "firma_invalida", "no_soportado") and h is None:
            raise ValueError("estado sin huella")
        if doc["estado"] in ("no_legible", "limite", "modificado") and h is not None:
            raise ValueError("huella no acreditada para estado de incidencia")
        if not doc["motivo"]:
            raise ValueError("motivo ausente")
    esperado_grupos = {h: sorted(ids) for h, ids in hashes.items() if len(ids) > 1}
    grupos = {}
    for grupo in exp["duplicados"]:
        h = grupo["sha256"]
        if h in grupos:
            raise ValueError("grupo repetido")
        grupos[h] = sorted(grupo["documentos"])
    if grupos != esperado_grupos:
        raise ValueError("relaciones de duplicación incoherentes")
    for coleccion in (exp["campos"], exp["hallazgos"], exp["pagos"]):
        ids = set()
        for item in coleccion:
            if not item["id"] or item["id"] in ids:
                raise ValueError("identidad de evidencia repetida o vacía")
            ids.add(item["id"])
            clave_valor = ("valor" if "valor" in item else
                           "importe" if "importe" in item else "descripcion")
            contenido = item[clave_valor]
            if item["estado"] == "presente":
                if not contenido or not item["fuentes"]:
                    raise ValueError("evidencia presente sin contenido o fuente")
                if clave_valor == "importe" and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", contenido):
                    raise ValueError("importe no decimal")
            elif contenido is not None:
                raise ValueError("valor afirmado sin estado presente")
            for fuente in item["fuentes"]:
                doc = docs.get(fuente["documento_id"])
                if (doc is None or doc["version_id"] != fuente["version_id"]
                        or fuente["pagina"] == 0):
                    raise ValueError("referencia documental inválida")
    return exp


def validar_expediente_anterior(valor: object, version: str) -> Expediente:
    """Valida el inventario de la versión manifestada y proyecta 2.0.0 en memoria.

    El único cambio de contrato 2.0.0 a 2.1.0 es el dominio del ID y la
    versión. Se exige el dominio histórico antes de validar íntegramente la
    proyección, sin modificar el objeto original ni sus bytes en disco.
    """
    if not isinstance(valor, dict) or valor.get("schema_version") != version:
        raise ValueError("versión de inventario distinta del manifiesto")
    if version == VERSION:
        return validar_expediente(valor)
    if version != "2.0.0":
        raise ValueError("versión anterior incompatible")
    if not isinstance(valor.get("expediente_id"), str) or not re.fullmatch(
        r"EXP-00[1-4]", valor["expediente_id"]
    ):
        raise ValueError("identificador incompatible con contrato histórico")
    return validar_expediente({**valor, "schema_version": VERSION})
