import json
import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field


class Example(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    spanish: str = Field(min_length=1)
    russian: str = Field(min_length=1)


class Word(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    word: str = Field(min_length=1, max_length=200)
    translation: str = Field(min_length=1)
    part_of_speech: str = Field(min_length=1)
    examples: list[Example] = Field(min_length=1)


class WordResponse(Word):
    id: int


def create_app(db_path=None):
    db_path = Path(
        db_path or os.getenv("DB_PATH", "dictionary.db")
    )

    db_path.parent.mkdir(parents=True, exist_ok=True)

    app = FastAPI(
        title="Spanish-Russian Dictionary",
        description="API испанско-русского словаря",
        version="1.0.0"
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "https://dshevard.github.io",
            "http://localhost:5173",
            "http://127.0.0.1:5173"
        ],
        allow_methods=["*"],
        allow_headers=["*"]
    )

    @contextmanager
    def database():
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row

        connection.create_function(
            "casefold", 1, lambda value: value.casefold()
        )

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def serialize(row):
        result = dict(row)
        result["examples"] = json.loads(result["examples"])
        return result

    with database() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL,
                translation TEXT NOT NULL,
                part_of_speech TEXT NOT NULL,
                examples TEXT NOT NULL
            )
        """)

        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            initial_words = [
                (
                    "hola",
                    "привет",
                    "междометие",
                    [{
                        "spanish": "¡Hola! ¿Cómo estás?",
                        "russian": "Привет! Как дела?"
                    }]
                ),
                (
                    "aprender",
                    "учить, изучать",
                    "глагол",
                    [{
                        "spanish": "Quiero aprender español.",
                        "russian": "Я хочу выучить испанский."
                    }]
                ),
                (
                    "cansado",
                    "уставший",
                    "прилагательное",
                    [{
                        "spanish": "Estoy muy cansado hoy.",
                        "russian": "Я сегодня очень устал."
                    }]
                ),
                (
                    "siempre",
                    "всегда",
                    "наречие",
                    [{
                        "spanish": "Siempre tengo tiempo para ti.",
                        "russian": "У меня всегда есть время для тебя."
                    }]
                ),
                (
                    "trabajo",
                    "работа",
                    "существительное",
                    [{
                        "spanish": "Tengo mucho trabajo.",
                        "russian": "У меня много работы."
                    }]
                )
            ]

            for word, translation, part, examples in initial_words:
                db.execute("""
                    INSERT INTO words
                    (word, translation, part_of_speech, examples)
                    VALUES (?, ?, ?, ?)
                """, (
                    word,
                    translation,
                    part,
                    json.dumps(examples, ensure_ascii=False)
                ))

            db.execute("PRAGMA user_version = 1")

    @app.get("/health")
    def health():
        with database() as db:
            db.execute("SELECT 1")

        return {"status": "ok"}

    @app.get("/api/words", response_model=list[WordResponse])
    def get_words(q: str = ""):
        search = q.strip().casefold()

        with database() as db:
            rows = db.execute("""
                SELECT * FROM words
                WHERE instr(casefold(word), ?) > 0
                   OR instr(casefold(translation), ?) > 0
                ORDER BY word
            """, (search, search)).fetchall()

        return [serialize(row) for row in rows]

    @app.get("/api/words/{word_id}", response_model=WordResponse)
    def get_word(word_id: int):
        with database() as db:
            row = db.execute(
                "SELECT * FROM words WHERE id = ?",
                (word_id,)
            ).fetchone()

        if row is None:
            raise HTTPException(404, "Слово не найдено")

        return serialize(row)

    @app.post(
        "/api/words",
        response_model=WordResponse,
        status_code=201
    )
    def create_word(word: Word):
        examples = json.dumps(
            [example.model_dump() for example in word.examples],
            ensure_ascii=False
        )

        with database() as db:
            cursor = db.execute("""
                INSERT INTO words
                (word, translation, part_of_speech, examples)
                VALUES (?, ?, ?, ?)
            """, (
                word.word,
                word.translation,
                word.part_of_speech,
                examples
            ))

            row = db.execute(
                "SELECT * FROM words WHERE id = ?",
                (cursor.lastrowid,)
            ).fetchone()

        return serialize(row)

    @app.put(
        "/api/words/{word_id}",
        response_model=WordResponse
    )
    def update_word(word_id: int, word: Word):
        examples = json.dumps(
            [example.model_dump() for example in word.examples],
            ensure_ascii=False
        )

        with database() as db:
            cursor = db.execute("""
                UPDATE words
                SET word = ?,
                    translation = ?,
                    part_of_speech = ?,
                    examples = ?
                WHERE id = ?
            """, (
                word.word,
                word.translation,
                word.part_of_speech,
                examples,
                word_id
            ))

            if cursor.rowcount == 0:
                raise HTTPException(404, "Слово не найдено")

            row = db.execute(
                "SELECT * FROM words WHERE id = ?",
                (word_id,)
            ).fetchone()

        return serialize(row)

    @app.delete("/api/words/{word_id}", status_code=204)
    def delete_word(word_id: int):
        with database() as db:
            cursor = db.execute(
                "DELETE FROM words WHERE id = ?",
                (word_id,)
            )

            if cursor.rowcount == 0:
                raise HTTPException(404, "Слово не найдено")

    return app
