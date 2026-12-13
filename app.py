import os
import pymysql
from flask import Flask, jsonify, request

app = Flask(__name__)


def get_db():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "db"),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def init_db():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL
            )
        """)
        


@app.route("/")
def home():
    return "Welcome to the Flask Application."


@app.route("/tasks", methods=["GET"])
def get_tasks():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, title FROM tasks ORDER BY id")
        return jsonify(cur.fetchall())


@app.route("/tasks", methods=["POST"])
def add_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    if not title:
        return jsonify({"error": "title is required"}), 400
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO tasks (title) VALUES (%s)", (title,))
        return jsonify({"id": cur.lastrowid, "title": title}), 201


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    return "", 204


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
