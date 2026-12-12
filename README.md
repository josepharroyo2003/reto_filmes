# Netflix app: dashboard de filmes

Dashboard interactivo en Streamlit, conectado a Firestore y PostgreSQL.

## Funcionalidades

- Ver todos los filmes.
- Buscar por titulo (coincidencia parcial, sin distinguir mayusculas).
- Filtrar por director y mostrar el total.
- Registrar un nuevo filme en Firestore.
- Libro de visitas: registrar y ver comentarios en PostgreSQL.

## Archivos

| Archivo | Descripcion |
|---|---|
| `app.py` | Aplicacion principal |
| `insert_movies.py` | Carga los 20 filmes iniciales en la coleccion `movies` |
| `create_table.py` | Crea la tabla `people` en la base `guests` |
| `requirements.txt` | Modulos necesarios |

## Ejecucion local

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

1. Guardar la clave de Firebase como `serviceAccountKey.json` en la raiz.
2. Crear `.streamlit/secrets.toml`:

```toml
[postgres]
uri = "postgres://USUARIO:CLAVE@HOST:PUERTO/guests?sslmode=require"
```

3. Preparar los datos (una sola vez) e iniciar la aplicacion:

```bash
python insert_movies.py
python create_table.py
streamlit run app.py
```

## Despliegue

En Streamlit Community Cloud, las claves se registran en **Secrets**, en las
secciones `[firebase]` y `[postgres]`. Nunca se suben al repositorio.
