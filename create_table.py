"""Crea la tabla 'people' en la base de datos PostgreSQL 'guests'."""
import psycopg2
import streamlit as st

SQL = """
CREATE TABLE IF NOT EXISTS people (
    email   VARCHAR(255) NOT NULL,
    comment TEXT         NOT NULL
);
"""


def main():
    # La cadena de conexion se lee de .streamlit/secrets.toml
    conn = psycopg2.connect(st.secrets["postgres"]["uri"])
    with conn, conn.cursor() as cur:  # confirma los cambios al salir
        cur.execute(SQL)
        cur.execute("SELECT current_database()")
        database = cur.fetchone()[0]
        cur.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'people' ORDER BY ordinal_position"
        )
        columns = [row[0] for row in cur.fetchall()]
    conn.close()
    print(f"Base de datos: {database}")
    print(f"Tabla 'people' lista con los campos: {', '.join(columns)}")


if __name__ == "__main__":
    main()
