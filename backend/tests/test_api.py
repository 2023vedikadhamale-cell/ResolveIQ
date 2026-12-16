from pathlib import Path
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.app.config import ROOT, Settings
from backend.app.database import database
from backend.app.main import create_app
from backend.app.services import inference

API = "/api/v1"
TICKETS = API + "/tickets"
BODY = {"title":"Printer queue stalled","description":"Demo printer is paused","employee_id":"DEMO-EMP-001"}


@pytest.fixture
def client(tmp_path):
    settings = Settings(demo=tmp_path/"demo.db")
    with TestClient(create_app(settings)) as c:
        yield c


def test_system(client):
    assert client.get("/health").json()["status"]=="healthy"
    info = client.get(API+"/system/info").json()
    assert all(info["databases"].values()) and all(info["reports"].values())
    assert all(v["available"] and v["version"] for v in info["models"].values())
    assert client.get("/docs").status_code==200
    assert client.get("/",follow_redirects=False).headers["location"]=="/docs"


def test_dashboard(client):
    dash = client.get(API+"/dashboard").json()
    assert dash["synthetic"]["snapshot"]["source"]=="synthetic_demo"
    assert dash["synthetic"]["live"]=={"source":"synthetic_live","by_status":[],"active_records":0}
    overview = client.get(API+"/analytics/overview").json()
    assert overview["total_incidents"]==24918 and overview["total_events"]==141712
    assert overview["median_resolution_hours"]==pytest.approx(22.1)
    assert overview["average_resolution_hours"]==pytest.approx(178.17,abs=.01)
    assert overview["recorded_true_rate"]==pytest.approx(15803/24918)
    assert overview["ever_reopened_rate"]==pytest.approx(275/24918)
    assert overview=={"source":"uci_498",**dash["historical"]["summary"]}
    assert len(dash["insights"])>=5 and set(dash["models"])=={"sla","ticket","duration"}
    for path in ["trends","trends?interval=daily","categories","priorities","support-groups","insights","statistics","sla","resolution"]:
        assert client.get(API+"/analytics/"+path).status_code==200


def test_history(client):
    url = API+"/incidents"
    first = client.get(url,params={"page_size":1}).json()
    assert first["total"]==24918 and len(first["items"])==1
    sample = first["items"][0]
    params = {"search":sample["number"],"priority":sample["opening_priority"],"category":sample["opening_category"],
              "date_from":sample["opened_at"][:10],"date_to":sample["opened_at"][:10],"sort":"number","direction":"asc"}
    assert client.get(url,params=params).json()["items"]==[sample]
    assert client.get(url,params={"page_size":1,"page":2}).json()["items"]!=[sample]
    detail = url+"/"+sample["number"]
    assert client.get(detail).json()==sample
    events = client.get(detail+"/events",params={"page_size":1}).json()
    assert events["total"]>=1 and events["items"][0]["number"]==sample["number"]
    for params in [{"page_size":101},{"sort":"invalid"},{"date_from":"2017-01-02","date_to":"2016-12-31"}]:
        assert client.get(url,params=params).status_code==422
    for path in ["/absent","/absent/events"]:
        assert client.get(url+path).status_code==404
    assert client.delete(detail).status_code==405


def test_read_only_and_isolation(tmp_path):
    path = tmp_path/"historical.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE sample (id INTEGER)")
    with database(path) as db, pytest.raises(sqlite3.OperationalError,match="readonly"):
        db.execute("INSERT INTO sample VALUES (1)")
    with pytest.raises(ValueError,match="distinct"):
        Settings(history=path,demo=path)


def test_ticket_lifecycle(client):
    assert client.post(TICKETS,json=BODY|{"employee_id":"missing"}).status_code==422
    response = client.post(TICKETS,json=BODY)
    assert response.status_code==201
    ticket = response.json()
    assert ticket["status"]=="Open" and ticket["source"]=="synthetic_live"
    url = TICKETS+"/"+ticket["ticket_id"]
    assert client.patch(url,json={"status":"Closed"}).status_code==409
    assert client.patch(url,json={"engineer_id":"missing","status":"Assigned"}).status_code==422
    assert len(client.get(url).json()["activity"])==1
    assigned = client.patch(url,json={"status":"Assigned"}).json()
    assert assigned["engineer_id"]=="DEMO-ENG-001"
    assert client.patch(url,json={"status":"In Progress"}).status_code==200
    assert client.patch(url,json={"status":"Resolved"}).status_code==422
    assert client.patch(url,json={"status":"Resolved","note":"Restarted printer"}).status_code==200
    assert client.patch(url,json={"status":"In Progress","note":"Issue recurred"}).status_code==200
    assert client.patch(url,json={"status":"Resolved","note":"Updated driver"}).status_code==200
    assert client.patch(url,json={"status":"Closed"}).status_code==200
    assert client.get(TICKETS).json()["total"]==1
    assert client.get(url).json()["activity"][-1]["detail"]["changes"]["status"]=="Closed"
    assert client.delete(url).status_code==204
    assert client.get(url).status_code==404 and client.get(TICKETS).json()["total"]==0
    with database(client.app.state.settings.demo) as db:
        assert db.execute("SELECT archived FROM tickets").fetchone()[0]==1
        assert db.execute("SELECT action FROM activity ORDER BY id DESC LIMIT 1").fetchone()[0]=="archived"


def test_restart_and_rollback(client):
    key = client.post(TICKETS,json=BODY).json()["ticket_id"]
    path = client.app.state.settings.demo
    with database(path,writable=True) as db:
        db.execute("CREATE TRIGGER fail_history BEFORE INSERT ON activity BEGIN SELECT RAISE(ABORT,'forced'); END;")
    assert client.patch(TICKETS+"/"+key,json={"status":"Assigned"}).status_code==503
    with TestClient(create_app(Settings(demo=path))) as restarted:
        original = restarted.get(TICKETS+"/"+key).json()
        assert original["status"]=="Open" and len(original["activity"])==1


@pytest.mark.parametrize("task,endpoint",[("ticket","category"),("duration","resolution"),("sla","sla")])
def test_prediction(client,task,endpoint):
    example = client.get(API+"/models/examples").json()[task]
    body = {"text":example["request"]} if task=="ticket" else example["request"]
    response = client.post(API+"/predict/"+endpoint,json=body)
    assert response.status_code==200
    result = response.json()
    assert result.pop("limitations") and result==example["response"]


@pytest.mark.parametrize("endpoint,body",[("category",{"text":" "}),("sla",{}),
    ("resolution",{"final_resolution_hours":2}),("sla",{"initial_month":True}),("resolution",{"initial_priority":"High"})])
def test_invalid_predictions(client,endpoint,body):
    assert client.post(API+"/predict/"+endpoint,json=body).status_code==422


def test_missing_models(client,monkeypatch,tmp_path):
    monkeypatch.setattr(inference,"ARTIFACT",tmp_path/"missing")
    assert client.get("/health").status_code==503
    assert client.get(API+"/models").json()["ticket"]["available"] is False
    assert client.post(API+"/predict/category",json={"text":"Outlook"}).status_code==503
    assert client.get(API+"/models/metrics").status_code==200


def test_history_missing(tmp_path):
    settings = Settings(history=tmp_path/"absent.db",demo=tmp_path/"demo.db")
    with TestClient(create_app(settings)) as c:
        assert c.get("/health").json()["databases"]=={"historical":False,"demo":True}
        assert c.get(API+"/incidents").status_code==503
        assert c.get(TICKETS).status_code==200
        assert not settings.history.exists()
