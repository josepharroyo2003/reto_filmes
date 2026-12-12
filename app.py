"""Netflix app: dashboard de filmes con libro de visitas.

- Firestore: coleccion 'movies' (consultas y altas de filmes).
- PostgreSQL: tabla 'people' (libro de visitas).
"""
import re
from pathlib import Path

import firebase_admin
import pandas as pd
import psycopg2
import streamlit as st
from firebase_admin import credentials, firestore
from google.api_core.exceptions import AlreadyExists

KEY_PATH = Path(__file__).parent / "serviceAccountKey.json"
COLUMNS = ["name", "genre", "director", "company"]


@st.cache_resource
def get_db():
    """Abre la conexion con Firestore una sola vez."""
    if KEY_PATH.exists():  # en tu computadora
        cred = credentials.Certificate(str(KEY_PATH))
    else:  # en produccion: la clave se guarda en los secretos de Streamlit
        cred = credentials.Certificate(dict(st.secrets["firebase"]))
    try:
        firebase_admin.get_app()
    except ValueError:
        firebase_admin.initialize_app(cred)
    return firestore.client()


@st.cache_data(ttl=600)
def load_movies() -> pd.DataFrame:
    """Lee todos los documentos de 'movies' y devuelve un DataFrame."""
    docs = get_db().collection("movies").stream()
    df = pd.DataFrame([doc.to_dict() for doc in docs], columns=COLUMNS)
    return df.sort_values("name").reset_index(drop=True)


def search_by_title(movies: pd.DataFrame, title: str) -> pd.DataFrame:
    """Filmes cuyo titulo contiene el texto, sin distinguir mayusculas."""
    mask = movies["name"].str.contains(title, case=False, regex=False, na=False)
    return movies[mask]


def filter_by_director(movies: pd.DataFrame, director: str) -> pd.DataFrame:
    """Filmes realizados por el director indicado."""
    return movies[movies["director"] == director]


def next_movie_number(collection) -> int:
    """Numero que sigue al mayor ID con formato movie_###."""
    ids = (doc.id for doc in collection.stream())
    numbers = [int(i[6:]) for i in ids if re.fullmatch(r"movie_\d+", i)]
    return max(numbers, default=0) + 1


def insert_movie(name: str, genre: str, director: str, company: str) -> None:
    """Inserta un filme en Firestore y limpia la cache para releer los datos."""
    collection = get_db().collection("movies")
    data = {"name": name, "genre": genre, "director": director, "company": company}
    number = next_movie_number(collection)
    while True:
        try:
            # create() falla si el ID ya existe, asi no se sobrescribe nada
            collection.document(f"movie_{number:03d}").create(data)
            break
        except AlreadyExists:  # otro visitante uso ese numero
            number += 1
    load_movies.clear()


def options(movies: pd.DataFrame, column: str) -> list:
    """Valores unicos y ordenados de una columna, para llenar listas."""
    return sorted(movies[column].dropna().unique())


def new_movie_form(movies: pd.DataFrame) -> None:
    """Formulario del sidebar para dar de alta un filme."""
    st.sidebar.subheader("Nuevo filme")
    with st.sidebar.form("new_movie", clear_on_submit=True):
        name = st.text_input("Name:")
        company = st.selectbox(
            "Company", options(movies, "company"), accept_new_options=True
        )
        director = st.selectbox(
            "Director", options(movies, "director"), accept_new_options=True
        )
        genre = st.selectbox(
            "Genre", options(movies, "genre"), accept_new_options=True
        )
        submitted = st.form_submit_button("Crear nuevo filme")

    if submitted:
        # quita espacios sobrantes, tambien en los valores escritos a mano
        name, company, director, genre = (
            (value or "").strip() for value in (name, company, director, genre)
        )
        if not all([name, company, director, genre]):
            st.sidebar.warning("Completa todos los campos.")
        elif name.lower() in movies["name"].str.lower().values:
            st.sidebar.warning("Ese filme ya existe.")
        else:
            insert_movie(name, genre, director, company)
            st.session_state["message"] = f"Filme '{name}' creado."
            st.rerun()  # vuelve a cargar la app con el filme nuevo

    if "message" in st.session_state:
        st.sidebar.success(st.session_state.pop("message"))


def insert_visit(email: str, comment: str) -> None:
    """Guarda un comentario en la tabla 'people' de PostgreSQL."""
    conn = psycopg2.connect(st.secrets["postgres"]["uri"], connect_timeout=10)
    try:
        with conn, conn.cursor() as cur:  # confirma los cambios al salir
            # Los %s evitan la inyeccion SQL
            cur.execute(
                "INSERT INTO people (email, comment) VALUES (%s, %s)",
                (email, comment),
            )
    finally:
        conn.close()


def guestbook_form() -> None:
    """Formulario del libro de visitas en el sidebar."""
    st.sidebar.divider()
    st.sidebar.subheader("Libro de visitas")
    with st.sidebar.form("guestbook"):
        email = st.text_input("email :").strip()
        comment = st.text_input("Comentario :").strip()
        submitted = st.form_submit_button("Registrar Visita")

    if not submitted:
        return
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        st.sidebar.warning("Escribe un email valido.")
    elif not comment:
        st.sidebar.warning("Escribe un comentario.")
    else:
        try:
            insert_visit(email, comment)
            st.sidebar.success("Visita registrada. Gracias por tu comentario.")
        except psycopg2.Error:
            st.sidebar.error("No se pudo guardar. Revisa la conexion con PostgreSQL.")


def load_visits() -> list:
    """Lee todos los comentarios de la tabla 'people'."""
    conn = psycopg2.connect(st.secrets["postgres"]["uri"], connect_timeout=10)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT email, comment FROM people")
            return cur.fetchall()
    finally:
        conn.close()


def show_visits() -> None:
    """Boton del sidebar para ver los comentarios de los visitantes."""
    st.sidebar.divider()
    if not st.sidebar.button("Ver visitas"):
        return
    try:
        visits = load_visits()
    except psycopg2.Error:
        st.sidebar.error("No se pudo leer. Revisa la conexion con PostgreSQL.")
        return
    if not visits:
        st.sidebar.info("Aun no hay visitas registradas.")
    for number, (email, comment) in enumerate(visits, start=1):
        # text() muestra lo escrito por el visitante sin interpretarlo
        st.sidebar.text(f"{number}.- {comment} | {email}")


def main():
    """Arma la pagina y el sidebar."""
    st.set_page_config(page_title="Netflix app", layout="wide")
    st.title("Netflix app")

    movies = load_movies()  # dataset base para listas y filtros
    st.text("Done! (using st.cache)")

    if movies.empty:
        st.warning("La coleccion 'movies' no tiene documentos.")
        return

    # Sidebar
    if st.sidebar.checkbox("Mostrar todos los filmes"):
        st.header("Todos los filmes")
        st.dataframe(movies)

    title = st.sidebar.text_input("Titulo del filme :")
    if st.sidebar.button("Buscar filmes"):
        if title.strip():
            results = search_by_title(movies, title.strip())
            st.write(f"Total filmes mostrados : {len(results)}")
            st.dataframe(results)
        else:
            st.sidebar.warning("Escribe un titulo para buscar.")

    director = st.sidebar.selectbox(
        "Seleccionar Director", options(movies, "director")
    )
    if st.sidebar.button("Filtrar director"):
        results = filter_by_director(movies, director)
        st.write(f"Total filmes : {len(results)}")
        st.dataframe(results)

    new_movie_form(movies)
    guestbook_form()
    show_visits()


if __name__ == "__main__":
    main()
