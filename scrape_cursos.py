#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Robot de cursos · Formación FFRM
--------------------------------
Lee la Escuela de Entrenadores de la FFRM en la Academia RFEF y genera
cursos.json con las convocatorias disponibles.

Usa Playwright (navegador headless) para que funcione tanto si la página es
renderizada en servidor como si carga los cursos por JavaScript.

Ejecución local:
    pip install playwright && python -m playwright install chromium
    python scrape_cursos.py
Genera cursos.json en la carpeta actual.
"""

import json
import re
import sys
import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

FED_ID = "hILep5wqQRQZ093bvTn2"
LISTADO_URL = f"https://academia.rfef.es/escuela-entrenadores/{FED_ID}"
CURSO_BASE = f"https://academia.rfef.es/fed/{FED_ID}/curso/"
TZ = datetime.timezone(datetime.timedelta(hours=1))  # Europe/Madrid


def scrape():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="es-ES")
        page.goto(LISTADO_URL, wait_until="networkidle", timeout=60000)

        # Esperar a que aparezca al menos una tarjeta de curso (enlace a /curso/).
        try:
            page.wait_for_selector(f'a[href*="/curso/"]', timeout=20000)
        except Exception:
            # Puede que no haya cursos abiertos: devolvemos lista vacía.
            browser.close()
            return []

        # Extraer cada tarjeta leyendo líneas del DOM (innerText conserva saltos).
        cursos = page.eval_on_selector_all(
            'a[href*="/curso/"]',
            r"""(cards) => cards.map(a => {
                // Líneas visibles de la tarjeta, sin vacías.
                const lines = a.innerText.split('\n').map(s => s.trim()).filter(Boolean);
                return { href: a.getAttribute('href'), lines: lines };
            })"""
        )
        browser.close()
        return [_normaliza(c) for c in cursos]


# Palabras/etiquetas que NO forman parte del título.
_METAS = {"INICIO", "DURACIÓN", "DURACION", "SEDE", "PLAZAS", "MODALIDAD", "PRECIO"}


def _normaliza(c):
    href = c.get("href") or ""
    cid = href.rsplit("/", 1)[-1]
    lines = c.get("lines", [])

    def is_estado(s):
        return re.match(r"^(Abierta|Cierra|Cerrada|Preinscripción|Agotad|Completo|Próx)", s, re.I)

    estado = next((s for s in lines if is_estado(s)), None)

    # Etiqueta corta (badge): línea TODO-MAYÚSCULAS corta tipo "UEFA C", "NAC. C".
    etiqueta = None
    for s in lines:
        if is_estado(s):
            continue
        letras = re.sub(r"[^A-Za-zÁÉÍÓÚÑ]", "", s)
        if letras and s.upper() == s and len(s) <= 16 and "·" not in s:
            etiqueta = s
            break

    # Modalidad: línea con "·" tipo "Fútbol · Fútbol UEFA C".
    modalidad = None
    linea_modalidad = next((s for s in lines if "·" in s), None)
    if linea_modalidad:
        modalidad = linea_modalidad.split("·")[0].strip()

    # Pares meta (Inicio/Duración/Sede): el valor es la línea siguiente a la clave.
    def valor_tras(clave):
        for i, s in enumerate(lines):
            if s.upper() == clave and i + 1 < len(lines):
                return lines[i + 1].strip()
        return None

    inicio = valor_tras("INICIO")
    duracion = valor_tras("DURACIÓN") or valor_tras("DURACION")
    sede = valor_tras("SEDE") or "Murcia"

    precio = None
    for s in lines:
        m = re.match(r"^\d[\d.,]*\s*€$", s)
        if m:
            precio = s
            break

    # Título: primera línea "larga" que no sea estado, etiqueta, modalidad,
    # meta, valor de meta, precio, edición ni el nombre de la federación.
    idx_inicio = next((i for i, s in enumerate(lines) if s.upper() == "INICIO"), len(lines))
    candidatas = []
    for s in lines[:idx_inicio]:
        if (is_estado(s) or s == etiqueta or s == linea_modalidad
                or s.upper() in _METAS
                or re.match(r"^ED\.?\s", s, re.I)
                or "Federación de Fútbol" in s
                or s == "→"):
            continue
        candidatas.append(s)
    # La más larga suele ser el título.
    titulo = max(candidatas, key=len) if candidatas else "Curso"
    edicion = next((s for s in lines if re.match(r"^(ED\.?|Ed\.?)\s", s)), None)

    return {
        "titulo": titulo,
        "edicion": edicion,
        "etiqueta": etiqueta,
        "modalidad": modalidad,
        "inicio": inicio,
        "duracion": duracion,
        "sede": sede,
        "precio": precio,
        "estado": estado,
        "url": CURSO_BASE + cid if cid else href,
    }


def main():
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("cursos.json")
    try:
        cursos = scrape()
    except Exception as e:  # noqa
        print("ERROR al leer la Academia RFEF:", e, file=sys.stderr)
        sys.exit(1)

    data = {
        "fuente": LISTADO_URL,
        "actualizado": datetime.datetime.now(TZ).isoformat(timespec="seconds"),
        "cursos": cursos,
    }
    salida.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {len(cursos)} cursos -> {salida}")


if __name__ == "__main__":
    main()
