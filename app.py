import json
import sqlite3
from pathlib import Path
from flask import Flask, jsonify, request

app = Flask(__name__)


def init_db(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL
            )
            """
        )
        conn.commit()


def create_task(db_path: Path, title: object) -> dict:
    if not isinstance(title, str):
        raise ValueError("title must be a string")
    cleaned = title.strip()
    if not cleaned:
        raise ValueError("title must not be empty")

    with sqlite3.connect(db_path) as conn:
        cur = conn.execute("INSERT INTO tasks (title) VALUES (?)", (cleaned,))
        conn.commit()
        task_id = cur.lastrowid
    return {"id": task_id, "title": cleaned}


def list_tasks(db_path: Path) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT id, title FROM tasks ORDER BY id ASC").fetchall()
    return [{"id": r["id"], "title": r["title"]} for r in rows]


def delete_task(db_path: Path, task_id: int) -> bool:
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cur.rowcount > 0


def export_tasks(db_path: Path, output_path: Path) -> list[dict]:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    tasks = list_tasks(db_path)
    output_path.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    return tasks


def load_tasks_from_json(json_path: Path) -> list[dict]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("JSON root must be a list")
    return data


def create_app(db_path: Path) -> Flask:
    init_db(db_path)
    flask_app = Flask(__name__)

    @flask_app.get("/tasks")
    def get_tasks_route():
        return jsonify(list_tasks(db_path)), 200

    @flask_app.post("/tasks")
    def create_task_route():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or "title" not in payload:
            return jsonify({"error": "title is required"}), 400
        try:
            task = create_task(db_path, payload["title"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(task), 201

    @flask_app.delete("/tasks/<int:task_id>")
    def delete_task_route(task_id: int):
        deleted = delete_task(db_path, task_id)
        if not deleted:
            return jsonify({"error": "task not found"}), 404
        return jsonify({"deleted": task_id}), 200

    return flask_app