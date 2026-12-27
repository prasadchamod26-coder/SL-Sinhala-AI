"""Persistent, structured memory for the independent SL Sinhala AI core.

Only local SQLite is used. No hosted model or external inference is called.
"""
import json
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


def utc_now():
    return datetime.now(timezone.utc).isoformat()


# Words too common to show that two sentences are about the same thing.
STOP_WORDS = frozenset(
    "මම මට මගේ අපි අපේ ඔබ ඔබේ ඔබගේ ඔයා ඔයාගේ එය එක ඒ මේ මෙම ඔය ගැන සහ හා හෝ නම් කුමක් කුමක්ද මොකක් මොකක්ද "
    "මොනවා මොනවද කවුද කොහෙද කොහොමද ඇයි කියන්න the is are my your what and or of to in about".split())


class Memory:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self):
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    goal_id INTEGER,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    priority INTEGER NOT NULL DEFAULT 3,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(goal_id) REFERENCES goals(id)
                );
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    decision TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS approvals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    details TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    resolved_at TEXT
                );
            """)

    def remember(self, category: str, content: str):
        with self._connect() as db:
            db.execute(
                "INSERT INTO memories(category,content,created_at) VALUES(?,?,?)",
                (category.strip() or "note", content.strip(), utc_now()),
            )

    def recent(self, limit: int = 20):
        limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            rows = db.execute(
                "SELECT category,content,created_at FROM memories ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]


    @staticmethod
    def _search_terms(value: str) -> set[str]:
        """Tokenize Unicode words without external NLP dependencies."""
        terms = set()
        current = []
        for char in unicodedata.normalize("NFC", value).lower() + " ":
            # Sinhala conjuncts such as ශ්‍රී contain a zero width joiner; it is part of the word.
            if unicodedata.category(char)[0] in {"L", "N", "M"} or char in "\u200c\u200d":
                current.append(char)
            elif current:
                token = "".join(current)
                if len(token) > 1 and token not in STOP_WORDS:
                    terms.add(token)
                current = []
        return terms

    def search_memories(self, query: str, limit: int = 5):
        """Return recent memories ranked by transparent Unicode token overlap."""
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        query_terms = self._search_terms(query)
        if not query_terms:
            return []
        limit = max(1, min(int(limit), 20))
        with self._connect() as db:
            rows = db.execute(
                "SELECT id, category, content, created_at FROM memories ORDER BY id DESC LIMIT 1000"
            ).fetchall()
        ranked = []
        normalized_query = " ".join(query.lower().split())
        for row in rows:
            item = dict(row)
            memory_terms = self._search_terms(item["content"])
            overlap = query_terms.intersection(memory_terms)
            if not overlap:
                continue
            score = len(overlap) / len(query_terms)
            if normalized_query and normalized_query in item["content"].lower():
                score += 1.0
            if score >= 0.25:
                item["relevance"] = round(score, 4)
                ranked.append(item)
        ranked.sort(key=lambda item: (item["relevance"], item["id"]), reverse=True)
        return ranked[:limit]

    def create_goal(self, title: str, description: str):
        now = utc_now()
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO goals(title,description,created_at,updated_at) VALUES(?,?,?,?)",
                (title.strip(), description.strip(), now, now),
            )
            return cursor.lastrowid

    def add_tasks(self, goal_id: int, tasks):
        now = utc_now()
        with self._connect() as db:
            for task in tasks:
                db.execute(
                    """INSERT INTO tasks(goal_id,title,description,phase,priority,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?)""",
                    (goal_id, task["title"], task["description"], task["phase"],
                     int(task.get("priority", 3)), now, now),
                )

    def goals(self):
        with self._connect() as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM goals ORDER BY id DESC"
            ).fetchall()]

    def tasks(self, goal_id=None):
        query = "SELECT * FROM tasks"
        params = ()
        if goal_id is not None:
            query += " WHERE goal_id=?"
            params = (goal_id,)
        query += " ORDER BY status='done', priority, id"
        with self._connect() as db:
            return [dict(r) for r in db.execute(query, params).fetchall()]

    def record_decision(self, decision: str, rationale: str):
        with self._connect() as db:
            db.execute(
                "INSERT INTO decisions(decision,rationale,created_at) VALUES(?,?,?)",
                (decision, rationale, utc_now()),
            )

    def decisions(self, limit=20):
        limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM decisions ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()]

    def request_approval(self, action: str, details):
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO approvals(action,details,created_at) VALUES(?,?,?)",
                (action, json.dumps(details, ensure_ascii=False), utc_now()),
            )
            return cursor.lastrowid

    def pending_approvals(self):
        with self._connect() as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM approvals WHERE status='pending' ORDER BY id"
            ).fetchall()]
