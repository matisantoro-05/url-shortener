# Acortador de URLs

<a href="https://url-shortener-803r.onrender.com" target="_blank">🚀 Probar Acortador de URLs</a>

Aplicación web para acortar enlaces largos: genera un **alias** (código corto en la ruta `/{alias}`) que **redirige** a la URL original, guarda todo en **SQLite** y lleva un **contador de clics** por enlace. Opcionalmente permite **alias personalizado** y enlaces **temporales**.

---

## Cómo funciona la app

1. **Landing (`GET /`)**  
   El usuario pega una URL en el formulario. El frontend (HTML + Tailwind vía CDN + JavaScript con `fetch`) envía un `POST` a `/api/shorten` con JSON (`url`, y opcionalmente `custom_alias` y `expires_in_hours`).

2. **Creación del acortado (`POST /api/shorten`)**  
   El backend valida la URL (Pydantic `HttpUrl` y reglas de negocio: solo `http`/`https`, dominio presente).  
   - Si no indicas alias personalizado, se genera uno **aleatorio de 6 caracteres** (letras y números, usando `secrets`).  
   - Si indicas **alias personalizado**, debe ser único en la base de datos, cumplir formato (3–16 caracteres alfanuméricos) y no coincidir con rutas reservadas (`api`, `docs`, `static`, etc.).  
   - Si marcas **enlace temporal**, se guarda una fecha/hora de expiración en UTC (`expires_at`); pasado ese momento la redirección responde **410** (enlace expirado).  
   La respuesta incluye el enlace corto armado con el dominio actual, la URL original, el contador inicial (0) y, si aplica, la fecha de expiración.

3. **Redirección (`GET /{alias}`)**  
   Cualquier visita a `/{alias}` busca el registro en la base de datos. Si existe y no ha expirado, se incrementa el contador de clics con un `UPDATE` atómico y se responde **302** hacia la URL guardada.

4. **Consultar clics (`GET /api/stats/{alias}`)**  
   Devuelve el contador actual y datos de expiración. La interfaz usa esto en **“Actualizar clics”** para ver el total después de abrir el enlace en otra pestaña (el valor mostrado al crear siempre parte en 0).

**Alcance de los alias:** en una misma instalación (mismo servidor y mismo archivo `shorturl.db`), cada alias es **único globalmente** para todos los usuarios. Los enlaces temporales **siguen ocupando** el alias en base de datos tras caducar (no se liberan solos).

---

## Cómo está construida

| Capa | Rol |
|------|-----|
| **`app/main.py`** | Aplicación FastAPI: rutas HTTP, montaje de estáticos, plantillas Jinja2, ciclo de vida (crear tablas y migración ligera SQLite). |
| **`app/database.py`** | Motor SQLite, sesión SQLAlchemy y migración mínima (`ALTER TABLE` si falta una columna nueva). |
| **`app/models/`** | Modelo ORM `Link` (alias, URL original, clics, expiración, fechas). |
| **`app/schemas/`** | Modelos Pydantic para entrada/salida de la API (`ShortenRequest`, `ShortenResponse`, `LinkStatsResponse`). |
| **`app/services/`** | Lógica de negocio: normalización de URL, generación/validación de alias, incremento de clics, comprobación de expiración. |
| **`app/constants.py`** | Alias reservados que no pueden chocar con rutas del propio sitio. |
| **`app/templates/`** | HTML de la landing. |
| **`app/static/js/`** | Cliente: envío del formulario, panel avanzado, copiar enlace, refresco de clics y formato de fechas de expiración en hora local. |

**Stack:** Python **FastAPI**, **Uvicorn**, **SQLAlchemy 2** con **SQLite**, **Jinja2** para plantillas, **Tailwind CSS** por CDN y **JavaScript** sin framework.

---

## Requisitos

- Python 3.10+ recomendado

## Instalación

En la raíz del proyecto:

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

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/` | Landing con formulario y opciones avanzadas |
| `POST` | `/api/shorten` | Crea un acortado (JSON: `url`, opcional `custom_alias`, `expires_in_hours`) |
| `GET` | `/api/stats/{alias}` | Estadísticas del enlace (clics, expiración) |
| `GET` | `/{alias}` | Redirección a la URL original e incremento de clics |

## Base de datos

Se crea automáticamente el archivo SQLite **`shorturl.db`** en la raíz del proyecto al iniciar la aplicación. Las tablas se generan con SQLAlchemy; si el archivo ya existía de una versión anterior, se aplica una migración mínima para columnas nuevas cuando haga falta.
