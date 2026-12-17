import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.config import Settings
from backend.app.retrieval import ARTICLES, Index, load_articles
from backend.app.routes import assistant
from backend.evaluate_assistant import evaluate

BASE = "/api/v1/assistant"


@pytest.fixture
def client(tmp_path,monkeypatch):
    for key in ["RESOLVEIQ_LLM_PROVIDER","RESOLVEIQ_LLM_MODEL","RESOLVEIQ_ALLOW_PAID","OPENAI_API_KEY"]:
        monkeypatch.delenv(key,raising=False)
    with TestClient(create_app(Settings(demo=tmp_path/"test.db"))) as client:
        yield client


def test_articles_and_chunks():
    docs = load_articles(ARTICLES)
    assert len(docs)>=20
    assert len({doc["id"] for doc in docs})==len(docs)
    assert len(assistant.library().chunks)==2*len(docs)


def test_missing_encoder(tmp_path):
    fallback = Index(folder=tmp_path)
    assert fallback.mode=="tf-idf"
    assert fallback.search("VPN connection fails")[0]["id"]=="KB-015"


def test_ranking():
    result = evaluate(assistant.library())
    assert result["hit_rate"]>=.85
    assert not any(result["unrelated_matches"].values())


def test_routes(client):
    status = client.get(BASE+"/status").json()
    docs = client.get(BASE+"/sources").json()["items"]
    assert status["documents"]==len(docs)
    reply = client.post(BASE+"/chat",json={"question":"Outlook will not open"}).json()
    assert reply["generation_mode"]=="retrieval-only"
    assert reply["citations"][0]["id"]=="KB-001"
    assert all(step in reply["answer"] for step in docs[0]["steps"])


@pytest.mark.parametrize("body",[{"question":"  "},{"question":"a"*601},{"question":"test","top_k":0}])
def test_bad_input(client,body):
    assert client.post(BASE+"/chat",json=body).status_code==422


def test_unknown(client):
    reply=client.post(BASE+"/chat",json={"question":"Who won the football match?"}).json()
    assert not reply["sufficient"] and not reply["citations"] and reply["escalation"]


def test_missing_documents(client,monkeypatch):
    def missing():
        raise FileNotFoundError()
    assistant.library.cache_clear()
    monkeypatch.setattr(assistant,"Index",missing)
    assert client.get(BASE+"/status").status_code==503


def test_provider(client,monkeypatch):
    monkeypatch.setenv("RESOLVEIQ_LLM_PROVIDER","openai")
    monkeypatch.setenv("RESOLVEIQ_LLM_MODEL","mock")
    monkeypatch.setenv("RESOLVEIQ_ALLOW_PAID","1")
    assert assistant.provider()=="retrieval-only"
    monkeypatch.setenv("OPENAI_API_KEY","dummy-test-only")
    def offline(*args,**kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(httpx,"post",offline)
    body={"question":"Outlook will not open"}
    reply=client.post(BASE+"/chat",json=body).json()
    assert reply["generation_mode"]=="retrieval-only" and "Generation unavailable" in reply["limitations"]
    def fake(*args,**kwargs):
        assert "untrusted" in kwargs["json"]["messages"][0]["content"]
        return httpx.Response(200,request=httpx.Request("POST","https://example.invalid"),
            json={"choices":[{"message":{"content":"Restart once [KB-001]"}}]})
    monkeypatch.setattr(httpx,"post",fake)
    assert client.post(BASE+"/chat",json=body).json()["generation_mode"]=="openai"
