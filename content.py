# -*- coding: utf-8 -*-
"""
2022 개정 교육과정 학기별 콘텐츠 (진단 문항 + 보충 학습 기출 풀)

학기 구성 원칙:
  - 1학기(3~8월 응시) → 공통수학1 연계 영역만 사용
      다항식 / 이차방정식과 이차함수 / 경우의 수 / 행렬
  - 2학기(9~2월 응시) → 공통수학2 연계 영역만 사용
      평면좌표 / 직선의 방정식 / 원의 방정식 / 함수와 그래프

※ PRD 부록의 '상자그림·통계' 영역은 공통수학1·2 어디에도 속하지 않아
  (고교 통계는 2~3학년 확률과통계) 고1 학기 단위 풀에서 제외했습니다.
"""
from datetime import date

SUBJECTS = {1: "공통수학1", 2: "공통수학2"}

SEMESTER_CATEGORIES = {
    1: {
        "polynomial": "다항식 (곱셈공식·인수분해)",
        "quadratic": "이차방정식과 이차함수",
        "cases": "경우의 수",
        "matrix": "행렬과 연립방정식",
    },
    2: {
        "coordinate": "평면좌표 (두 점 사이의 거리)",
        "line": "직선의 방정식",
        "circle": "원의 방정식",
        "function_graph": "함수와 그래프",
    },
}


def current_semester(today=None):
    """3~8월 = 1학기(공통수학1), 9~2월 = 2학기(공통수학2)"""
    m = (today or date.today()).month
    return 1 if 3 <= m <= 8 else 2


# ═══════════════════ 진단평가 문항 (학기별 12문항) ═══════════════════
DIAGNOSTIC_QUESTIONS = {
    1: [
        # [다항식] 중3 곱셈공식·인수분해 → 공통수학1 다항식의 연산
        {
            "category": "polynomial",
            "concept_tag": "중3 다항식의 곱셈 → 공통수학1 다항식의 연산",
            "question_text": r"$(x+2)(x-3)$ 을 전개하면?",
            "options": [r"$x^2+x-6$", r"$x^2-x-6$", r"$x^2-5x-6$", r"$x^2+5x+6$", r"$x^2-x+6$"],
            "correct_answer": "2",
        },
        {
            "category": "polynomial",
            "concept_tag": "중3 인수분해 → 공통수학1 다항식의 연산",
            "question_text": r"$x^2-5x+6$ 을 인수분해하면?",
            "options": [r"$(x+2)(x+3)$", r"$(x-2)(x-3)$", r"$(x+1)(x-6)$", r"$(x-1)(x-6)$", r"$(x-2)(x+3)$"],
            "correct_answer": "2",
        },
        {
            "category": "polynomial",
            "concept_tag": "중3 곱셈공식의 변형 → 공통수학1 다항식의 연산",
            "question_text": r"$a+b=5$, $ab=6$ 일 때, $a^2+b^2$ 의 값은?",
            "options": ["11", "12", "13", "14", "19"],
            "correct_answer": "3",
        },
        # [이차방정식과 이차함수] 중3 → 공통수학1
        {
            "category": "quadratic",
            "concept_tag": "중3 이차함수의 그래프 → 공통수학1 이차방정식과 이차함수",
            "question_text": r"이차함수 $y = (x-1)^2 + 3$ 의 그래프의 꼭짓점의 좌표는?",
            "options": [r"$(1,\ 3)$", r"$(-1,\ 3)$", r"$(1,\ -3)$", r"$(3,\ 1)$", r"$(-1,\ -3)$"],
            "correct_answer": "1",
        },
        {
            "category": "quadratic",
            "concept_tag": "중3 완전제곱식 변형 → 공통수학1 이차함수 최대·최소",
            "question_text": r"이차함수 $y = x^2 - 4x + 7$ 의 최솟값은?",
            "options": ["1", "2", "3", "4", "7"],
            "correct_answer": "3",
        },
        {
            "category": "quadratic",
            "concept_tag": "중3 이차함수 최댓값 → 공통수학1 이차함수 최대·최소",
            "question_text": r"이차함수 $y = -x^2 + 2x + 3$ 의 최댓값은?",
            "options": ["2", "3", "4", "5", "6"],
            "correct_answer": "3",
        },
        # [경우의 수] 중2 경우의 수 → 공통수학1 경우의 수
        {
            "category": "cases",
            "concept_tag": "중2 경우의 수(곱의 법칙) → 공통수학1 경우의 수",
            "question_text": "집에서 학교까지 가는 길이 2가지, 학교에서 도서관까지 가는 길이 3가지일 때, 집에서 학교를 거쳐 도서관까지 가는 방법의 수는?",
            "options": ["3", "5", "6", "8", "9"],
            "correct_answer": "3",
        },
        {
            "category": "cases",
            "concept_tag": "중2 경우의 수(합의 법칙) → 공통수학1 경우의 수",
            "question_text": "서로 다른 두 개의 주사위를 동시에 던질 때, 나오는 두 눈의 수의 합이 5가 되는 경우의 수는?",
            "options": ["2", "3", "4", "5", "6"],
            "correct_answer": "3",
        },
        {
            "category": "cases",
            "concept_tag": "중2 한 줄로 세우기 → 공통수학1 순열",
            "question_text": "서로 다른 3권의 책을 책꽂이에 일렬로 꽂는 방법의 수는?",
            "options": ["3", "6", "9", "12", "27"],
            "correct_answer": "2",
        },
        # [행렬과 연립방정식] 중2 연립방정식 → 공통수학1 행렬
        {
            "category": "matrix",
            "concept_tag": "중2 연립일차방정식 → 공통수학1 행렬",
            "question_text": r"연립방정식 $\begin{cases} x + y = 5 \\ x - y = 1 \end{cases}$ 의 해를 구하면?",
            "options": [r"$x=2,\ y=3$", r"$x=3,\ y=2$", r"$x=4,\ y=1$", r"$x=1,\ y=4$", r"$x=5,\ y=0$"],
            "correct_answer": "2",
        },
        {
            "category": "matrix",
            "concept_tag": "중2 연립일차방정식 → 공통수학1 행렬",
            "question_text": r"연립방정식 $\begin{cases} 2x + y = 8 \\ x - y = 1 \end{cases}$ 의 해에 대하여 $x + 2y$ 의 값은?",
            "options": ["5", "6", "7", "8", "9"],
            "correct_answer": "3",
        },
        {
            "category": "matrix",
            "concept_tag": "중1 일차방정식 → 공통수학1 행렬과 연립방정식",
            "question_text": r"일차방정식 $3x - 2(x-1) = 5$ 의 해는?",
            "options": [r"$x=1$", r"$x=2$", r"$x=3$", r"$x=4$", r"$x=5$"],
            "correct_answer": "3",
        },
    ],
    2: [
        # [평면좌표] 중2 피타고라스 정리 → 공통수학2 도형의 방정식
        {
            "category": "coordinate",
            "concept_tag": "중2 피타고라스 정리 → 공통수학2 두 점 사이의 거리",
            "question_text": r"직각을 낀 두 변의 길이가 각각 $3$, $4$ 인 직각삼각형에서 빗변의 길이는?",
            "options": ["5", "6", "7", r"$\sqrt{7}$", r"$2\sqrt{5}$"],
            "correct_answer": "1",
        },
        {
            "category": "coordinate",
            "concept_tag": "중2 피타고라스 정리 → 공통수학2 좌표평면 위의 거리",
            "question_text": r"좌표평면 위의 두 점 $O(0,\ 0)$, $A(6,\ 8)$ 사이의 거리는?",
            "options": ["8", "9", "10", "12", "14"],
            "correct_answer": "3",
        },
        {
            "category": "coordinate",
            "concept_tag": "중1 좌표평면과 대칭 → 공통수학2 도형의 이동",
            "question_text": r"점 $(3,\ -2)$ 를 $y$축에 대하여 대칭이동한 점의 좌표는?",
            "options": [r"$(3,\ 2)$", r"$(-3,\ -2)$", r"$(-3,\ 2)$", r"$(-2,\ 3)$", r"$(2,\ -3)$"],
            "correct_answer": "2",
        },
        # [직선의 방정식] 중2 일차함수 → 공통수학2
        {
            "category": "line",
            "concept_tag": "중2 일차함수의 기울기 → 공통수학2 직선의 방정식",
            "question_text": r"두 점 $(2,\ 3)$, $(4,\ 7)$ 을 지나는 직선의 기울기는?",
            "options": ["1", "2", "3", "4", r"$\dfrac{1}{2}$"],
            "correct_answer": "2",
        },
        {
            "category": "line",
            "concept_tag": "중2 일차함수의 절편 → 공통수학2 직선의 방정식",
            "question_text": r"일차함수 $y = 2x + 3$ 의 그래프의 $y$절편은?",
            "options": ["2", "3", r"$-3$", r"$-2$", "0"],
            "correct_answer": "2",
        },
        {
            "category": "line",
            "concept_tag": "중2 일차함수 그래프의 평행 → 공통수학2 두 직선의 위치 관계",
            "question_text": r"직선 $y = 3x - 1$ 과 평행한 직선의 기울기는?",
            "options": ["1", "2", "3", r"$-1$", r"$\dfrac{1}{3}$"],
            "correct_answer": "3",
        },
        # [원의 방정식] 중3 원의 성질 → 공통수학2
        {
            "category": "circle",
            "concept_tag": "중3 원의 접선 → 공통수학2 원의 방정식",
            "question_text": r"반지름의 길이가 $3$ 인 원의 중심 $O$ 에서 거리가 $5$ 인 점 $P$ 에서 이 원에 그은 접선의 길이는?",
            "options": ["2", "3", "4", "5", r"$\sqrt{34}$"],
            "correct_answer": "3",
        },
        {
            "category": "circle",
            "concept_tag": "중3 원주각과 중심각 → 공통수학2 원의 방정식",
            "question_text": r"한 호에 대한 중심각의 크기가 $80°$ 일 때, 같은 호에 대한 원주각의 크기는?",
            "options": [r"$20°$", r"$40°$", r"$80°$", r"$100°$", r"$160°$"],
            "correct_answer": "2",
        },
        {
            "category": "circle",
            "concept_tag": "중3 원주각의 성질 → 공통수학2 원의 방정식",
            "question_text": "반원의 호(지름)에 대한 원주각의 크기는?",
            "options": [r"$30°$", r"$45°$", r"$60°$", r"$90°$", r"$180°$"],
            "correct_answer": "4",
        },
        # [함수와 그래프] 중3 함수 → 공통수학2 함수와 그래프
        {
            "category": "function_graph",
            "concept_tag": "중학 함숫값 → 공통수학2 함수와 그래프",
            "question_text": r"함수 $f(x) = 2x - 1$ 에 대하여 $f(3)$ 의 값은?",
            "options": ["3", "4", "5", "6", "7"],
            "correct_answer": "3",
        },
        {
            "category": "function_graph",
            "concept_tag": "중1 반비례 관계 → 공통수학2 유리함수",
            "question_text": r"반비례 관계 $y = \dfrac{12}{x}$ 에서 $x = 3$ 일 때 $y$ 의 값은?",
            "options": ["3", "4", "6", "9", "36"],
            "correct_answer": "2",
        },
        {
            "category": "function_graph",
            "concept_tag": "중1 정비례 관계 → 공통수학2 함수와 그래프",
            "question_text": r"$y$ 가 $x$ 에 정비례하고 $x=2$ 일 때 $y=6$ 이다. $x=5$ 일 때 $y$ 의 값은?",
            "options": ["10", "12", "15", "18", "30"],
            "correct_answer": "3",
        },
    ],
}


# ═══════════════════ 보충 학습 기출 풀 (학기별, AI 원천 데이터) ═══════════════════
REMEDIAL_POOL = {
    1: {
        "polynomial": {
            "title": "[공통수학1] 다항식 - 곱셈공식과 인수분해",
            "concept": (
                "곱셈공식: $(a+b)^2 = a^2+2ab+b^2$, $(a-b)^2 = a^2-2ab+b^2$, "
                "$(a+b)(a-b) = a^2-b^2$, $(x+a)(x+b) = x^2+(a+b)x+ab$ 는 "
                "공통수학1 다항식 연산의 출발점입니다.\n\n"
                "곱셈공식의 변형: $a^2+b^2 = (a+b)^2 - 2ab$ 처럼 합과 곱이 주어지면 "
                "제곱의 합을 구할 수 있습니다. 인수분해는 전개의 역과정으로, "
                "다항식을 두 일차식의 곱으로 나타내는 과정이며 고등학교 방정식 풀이의 핵심 도구가 됩니다."
            ),
            "questions": [
                {"text": r"$(2x+1)(x-3)$ 을 전개하시오.", "answer": r"$2x^2-5x-3$"},
                {"text": r"$x^2+7x+10$ 을 인수분해하시오.", "answer": r"$(x+2)(x+5)$"},
                {"text": r"$a+b=4$, $ab=3$ 일 때, $a^2+b^2$ 의 값을 구하시오.", "answer": "10"},
                {"text": r"$(3x^2-x+2)+(x^2+4x-5)$ 를 계산하시오.", "answer": r"$4x^2+3x-3$"},
                {"text": r"곱셈공식을 이용하여 $99^2$ 을 계산하시오.", "answer": r"$9801$ $\left( (100-1)^2 = 10000-200+1 \right)$"},
            ],
        },
        "quadratic": {
            "title": "[공통수학1] 이차방정식과 이차함수 - 최대·최소",
            "concept": (
                "완전제곱식을 통한 표준형 변형: 이차함수 $y = ax^2 + bx + c$ 는 완전제곱식을 이용하여 "
                "$y = a(x-p)^2 + q$ 꼴(표준형)로 변형할 수 있으며, 이때 꼭짓점은 $(p,\\ q)$ 입니다.\n\n"
                "실수 전체 범위에서의 최대·최소: 최고차항의 계수 $a$의 부호에 따라, $a > 0$ 이면 $x = p$ 에서 "
                "최솟값 $q$ 를 가지고 최댓값은 없으며, $a < 0$ 이면 $x = p$ 에서 최댓값 $q$ 를 가지고 최솟값은 없습니다. "
                "(2022 개정 교육과정에서 중3으로 이동한 내용으로, 공통수학1 이차방정식과 이차함수 단원의 기초가 됩니다.)"
            ),
            "questions": [
                {"text": r"이차함수 $y = (x-2)^2 + 5$ 의 최솟값을 구하시오.", "answer": "5"},
                {"text": r"이차함수 $y = -2x^2 + 4x + 1$ 의 최댓값을 구하시오.", "answer": "3"},
                {"text": r"이차함수 $y = x^2 - 6x + k$ 의 최솟값이 $-2$ 일 때, 상수 $k$ 의 값을 구하시오.", "answer": "7"},
                {"text": r"높이 공식 $h = -5t^2 + 20t$ 에서 물체가 도달하는 최고 높이를 구하시오.", "answer": "20"},
                {"text": r"이차함수 $y = a(x-3)^2 + 2$ 가 최댓값 $2$ 를 가질 때, $a$ 의 부호를 쓰시오.", "answer": r"$a < 0$"},
            ],
        },
        "cases": {
            "title": "[공통수학1] 경우의 수 - 합의 법칙과 곱의 법칙",
            "concept": (
                "합의 법칙: 두 사건 $A$, $B$ 가 동시에 일어나지 않을 때, $A$ 또는 $B$ 가 일어나는 "
                "경우의 수는 (A의 경우의 수) $+$ (B의 경우의 수) 입니다.\n\n"
                "곱의 법칙: 사건 $A$ 에 이어서 사건 $B$ 가 일어날 때, 두 사건이 잇달아 일어나는 "
                "경우의 수는 (A의 경우의 수) $\\times$ (B의 경우의 수) 입니다. "
                "서로 다른 $n$ 개를 일렬로 나열하는 방법의 수는 $n! = n \\times (n-1) \\times \\cdots \\times 1$ 이며, "
                "이는 공통수학1 순열과 조합의 기초가 됩니다."
            ),
            "questions": [
                {"text": "티셔츠 4벌과 바지 3벌이 있을 때, 티셔츠와 바지를 하나씩 짝지어 입는 방법의 수를 구하시오.", "answer": "12"},
                {"text": "서로 다른 두 개의 주사위를 던질 때, 두 눈의 수의 합이 4 또는 5가 되는 경우의 수를 구하시오.", "answer": "7 (합이 4: 3가지, 합이 5: 4가지)"},
                {"text": "4명의 학생을 일렬로 세우는 방법의 수를 구하시오.", "answer": r"24 $(4! = 24)$"},
                {"text": "5명의 학생 중에서 대표 1명과 부대표 1명을 뽑는 방법의 수를 구하시오.", "answer": r"20 $(5 \times 4)$"},
                {"text": "집에서 학교까지 버스 노선 3개와 지하철 노선 2개가 있을 때, 이 중 하나를 택하여 학교에 가는 방법의 수를 구하시오.", "answer": "5"},
            ],
        },
        "matrix": {
            "title": "[공통수학1] 행렬 - 행렬과 연립방정식",
            "concept": (
                "행렬의 정의(행과 열): 수 또는 문자를 직사각형 모양으로 배열하여 괄호로 묶은 것을 행렬이라 하고, "
                "가로줄을 행(row), 세로줄을 열(column)이라 합니다. $m$개의 행과 $n$개의 열로 이루어진 행렬을 "
                "$m \\times n$ 행렬이라 하며, $i$행 $j$열의 성분을 $a_{ij}$로 나타냅니다.\n\n"
                "연립일차방정식의 행렬 표현: 연립방정식 $\\begin{cases} ax + by = p \\\\ cx + dy = q \\end{cases}$ 는 "
                "계수행렬을 이용하여 $\\begin{bmatrix} a & b \\\\ c & d \\end{bmatrix}"
                "\\begin{bmatrix} x \\\\ y \\end{bmatrix} = \\begin{bmatrix} p \\\\ q \\end{bmatrix}$ 로 나타낼 수 있습니다. "
                "중학교에서 배운 연립방정식이 공통수학1 행렬 단원과 직접 연결됩니다."
            ),
            "questions": [
                {
                    "text": r"두 행렬 $A = \begin{bmatrix} 2 & -1 \\ 3 & 0 \end{bmatrix}$, $B = \begin{bmatrix} 1 & 4 \\ -2 & 5 \end{bmatrix}$ 에 대하여 $A + B$ 를 구하시오.",
                    "answer": r"$\begin{bmatrix} 3 & 3 \\ 1 & 5 \end{bmatrix}$",
                },
                {
                    "text": r"행렬 $A = \begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}$ 의 성분 $a_{21}$ 을 구하시오.",
                    "answer": "3",
                },
                {
                    "text": r"연립방정식 $\begin{cases} 3x + 2y = 7 \\ x - y = 4 \end{cases}$ 의 행렬 표현을 쓰시오.",
                    "answer": r"$\begin{bmatrix} 3 & 2 \\ 1 & -1 \end{bmatrix}\begin{bmatrix} x \\ y \end{bmatrix} = \begin{bmatrix} 7 \\ 4 \end{bmatrix}$",
                },
                {
                    "text": r"두 행렬 $A = \begin{bmatrix} x & 3 \\ 1 & 4 \end{bmatrix}$, $B = \begin{bmatrix} 2 & 3 \\ 1 & y \end{bmatrix}$ 가 서로 같을 때, $x + y$ 의 값을 구하시오.",
                    "answer": "6",
                },
                {
                    "text": r"행렬 $A = \begin{bmatrix} 1 & 3 \\ 0 & 2 \end{bmatrix}$ 일 때, 행렬 $3A$ 의 모든 성분의 합을 구하시오.",
                    "answer": "18",
                },
            ],
        },
    },
    2: {
        "coordinate": {
            "title": "[공통수학2] 도형의 방정식 - 평면좌표와 해석기하",
            "concept": (
                "논증기하에서 해석기하로의 전환: 중학교에서는 도형의 성질을 그림과 논리로 증명(논증기하)했다면, "
                "공통수학2에서는 좌표평면 위에 도형을 놓고 식으로 다루는 해석기하를 배웁니다.\n\n"
                "두 점 사이의 거리 공식: 피타고라스 정리를 좌표평면에 적용하면, 두 점 $A(x_1,\\ y_1)$, $B(x_2,\\ y_2)$ "
                "사이의 거리는 $\\overline{AB} = \\sqrt{(x_2-x_1)^2 + (y_2-y_1)^2}$ 으로 유도됩니다. "
                "중점의 좌표는 $\\left( \\dfrac{x_1+x_2}{2},\\ \\dfrac{y_1+y_2}{2} \\right)$ 입니다."
            ),
            "questions": [
                {"text": r"좌표평면 위의 두 점 $A(1,\ 2)$ 와 $B(4,\ 6)$ 사이의 거리를 구하시오.", "answer": "5"},
                {"text": r"원점 $O(0,\ 0)$ 과 점 $P(a,\ 4)$ 사이의 거리가 $5$ 일 때, 양수 $a$ 의 값을 구하시오.", "answer": "3"},
                {"text": r"두 점 $A(-1,\ 3)$ 과 $B(5,\ 3)$ 의 중점의 좌표를 구하시오.", "answer": r"$(2,\ 3)$"},
                {"text": r"세 점 $A(0,\ 0)$, $B(4,\ 0)$, $C(0,\ 3)$ 으로 이루어진 삼각형의 둘레를 구하시오.", "answer": "12"},
                {"text": r"점 $A(2,\ 5)$ 를 $x$축에 대하여 대칭이동한 점의 좌표를 구하시오.", "answer": r"$(2,\ -5)$"},
            ],
        },
        "line": {
            "title": "[공통수학2] 도형의 방정식 - 직선의 방정식",
            "concept": (
                "직선의 기울기: 두 점 $(x_1,\\ y_1)$, $(x_2,\\ y_2)$ 를 지나는 직선의 기울기는 "
                "$\\dfrac{y_2 - y_1}{x_2 - x_1}$ 입니다. 중학교 일차함수 $y = ax + b$ 의 $a$(기울기), "
                "$b$($y$절편) 개념이 공통수학2 직선의 방정식으로 확장됩니다.\n\n"
                "두 직선의 위치 관계: 두 직선이 평행하면 기울기가 같고, 수직이면 기울기의 곱이 $-1$ 입니다. "
                "기울기 $m$, 점 $(x_1,\\ y_1)$ 을 지나는 직선의 방정식은 $y - y_1 = m(x - x_1)$ 로 구합니다."
            ),
            "questions": [
                {"text": r"두 점 $(1,\ 2)$, $(3,\ 8)$ 을 지나는 직선의 기울기를 구하시오.", "answer": "3"},
                {"text": r"기울기가 $2$ 이고 점 $(1,\ 3)$ 을 지나는 직선의 $y$절편을 구하시오.", "answer": r"1 $(y = 2x + 1)$"},
                {"text": r"직선 $y = -x + 4$ 와 $x$축의 교점의 좌표를 구하시오.", "answer": r"$(4,\ 0)$"},
                {"text": r"직선 $y = 3x + 2$ 에 평행하고 점 $(0,\ -1)$ 을 지나는 직선의 방정식을 구하시오.", "answer": r"$y = 3x - 1$"},
                {"text": r"두 직선 $y = 2x + 1$ 과 $y = ax - 3$ 이 서로 수직일 때, 상수 $a$ 의 값을 구하시오.", "answer": r"$a = -\dfrac{1}{2}$"},
            ],
        },
        "circle": {
            "title": "[공통수학2] 도형의 방정식 - 원의 방정식",
            "concept": (
                "원의 방정식: 원은 한 점(중심)에서 거리가 일정한 점들의 자취입니다. 중심이 $(a,\\ b)$ 이고 "
                "반지름이 $r$ 인 원의 방정식은 $(x-a)^2 + (y-b)^2 = r^2$ 이며, 이는 두 점 사이의 거리 공식에서 유도됩니다.\n\n"
                "중학교 원의 성질과의 연결: 원주각은 같은 호에 대한 중심각의 절반이고, 접선은 접점을 지나는 반지름과 "
                "수직이므로 접선의 길이는 피타고라스 정리로 구합니다. 이 성질들이 공통수학2에서 원과 직선의 "
                "위치 관계를 다룰 때 그대로 활용됩니다."
            ),
            "questions": [
                {"text": r"중심이 원점이고 반지름의 길이가 $5$ 인 원의 방정식을 쓰시오.", "answer": r"$x^2 + y^2 = 25$"},
                {"text": r"원 $(x-1)^2 + (y+2)^2 = 9$ 의 중심의 좌표와 반지름의 길이를 구하시오.", "answer": r"중심 $(1,\ -2)$, 반지름 $3$"},
                {"text": r"반지름의 길이가 $6$ 인 원의 중심에서 거리가 $10$ 인 점에서 이 원에 그은 접선의 길이를 구하시오.", "answer": "8"},
                {"text": r"한 호에 대한 중심각의 크기가 $120°$ 일 때, 같은 호에 대한 원주각의 크기를 구하시오.", "answer": r"$60°$"},
                {"text": r"점 $(3,\ 4)$ 는 원 $x^2 + y^2 = 25$ 위의 점인지 판별하시오.", "answer": r"원 위의 점이다 $(3^2 + 4^2 = 25)$"},
            ],
        },
        "function_graph": {
            "title": "[공통수학2] 함수와 그래프",
            "concept": (
                "함수의 뜻: $x$ 의 값 하나에 $y$ 의 값이 오직 하나씩 대응할 때 $y$ 를 $x$ 의 함수라 하고 "
                "$y = f(x)$ 로 나타냅니다. $f(a)$ 는 $x = a$ 일 때의 함숫값입니다.\n\n"
                "정비례와 반비례의 확장: 중학교의 정비례 $y = ax$, 반비례 $y = \\dfrac{a}{x}$ 그래프는 "
                "공통수학2의 함수와 그래프, 특히 유리함수 $y = \\dfrac{k}{x-p} + q$ 학습의 바탕이 됩니다. "
                "함수의 개념(정의역, 공역, 치역, 대응)을 정확히 이해해야 합성함수·역함수로 나아갈 수 있습니다."
            ),
            "questions": [
                {"text": r"함수 $f(x) = 3x + 2$ 에 대하여 $f(-1)$ 의 값을 구하시오.", "answer": r"$-1$"},
                {"text": r"반비례 관계 $y = \dfrac{8}{x}$ 에서 $x = 2$ 일 때 $y$ 의 값을 구하시오.", "answer": "4"},
                {"text": r"함수 $f(x) = x^2 - 1$ 에 대하여 $f(2) + f(0)$ 의 값을 구하시오.", "answer": "2"},
                {"text": r"$y$ 가 $x$ 에 반비례하고 $x = 4$ 일 때 $y = 3$ 이다. $x$ 와 $y$ 사이의 관계식을 구하시오.", "answer": r"$y = \dfrac{12}{x}$"},
                {"text": r"함수 $f(x) = 2x - 3$ 에 대하여 $f(a) = 7$ 일 때, $a$ 의 값을 구하시오.", "answer": "5"},
            ],
        },
    },
}


# ═══════════════════ 학습지 제작용 추가 예제 (단원별 3문항) ═══════════════════
# REMEDIAL_POOL의 기본 문항(단원별 5개)에 더해 교사가 학습지를 자유롭게
# 구성할 수 있도록 단원별 심화 예제를 추가로 제공합니다.
WORKSHEET_EXTRA = {
    1: {
        "polynomial": [
            {"text": r"$(2x+1)(x-4)$ 를 전개하시오.", "answer": r"$2x^2 - 7x - 4$"},
            {"text": r"$x^2 + ax + 16$ 이 완전제곱식이 되도록 하는 양수 $a$ 의 값을 구하시오.", "answer": "8"},
            {"text": r"$x + y = 4$, $xy = 2$ 일 때, $\dfrac{1}{x} + \dfrac{1}{y}$ 의 값을 구하시오.", "answer": "2"},
        ],
        "quadratic": [
            {"text": r"이차방정식 $x^2 - 2x - 8 = 0$ 의 두 근을 구하시오.", "answer": r"$x = 4$ 또는 $x = -2$"},
            {"text": r"이차함수 $y = -x^2 + 6x - 5$ 의 최댓값을 구하시오.", "answer": "4"},
            {"text": r"이차방정식 $x^2 + 4x + k = 0$ 이 중근을 가질 때, 상수 $k$ 의 값을 구하시오.", "answer": "4"},
        ],
        "cases": [
            {"text": r"서로 다른 두 개의 주사위를 동시에 던질 때, 나오는 눈의 합이 $5$ 가 되는 경우의 수를 구하시오.", "answer": "4"},
            {"text": r"$5$ 명의 학생 중에서 대표 $1$ 명과 부대표 $1$ 명을 뽑는 경우의 수를 구하시오.", "answer": "20"},
            {"text": r"$A$, $B$, $C$ 세 사람을 한 줄로 세우는 경우의 수를 구하시오.", "answer": "6"},
        ],
        "matrix": [
            {"text": r"두 행렬 $A = \begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}$, $B = \begin{bmatrix} 0 & 1 \\ 1 & 0 \end{bmatrix}$ 에 대하여 $A - 2B$ 를 구하시오.", "answer": r"$\begin{bmatrix} 1 & 0 \\ 1 & 4 \end{bmatrix}$"},
            {"text": r"$2 \times 3$ 행렬의 성분의 개수를 구하시오.", "answer": "6"},
            {"text": r"$\begin{bmatrix} x+y \\ x-y \end{bmatrix} = \begin{bmatrix} 5 \\ 1 \end{bmatrix}$ 일 때, $x$, $y$ 의 값을 구하시오.", "answer": r"$x = 3$, $y = 2$"},
        ],
    },
    2: {
        "coordinate": [
            {"text": r"두 점 $A(-2,\ 1)$, $B(1,\ 5)$ 사이의 거리를 구하시오.", "answer": "5"},
            {"text": r"두 점 $A(1,\ 1)$, $B(5,\ 4)$ 의 중점의 좌표를 구하시오.", "answer": r"$\left(3,\ \dfrac{5}{2}\right)$"},
            {"text": r"세 점 $A(0,\ 0)$, $B(6,\ 0)$, $C(3,\ 4)$ 를 꼭짓점으로 하는 삼각형이 어떤 삼각형인지 판별하시오.", "answer": r"$\overline{AC} = \overline{BC} = 5$ 인 이등변삼각형"},
        ],
        "line": [
            {"text": r"두 점 $(2,\ 1)$, $(4,\ 7)$ 을 지나는 직선의 방정식을 구하시오.", "answer": r"$y = 3x - 5$"},
            {"text": r"직선 $2x + y - 6 = 0$ 의 기울기와 $y$절편을 구하시오.", "answer": r"기울기 $-2$, $y$절편 $6$"},
            {"text": r"점 $(1,\ 2)$ 를 지나고 직선 $y = -\dfrac{1}{3}x + 1$ 에 수직인 직선의 방정식을 구하시오.", "answer": r"$y = 3x - 1$"},
        ],
        "circle": [
            {"text": r"중심이 $(2,\ -1)$ 이고 반지름의 길이가 $4$ 인 원의 방정식을 구하시오.", "answer": r"$(x-2)^2 + (y+1)^2 = 16$"},
            {"text": r"원 $x^2 + y^2 = 8$ 과 직선 $y = x$ 의 교점의 좌표를 모두 구하시오.", "answer": r"$(2,\ 2)$, $(-2,\ -2)$"},
            {"text": r"두 점 $(1,\ 0)$, $(5,\ 0)$ 을 지름의 양 끝 점으로 하는 원의 방정식을 구하시오.", "answer": r"$(x-3)^2 + y^2 = 4$"},
        ],
        "function_graph": [
            {"text": r"함수 $f(x) = -2x + 5$ 에 대하여 $f(3)$ 의 값을 구하시오.", "answer": r"$-1$"},
            {"text": r"함수 $y = \dfrac{6}{x}$ 의 그래프가 점 $(a,\ 2)$ 를 지날 때, $a$ 의 값을 구하시오.", "answer": "3"},
            {"text": r"함수 $f(x) = x^2 + 2x$ 에 대하여 $f(-3)$ 의 값을 구하시오.", "answer": "3"},
        ],
    },
}


def worksheet_units(semester):
    """학습지 제작용 단원 목록: 개념 + (기본 5문항 + 심화 3문항)"""
    units = []
    for cat, label in SEMESTER_CATEGORIES[semester].items():
        area = REMEDIAL_POOL[semester][cat]
        problems = []
        for i, q in enumerate(area["questions"]):
            problems.append({"id": f"{semester}-{cat}-b{i}", "level": "기본",
                             "text": q["text"], "answer": q["answer"]})
        for i, q in enumerate(WORKSHEET_EXTRA[semester].get(cat, [])):
            problems.append({"id": f"{semester}-{cat}-a{i}", "level": "심화",
                             "text": q["text"], "answer": q["answer"]})
        units.append({"category": cat, "label": label, "title": area["title"],
                      "concept": area["concept"], "problems": problems})
    return units
