# Acortador de URLs (FastAPI + SQLite + Tailwind)

Aplicacion web para acortar URLs largas generando un alias aleatorio de **6 caracteres** alfanumericos, persistiendo en **SQLite** con **SQLAlchemy**, y exponiendo una **landing** con **Tailwind (CDN)** y **JavaScript vanilla** usando `fetch`.

## Requisitos

- Python 3.10+ recomendado

## Instalacion

En la raiz del proyecto:

```bash
python -m venv .venv
```

Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Ejecutar en local (uvicorn)

```bash
uvicorn app.main:app --reload
```

Abre `http://127.0.0.1:8000`.

## Endpoints

- `GET /`: landing con formulario
- `POST /api/shorten`: crea un alias (JSON `{"url": "https://..."}`)
- `GET /{alias}`: redirecciona a la URL original e incrementa el contador de clics

## Base de datos

Se crea automaticamente un archivo SQLite `shorturl.db` en la raiz del proyecto al iniciar la app.
