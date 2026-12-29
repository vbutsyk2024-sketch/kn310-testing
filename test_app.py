import json
import pytest
from app import create_app, export_tasks, init_db, load_tasks_from_json


def test_db_order_and_export_json(tmp_path):
    db_path = tmp_path / "tasks.db"
    export_path = tmp_path / "tasks.json"

    flask_app = create_app(db_path)
    client = flask_app.test_client()

    r1 = client.post("/tasks", json={"title": "Перше завдання"})
    r2 = client.post("/tasks", json={"title": "Друге завдання"})
    assert r1.status_code == 201
    assert r2.status_code == 201

    tasks = client.get("/tasks").get_json()
    assert [t["title"] for t in tasks] == ["Перше завдання", "Друге завдання"]

    exported = export_tasks(db_path, export_path)
    assert len(exported) == 2
    assert json.loads(export_path.read_text(encoding="utf-8")) == tasks


def test_export_empty_list(tmp_path):
    db_path = tmp_path / "empty.db"
    export_path = tmp_path / "empty.json"
    init_db(db_path)

    exported = export_tasks(db_path, export_path)
    assert exported == []
    assert json.loads(export_path.read_text(encoding="utf-8")) == []


def test_corrupted_json(tmp_path):
    bad_json = tmp_path / "broken.json"
    bad_json.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_tasks_from_json(bad_json)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": None},
        {"title": 123},
        {"title": ""},
        {"title": "   "},
        {"title": ["list"]},
    ],
)
def test_create_task_invalid_payloads(tmp_path, payload):
    flask_app = create_app(tmp_path / "tasks.db")
    client = flask_app.test_client()

    resp = client.post("/tasks", json=payload)
    assert resp.status_code == 400


def test_delete_task_integration_and_export(tmp_path):
    db_path = tmp_path / "tasks.db"
    export_path = tmp_path / "after_delete.json"

    flask_app = create_app(db_path)
    client = flask_app.test_client()

    t1 = client.post("/tasks", json={"title": "Task 1"}).get_json()
    t2 = client.post("/tasks", json={"title": "Task 2"}).get_json()

    del_resp = client.delete(f"/tasks/{t1['id']}")
    assert del_resp.status_code == 200

    remaining = client.get("/tasks").get_json()
    assert [t["id"] for t in remaining] == [t2["id"]]

    export_tasks(db_path, export_path)
    assert json.loads(export_path.read_text(encoding="utf-8")) == remaining