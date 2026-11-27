from fastapi.testclient import TestClient

from app.main import app


class FakeRetrieval:
    def retrieve(self, question):
        return [{
            "chunk_id": "fc_00001",
            "chapter": "غزو مصر",
            "pages": "98",
            "similarity": 0.9,
            "adjusted_score": 0.9,
            "text": "نص تجريبي",
        }]


class FakeGeneration:
    def generate(self, question, chunks):
        return "إجابة تجريبية", ["fc_00001 (غزو مصر، صـ 98)"]


# No `with` block -> lifespan is skipped, so no models are loaded in tests
client = TestClient(app)


def setup_module(module):
    app.state.retrieval = FakeRetrieval()
    app.state.generation = FakeGeneration()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_query_happy_path():
    response = client.post("/query", json={"question": "ما هي دوافع فرنسا لغزو مصر؟"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "إجابة تجريبية"
    assert body["sources"] == ["fc_00001 (غزو مصر، صـ 98)"]


def test_query_invalid_input_missing_field():
    response = client.post("/query", json={})
    assert response.status_code == 422


def test_query_invalid_input_empty_question():
    response = client.post("/query", json={"question": "   "})
    assert response.status_code == 422
