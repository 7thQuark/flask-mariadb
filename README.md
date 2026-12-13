# Flask + MariaDB with Docker Compose

[← Back to all guides: It Works On My Container](https://github.com/7thQuark/it-works-on-my-container)

Build a small task API: add, list and delete tasks, stored in MariaDB. Docker runs both the app and the database, so you only need Docker installed.

**You'll end up with:**

```
flask-mariadb/
├── app.py               # the Flask app
├── requirements.txt     # Python packages
├── Dockerfile           # how to build the app image
├── docker-compose.yml   # runs the app + database together
├── .env                 # your passwords (never commit this)
└── .gitignore
```

## 1. Make the project folder

```bash
mkdir flask-mariadb && cd flask-mariadb
```

## 2. Python packages

Flask is the web framework; PyMySQL talks to MariaDB.

Copy into **`requirements.txt`**:

```
flask
pymysql
```

## 3. The app

Connects to the database, creates a `tasks` table on start-up, and serves four routes.

Copy into **`app.py`**:

```python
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
```

| Route | Does |
|---|---|
| `GET /` | Welcome message |
| `GET /tasks` | List all tasks |
| `POST /tasks` | Add a task: `{"title": "..."}` |
| `DELETE /tasks/<id>` | Delete a task |

## 4. The Dockerfile

Builds an image with Python, your packages and your code.

Copy into **`Dockerfile`**:

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

## 5. Docker Compose

Runs two containers: `db` (MariaDB) and `web` (your app). The app is reachable on port **8000**.

Copy into **`docker-compose.yml`**:

```yaml
services:
  db:
    image: mariadb:11
    environment:
      MARIADB_ROOT_PASSWORD: ${DB_ROOT_PASSWORD}
      MARIADB_DATABASE: ${DB_NAME}
      MARIADB_USER: ${DB_USER}
      MARIADB_PASSWORD: ${DB_PASSWORD}
    volumes:
      - db_data:/var/lib/mysql   # keeps the data when containers are recreated

  web:
    build: .
    ports:
      - "8000:5000"
    environment:
      DB_HOST: db
      DB_NAME: ${DB_NAME}
      DB_USER: ${DB_USER}
      DB_PASSWORD: ${DB_PASSWORD}
    depends_on:
      - db
    # MariaDB takes a few seconds to start. If Flask starts first and can't
    # connect, it crashes and Docker simply starts it again until it works.
    restart: on-failure

volumes:
  db_data:
```

## 6. Passwords

Compose reads these from `.env`. Pick your own values.

Copy into **`.env`**:

```
DB_ROOT_PASSWORD=change-me-root
DB_NAME=tasks
DB_USER=app
DB_PASSWORD=change-me
```

Keep it out of git. Copy into **`.gitignore`**:

```
.env
```

> This repo ships `.env.example` instead. Start with `cp .env.example .env`.

## 7. Run it

```bash
docker compose up --build
```

Wait for `Running on http://0.0.0.0:5000`, then open <http://localhost:8000>.

## 8. Try it

```bash
# add a task
curl -X POST localhost:8000/tasks -H "Content-Type: application/json" -d '{"title":"Buy milk"}'

# list tasks
curl localhost:8000/tasks

# delete task 1
curl -X DELETE localhost:8000/tasks/1
```

## Stop and clean up

| Command | Does |
|---|---|
| `Ctrl+C` | Stop |
| `docker compose down` | Remove containers (data kept) |
| `docker compose down -v` | Remove containers **and** the database data |
