# -*- coding: utf-8 -*-
"""
[PRD] 2022 개정 수학 진단 및 AI 맞춤형 피드백 시스템 — Flask 서버
실행: python app.py  →  http://localhost:5000

데이터 저장소: Firebase Firestore (serviceAccountKey.json 존재 시) / SQLite 폴백
학기 정책: 3~8월 응시 = 1학기(공통수학1), 9~2월 응시 = 2학기(공통수학2)
"""
import csv
import io
import json
import os
import re
from functools import wraps

from flask import (
    Flask, request, session, jsonify, render_template, redirect, url_for, Response
)
from werkzeug.security import generate_password_hash, check_password_hash

from content import (
    SUBJECTS, SEMESTER_CATEGORIES, REMEDIAL_POOL, current_semester, worksheet_units
)
from datastore import get_store
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "math-diag-hackathon-secret-2026")

WEAK_THRESHOLD = 60  # 성취도 60% 미만이면 취약 영역

store = get_store()
try:
    # 콜드스타트마다 실행됨(멱등적). 시딩 실패가 앱 전체를 다운시키지 않도록 방어.
    store.ensure_seed(with_demo=True)
except Exception as e:
    print(f"[seed] 시딩 실패/건너뜀: {e}")

# ── 구글 로그인 설정 ──
# firebase_web_config.json + Firestore 백엔드일 때 활성화 (관리자가 계정에 등록한 이메일만 허용)
FIREBASE_WEB_CONFIG = None
_cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "firebase_web_config.json")
if os.path.exists(_cfg_path):
    with open(_cfg_path, encoding="utf-8") as f:
        FIREBASE_WEB_CONFIG = json.load(f)
GOOGLE_LOGIN_ENABLED = bool(FIREBASE_WEB_CONFIG) and store.backend == "firestore"
print(f"[auth] 구글 로그인 {'활성화' if GOOGLE_LOGIN_ENABLED else '비활성화 (firebase_web_config.json 필요)'}")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(raw):
    """빈값이면 None, 형식 오류면 ValueError"""
    email = (raw or "").strip().lower()
    if not email:
        return None
    if not EMAIL_RE.match(email):
        raise ValueError(f"이메일 형식이 올바르지 않습니다: {email}")
    return email


def _semester_arg():
    """요청 파라미터의 학기(1/2), 없으면 현재 날짜 기준"""
    s = request.args.get("semester", type=int)
    return s if s in (1, 2) else current_semester()


# ─────────────────────────── 인증 유틸 ───────────────────────────
def login_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "로그인이 필요합니다."}), 401
                return redirect(url_for("login_page"))
            if roles and session.get("role") not in roles:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "접근 권한이 없습니다."}), 403
                return redirect(url_for("dashboard_page"))
            return fn(*args, **kwargs)
        return wrapper
    return deco


# ─────────────────────────── 페이지 라우팅 ───────────────────────────
@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login_page"))
    return redirect(url_for("dashboard_page"))


@app.route("/login")
def login_page():
    if "user_id" in session:
        return redirect(url_for("dashboard_page"))
    return render_template("login.html", google_enabled=GOOGLE_LOGIN_ENABLED)


@app.route("/admin/accounts")
@login_required("admin", "teacher")
def admin_page():
    # 관리자: 교사/학생 생성 · 교사: 학생 생성만
    return render_template("admin.html", user_name=session["name"], role=session["role"])


@app.route("/test")
@login_required("student")
def test_page():
    if store.get_attempt(session["user_id"], current_semester()):
        return redirect(url_for("dashboard_page"))  # 이번 학기 이미 응시
    return render_template("test.html", user_name=session["name"])


@app.route("/dashboard")
@login_required()
def dashboard_page():
    role = session["role"]
    if role == "admin":
        return redirect(url_for("admin_page"))
    return render_template("dashboard.html", role=role, user_name=session["name"])


@app.route("/remedial")
@login_required("teacher", "student")
def remedial_page():
    return render_template("remedial.html", role=session["role"], user_name=session["name"])


@app.route("/worksheet")
@login_required("teacher")
def worksheet_page():
    return render_template("worksheet.html", role=session["role"], user_name=session["name"])


# ─────────────────────────── 인증 API ───────────────────────────
def _record_ethics_agreement(user):
    """윤리 핵심가이드 실천 서약을 계정당 최초 1회 DB에 기록"""
    if not user.get("ethics_agreed_at"):
        store.update_user_ethics_agreed(
            user["id"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    if data.get("ethics_agreed") is not True:
        return jsonify({"error": "윤리 핵심가이드를 빠짐없이 읽고 실천 서약에 동의해야 로그인할 수 있습니다."}), 400
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = store.get_user_by_username(username)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "아이디 또는 비밀번호가 올바르지 않습니다."}), 401
    _record_ethics_agreement(user)
    session.clear()
    session["user_id"] = str(user["id"])
    session["role"] = user["role"]
    session["name"] = user["name"]
    redirect_map = {"admin": "/admin/accounts", "teacher": "/dashboard", "student": "/dashboard"}
    return jsonify({"ok": True, "role": user["role"], "redirect": redirect_map[user["role"]]})


@app.route("/api/docs/<name>")
def api_docs(name):
    """이용약관·개인정보처리방침 마크다운 문서 (로그인 전 공개 열람)"""
    files = {"terms": "TERMS_OF_SERVICE.md", "privacy": "PRIVACY_POLICY.md"}
    if name not in files:
        return jsonify({"error": "존재하지 않는 문서입니다."}), 404
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", files[name])
    if not os.path.exists(path):
        return jsonify({"error": "문서 파일이 없습니다."}), 404
    with open(path, encoding="utf-8") as f:
        return Response(f.read(), mimetype="text/markdown; charset=utf-8")


@app.route("/api/config/firebase")
def api_firebase_config():
    """클라이언트 Firebase SDK 초기화용 웹 구성 (공개 정보)"""
    if not GOOGLE_LOGIN_ENABLED:
        return jsonify({"error": "구글 로그인이 설정되지 않았습니다."}), 404
    return jsonify(FIREBASE_WEB_CONFIG)


@app.route("/api/login/google", methods=["POST"])
def api_login_google():
    """구글 로그인: Firebase ID 토큰 검증 → 관리자가 등록한 이메일과 매칭되는 계정만 허용"""
    if not GOOGLE_LOGIN_ENABLED:
        return jsonify({"error": "구글 로그인이 활성화되어 있지 않습니다."}), 400
    data = request.get_json(silent=True) or {}
    if data.get("ethics_agreed") is not True:
        return jsonify({"error": "윤리 핵심가이드를 빠짐없이 읽고 실천 서약에 동의해야 로그인할 수 있습니다."}), 400
    id_token = data.get("id_token")
    if not id_token:
        return jsonify({"error": "id_token이 필요합니다."}), 400
    try:
        from firebase_admin import auth as fb_auth
        decoded = fb_auth.verify_id_token(id_token)
    except Exception:
        return jsonify({"error": "구글 인증 토큰 검증에 실패했습니다. 다시 시도해주세요."}), 401
    email = (decoded.get("email") or "").lower()
    if not email:
        return jsonify({"error": "구글 계정에서 이메일을 확인할 수 없습니다."}), 401
    user = store.get_user_by_email(email)
    if not user:
        return jsonify({"error": f"등록되지 않은 이메일입니다: {email}\n"
                                 "관리자(또는 담당 교사)에게 계정에 이메일 등록을 요청하세요."}), 403
    _record_ethics_agreement(user)
    session.clear()
    session["user_id"] = str(user["id"])
    session["role"] = user["role"]
    session["name"] = user["name"]
    redirect_map = {"admin": "/admin/accounts", "teacher": "/dashboard", "student": "/dashboard"}
    return jsonify({"ok": True, "role": user["role"], "redirect": redirect_map[user["role"]]})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/me")
@login_required()
def api_me():
    user = store.get_user(session["user_id"])
    semester = current_semester()
    cls = store.get_class(user["class_id"]) if user.get("class_id") else None
    attempted = store.get_attempt(user["id"], semester) is not None
    remedial = store.get_remedial(user["id"], semester)
    return jsonify({
        "id": user["id"], "username": user["username"], "name": user["name"],
        "role": user["role"], "class_id": user.get("class_id"),
        "class_label": f"{cls['grade']}학년 {cls['class_number']}반" if cls else None,
        "semester": semester, "subject": SUBJECTS[semester],
        "attempted": attempted,
        "remedial_available": bool(remedial and remedial["is_distributed"]),
    })


# ─────────────────────────── 관리자: 계정 관리 API ───────────────────────────
@app.route("/api/admin/classes")
@login_required("admin", "teacher")
def api_classes():
    return jsonify(store.list_classes())


@app.route("/api/admin/accounts")
@login_required("admin", "teacher")
def api_accounts_list():
    accounts = store.list_accounts()
    if session["role"] == "teacher":
        # 교사는 자기 학급 학생만 조회
        me = store.get_user(session["user_id"])
        accounts = [u for u in accounts
                    if u["role"] == "student" and u.get("class_id") == me.get("class_id")]
    classes = {c["id"]: c for c in store.list_classes()}
    out = []
    for u in accounts:
        cls = classes.get(u.get("class_id"))
        out.append({
            "id": u["id"], "username": u["username"], "name": u["name"], "role": u["role"],
            "student_number": u.get("student_number"), "email": u.get("email"),
            "ethics_agreed_at": u.get("ethics_agreed_at"),
            "created_at": u.get("created_at"),
            "grade": cls["grade"] if cls else None,
            "class_number": cls["class_number"] if cls else None,
        })
    out.sort(key=lambda a: (a["role"] != "teacher", a["grade"] or 0, a["class_number"] or 0,
                            a["student_number"] or "", a["name"]))
    return jsonify(out)


@app.route("/api/admin/accounts", methods=["POST"])
@login_required("admin", "teacher")
def api_account_create():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    role = data.get("role")
    if session["role"] == "teacher" and role != "student":
        return jsonify({"error": "교사는 학생 계정만 생성할 수 있습니다."}), 403
    grade = data.get("grade")
    class_number = data.get("class_number")
    student_number = (data.get("student_number") or "").strip() or None
    try:
        email = _normalize_email(data.get("email"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    if not name or not username or not password:
        return jsonify({"error": "이름, 아이디, 비밀번호는 필수입니다."}), 400
    if role not in ("teacher", "student"):
        return jsonify({"error": "역할은 teacher 또는 student 여야 합니다."}), 400
    if role == "student" and (not grade or not class_number):
        return jsonify({"error": "학생 계정은 학년/반이 필수입니다."}), 400
    if store.get_user_by_username(username):
        return jsonify({"error": f"이미 존재하는 아이디입니다: {username}"}), 409
    if email and store.get_user_by_email(email):
        return jsonify({"error": f"이미 다른 계정에 등록된 이메일입니다: {email}"}), 409

    class_id = None
    if grade and class_number:
        class_id = store.get_or_create_class(int(grade), int(class_number))
    store.create_user(username, generate_password_hash(password), name, role,
                      class_id, student_number, email)
    return jsonify({"ok": True})


@app.route("/api/admin/accounts/<user_id>/email", methods=["PATCH"])
@login_required("admin", "teacher")
def api_account_email(user_id):
    """구글 로그인용 이메일 등록/수정/해제 (관리자: 전체, 교사: 자기 학급 학생만)"""
    target = store.get_user(user_id)
    if not target:
        return jsonify({"error": "존재하지 않는 계정입니다."}), 404
    if target["role"] == "admin" and session["role"] != "admin":
        return jsonify({"error": "권한이 없습니다."}), 403
    if session["role"] == "teacher":
        me = store.get_user(session["user_id"])
        if target["role"] != "student" or target.get("class_id") != me.get("class_id"):
            return jsonify({"error": "자기 학급 학생의 이메일만 관리할 수 있습니다."}), 403
    data = request.get_json(silent=True) or {}
    try:
        email = _normalize_email(data.get("email"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if email:
        dup = store.get_user_by_email(email)
        if dup and str(dup["id"]) != str(target["id"]):
            return jsonify({"error": f"이미 다른 계정에 등록된 이메일입니다: {email}"}), 409
    store.update_user_email(user_id, email)
    return jsonify({"ok": True, "email": email})


@app.route("/api/admin/accounts/<user_id>", methods=["DELETE"])
@login_required("admin")
def api_account_delete(user_id):
    user = store.get_user(user_id)
    if not user:
        return jsonify({"error": "존재하지 않는 계정입니다."}), 404
    if user["role"] == "admin":
        return jsonify({"error": "관리자 계정은 삭제할 수 없습니다."}), 400
    store.delete_user_cascade(user_id)
    return jsonify({"ok": True})


@app.route("/api/admin/template.csv")
@login_required("admin", "teacher")
def api_template_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["역할(teacher/student)", "이름", "아이디", "비밀번호", "학년", "반", "학번", "이메일(구글로그인용·선택)"])
    writer.writerow(["student", "홍길동", "student99", "pass1234", "1", "1", "10199", "hong@gmail.com"])
    writer.writerow(["teacher", "이교사", "teacher9", "pass1234", "1", "2", "", ""])
    csv_bytes = ("﻿" + output.getvalue()).encode("utf-8")  # BOM: 한글 엑셀 호환
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=account_template.csv"},
    )


@app.route("/api/admin/accounts/bulk", methods=["POST"])
@login_required("admin", "teacher")
def api_accounts_bulk():
    """CSV 파일 업로드 또는 (엑셀은 프런트에서 SheetJS로 파싱한) rows JSON 수신"""
    rows = []
    if request.files.get("file"):
        f = request.files["file"]
        try:
            text = f.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            f.seek(0)
            text = f.read().decode("cp949", errors="replace")
        reader = csv.reader(io.StringIO(text))
        rows = [r for r in reader if any(cell.strip() for cell in r)]
        if rows:
            rows = rows[1:]  # 헤더 제거
    else:
        data = request.get_json(silent=True) or {}
        rows = data.get("rows") or []

    if not rows:
        return jsonify({"error": "업로드된 데이터가 없습니다."}), 400

    created, errors = 0, []
    seen_in_file = set()
    seen_emails = set()
    for i, r in enumerate(rows, start=2):
        r = [str(c).strip() if c is not None else "" for c in r]
        r += [""] * (8 - len(r))
        role, name, username, password, grade, class_number, student_number, email_raw = r[:8]
        role = role.lower()
        if role not in ("teacher", "student"):
            errors.append(f"{i}행: 역할이 올바르지 않습니다 ({role or '빈값'})")
            continue
        if session["role"] == "teacher" and role != "student":
            errors.append(f"{i}행: 교사는 학생 계정만 생성할 수 있습니다 ({name})")
            continue
        if not name or not username or not password:
            errors.append(f"{i}행: 이름/아이디/비밀번호 누락")
            continue
        if username in seen_in_file or store.get_user_by_username(username):
            errors.append(f"{i}행: 아이디 중복 ({username})")
            continue
        if role == "student" and (not grade or not class_number):
            errors.append(f"{i}행: 학생은 학년/반 필수 ({name})")
            continue
        try:
            email = _normalize_email(email_raw)
        except ValueError as e:
            errors.append(f"{i}행: {e}")
            continue
        if email and (email in seen_emails or store.get_user_by_email(email)):
            errors.append(f"{i}행: 이메일 중복 ({email})")
            continue
        class_id = None
        if grade and class_number:
            try:
                class_id = store.get_or_create_class(int(float(grade)), int(float(class_number)))
            except ValueError:
                errors.append(f"{i}행: 학년/반은 숫자여야 합니다 ({grade}/{class_number})")
                continue
        store.create_user(username, generate_password_hash(password), name, role,
                          class_id, student_number or None, email)
        seen_in_file.add(username)
        if email:
            seen_emails.add(email)
        created += 1
    return jsonify({"ok": True, "created": created, "errors": errors})


# ─────────────────────────── 테스트 및 채점 엔진 API ───────────────────────────
@app.route("/api/test/questions")
@login_required("student")
def api_test_questions():
    semester = current_semester()
    if store.get_attempt(session["user_id"], semester):
        return jsonify({"error": "이번 학기 진단평가를 이미 응시했습니다.", "attempted": True}), 409
    categories = SEMESTER_CATEGORIES[semester]
    questions = [{
        "id": q["id"], "category": q["category"],
        "category_label": categories.get(q["category"], q["category"]),
        "concept_tag": q["concept_tag"], "question_text": q["question_text"],
        "options": q["options"], "points": q["points"],
    } for q in store.list_questions(semester)]
    return jsonify({"semester": semester, "subject": SUBJECTS[semester], "questions": questions})


@app.route("/api/test/submit", methods=["POST"])
@login_required("student")
def api_test_submit():
    data = request.get_json(silent=True) or {}
    answers = data.get("answers") or {}  # {question_id: answer}
    semester = current_semester()
    if store.get_attempt(session["user_id"], semester):
        return jsonify({"error": "이번 학기 진단평가를 이미 응시했습니다."}), 409

    questions = store.list_questions(semester)
    total, max_score = 0, 0
    graded = []
    for q in questions:
        max_score += q["points"]
        student_answer = str(answers.get(str(q["id"]), "") or "").strip()
        is_correct = student_answer == str(q["correct_answer"]).strip()
        if is_correct:
            total += q["points"]
        graded.append({"question_id": q["id"], "student_answer": student_answer,
                       "is_correct": is_correct})

    store.create_attempt(session["user_id"], semester, total, max_score, graded)
    return jsonify({"ok": True, "total_score": total, "max_score": max_score,
                    "semester": semester, "subject": SUBJECTS[semester]})


# ─────────────────────────── 대시보드 API ───────────────────────────
def _attempt_analysis(user_id, semester):
    """학생의 해당 학기 응시에 대한 영역별 성취도 + 문항별 정오답"""
    attempt = store.get_attempt(user_id, semester)
    if not attempt:
        return None
    questions = {q["id"]: q for q in store.list_questions(semester)}
    categories = SEMESTER_CATEGORIES[semester]

    by_cat = {}
    details = []
    ordered = sorted(attempt["answers"], key=lambda a: questions.get(a["question_id"], {}).get("ord", 0))
    for i, a in enumerate(ordered, start=1):
        q = questions.get(a["question_id"])
        if not q:
            continue
        cat = q["category"]
        by_cat.setdefault(cat, {"correct": 0, "total": 0})
        by_cat[cat]["total"] += 1
        if a["is_correct"]:
            by_cat[cat]["correct"] += 1
        details.append({
            "no": i, "question_id": q["id"], "category": cat,
            "category_label": categories.get(cat, cat),
            "concept_tag": q["concept_tag"], "question_text": q["question_text"],
            "options": q["options"], "student_answer": a["student_answer"],
            "correct_answer": q["correct_answer"], "is_correct": bool(a["is_correct"]),
        })

    category_stats = []
    for cat, label in categories.items():
        s = by_cat.get(cat, {"correct": 0, "total": 0})
        rate = round(s["correct"] / s["total"] * 100) if s["total"] else 0
        category_stats.append({
            "category": cat, "label": label,
            "correct": s["correct"], "total": s["total"],
            "rate": rate, "weak": rate < WEAK_THRESHOLD,
        })

    return {
        "attempt_id": attempt["id"], "semester": semester, "subject": SUBJECTS[semester],
        "total_score": attempt["total_score"], "max_score": attempt["max_score"],
        "submitted_at": attempt.get("submitted_at"),
        "categories": category_stats, "details": details,
    }


@app.route("/api/dashboard/student/<user_id>")
@login_required("teacher", "student", "admin")
def api_dashboard_student(user_id):
    if session["role"] == "student" and session["user_id"] != str(user_id):
        return jsonify({"error": "본인 성적만 조회할 수 있습니다."}), 403
    student = store.get_user(user_id)
    if not student:
        return jsonify({"error": "존재하지 않는 학생입니다."}), 404
    semester = _semester_arg()
    cls = store.get_class(student["class_id"]) if student.get("class_id") else None
    analysis = _attempt_analysis(user_id, semester)
    remedial = store.get_remedial(user_id, semester)
    return jsonify({
        "student": {
            "id": student["id"], "name": student["name"],
            "student_number": student.get("student_number"),
            "class_label": f"{cls['grade']}학년 {cls['class_number']}반" if cls else None,
        },
        "semester": semester, "subject": SUBJECTS[semester],
        "analysis": analysis,
        "remedial_distributed": bool(remedial and remedial["is_distributed"]),
    })


@app.route("/api/dashboard/class")
@login_required("teacher")
def api_dashboard_class():
    me = store.get_user(session["user_id"])
    semester = _semester_arg()
    class_id = request.args.get("class_id") or me.get("class_id")
    if not class_id:
        classes = store.list_classes()
        class_id = classes[0]["id"] if classes else None
    if not class_id:
        return jsonify({"error": "등록된 학급이 없습니다."}), 404
    cls = store.get_class(class_id)
    if not cls:
        return jsonify({"error": "존재하지 않는 학급입니다."}), 404

    students = store.list_class_students(class_id)
    students.sort(key=lambda s: (s.get("student_number") or "", s["name"]))

    categories = SEMESTER_CATEGORIES[semester]
    cat_agg = {cat: {"correct": 0, "total": 0} for cat in categories}
    student_rows = []
    for s in students:
        analysis = _attempt_analysis(s["id"], semester)
        remedial = store.get_remedial(s["id"], semester)
        weak = []
        if analysis:
            for c in analysis["categories"]:
                cat_agg[c["category"]]["correct"] += c["correct"]
                cat_agg[c["category"]]["total"] += c["total"]
                if c["weak"]:
                    weak.append(c["label"])
        student_rows.append({
            "id": s["id"], "name": s["name"], "student_number": s.get("student_number"),
            "attempted": analysis is not None,
            "total_score": analysis["total_score"] if analysis else None,
            "max_score": analysis["max_score"] if analysis else None,
            "weak_categories": weak,
            "remedial_distributed": bool(remedial and remedial["is_distributed"]),
        })

    class_stats = []
    for cat, label in categories.items():
        agg = cat_agg[cat]
        rate = round(agg["correct"] / agg["total"] * 100) if agg["total"] else 0
        class_stats.append({
            "category": cat, "label": label, "rate": rate,
            "weak": agg["total"] > 0 and rate < WEAK_THRESHOLD,
        })

    return jsonify({
        "class": {"id": cls["id"], "label": f"{cls['grade']}학년 {cls['class_number']}반"},
        "semester": semester, "subject": SUBJECTS[semester],
        "class_stats": class_stats,
        "students": student_rows,
        "attempted_count": sum(1 for s in student_rows if s["attempted"]),
    })


# ─────────────────────────── 학습지 제작 API ───────────────────────────
@app.route("/api/worksheet/units")
@login_required("teacher")
def api_worksheet_units():
    """학기별 단원 목록: 개념 정리 + 예제 문제(기본 5 + 심화 3)"""
    semester = _semester_arg()
    return jsonify({
        "semester": semester, "subject": SUBJECTS[semester],
        "units": worksheet_units(semester),
    })


# ─────────────────────────── AI 보충 자료 API ───────────────────────────
def _build_remedial_content(analysis, semester):
    """AI 핸들러: 성취도 60% 미만 영역을 파악하여
    '해당 학기 과목(공통수학1/2)'의 개념 + 문항 5선만 동적 조합"""
    weak = [c for c in analysis["categories"] if c["weak"]]
    if not weak:
        return None, []
    pool = REMEDIAL_POOL[semester]
    sections = []
    for c in weak:
        area = pool.get(c["category"])
        if not area:
            continue
        sections.append({
            "category": c["category"], "label": c["label"], "rate": c["rate"],
            "title": area["title"], "concept": area["concept"],
            "questions": area["questions"],
        })
    content = {
        "semester": semester, "subject": SUBJECTS[semester],
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "sections": sections,
    }
    return content, [c["category"] for c in weak]


@app.route("/api/remedial/preview/<user_id>")
@login_required("teacher")
def api_remedial_preview(user_id):
    student = store.get_user(user_id)
    if not student or student["role"] != "student":
        return jsonify({"error": "존재하지 않는 학생입니다."}), 404
    semester = _semester_arg()
    analysis = _attempt_analysis(user_id, semester)
    if not analysis:
        return jsonify({"error": f"{semester}학기 진단평가를 아직 응시하지 않은 학생입니다."}), 400
    content, weak_cats = _build_remedial_content(analysis, semester)
    existing = store.get_remedial(user_id, semester)
    return jsonify({
        "student": {"id": student["id"], "name": student["name"]},
        "semester": semester, "subject": SUBJECTS[semester],
        "analysis_summary": [
            {"label": c["label"], "rate": c["rate"], "weak": c["weak"]}
            for c in analysis["categories"]
        ],
        "content": content,
        "no_weak_area": content is None,
        "already_distributed": bool(existing and existing["is_distributed"]),
        "distributed_at": existing["distributed_at"] if existing else None,
    })


@app.route("/api/remedial/distribute/<user_id>", methods=["POST"])
@login_required("teacher")
def api_remedial_distribute(user_id):
    student = store.get_user(user_id)
    if not student or student["role"] != "student":
        return jsonify({"error": "존재하지 않는 학생입니다."}), 404
    semester = _semester_arg()
    analysis = _attempt_analysis(user_id, semester)
    if not analysis:
        return jsonify({"error": f"{semester}학기 진단평가를 아직 응시하지 않은 학생입니다."}), 400
    content, weak_cats = _build_remedial_content(analysis, semester)
    if not content:
        return jsonify({"error": "취약 영역이 없어 보충 자료가 필요하지 않은 학생입니다."}), 400

    now = store.upsert_remedial(user_id, semester, analysis["attempt_id"],
                                weak_cats, content, session["user_id"])
    store.mark_attempt_distributed(analysis["attempt_id"])  # PRD 스키마 호환 플래그
    return jsonify({"ok": True, "distributed_at": now})


@app.route("/api/remedial/my")
@login_required("student")
def api_remedial_my():
    semester = current_semester()
    row = store.get_remedial(session["user_id"], semester)
    if not row or not row["is_distributed"]:
        return jsonify({"error": "아직 배부된 보충 자료가 없습니다.", "distributed": False}), 404
    teacher = store.get_user(row["distributed_by"]) if row.get("distributed_by") else None
    return jsonify({
        "distributed": True,
        "content": row["content"],
        "distributed_at": row.get("distributed_at"),
        "teacher_name": teacher["name"] if teacher else None,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
