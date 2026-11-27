# Robot de cursos · Formación FFRM

Mantiene actualizado automáticamente el listado de cursos de la
**Escuela de Entrenadores de la FFRM** que aparece en la web de formación,
leyendo cada día la Academia RFEF.

## Cómo funciona

1. GitHub Actions ejecuta `robot/scrape_cursos.py` una vez al día.
2. El script abre la página de la Academia RFEF con un navegador headless
   (Playwright), extrae los cursos disponibles y escribe `cursos.json`.
3. Si hay cambios (cursos nuevos, cerrados o modificados), hace commit del
   nuevo `cursos.json`.
4. La web de formación lee ese `cursos.json` y pinta las tarjetas.

## Puesta en marcha (una sola vez)

1. Sube a este repositorio los archivos:
   - `robot/scrape_cursos.py`
   - `.github/workflows/actualizar-cursos.yml`
   - `cursos.json` (versión inicial, ya incluida)
2. En el repositorio, ve a **Settings → Actions → General → Workflow permissions**
   y marca **"Read and write permissions"**. Esto permite al robot guardar el
   `cursos.json`.
3. En la pestaña **Actions**, abre *"Actualizar cursos FFRM"* y pulsa
   **"Run workflow"** para probarlo manualmente. Debería generar `cursos.json`.

## URL pública del JSON

Una vez el repo es público, el `cursos.json` está disponible en:

```
https://raw.githubusercontent.com/<usuario>/<repo>/main/cursos.json
```

Copia esa URL y pégala en la web de formación, en `index.html`, en la línea:

```js
var FF_CURSOS_URL = 'cursos.json'; // <-- poner aquí la URL raw de GitHub
```

Así la web leerá siempre la versión actualizada por el robot, esté donde esté
alojada la web.

## Frecuencia

Configurada a diario (05:15 UTC ≈ 06:15 Madrid) en el `cron` del workflow.
Para cambiarla, edita la línea `cron:` en `.github/workflows/actualizar-cursos.yml`.

## Si la RFEF cambia la web

El script depende de la estructura de la página de la Academia. Si algún día
deja de extraer bien los cursos, hay que ajustar los selectores de
`scrape_cursos.py`. El `cursos.json` anterior se conserva: ante un error, el
robot no lo sobrescribe con datos vacíos.
