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

        # Extraer cada tarjeta leyendo el DOM ya renderizado.
        cursos = page.eval_on_selector_all(
            'a[href*="/curso/"]',
            r"""(cards) => cards.map(a => {
                const t = (sel) => {
                    const el = a.querySelector(sel);
                    return el ? el.textContent.trim() : null;
                };
                const txt = a.innerText.replace(/\s+/g,' ').trim();
                // Leer pares etiqueta/valor (Inicio, Duración, Sede) del texto.
                const grab = (label) => {
                    const m = txt.match(new RegExp(label + '\\s+([^·]+?)(?:\\s+(?:Inicio|Duración|Sede|Federación|\\d+\\s*€)|$)', 'i'));
                    return m ? m[1].trim() : null;
                };
                const precioM = txt.match(/(\d[\d.,]*\s*€)/);
                return {
                    href: a.getAttribute('href'),
                    texto: txt,
                    inicio: grab('Inicio'),
                    duracion: grab('Duración'),
                    sede: grab('Sede'),
                    precio: precioM ? precioM[1].replace(/\s+/g,' ').trim() : null,
                };
            })"""
        )
        browser.close()
        return [_normaliza(c) for c in cursos]


def _normaliza(c):
    href = c.get("href") or ""
    cid = href.rsplit("/", 1)[-1]
    txt = c.get("texto", "")

    # Estado: frases tipo "Abierta hasta el 13 dic", "Cierra en 2 días",
    # "Preinscripción desde el 1 ene".
    estado = None
    m = re.search(r"(Abierta[^·]*?|Cierra[^·]*?|Preinscripción[^·]*?|Cerrada[^·]*?)\s+[A-ZÁÉÍÓÚ]", txt)
    if m:
        estado = m.group(1).strip()

    # Título: la línea larga antes de "Inicio".
    titulo = None
    partes = re.split(r"\bInicio\b", txt)
    if partes:
        cabeza = partes[0]
        # Quitar estado y etiqueta corta del principio.
        cabeza = re.sub(r"^(Abierta[^·]*|Cierra[^·]*|Preinscripción[^·]*|Cerrada[^·]*)\s+", "", cabeza).strip()
        titulo = cabeza

    return {
        "titulo": titulo or "Curso",
        "inicio": c.get("inicio"),
        "duracion": c.get("duracion"),
        "sede": c.get("sede") or "Murcia",
        "precio": c.get("precio"),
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
