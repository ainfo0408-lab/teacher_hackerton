# -*- coding: utf-8 -*-
"""
데이터 저장소 계층 (Firebase Firestore 기본 / SQLite 폴백)

Firebase 사용:
  프로젝트 루트에 serviceAccountKey.json 을 두거나
  환경변수 FIREBASE_CREDENTIALS 에 키 파일 경로를 지정하면 Firestore 를 사용합니다.
  자격증명이 없으면 자동으로 SQLite(mathdiag.db)로 동작합니다.

모든 메서드는 id 를 문자열로 다루는 dict 를 반환하여 두 백엔드가 동일하게 동작합니다.
"""
import json
import os
import sqlite3
import sys
import uuid
import warnings
from datetime import datetime

# google-cloud-firestore 의 positional where 사용 경고 억제 (mock-firestore 호환 유지 목적)
warnings.filterwarnings("ignore", message="Detected filter using positional arguments")

from werkzeug.security import generate_password_hash

from content import DIAGNOSTIC_QUESTIONS, current_semester

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 서버리스(Vercel 등)는 앱 디렉터리가 읽기 전용이므로 SQLite는 /tmp에 둔다.
# (Vercel은 VERCEL 환경변수를 자동 주입 · SQLITE_DB_PATH로 직접 지정도 가능)
_DEFAULT_DB_DIR = "/tmp" if os.environ.get("VERCEL") else BASE_DIR
DB_PATH = os.environ.get("SQLITE_DB_PATH") or os.path.join(_DEFAULT_DB_DIR, "mathdiag.db")

USER_FIELDS = ("username", "password_hash", "name", "role", "class_id", "student_number", "created_at")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _new_id():
    return uuid.uuid4().hex[:20]


# ═══════════════════════════ SQLite 폴백 ═══════════════════════════
SCHEMA = """
CREATE TABLE IF NOT EXISTS classes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grade INTEGER NOT NULL,
    class_number INTEGER NOT NULL,
    teacher_name VARCHAR(50),
    UNIQUE(grade, class_number)
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(50) NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'teacher', 'student')),
    class_id INTEGER,
    student_number VARCHAR(20),
    email VARCHAR(100),
    ethics_agreed_at TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    semester INTEGER NOT NULL,
    ord INTEGER NOT NULL,
    category VARCHAR(50) NOT NULL,
    concept_tag VARCHAR(100),
    question_text TEXT NOT NULL,
    options TEXT,
    correct_answer VARCHAR(50) NOT NULL,
    points INTEGER DEFAULT 10
);
CREATE TABLE IF NOT EXISTS test_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    semester INTEGER NOT NULL,
    total_score INTEGER DEFAULT 0,
    max_score INTEGER DEFAULT 0,
    submitted_at TEXT,
    UNIQUE(user_id, semester)
);
CREATE TABLE IF NOT EXISTS student_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    student_answer VARCHAR(50),
    is_correct BOOLEAN NOT NULL,
    is_distributed BOOLEAN DEFAULT 0
);
CREATE TABLE IF NOT EXISTS remedial_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    semester INTEGER NOT NULL,
    attempt_id INTEGER NOT NULL,
    weak_categories TEXT NOT NULL,
    content TEXT NOT NULL,
    is_distributed BOOLEAN DEFAULT 0,
    distributed_by INTEGER,
    distributed_at TEXT,
    UNIQUE(user_id, semester)
);
"""


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


class SQLiteStore:
    backend = "sqlite"

    def __init__(self, path=DB_PATH):
        self.path = path

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _user(row):
        if not row:
            return None
        d = dict(row)
        d["id"] = str(d["id"])
        d["class_id"] = str(d["class_id"]) if d.get("class_id") is not None else None
        return d

    # ── users ──
    def get_user_by_username(self, username):
        with self._conn() as c:
            return self._user(c.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone())

    def get_user(self, user_id):
        uid = _int(user_id)
        if uid is None:
            return None
        with self._conn() as c:
            return self._user(c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())

    def create_user(self, username, password_hash, name, role, class_id=None, student_number=None, email=None):
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO users (username, password_hash, name, role, class_id, student_number, email, created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (username, password_hash, name, role, _int(class_id), student_number,
                 email.lower() if email else None, _now()),
            )
            return str(cur.lastrowid)

    def get_user_by_email(self, email):
        if not email:
            return None
        with self._conn() as c:
            return self._user(c.execute(
                "SELECT * FROM users WHERE email=?", (email.lower(),)).fetchone())

    def update_user_email(self, user_id, email):
        with self._conn() as c:
            c.execute("UPDATE users SET email=? WHERE id=?",
                      (email.lower() if email else None, _int(user_id)))

    def update_user_ethics_agreed(self, user_id, when):
        with self._conn() as c:
            c.execute("UPDATE users SET ethics_agreed_at=? WHERE id=?", (when, _int(user_id)))

    def list_accounts(self):
        with self._conn() as c:
            rows = c.execute("SELECT * FROM users WHERE role != 'admin'").fetchall()
        return [self._user(r) for r in rows]

    def delete_user_cascade(self, user_id):
        uid = _int(user_id)
        with self._conn() as c:
            attempt_ids = [r["id"] for r in c.execute(
                "SELECT id FROM test_attempts WHERE user_id=?", (uid,)).fetchall()]
            c.execute("DELETE FROM remedial_assignments WHERE user_id=?", (uid,))
            for aid in attempt_ids:
                c.execute("DELETE FROM student_answers WHERE attempt_id=?", (aid,))
            c.execute("DELETE FROM test_attempts WHERE user_id=?", (uid,))
            c.execute("DELETE FROM users WHERE id=?", (uid,))

    # ── classes ──
    def get_class(self, class_id):
        cid = _int(class_id)
        if cid is None:
            return None
        with self._conn() as c:
            row = c.execute("SELECT * FROM classes WHERE id=?", (cid,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["id"] = str(d["id"])
        return d

    def get_or_create_class(self, grade, class_number):
        with self._conn() as c:
            row = c.execute("SELECT id FROM classes WHERE grade=? AND class_number=?",
                            (grade, class_number)).fetchone()
            if row:
                return str(row["id"])
            cur = c.execute("INSERT INTO classes (grade, class_number) VALUES (?,?)",
                            (grade, class_number))
            return str(cur.lastrowid)

    def list_classes(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT c.*, (SELECT COUNT(*) FROM users u WHERE u.class_id=c.id AND u.role='student') "
                "AS student_count FROM classes c ORDER BY grade, class_number"
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["id"] = str(d["id"])
            out.append(d)
        return out

    def list_class_students(self, class_id):
        cid = _int(class_id)
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM users WHERE role='student' AND class_id=?", (cid,)).fetchall()
        return [self._user(r) for r in rows]

    # ── questions ──
    def list_questions(self, semester):
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM questions WHERE semester=? ORDER BY ord", (semester,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["id"] = str(d["id"])
            d["options"] = json.loads(d["options"]) if d["options"] else None
            out.append(d)
        return out

    # ── attempts ──
    def get_attempt(self, user_id, semester):
        uid = _int(user_id)
        with self._conn() as c:
            row = c.execute(
                "SELECT * FROM test_attempts WHERE user_id=? AND semester=?",
                (uid, semester)).fetchone()
            if not row:
                return None
            d = dict(row)
            answers = c.execute(
                "SELECT question_id, student_answer, is_correct FROM student_answers "
                "WHERE attempt_id=? ORDER BY id", (d["id"],)).fetchall()
        d["id"] = str(d["id"])
        d["user_id"] = str(d["user_id"])
        d["answers"] = [
            {"question_id": str(a["question_id"]), "student_answer": a["student_answer"],
             "is_correct": bool(a["is_correct"])} for a in answers
        ]
        return d

    def create_attempt(self, user_id, semester, total_score, max_score, answers):
        uid = _int(user_id)
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO test_attempts (user_id, semester, total_score, max_score, submitted_at) "
                "VALUES (?,?,?,?,?)", (uid, semester, total_score, max_score, _now()))
            attempt_id = cur.lastrowid
            for a in answers:
                c.execute(
                    "INSERT INTO student_answers (attempt_id, question_id, student_answer, is_correct) "
                    "VALUES (?,?,?,?)",
                    (attempt_id, _int(a["question_id"]), a["student_answer"], 1 if a["is_correct"] else 0))
        return str(attempt_id)

    def mark_attempt_distributed(self, attempt_id):
        with self._conn() as c:
            c.execute("UPDATE student_answers SET is_distributed=1 WHERE attempt_id=?",
                      (_int(attempt_id),))

    # ── remedial ──
    def get_remedial(self, user_id, semester):
        uid = _int(user_id)
        with self._conn() as c:
            row = c.execute(
                "SELECT * FROM remedial_assignments WHERE user_id=? AND semester=?",
                (uid, semester)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["id"] = str(d["id"])
        d["user_id"] = str(d["user_id"])
        d["attempt_id"] = str(d["attempt_id"])
        d["distributed_by"] = str(d["distributed_by"]) if d["distributed_by"] else None
        d["weak_categories"] = json.loads(d["weak_categories"])
        d["content"] = json.loads(d["content"])
        d["is_distributed"] = bool(d["is_distributed"])
        return d

    def upsert_remedial(self, user_id, semester, attempt_id, weak_categories, content, distributed_by):
        now = _now()
        with self._conn() as c:
            c.execute(
                "INSERT INTO remedial_assignments "
                "(user_id, semester, attempt_id, weak_categories, content, is_distributed, distributed_by, distributed_at) "
                "VALUES (?,?,?,?,?,1,?,?) "
                "ON CONFLICT(user_id, semester) DO UPDATE SET "
                "attempt_id=excluded.attempt_id, weak_categories=excluded.weak_categories, "
                "content=excluded.content, is_distributed=1, "
                "distributed_by=excluded.distributed_by, distributed_at=excluded.distributed_at",
                (_int(user_id), semester, _int(attempt_id),
                 json.dumps(weak_categories, ensure_ascii=False),
                 json.dumps(content, ensure_ascii=False), _int(distributed_by), now))
        return now

    # ── seed ──
    def ensure_seed(self, with_demo=True):
        with self._conn() as c:
            c.executescript(SCHEMA)
            try:  # 기존 DB 마이그레이션: email 컬럼 추가
                c.execute("ALTER TABLE users ADD COLUMN email VARCHAR(100)")
            except sqlite3.OperationalError:
                pass
            try:  # 기존 DB 마이그레이션: 윤리 가이드 동의 일시 컬럼 추가
                c.execute("ALTER TABLE users ADD COLUMN ethics_agreed_at TEXT")
            except sqlite3.OperationalError:
                pass
        _seed_common(self, with_demo)

    def _questions_empty(self):
        with self._conn() as c:
            return c.execute("SELECT COUNT(*) AS n FROM questions").fetchone()["n"] == 0

    def _insert_question(self, semester, ord_, q):
        with self._conn() as c:
            c.execute(
                "INSERT INTO questions (semester, ord, category, concept_tag, question_text, options, correct_answer, points) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (semester, ord_, q["category"], q["concept_tag"], q["question_text"],
                 json.dumps(q["options"], ensure_ascii=False), q["correct_answer"], 10))

    def wipe(self):
        if os.path.exists(self.path):
            os.remove(self.path)


# ═══════════════════════════ Firestore ═══════════════════════════
class FirestoreStore:
    """Firebase Firestore 백엔드.

    컬렉션 구조:
      users/{id}        classes/{id}       questions/{id}(semester, ord ...)
      attempts/{id}     (answers 배열 내장)
      remedials/{userId_semester}
    """
    backend = "firestore"

    def __init__(self, client):
        self.db = client

    @staticmethod
    def _doc(snap):
        if snap is None or not getattr(snap, "exists", True):
            return None
        d = snap.to_dict()
        d["id"] = snap.id
        return d

    def _stream(self, query):
        return [self._doc(s) for s in query.stream()]

    # ── users ──
    def get_user_by_username(self, username):
        docs = self._stream(self.db.collection("users").where("username", "==", username))
        return docs[0] if docs else None

    def get_user(self, user_id):
        return self._doc(self.db.collection("users").document(str(user_id)).get())

    def create_user(self, username, password_hash, name, role, class_id=None, student_number=None, email=None):
        uid = _new_id()
        self.db.collection("users").document(uid).set({
            "username": username, "password_hash": password_hash, "name": name,
            "role": role, "class_id": str(class_id) if class_id else None,
            "student_number": student_number, "email": email.lower() if email else None,
            "created_at": _now(),
        })
        return uid

    def get_user_by_email(self, email):
        if not email:
            return None
        docs = self._stream(self.db.collection("users").where("email", "==", email.lower()))
        return docs[0] if docs else None

    def update_user_email(self, user_id, email):
        self.db.collection("users").document(str(user_id)).update(
            {"email": email.lower() if email else None})

    def update_user_ethics_agreed(self, user_id, when):
        self.db.collection("users").document(str(user_id)).update({"ethics_agreed_at": when})

    def list_accounts(self):
        return [u for u in self._stream(self.db.collection("users")) if u.get("role") != "admin"]

    def delete_user_cascade(self, user_id):
        uid = str(user_id)
        for snap in self.db.collection("attempts").where("user_id", "==", uid).stream():
            snap.reference.delete()
        for snap in self.db.collection("remedials").where("user_id", "==", uid).stream():
            snap.reference.delete()
        self.db.collection("users").document(uid).delete()

    # ── classes ──
    def get_class(self, class_id):
        return self._doc(self.db.collection("classes").document(str(class_id)).get())

    def get_or_create_class(self, grade, class_number):
        docs = self._stream(
            self.db.collection("classes")
            .where("grade", "==", grade).where("class_number", "==", class_number))
        if docs:
            return docs[0]["id"]
        cid = _new_id()
        self.db.collection("classes").document(cid).set({
            "grade": grade, "class_number": class_number, "teacher_name": None})
        return cid

    def list_classes(self):
        classes = self._stream(self.db.collection("classes"))
        counts = {}
        for u in self._stream(self.db.collection("users").where("role", "==", "student")):
            if u.get("class_id"):
                counts[u["class_id"]] = counts.get(u["class_id"], 0) + 1
        for c in classes:
            c["student_count"] = counts.get(c["id"], 0)
        classes.sort(key=lambda c: (c.get("grade") or 0, c.get("class_number") or 0))
        return classes

    def list_class_students(self, class_id):
        return self._stream(
            self.db.collection("users")
            .where("role", "==", "student").where("class_id", "==", str(class_id)))

    # ── questions ──
    def list_questions(self, semester):
        qs = self._stream(self.db.collection("questions").where("semester", "==", semester))
        qs.sort(key=lambda q: q.get("ord", 0))
        return qs

    # ── attempts ──
    def get_attempt(self, user_id, semester):
        docs = self._stream(
            self.db.collection("attempts")
            .where("user_id", "==", str(user_id)).where("semester", "==", semester))
        return docs[0] if docs else None

    def create_attempt(self, user_id, semester, total_score, max_score, answers):
        aid = _new_id()
        self.db.collection("attempts").document(aid).set({
            "user_id": str(user_id), "semester": semester,
            "total_score": total_score, "max_score": max_score,
            "submitted_at": _now(),
            "answers": [
                {"question_id": str(a["question_id"]), "student_answer": a["student_answer"],
                 "is_correct": bool(a["is_correct"])} for a in answers
            ],
        })
        return aid

    def mark_attempt_distributed(self, attempt_id):
        self.db.collection("attempts").document(str(attempt_id)).update({"answers_distributed": True})

    # ── remedial ──
    def get_remedial(self, user_id, semester):
        return self._doc(self.db.collection("remedials").document(f"{user_id}_{semester}").get())

    def upsert_remedial(self, user_id, semester, attempt_id, weak_categories, content, distributed_by):
        now = _now()
        self.db.collection("remedials").document(f"{user_id}_{semester}").set({
            "user_id": str(user_id), "semester": semester, "attempt_id": str(attempt_id),
            "weak_categories": weak_categories, "content": content,
            "is_distributed": True, "distributed_by": str(distributed_by), "distributed_at": now,
        })
        return now

    # ── seed ──
    def ensure_seed(self, with_demo=True):
        _seed_common(self, with_demo)

    def _questions_empty(self):
        return len(list(self.db.collection("questions").limit(1).stream())) == 0

    def _insert_question(self, semester, ord_, q):
        self.db.collection("questions").document(f"s{semester}q{ord_:02d}").set({
            "semester": semester, "ord": ord_, "category": q["category"],
            "concept_tag": q["concept_tag"], "question_text": q["question_text"],
            "options": q["options"], "correct_answer": q["correct_answer"], "points": 10,
        })

    def wipe(self):
        for col in ("users", "classes", "questions", "attempts", "remedials"):
            for snap in self.db.collection(col).stream():
                snap.reference.delete()


# ═══════════════════════════ 공통 시드 ═══════════════════════════
def _seed_common(store, with_demo):
    # 초기 관리자 (최초 구동 시 선제 생성)
    if not store.get_user_by_username("admin"):
        store.create_user("admin", generate_password_hash("admin1234"), "최고관리자", "admin")
        print("[seed] 관리자 계정 생성: admin / admin1234")

    # 학기별 진단 문항
    if store._questions_empty():
        for semester, questions in DIAGNOSTIC_QUESTIONS.items():
            for i, q in enumerate(questions, start=1):
                store._insert_question(semester, i, q)
            print(f"[seed] {semester}학기 진단 문항 {len(questions)}개 시드 완료")

    if with_demo and not store.get_user_by_username("teacher1"):
        _seed_demo(store)


def _seed_demo(store):
    class_id = store.get_or_create_class(1, 1)
    store.create_user("teacher1", generate_password_hash("teacher1234"),
                      "김수학", "teacher", class_id)

    students = [
        ("student01", "이하늘", "10101"),
        ("student02", "박준서", "10102"),
        ("student03", "최서연", "10103"),
        ("student04", "정민재", "10104"),
        ("student05", "한지우", "10105"),
    ]
    ids = {}
    for username, name, number in students:
        ids[username] = store.create_user(
            username, generate_password_hash("student1234"), name, "student", class_id, number)

    # 현재 학기 기준 데모 응시 데이터 (문항 순서: 시드 순서 1~12)
    semester = current_semester()
    questions = store.list_questions(semester)
    patterns = {
        # 이하늘: 2번째 영역(문항4~6) 1/3, 3번째 영역(문항7~9) 0/3 취약
        "student01": [True, True, True, False, True, False, False, False, False, True, True, True],
        # 박준서: 1번째 영역(문항1~3) 0/3, 4번째 영역(문항10~12) 1/3 취약
        "student02": [False, False, False, True, True, True, True, True, True, False, False, True],
        # 최서연: 전 영역 우수
        "student03": [True] * 12,
    }
    for username, pattern in patterns.items():
        answers = []
        score = 0
        for q, ok in zip(questions, pattern):
            if ok:
                score += q["points"]
            answers.append({
                "question_id": q["id"],
                "student_answer": q["correct_answer"] if ok else "0",
                "is_correct": ok,
            })
        store.create_attempt(ids[username], semester, score, len(questions) * 10, answers)

    print(f"[seed] 데모 데이터 시드 완료 ({semester}학기 기준 응시: student01~03, 미응시: student04~05)")


# ═══════════════════════════ 팩토리 ═══════════════════════════
def _load_firebase_credential():
    """Firebase 서비스 계정 자격증명을 다음 우선순위로 로드한다.
    1) FIREBASE_CREDENTIALS_JSON  : 키 JSON 전체를 담은 환경변수 (Vercel 등 서버리스 권장)
    2) FIREBASE_CREDENTIALS        : 키 파일 경로
    3) serviceAccountKey.json      : 앱 디렉터리의 키 파일 (로컬 개발)
    반환: credentials.Certificate 인자로 넘길 dict/경로, 없으면 None
    """
    raw = os.environ.get("FIREBASE_CREDENTIALS_JSON")
    if raw:
        return json.loads(raw), "env:FIREBASE_CREDENTIALS_JSON"
    path = os.environ.get("FIREBASE_CREDENTIALS") or os.path.join(BASE_DIR, "serviceAccountKey.json")
    if os.path.exists(path):
        return path, path
    return None, None


def get_store():
    """Firebase 자격증명이 있으면 Firestore, 없으면 SQLite 폴백"""
    cred, source = _load_firebase_credential()
    if cred is not None:
        try:
            import firebase_admin
            from firebase_admin import credentials, firestore
            if not firebase_admin._apps:
                firebase_admin.initialize_app(credentials.Certificate(cred))
            db = firestore.client()
            if os.environ.get("FIRESTORE_TRANSPORT", "").lower() == "rest":
                # SSL 가로채기 프록시가 HTTP/2 ALPN을 지원하지 않으면 gRPC 불가 → REST(HTTP/1.1) 전송 사용
                # (학교망 ePrism 프록시 우회용 · Vercel 등 정상 네트워크에서는 설정하지 말 것)
                from google.cloud.firestore_v1.services.firestore.client import FirestoreClient
                db._firestore_api_internal = FirestoreClient(credentials=db._credentials, transport="rest")
                print("[datastore] Firestore REST 전송 사용 (FIRESTORE_TRANSPORT=rest)")
            store = FirestoreStore(db)
            print(f"[datastore] Firebase Firestore 사용 (자격증명: {source})")
            return store
        except Exception as e:
            print(f"[datastore] Firebase 초기화 실패({e}) → SQLite 폴백")
    else:
        print("[datastore] Firebase 자격증명 없음 → SQLite 폴백 (Firebase 연결 방법은 README 참고)")
    return SQLiteStore()


if __name__ == "__main__":
    store = get_store()
    if "--fresh" in sys.argv:
        store.wipe()
        print(f"[reset] {store.backend} 데이터 초기화")
        if store.backend == "sqlite":
            store = SQLiteStore()
    store.ensure_seed(with_demo="--no-demo" not in sys.argv)
    print(f"[done] {store.backend} 데이터 준비 완료")
