import pytest

from fastapi.testclient import TestClient
from main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "test.db")

    with TestClient(app) as test_client:
        yield test_client


def sample_word():
    return {
        "word": "hablar",
        "translation": "говорить",
        "part_of_speech": "глагол",
        "examples": [
            {
                "spanish": "Quiero hablar contigo.",
                "russian": "Я хочу поговорить с тобой."
            }
        ]
    }


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_words(client):
    response = client.get("/api/words")

    assert response.status_code == 200
    assert len(response.json()) == 5


def test_create_word(client):
    response = client.post(
        "/api/words", json=sample_word()
    )

    assert response.status_code == 201
    assert response.json()["word"] == "hablar"


def test_get_word(client):
    created = client.post(
        "/api/words", json=sample_word()
    ).json()

    response = client.get(
        f"/api/words/{created['id']}"
    )

    assert response.status_code == 200
    assert response.json()["word"] == "hablar"


def test_search_spanish(client):
    response = client.get(
        "/api/words", params={"q": "HOLA"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["word"] == "hola"


def test_search_russian(client):
    response = client.get(
        "/api/words", params={"q": "ПРИВЕТ"}
    )

    assert response.status_code == 200
    assert response.json()[0]["word"] == "hola"


def test_update_word(client):
    word = sample_word()

    created = client.post(
        "/api/words", json=word
    ).json()

    word["translation"] = "говорить, разговаривать"

    response = client.put(
        f"/api/words/{created['id']}",
        json=word
    )

    assert response.status_code == 200
    assert response.json()["translation"] == word["translation"]


def test_delete_word(client):
    created = client.post(
        "/api/words", json=sample_word()
    ).json()

    url = f"/api/words/{created['id']}"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_invalid_word(client):
    word = sample_word()
    word["word"] = "   "

    response = client.post("/api/words", json=word)

    assert response.status_code == 422


def test_missing_examples(client):
    word = sample_word()
    word["examples"] = []

    response = client.post("/api/words", json=word)

    assert response.status_code == 422


def test_word_not_found(client):
    response = client.get("/api/words/999999")

    assert response.status_code == 404


def test_persistence(tmp_path):
    path = tmp_path / "persistent.db"

    with TestClient(create_app(path)) as client:
        response = client.post(
            "/api/words", json=sample_word()
        )

        word_id = response.json()["id"]

    with TestClient(create_app(path)) as client:
        response = client.get(f"/api/words/{word_id}")

        assert response.status_code == 200
        assert response.json()["word"] == "hablar"
