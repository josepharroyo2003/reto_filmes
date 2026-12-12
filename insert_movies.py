"""Crea la coleccion 'movies' en Firestore e inserta 20 documentos."""
from pathlib import Path

import firebase_admin
from firebase_admin import credentials, firestore

# La clave privada debe estar en la misma carpeta que este archivo
KEY_PATH = Path(__file__).parent / "serviceAccountKey.json"

# (name, genre, director, company)
MOVIES = [
    ("Inception", "Sci-Fi", "Christopher Nolan", "Warner Bros."),
    ("The Dark Knight", "Action", "Christopher Nolan", "Warner Bros."),
    ("The Matrix", "Sci-Fi", "Lana Wachowski, Lilly Wachowski", "Warner Bros."),
    ("The Godfather", "Crime", "Francis Ford Coppola", "Paramount Pictures"),
    ("Forrest Gump", "Drama", "Robert Zemeckis", "Paramount Pictures"),
    ("Pulp Fiction", "Crime", "Quentin Tarantino", "Miramax"),
    ("Jurassic Park", "Adventure", "Steven Spielberg", "Universal Pictures"),
    ("Titanic", "Romance", "James Cameron", "20th Century Fox"),
    ("Gladiator", "Action", "Ridley Scott", "DreamWorks Pictures"),
    ("Toy Story", "Animation", "John Lasseter", "Pixar"),
    ("Spirited Away", "Animation", "Hayao Miyazaki", "Studio Ghibli"),
    ("Parasite", "Thriller", "Bong Joon-ho", "Barunson E&A"),
    ("Get Out", "Horror", "Jordan Peele", "Blumhouse Productions"),
    ("Roma", "Drama", "Alfonso Cuaron", "Esperanto Filmoj"),
    ("The Irishman", "Crime", "Martin Scorsese", "Netflix"),
    ("Marriage Story", "Drama", "Noah Baumbach", "Netflix"),
    ("Klaus", "Animation", "Sergio Pablos", "The SPA Studios"),
    ("Extraction", "Action", "Sam Hargrave", "AGBO"),
    ("Don't Look Up", "Comedy", "Adam McKay", "Hyperobject Industries"),
    ("The Platform", "Horror", "Galder Gaztelu-Urrutia", "Basque Films"),
]


def main():
    firebase_admin.initialize_app(credentials.Certificate(str(KEY_PATH)))
    db = firestore.client()
    collection = db.collection("movies")

    # Un ID fijo por filme evita duplicados si ejecutas el script otra vez
    batch = db.batch()
    for i, (name, genre, director, company) in enumerate(MOVIES, start=1):
        batch.set(
            collection.document(f"movie_{i:03d}"),
            {"name": name, "genre": genre, "director": director, "company": company},
        )
    batch.commit()

    total = sum(1 for _ in collection.stream())
    print(f"Carga completada. Documentos en 'movies': {total}")


if __name__ == "__main__":
    main()
