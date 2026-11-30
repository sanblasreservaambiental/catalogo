#!/usr/bin/env python3
"""Genera distribucion.js: en qué islas vive cada especie del catálogo y, si se
conoce, su distribución fuera de Canarias.

- Islas: del listado del Banco de Datos de Biodiversidad de Canarias
  (herramientas/bdbc-especies.csv). Solo cuentan las islas con presencia
  segura (código «s»); no las dudosas, traslocadas ni extinguidas.
  Si la ficha es de una subespecie, se usa la fila de esa subespecie.
- Fuera de Canarias: herramientas/distribucion-mundo.json (textos en tres
  idiomas, con su fuente). Ver README, «Distribución».

Uso: python3 herramientas/generar_distribucion.py
(actualizar_inat.py lo llama al final, igual que generar_offline.py).
"""
import csv
import json
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ORDEN = "HPGTCFL"

# Nombres del catálogo que el BDBC recoge con otro nombre
ALIAS = {
    "cneorum pulverulentum": "neochamaelea pulverulenta",
    "lanius meridionalis koenigi": "lanius excubitor koenigi",
}

# Islas añadidas a mano por el equipo, además de las del BDBC
# (30-11-2026: la tunera india está en la reserva, aunque el BDBC solo la dé
# segura en Gran Canaria; decidido por la persona, igual que en la guía impresa)
ISLAS_MANUAL = {
    "opuntia stricta": "T",
}


def clave(nombre, palabras=2):
    return " ".join(nombre.lower().split()[:palabras])


def nombre_bdbc(especie):
    """«Euphorbia lamarckii Sweet subsp. lamarckii» → «euphorbia lamarckii lamarckii»."""
    p = especie.split()
    base = " ".join(p[:2]).lower()
    for i, w in enumerate(p):
        if w in ("subsp.", "var.") and i + 1 < len(p):
            return f"{base} {p[i + 1].lower()}"
    # Trinomio zoológico o botánico sin «subsp.»: tercera palabra en minúscula
    if len(p) > 2 and re.fullmatch(r"[a-z\-]+", p[2]) and p[2] not in ("ex", "de", "in", "et"):
        return f"{base} {p[2]}"
    return base


def leer_bdbc():
    filas = {}
    with open(os.path.join(AQUI, "bdbc-especies.csv"), encoding="utf-8") as f:
        for r in csv.reader(f, delimiter=";"):
            if len(r) < 10 or r[0] == "Código" or not r[1]:
                continue
            filas.setdefault(nombre_bdbc(r[1]), r)
    return filas


def islas_seguras(presencia):
    cod = {c[0] for c in presencia.split() if len(c) == 2 and c[1] == "s"}
    return "".join(i for i in ORDEN if i in cod)


def nombres_catalogo():
    nombres = []
    with open(os.path.join(RAIZ, "datos.js"), encoding="utf-8") as f:
        nombres += re.findall(r'cientifico:\s*"([^"]+)"', f.read())
    with open(os.path.join(RAIZ, "datos-inat.js"), encoding="utf-8") as f:
        nombres += re.findall(r'"cientifico":\s*"([^"]+)"', f.read())
    vistos, unicos = set(), []
    for n in nombres:
        if clave(n) not in vistos:
            vistos.add(clave(n))
            unicos.append(n)
    return unicos


def main():
    bdbc = leer_bdbc()
    islas, sin_datos = {}, []
    for n in nombres_catalogo():
        completo = " ".join(w for w in n.lower().split() if w not in ("subsp.", "var."))
        completo = ALIAS.get(completo, ALIAS.get(clave(completo), completo))
        fila = bdbc.get(clave(completo, 3)) or bdbc.get(clave(completo))
        if not fila:
            sin_datos.append(n)
            continue
        i = islas_seguras(fila[5]) + ISLAS_MANUAL.get(clave(n), "")
        i = "".join(x for x in ORDEN if x in i)
        if i:
            islas[clave(n)] = i
    try:
        with open(os.path.join(AQUI, "distribucion-mundo.json"), encoding="utf-8") as f:
            mundo = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    except FileNotFoundError:
        mundo = {}
    with open(os.path.join(RAIZ, "distribucion.js"), "w", encoding="utf-8") as f:
        f.write("/* Generado por herramientas/generar_distribucion.py. No editar a mano. */\n")
        f.write("/* Islas con presencia segura según el Banco de Datos de Biodiversidad de Canarias */\n")
        f.write("window.ISLAS = " + json.dumps(islas, ensure_ascii=False, indent=1, sort_keys=True) + ";\n")
        f.write("/* Distribución fuera de Canarias (herramientas/distribucion-mundo.json) */\n")
        f.write("window.MUNDO = " + json.dumps(mundo, ensure_ascii=False, indent=1, sort_keys=True) + ";\n")
    print(f"distribucion.js: {len(islas)} especies con islas, {len(mundo)} con distribución mundial")
    if sin_datos:
        print("Sin fila en el BDBC:", ", ".join(sin_datos))


if __name__ == "__main__":
    main()
