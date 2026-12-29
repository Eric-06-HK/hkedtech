"""Seed data for the HK secondary mathematics knowledge graph (v3 model).

Main graph: Stage -> Strand -> LearningUnit -> LearningObjective -> KnowledgeNode
Appendix:   SchemeOfWork -> Chapter -> Section -> COVERS -> KnowledgeNode

The first section covers the units used by the product demos (congruence,
similarity, Pythagoras, trigonometry, quadratics). `seed_data_ext.py` completes
the main graph with the remaining EDB units: junior secondary 1-31, senior
compulsory 1-19, Module 1 and Module 2. The appendix contains two schools
teaching the same nodes in different forms/orders.

IDs are curriculum-independent (`kn-sss`, not `s1-ch4-sss`).
"""

from __future__ import annotations

from seed_data_ext import (
    EXTRA_EDGES,
    EXTRA_NODES,
    EXTRA_STRAND_OF_UNIT,
    EXTRA_UNITS,
    JUNIOR_SUPPLEMENT,
)


def K(
    id: str,
    labels: list[str],
    name_en: str,
    name_zh: str,
    owner_unit_id: str,
    stage: str,
    aliases: list[str] | None = None,
    summary: str = "",
) -> dict:
    """A main-graph knowledge node."""
    return {
        "id": id,
        "labels": ["KnowledgeNode", *labels],
        "name_en": name_en,
        "name_zh": name_zh,
        "ownerUnitId": owner_unit_id,
        "introducedStage": stage,
        "aliases": aliases or [],
        "summary": summary,
        "status": "active",
        "depth": 2,
    }


def O(
    id: str,
    code: str,
    statement_en: str,
    statement_zh: str,
    verb: str,
    requires: list[tuple[str, str, int]],
) -> dict:
    """A learning objective plus its REQUIRES edges (node id, role, depth)."""
    return {
        "id": id,
        "code": code,
        "statement_en": statement_en,
        "statement_zh": statement_zh,
        "verb": verb,
        "requires": requires,
    }


def U(
    id: str,
    code: str,
    name_en: str,
    name_zh: str,
    stage: str,
    sequence: int,
    objectives: list[dict],
    track: str = "compulsory",
) -> dict:
    return {
        "id": id,
        "code": code,
        "name_en": name_en,
        "name_zh": name_zh,
        "stage": stage,
        "sequence": sequence,
        "track": track,
        "objectives": objectives,
    }


# --------------------------------------------------------------------------- #
# Stages and strands
# --------------------------------------------------------------------------- #

STAGES = [
    {"id": "stage-junior", "name_en": "Junior Secondary", "name_zh": "初中", "forms": [1, 2, 3]},
    {"id": "stage-senior", "name_en": "Senior Secondary", "name_zh": "高中", "forms": [4, 5, 6]},
]

# Strands are stage-scoped even though the three strand *types* repeat. Keeping
# them separate makes Stage -> Strand -> LearningUnit unambiguous: a unit has
# exactly one stage, so traversing up from a unit reaches exactly one Stage.
STRANDS = [
    {"id": "strand-junior-na", "code": "NA", "stage": "junior",
     "name_en": "Number & Algebra", "name_zh": "數與代數"},
    {"id": "strand-junior-mss", "code": "MSS", "stage": "junior",
     "name_en": "Measures, Shape & Space", "name_zh": "度量、圖形與空間"},
    {"id": "strand-junior-dh", "code": "DH", "stage": "junior",
     "name_en": "Data Handling", "name_zh": "數據處理"},
    {"id": "strand-senior-na", "code": "NA", "stage": "senior",
     "name_en": "Number & Algebra", "name_zh": "數與代數"},
    {"id": "strand-senior-mss", "code": "MSS", "stage": "senior",
     "name_en": "Measures, Shape & Space", "name_zh": "度量、圖形與空間"},
    {"id": "strand-senior-dh", "code": "DH", "stage": "senior",
     "name_en": "Data Handling", "name_zh": "數據處理"},
]

STRAND_OF_UNIT = {}


# --------------------------------------------------------------------------- #
# Junior secondary units
# --------------------------------------------------------------------------- #

JUNIOR_NA = [
    U("lu-j-directed", "NA-J-01", "Directed Numbers", "有向數", "junior", 2, [
        O("lo-j-directed-1", "NA-J-01-01",
          "Represent directed numbers on a number line and compare them",
          "在數線上表示有向數並比較大小", "represent",
          [("kn-directed-number", "introduced", 2), ("kn-number-line", "applied", 1)]),
        O("lo-j-directed-2", "NA-J-01-02",
          "Add, subtract, multiply and divide directed numbers",
          "進行有向數的加、減、乘、除運算", "apply",
          [("kn-directed-number", "introduced", 2), ("kn-sign-rules", "introduced", 2)]),
    ]),
    U("lu-j-algebra", "NA-J-02", "Algebraic Expressions", "代數式", "junior", 7, [
        O("lo-j-algebra-1", "NA-J-02-01",
          "Translate word phrases into algebraic expressions",
          "把文字描述轉化為代數式", "translate",
          [("kn-algebraic-expression", "introduced", 2), ("kn-variable", "introduced", 1)]),
        O("lo-j-algebra-2", "NA-J-02-02",
          "Simplify algebraic expressions by collecting like terms",
          "合併同類項以化簡代數式", "simplify",
          [("kn-algebraic-expression", "applied", 2), ("kn-like-terms", "introduced", 2)]),
    ]),
    U("lu-j-linear-eq-1", "NA-J-03", "Linear Equations in One Unknown", "一元一次方程", "junior", 8, [
        O("lo-j-linear-eq-1-1", "NA-J-03-01",
          "Solve linear equations in one unknown",
          "解一元一次方程", "solve",
          [("kn-linear-equation", "introduced", 2), ("kn-equation-balance", "introduced", 2)]),
        O("lo-j-linear-eq-1-2", "NA-J-03-02",
          "Form and solve linear equations from word problems",
          "根據文字題列方程並求解", "form",
          [("kn-form-equation", "introduced", 2), ("kn-linear-equation", "applied", 2)]),
    ]),
    U("lu-j-linear-eq-2", "NA-J-04", "Linear Equations in Two Unknowns", "二元一次方程", "junior", 9, [
        O("lo-j-linear-eq-2-1", "NA-J-04-01",
          "Solve simultaneous linear equations by substitution and elimination",
          "用代入法與消元法解二元一次聯立方程", "solve",
          [("kn-simultaneous-equations", "introduced", 2),
           ("kn-substitution", "introduced", 2),
           ("kn-elimination", "introduced", 2)]),
        O("lo-j-linear-eq-2-2", "NA-J-04-02",
          "Form simultaneous equations from problems and interpret the solution",
          "根據問題列聯立方程並解釋答案", "form",
          [("kn-form-equation", "applied", 2), ("kn-simultaneous-equations", "applied", 2)]),
    ]),
    U("lu-j-indices", "NA-J-05", "Laws of Indices", "指數定律", "junior", 10, [
        O("lo-j-indices-1", "NA-J-05-01",
          "Apply the laws of indices to simplify expressions",
          "運用指數定律化簡代數式", "apply",
          [("kn-index-notation", "introduced", 2), ("kn-index-laws", "introduced", 2)]),
        O("lo-j-indices-2", "NA-J-05-02",
          "Evaluate expressions with zero and negative indices",
          "計算含零指數與負指數的式子", "evaluate",
          [("kn-zero-negative-index", "introduced", 2), ("kn-index-laws", "applied", 2)]),
    ]),
    U("lu-j-polynomials", "NA-J-06", "Polynomials", "多項式", "junior", 11, [
        O("lo-j-polynomials-1", "NA-J-06-01",
          "Perform addition, subtraction and multiplication of polynomials",
          "進行多項式的加、減、乘運算", "perform",
          [("kn-polynomial", "introduced", 2), ("kn-polynomial-ops", "introduced", 2)]),
        O("lo-j-polynomials-2", "NA-J-06-02",
          "Identify the degree and terms of a polynomial",
          "辨認多項式的次數與項", "identify",
          [("kn-degree", "introduced", 1), ("kn-polynomial", "applied", 1)]),
    ]),
    U("lu-j-factorization", "J12", "Identities and Factorisation", "恆等式與因式分解", "junior", 12, [
        O("lo-j-factorization-1", "NA-J-07-01",
          "Factorise polynomials using common factors and algebraic identities",
          "用公因式與代數恆等式作因式分解", "factorise",
          [("kn-factorization", "introduced", 2), ("kn-common-factor", "introduced", 2),
           ("kn-difference-of-squares", "introduced", 2), ("kn-perfect-square", "introduced", 2)]),
        O("lo-j-factorization-2", "NA-J-07-02",
          "Factorise quadratic expressions by the cross method",
          "用十字相乘法分解二次式", "factorise",
          [("kn-cross-method", "introduced", 2), ("kn-factorization", "applied", 2)]),
        O("lo-j-identities-1", "J12-03",
          "Use algebraic identities to expand and factorise expressions",
          "運用代數恆等式展開及因式分解", "apply",
          [("kn-identity", "introduced", 2), ("kn-perfect-square", "applied", 2),
           ("kn-difference-of-squares", "applied", 2)]),
    ]),
    U("lu-j-ratio-rate", "NA-J-08", "Rate and Ratio", "率與比", "junior", 6, [
        O("lo-j-ratio-1", "NA-J-08-01",
          "Use ratio and rate to solve problems",
          "運用比與率解決問題", "apply",
          [("kn-ratio", "introduced", 2), ("kn-rate", "introduced", 2)]),
        O("lo-j-ratio-2", "NA-J-08-02",
          "Solve problems involving direct and inverse proportion",
          "解決涉及正比與反比的問題", "solve",
          [("kn-proportion", "introduced", 2), ("kn-ratio", "applied", 2)]),
    ]),
    U("lu-j-percentages", "NA-J-09", "Percentages", "百分數", "junior", 5, [
        O("lo-j-percentages-1", "NA-J-09-01",
          "Solve problems involving percentage change, profit, loss and interest",
          "解決涉及百分變化、盈虧與利息的問題", "solve",
          [("kn-percentage", "introduced", 2), ("kn-percentage-change", "introduced", 2)]),
    ]),
    U("lu-j-inequalities", "NA-J-10", "Linear Inequalities in One Unknown", "一元一次不等式", "junior", 14, [
        O("lo-j-inequalities-1", "NA-J-10-01",
          "Solve linear inequalities and represent the solution on a number line",
          "解一元一次不等式並在數線上表示解", "solve",
          [("kn-inequality", "introduced", 2), ("kn-inequality-rules", "introduced", 2),
           ("kn-number-line", "applied", 1)]),
    ]),
]

JUNIOR_MSS = [
    U("lu-j-angles-lines", "MSS-J-01", "Angles Related to Lines", "與直線有關的角", "junior", 19, [
        O("lo-j-angles-1", "MSS-J-01-01",
          "Use angles at a point, angles on a straight line and vertically opposite angles",
          "運用同頂角、直線上的鄰角與對頂角", "apply",
          [("kn-angle-at-point", "introduced", 1), ("kn-angle-straight", "introduced", 1),
           ("kn-vertically-opposite", "introduced", 1)]),
        O("lo-j-angles-2", "MSS-J-01-02",
          "Use corresponding and alternate angles with parallel lines",
          "運用平行線的同位角與內錯角", "apply",
          [("kn-parallel-lines", "introduced", 2), ("kn-corresponding-angles", "introduced", 2),
           ("kn-alternate-angles", "introduced", 2)]),
    ]),
    U("lu-j-triangles-polygons", "MSS-J-02", "Triangles and Polygons", "三角形與多邊形", "junior", 20, [
        O("lo-j-triangles-1", "MSS-J-02-01",
          "Apply the angle sum of a triangle and the exterior angle theorem",
          "運用三角形內角和與外角定理", "apply",
          [("kn-angle-sum-triangle", "introduced", 2), ("kn-exterior-angle", "introduced", 2)]),
        O("lo-j-triangles-2", "MSS-J-02-02",
          "Apply the angle sum of polygons and properties of regular polygons",
          "運用多邊形內角和與正多邊形的性質", "apply",
          [("kn-polygon-angle-sum", "introduced", 2), ("kn-regular-polygon", "introduced", 2)]),
    ]),
    U("lu-j-congruence", "MSS-J-03", "Congruent Triangles", "全等三角形", "junior", 21, [
        O("lo-j-congruence-1", "MSS-J-03-01",
          "Identify congruent triangles and their corresponding parts",
          "辨認全等三角形及其對應部分", "identify",
          [("kn-triangle-congruence", "introduced", 2), ("kn-corresponding-parts", "introduced", 2)]),
        O("lo-j-congruence-2", "MSS-J-03-02",
          "Apply SSS, SAS, ASA, AAS and RHS to prove two triangles congruent",
          "運用邊邊邊、邊角邊、角邊角、角角邊及斜邊直角邊證明三角形全等", "apply",
          [("kn-congruence-criteria", "introduced", 2), ("kn-sss", "introduced", 2),
           ("kn-sas", "introduced", 2), ("kn-asa", "introduced", 2),
           ("kn-aas", "introduced", 2), ("kn-rhs", "introduced", 2)]),
        O("lo-j-congruence-3", "MSS-J-03-03",
          "Write a congruence proof with correct reasons",
          "寫出附有正確理由的全等證明", "prove",
          [("kn-congruence-proof", "introduced", 3), ("kn-congruence-criteria", "applied", 3)]),
    ]),
    U("lu-j-similarity", "MSS-J-04", "Similar Triangles", "相似三角形", "junior", 22, [
        O("lo-j-similarity-1", "MSS-J-04-01",
          "Identify similar triangles and use the scale factor",
          "辨認相似三角形並運用縮放比例", "apply",
          [("kn-similar-triangles", "introduced", 2), ("kn-scale-factor", "introduced", 2)]),
        O("lo-j-similarity-2", "MSS-J-04-02",
          "Apply the AAA, SAS and SSS similarity criteria",
          "運用角角角、邊角邊及邊邊邊相似判定條件", "apply",
          [("kn-similarity-criteria", "introduced", 2), ("kn-aaa-sim", "introduced", 2),
           ("kn-sas-sim", "introduced", 2), ("kn-sss-sim", "introduced", 2)]),
        O("lo-j-similarity-3", "MSS-J-04-03",
          "Write a similarity proof with correct reasons",
          "寫出附有正確理由的相似證明", "prove",
          [("kn-similarity-proof", "introduced", 3), ("kn-similarity-criteria", "applied", 3)]),
    ]),
    U("lu-j-pythagoras", "MSS-J-05", "Pythagoras' Theorem", "畢氏定理", "junior", 25, [
        O("lo-j-pythagoras-1", "MSS-J-05-01",
          "Apply Pythagoras' theorem and its converse",
          "運用畢氏定理及其逆定理", "apply",
          [("kn-pythagoras", "introduced", 2), ("kn-pythagoras-converse", "introduced", 2),
           ("kn-square-root", "applied", 1)]),
        O("lo-j-pythagoras-2", "MSS-J-05-02",
          "Solve 3-D problems using Pythagoras' theorem",
          "運用畢氏定理解決三維問題", "solve",
          [("kn-pythagoras-3d", "introduced", 3), ("kn-pythagoras", "applied", 3)]),
    ]),
    U("lu-j-area-volume", "J18", "Mensuration", "度量（面積與體積）", "junior", 18, [
        O("lo-j-area-1", "MSS-J-06-01",
          "Find areas of triangles, parallelograms and trapeziums",
          "求三角形、平行四邊形與梯形的面積", "calculate",
          [("kn-area-formulas", "introduced", 2)]),
        O("lo-j-area-2", "MSS-J-06-02",
          "Find volumes and surface areas of prisms and cylinders",
          "求柱體與圓柱的體積及表面積", "calculate",
          [("kn-volume-prism", "introduced", 2), ("kn-surface-area", "introduced", 2),
           ("kn-unit-conversion", "applied", 1)]),
    ]),
    U("lu-j-trig-ratios", "MSS-J-07", "Trigonometric Ratios", "三角比", "junior", 27, [
        O("lo-j-trig-1", "MSS-J-07-01",
          "Define and use the sine, cosine and tangent ratios",
          "定義並運用正弦、餘弦與正切比", "apply",
          [("kn-trig-ratios", "introduced", 2), ("kn-sin-cos-tan", "introduced", 2)]),
        O("lo-j-trig-2", "MSS-J-07-02",
          "Solve right-angled triangles and real-life problems",
          "解直角三角形並解決實際問題", "solve",
          [("kn-trig-applications", "introduced", 2), ("kn-special-angles", "introduced", 2),
           ("kn-pythagoras", "assumed", 2)]),
    ]),
]

JUNIOR_DH = [
    U("lu-j-stat-charts", "J29", "Presentation of Data", "數據的展示", "junior", 29, [
        O("lo-j-charts-1", "DH-J-01-01",
          "Construct and interpret bar charts, pie charts and line graphs",
          "製作並詮釋棒形圖、圓形圖與折線圖", "interpret",
          [("kn-bar-chart", "introduced", 1), ("kn-pie-chart", "introduced", 1),
           ("kn-line-graph", "introduced", 1), ("kn-data-interpretation", "introduced", 2)]),
        O("lo-j-charts-2", "DH-J-01-02",
          "Recognise misleading graphs and explain why they mislead",
          "辨認誤導圖表並解釋原因", "evaluate",
          [("kn-misleading-graph", "introduced", 2), ("kn-data-interpretation", "applied", 3)]),
    ]),
    U("lu-j-central-tendency", "DH-J-02", "Measures of Central Tendency", "集中趨勢的度量", "junior", 30, [
        O("lo-j-central-1", "DH-J-02-01",
          "Find the mean, median and mode from data and frequency tables",
          "從數據與頻數表求平均數、中位數與眾數", "calculate",
          [("kn-mean-median-mode", "introduced", 2), ("kn-frequency-table", "introduced", 2)]),
        O("lo-j-central-2", "DH-J-02-02",
          "Choose an appropriate measure of central tendency",
          "選擇合適的集中趨勢度量", "choose",
          [("kn-mean-median-mode", "applied", 3), ("kn-outlier", "introduced", 2)]),
    ]),
    U("lu-j-probability", "DH-J-03", "Probability", "概率", "junior", 31, [
        O("lo-j-probability-1", "DH-J-03-01",
          "Use sample space to find the probability of simple events",
          "運用樣本空間求簡單事件的概率", "calculate",
          [("kn-probability", "introduced", 2), ("kn-sample-space", "introduced", 2)]),
        O("lo-j-probability-2", "DH-J-03-02",
          "Apply the addition and multiplication rules of probability",
          "運用概率的加法定律與乘法定律", "apply",
          [("kn-probability-rules", "introduced", 3), ("kn-probability", "applied", 2)]),
    ]),
]


# --------------------------------------------------------------------------- #
# Senior secondary units
# --------------------------------------------------------------------------- #

SENIOR_NA = [
    U("lu-s-quadratic-equations", "NA-S-01", "Quadratic Equations", "二次方程", "senior", 1, [
        O("lo-s-quadratic-1", "NA-S-01-01",
          "Solve quadratic equations by factorisation, completing the square and the quadratic formula",
          "用因式分解、配方法與二次公式解二次方程", "solve",
          [("kn-quadratic-equation", "introduced", 3), ("kn-factorization", "assumed", 2),
           ("kn-completing-square", "introduced", 3), ("kn-quadratic-formula", "introduced", 3)]),
        O("lo-s-quadratic-2", "NA-S-01-02",
          "Use the discriminant to determine the nature of roots",
          "運用判別式判斷根的性質", "apply",
          [("kn-discriminant", "introduced", 3), ("kn-quadratic-formula", "applied", 3)]),
        O("lo-s-quadratic-3", "NA-S-01-03",
          "Use the sum and product of roots and extend the number system to complex numbers",
          "運用兩根之和與積，並把數系延伸至複數", "apply",
          [("kn-sum-product-roots", "introduced", 3), ("kn-complex-number", "introduced", 3)]),
    ]),
    U("lu-s-functions", "NA-S-02", "Functions", "函數", "senior", 2, [
        O("lo-s-functions-1", "NA-S-02-01",
          "Understand the concept of a function, its domain and range",
          "理解函數的概念、定義域與值域", "understand",
          [("kn-function", "introduced", 3), ("kn-domain-range", "introduced", 3)]),
        O("lo-s-functions-2", "NA-S-02-02",
          "Sketch and interpret graphs of functions",
          "繪畫並詮釋函數圖像", "sketch",
          [("kn-graph-of-function", "introduced", 3), ("kn-transformation", "introduced", 2)]),
    ]),
    U("lu-s-exponential-log", "NA-S-03", "Exponential and Logarithmic Functions", "指數與對數函數", "senior", 3, [
        O("lo-s-exp-log-1", "NA-S-03-01",
          "Apply the laws of indices and logarithms",
          "運用指數定律與對數定律", "apply",
          [("kn-exponential-function", "introduced", 3), ("kn-logarithm", "introduced", 3),
           ("kn-log-laws", "introduced", 3)]),
        O("lo-s-exp-log-2", "NA-S-03-02",
          "Solve exponential and logarithmic equations",
          "解指數方程與對數方程", "solve",
          [("kn-exponential-equation", "introduced", 3), ("kn-log-laws", "applied", 3)]),
        O("lo-s-exp-log-3", "NA-S-03-03",
          "Understand rational indices, the number e and exponential growth",
          "理解有理指數、常數 e 與指數增長", "understand",
          [("kn-rational-index", "introduced", 3), ("kn-e", "introduced", 3),
           ("kn-exponential-function", "applied", 3)]),
    ]),
    U("lu-s-sequences", "NA-S-04", "Sequences", "數列", "senior", 7, [
        O("lo-s-sequences-1", "NA-S-04-01",
          "Find terms and sums of arithmetic and geometric sequences",
          "求等差數列與等比數列的通項與和", "calculate",
          [("kn-sequence", "introduced", 2), ("kn-arithmetic-sequence", "introduced", 3),
           ("kn-geometric-sequence", "introduced", 3), ("kn-sequence-formulas", "introduced", 3)]),
    ]),
    U("lu-s-permutation-combination", "NA-S-05", "Permutations and Combinations", "排列與組合", "senior", 15, [
        O("lo-s-counting-1", "NA-S-05-01",
          "Apply permutations and combinations to counting problems",
          "運用排列與組合解決計數問題", "apply",
          [("kn-counting", "introduced", 2), ("kn-permutation", "introduced", 3),
           ("kn-combination", "introduced", 3), ("kn-factorial", "introduced", 2)]),
        O("lo-s-counting-2", "NA-S-05-02",
          "Decide whether order matters in a counting problem",
          "判斷計數問題中次序是否重要", "decide",
          [("kn-permutation", "applied", 3), ("kn-combination", "applied", 3)]),
    ]),
]

SENIOR_MSS = [
    U("lu-s-straight-lines", "MSS-S-01", "Equations of Straight Lines", "直線方程", "senior", 10, [
        O("lo-s-lines-1", "MSS-S-01-01",
          "Find the slope and equation of a straight line",
          "求直線的斜率與方程", "calculate",
          [("kn-straight-line", "introduced", 3), ("kn-slope", "introduced", 3),
           ("kn-point-slope-form", "introduced", 3)]),
        O("lo-s-lines-2", "MSS-S-01-02",
          "Determine whether two lines are parallel or perpendicular",
          "判斷兩直線是否平行或垂直", "determine",
          [("kn-parallel-perpendicular", "introduced", 3), ("kn-slope", "applied", 3)]),
    ]),
    U("lu-s-circles", "S11", "Basic Properties of Circles", "圓的基本性質", "senior", 11, [
        O("lo-s-circles-1", "MSS-S-02-01",
          "Apply circle properties and theorems to solve problems",
          "運用圓形性質與定理解決問題", "apply",
          [("kn-circle-properties", "introduced", 3), ("kn-circle-theorems", "introduced", 3)]),
    ]),
    U("lu-s-trig-identities", "MSS-S-03", "Trigonometric Identities and Equations", "三角恆等式與方程", "senior", 14, [
        O("lo-s-trig-1", "MSS-S-03-01",
          "Use trigonometric identities to simplify expressions",
          "運用三角恆等式化簡式子", "apply",
          [("kn-trig-identities", "introduced", 3), ("kn-trig-ratios", "assumed", 2)]),
        O("lo-s-trig-2", "MSS-S-03-02",
          "Solve trigonometric equations",
          "解三角方程", "solve",
          [("kn-trig-equations", "introduced", 3), ("kn-unit-circle", "introduced", 3)]),
    ]),
]

SENIOR_DH = [
    U("lu-s-dispersion", "DH-S-01", "Measures of Dispersion", "離差的度量", "senior", 17, [
        O("lo-s-dispersion-1", "DH-S-01-01",
          "Find the range, interquartile range and standard deviation",
          "求全距、四分位距與標準差", "calculate",
          [("kn-dispersion", "introduced", 3), ("kn-quartile", "introduced", 3),
           ("kn-standard-deviation", "introduced", 3)]),
        O("lo-s-dispersion-2", "DH-S-01-02",
          "Interpret and compare data using box plots",
          "運用箱形圖詮釋與比較數據", "interpret",
          [("kn-box-plot", "introduced", 3), ("kn-dispersion", "applied", 3)]),
    ]),
    U("lu-s-probability", "DH-S-02", "Further Probability", "進階概率", "senior", 16, [
        O("lo-s-probability-1", "DH-S-02-01",
          "Use conditional probability and independent events",
          "運用條件概率與獨立事件", "apply",
          [("kn-conditional-probability", "introduced", 3), ("kn-independence", "introduced", 3),
           ("kn-tree-diagram", "applied", 2)]),
    ]),
]


UNITS = (JUNIOR_NA + JUNIOR_MSS + JUNIOR_DH
         + SENIOR_NA + SENIOR_MSS + SENIOR_DH + EXTRA_UNITS)

for _u in UNITS:
    if _u["id"] == "lu-j-stat-charts":
        _u["objectives"].extend(JUNIOR_SUPPLEMENT)

for _u in UNITS:
    if "strand" in _u:
        _code = _u["strand"]
    elif _u["id"].startswith(("lu-j-directed", "lu-j-algebra", "lu-j-linear", "lu-j-indices",
                            "lu-j-polynomials", "lu-j-factorization", "lu-j-ratio",
                            "lu-j-percentages", "lu-j-inequalities",
                            "lu-s-quadratic", "lu-s-functions", "lu-s-exponential",
                            "lu-s-sequences", "lu-s-permutation")):
        _code = "na"
    elif _u["id"].startswith(("lu-j-angles", "lu-j-triangles", "lu-j-congruence",
                              "lu-j-similarity", "lu-j-pythagoras", "lu-j-area",
                              "lu-j-trig", "lu-s-straight", "lu-s-circles",
                              "lu-s-trig")):
        _code = "mss"
    else:
        _code = "dh"
    STRAND_OF_UNIT[_u["id"]] = f"strand-{_u['stage']}-{_code}"

STRAND_OF_UNIT.update(EXTRA_STRAND_OF_UNIT)


# --------------------------------------------------------------------------- #
# Knowledge nodes (main graph)
# --------------------------------------------------------------------------- #

KNOWLEDGE_NODES = [
    # Number & Algebra — junior
    K("kn-directed-number", ["Concept"], "Directed Numbers", "有向數", "lu-j-directed", "junior",
      ["integers", "negative numbers"], "Numbers with direction; includes negative numbers."),
    K("kn-number-line", ["Representation"], "Number Line", "數線", "lu-j-directed", "junior",
      ["number axis"], "A line on which numbers are placed in order."),
    K("kn-sign-rules", ["Skill"], "Sign Rules", "正負號法則", "lu-j-directed", "junior",
      ["rules of signs"], "Procedures for multiplying and dividing signed numbers."),
    K("kn-algebraic-expression", ["Concept"], "Algebraic Expression", "代數式", "lu-j-algebra", "junior",
      ["expression"], "A combination of variables, numbers and operations."),
    K("kn-like-terms", ["Skill"], "Collecting Like Terms", "合併同類項", "lu-j-algebra", "junior",
      ["combine like terms"], "Simplifying an expression by adding terms with the same variable part."),
    K("kn-variable", ["Concept"], "Variable", "變數", "lu-j-algebra", "junior",
      ["unknown"], "A symbol representing a number."),
    K("kn-linear-equation", ["Concept"], "Linear Equation in One Unknown", "一元一次方程", "lu-j-linear-eq-1", "junior",
      ["simple equation"], "An equation of degree one with one variable."),
    K("kn-equation-balance", ["Method"], "Balance Method", "天平法", "lu-j-linear-eq-1", "junior",
      ["balancing"], "Solve an equation by doing the same operation to both sides."),
    K("kn-form-equation", ["Skill"], "Forming Equations", "列方程", "lu-j-linear-eq-1", "junior",
      ["modelling with equations"], "Translate a word problem into an equation."),
    K("kn-simultaneous-equations", ["Concept"], "Simultaneous Linear Equations", "二元一次聯立方程", "lu-j-linear-eq-2", "junior",
      ["system of equations"], "Two linear equations in two unknowns solved together."),
    K("kn-substitution", ["Method"], "Substitution Method", "代入法", "lu-j-linear-eq-2", "junior",
      ["substitution"], "Solve simultaneous equations by substituting one equation into the other."),
    K("kn-elimination", ["Method"], "Elimination Method", "消元法", "lu-j-linear-eq-2", "junior",
      ["elimination"], "Solve simultaneous equations by eliminating one variable."),
    K("kn-index-notation", ["Concept"], "Index Notation", "指數記法", "lu-j-indices", "junior",
      ["exponent notation"], "Writing repeated multiplication as a power."),
    K("kn-index-laws", ["Formula"], "Laws of Indices", "指數定律", "lu-j-indices", "junior",
      ["index rules"], "Rules for multiplying, dividing and raising powers."),
    K("kn-zero-negative-index", ["Formula"], "Zero and Negative Indices", "零指數與負指數", "lu-j-indices", "junior",
      ["negative exponent"], "a^0 = 1 and a^-n = 1/a^n."),
    K("kn-polynomial", ["Concept"], "Polynomial", "多項式", "lu-j-polynomials", "junior",
      ["polynomials"], "A sum of terms with non-negative integer powers."),
    K("kn-polynomial-ops", ["Skill"], "Polynomial Operations", "多項式運算", "lu-j-polynomials", "junior",
      ["expand polynomials"], "Add, subtract and multiply polynomials."),
    K("kn-degree", ["Concept"], "Degree of a Polynomial", "多項式的次數", "lu-j-polynomials", "junior",
      ["order"], "The highest power of the variable in a polynomial."),
    K("kn-factorization", ["Skill"], "Factorization", "因式分解", "lu-j-factorization", "junior",
      ["factorising"], "Writing a polynomial as a product of factors."),
    K("kn-common-factor", ["Method"], "Common Factor", "公因式", "lu-j-factorization", "junior",
      ["greatest common factor"], "Take out a factor shared by every term."),
    K("kn-difference-of-squares", ["Formula"], "Difference of Squares", "平方差", "lu-j-factorization", "junior",
      ["a^2-b^2"], "a^2 - b^2 = (a+b)(a-b)."),
    K("kn-perfect-square", ["Formula"], "Perfect Square", "完全平方", "lu-j-factorization", "junior",
      ["perfect square identity"], "a^2 ± 2ab + b^2 = (a ± b)^2."),
    K("kn-cross-method", ["Method"], "Cross Method", "十字相乘法", "lu-j-factorization", "junior",
      ["cross multiplication"], "Factorise a quadratic by finding two numbers with the right sum and product."),
    K("kn-ratio", ["Concept"], "Ratio", "比", "lu-j-ratio-rate", "junior",
      ["ratios"], "A comparison of two or more quantities."),
    K("kn-rate", ["Concept"], "Rate", "率", "lu-j-ratio-rate", "junior",
      ["rates"], "A ratio comparing quantities with different units."),
    K("kn-proportion", ["Concept"], "Proportion", "比例", "lu-j-ratio-rate", "junior",
      ["direct proportion", "inverse proportion"], "An equation stating that two ratios are equal."),
    K("kn-percentage", ["Concept"], "Percentage", "百分數", "lu-j-percentages", "junior",
      ["percent"], "A fraction with denominator 100."),
    K("kn-percentage-change", ["Skill"], "Percentage Change", "百分變化", "lu-j-percentages", "junior",
      ["percentage increase", "percentage decrease"], "Change expressed as a percentage of the original value."),
    K("kn-inequality", ["Concept"], "Inequality", "不等式", "lu-j-inequalities", "junior",
      ["inequalities"], "A statement comparing expressions with <, >, ≤ or ≥."),
    K("kn-inequality-rules", ["Formula"], "Rules for Inequalities", "不等式的性質", "lu-j-inequalities", "junior",
      ["inequality properties"], "Operations that preserve or reverse an inequality."),

    # Measures, Shape & Space — junior
    K("kn-angle-at-point", ["Concept"], "Angles at a Point", "同頂角", "lu-j-angles-lines", "junior",
      ["angles round a point"], "Angles around a point sum to 360°."),
    K("kn-angle-straight", ["Concept"], "Angles on a Straight Line", "直線上的鄰角", "lu-j-angles-lines", "junior",
      ["adjacent angles on a line"], "Angles on a straight line sum to 180°."),
    K("kn-vertically-opposite", ["Concept"], "Vertically Opposite Angles", "對頂角", "lu-j-angles-lines", "junior",
      ["vertical angles"], "Opposite angles formed by two intersecting lines are equal."),
    K("kn-parallel-lines", ["Concept"], "Parallel Lines", "平行線", "lu-j-angles-lines", "junior",
      ["parallelism"], "Lines in the same plane that never meet."),
    K("kn-corresponding-angles", ["Concept"], "Corresponding Angles", "同位角", "lu-j-angles-lines", "junior",
      ["F angles"], "Angles in the same relative position at each intersection."),
    K("kn-alternate-angles", ["Concept"], "Alternate Angles", "內錯角", "lu-j-angles-lines", "junior",
      ["Z angles"], "Angles on opposite sides of a transversal between parallel lines."),
    K("kn-angle-sum-triangle", ["Theorem"], "Angle Sum of a Triangle", "三角形內角和", "lu-j-triangles-polygons", "junior",
      ["triangle angle sum"], "The interior angles of a triangle sum to 180°."),
    K("kn-exterior-angle", ["Theorem"], "Exterior Angle of a Triangle", "三角形的外角", "lu-j-triangles-polygons", "junior",
      ["exterior angle theorem"], "An exterior angle equals the sum of the two remote interior angles."),
    K("kn-polygon-angle-sum", ["Formula"], "Angle Sum of a Polygon", "多邊形內角和", "lu-j-triangles-polygons", "junior",
      ["polygon interior angles"], "The interior angles of an n-gon sum to (n-2)×180°."),
    K("kn-regular-polygon", ["Concept"], "Regular Polygon", "正多邊形", "lu-j-triangles-polygons", "junior",
      ["regular polygons"], "A polygon with equal sides and equal angles."),
    K("kn-triangle-congruence", ["Concept"], "Triangle Congruence", "三角形全等", "lu-j-congruence", "junior",
      ["congruent triangles", "congruence"], "Two triangles that are identical in shape and size."),
    K("kn-corresponding-parts", ["Concept"], "Corresponding Parts", "對應部分", "lu-j-congruence", "junior",
      ["CPCTC"], "Matching sides and angles of congruent figures."),
    K("kn-congruence-criteria", ["Concept"], "Congruence Criteria", "全等判定條件", "lu-j-congruence", "junior",
      ["congruence tests"], "The accepted tests for triangle congruence."),
    K("kn-sss", ["Criterion"], "SSS", "邊邊邊", "lu-j-congruence", "junior",
      ["side-side-side", "SSS criterion"], "Two triangles are congruent if three pairs of sides are equal."),
    K("kn-sas", ["Criterion"], "SAS", "邊角邊", "lu-j-congruence", "junior",
      ["side-angle-side", "SAS criterion"], "Two sides and the included angle are equal."),
    K("kn-asa", ["Criterion"], "ASA", "角邊角", "lu-j-congruence", "junior",
      ["angle-side-angle", "ASA criterion"], "Two angles and the included side are equal."),
    K("kn-aas", ["Criterion"], "AAS", "角角邊", "lu-j-congruence", "junior",
      ["angle-angle-side", "AAS criterion"], "Two angles and a non-included side are equal."),
    K("kn-rhs", ["Criterion"], "RHS", "斜邊直角邊", "lu-j-congruence", "junior",
      ["right-angle-hypotenuse-side", "HL"], "The hypotenuse and one leg of two right triangles are equal."),
    K("kn-congruence-proof", ["Skill"], "Congruence Proof", "全等證明", "lu-j-congruence", "junior",
      ["prove congruent triangles"], "Write a formal proof that two triangles are congruent."),
    K("kn-ssa-misconception", ["Misconception"], "SSA as a Congruence Test", "以 SSA 作全等判定", "lu-j-congruence", "junior",
      ["SSA", "ambiguous case"], "The false belief that two sides and a non-included angle determine a unique triangle."),
    K("kn-similar-triangles", ["Concept"], "Similar Triangles", "相似三角形", "lu-j-similarity", "junior",
      ["similarity"], "Triangles with equal corresponding angles and proportional sides."),
    K("kn-similarity-criteria", ["Concept"], "Similarity Criteria", "相似判定條件", "lu-j-similarity", "junior",
      ["similarity tests"], "The accepted tests for triangle similarity."),
    K("kn-scale-factor", ["Concept"], "Scale Factor", "縮放比例", "lu-j-similarity", "junior",
      ["ratio of similitude"], "The ratio of corresponding lengths in similar figures."),
    K("kn-aaa-sim", ["Criterion"], "AAA Similarity", "角角角相似", "lu-j-similarity", "junior",
      ["AA similarity", "equiangular"], "Triangles with equal corresponding angles are similar."),
    K("kn-sas-sim", ["Criterion"], "SAS Similarity", "邊角邊相似", "lu-j-similarity", "junior",
      ["SAS similarity"], "Two sides in proportion and the included angle equal."),
    K("kn-sss-sim", ["Criterion"], "SSS Similarity", "邊邊邊相似", "lu-j-similarity", "junior",
      ["SSS similarity"], "Three pairs of corresponding sides in proportion."),
    K("kn-similarity-proof", ["Skill"], "Similarity Proof", "相似證明", "lu-j-similarity", "junior",
      ["prove similar triangles"], "Write a formal proof that two triangles are similar."),
    K("kn-pythagoras", ["Theorem"], "Pythagoras' Theorem", "畢氏定理", "lu-j-pythagoras", "junior",
      ["Pythagorean theorem"], "In a right triangle, a² + b² = c²."),
    K("kn-pythagoras-converse", ["Theorem"], "Converse of Pythagoras' Theorem", "畢氏定理的逆定理", "lu-j-pythagoras", "junior",
      ["converse Pythagorean theorem"], "If a² + b² = c², the triangle is right-angled."),
    K("kn-pythagoras-3d", ["Skill"], "Pythagoras in 3-D", "三維畢氏定理應用", "lu-j-pythagoras", "junior",
      ["space diagonal"], "Apply Pythagoras' theorem in three-dimensional figures."),
    K("kn-square-root", ["Skill"], "Square Root", "平方根", "lu-j-pythagoras", "junior",
      ["radical"], "Find the side length from a squared value."),
    K("kn-area-formulas", ["Formula"], "Area Formulas", "面積公式", "lu-j-area-volume", "junior",
      ["area of triangle", "area of trapezium"], "Area formulas for triangles, parallelograms and trapeziums."),
    K("kn-volume-prism", ["Formula"], "Volume of a Prism", "柱體的體積", "lu-j-area-volume", "junior",
      ["prism volume"], "Volume = base area × height."),
    K("kn-surface-area", ["Formula"], "Surface Area", "表面積", "lu-j-area-volume", "junior",
      ["total surface area"], "The total area of all faces of a solid."),
    K("kn-unit-conversion", ["Skill"], "Unit Conversion", "單位換算", "lu-j-area-volume", "junior",
      ["metric conversion"], "Convert between units of length, area and volume."),
    K("kn-trig-ratios", ["Concept"], "Trigonometric Ratios", "三角比", "lu-j-trig-ratios", "junior",
      ["trigonometry"], "Ratios of sides in a right-angled triangle."),
    K("kn-sin-cos-tan", ["Formula"], "Sine, Cosine and Tangent", "正弦、餘弦與正切", "lu-j-trig-ratios", "junior",
      ["sin cos tan", "SOH CAH TOA"], "Definitions of the three basic trigonometric ratios."),
    K("kn-special-angles", ["Formula"], "Special Angles", "特殊角", "lu-j-trig-ratios", "junior",
      ["30 45 60 degrees"], "Exact trigonometric values for 30°, 45° and 60°."),
    K("kn-trig-applications", ["Skill"], "Applications of Trigonometry", "三角學應用", "lu-j-trig-ratios", "junior",
      ["angle of elevation", "angle of depression"], "Solve real-life problems using trigonometric ratios."),

    # Data Handling — junior
    K("kn-bar-chart", ["Representation"], "Bar Chart", "棒形圖", "lu-j-stat-charts", "junior",
      ["bar graph"], "A chart using bars to compare categories."),
    K("kn-pie-chart", ["Representation"], "Pie Chart", "圓形圖", "lu-j-stat-charts", "junior",
      ["pie graph"], "A circle divided into sectors to show proportions."),
    K("kn-line-graph", ["Representation"], "Line Graph", "折線圖", "lu-j-stat-charts", "junior",
      ["line chart"], "A graph joining data points to show change over time."),
    K("kn-misleading-graph", ["Misconception"], "Misleading Graph", "誤導圖表", "lu-j-stat-charts", "junior",
      ["truncated axis", "distorted scale"], "A graph whose scale or design exaggerates a conclusion."),
    K("kn-data-interpretation", ["Skill"], "Data Interpretation", "數據詮釋", "lu-j-stat-charts", "junior",
      ["read graphs"], "Extract and reason about information from charts."),
    K("kn-mean-median-mode", ["Concept"], "Mean, Median and Mode", "平均數、中位數與眾數", "lu-j-central-tendency", "junior",
      ["averages"], "Three measures of central tendency."),
    K("kn-frequency-table", ["Representation"], "Frequency Table", "頻數表", "lu-j-central-tendency", "junior",
      ["frequency distribution"], "A table showing how often each value occurs."),
    K("kn-outlier", ["Concept"], "Outlier", "離群值", "lu-j-central-tendency", "junior",
      ["extreme value"], "A value much smaller or larger than the rest of the data."),
    K("kn-probability", ["Concept"], "Probability", "概率", "lu-j-probability", "junior",
      ["chance"], "A measure of how likely an event is."),
    K("kn-sample-space", ["Concept"], "Sample Space", "樣本空間", "lu-j-probability", "junior",
      ["outcomes"], "The set of all possible outcomes of an experiment."),
    K("kn-probability-rules", ["Formula"], "Probability Rules", "概率法則", "lu-j-probability", "junior",
      ["addition rule", "multiplication rule"], "Rules for combining probabilities of events."),

    # Senior — Number & Algebra
    K("kn-quadratic-equation", ["Concept"], "Quadratic Equation", "二次方程", "lu-s-quadratic-equations", "senior",
      ["quadratic"], "An equation of the form ax² + bx + c = 0."),
    K("kn-quadratic-formula", ["Formula"], "Quadratic Formula", "二次公式", "lu-s-quadratic-equations", "senior",
      ["formula for roots"], "x = (-b ± √(b² - 4ac)) / 2a."),
    K("kn-completing-square", ["Method"], "Completing the Square", "配方法", "lu-s-quadratic-equations", "senior",
      ["complete the square"], "Rewrite a quadratic in vertex form."),
    K("kn-discriminant", ["Formula"], "Discriminant", "判別式", "lu-s-quadratic-equations", "senior",
      ["b²-4ac"], "The expression b² - 4ac determines the nature of the roots."),
    K("kn-function", ["Concept"], "Function", "函數", "lu-s-functions", "senior",
      ["mapping"], "A relation assigning exactly one output to each input."),
    K("kn-domain-range", ["Concept"], "Domain and Range", "定義域與值域", "lu-s-functions", "senior",
      ["domain", "range"], "The set of inputs and the set of outputs of a function."),
    K("kn-graph-of-function", ["Representation"], "Graph of a Function", "函數圖像", "lu-s-functions", "senior",
      ["curve sketching"], "The set of points (x, f(x)) in the plane."),
    K("kn-transformation", ["Concept"], "Transformation of Graphs", "圖像變換", "lu-s-functions", "senior",
      ["translation", "reflection", "dilation"], "How changing a function changes its graph."),
    K("kn-exponential-function", ["Concept"], "Exponential Function", "指數函數", "lu-s-exponential-log", "senior",
      ["exponential growth"], "A function of the form y = a^x."),
    K("kn-logarithm", ["Concept"], "Logarithm", "對數", "lu-s-exponential-log", "senior",
      ["log"], "The inverse relationship between logarithms and exponents."),
    K("kn-log-laws", ["Formula"], "Laws of Logarithms", "對數定律", "lu-s-exponential-log", "senior",
      ["log rules"], "Rules for combining and simplifying logarithms."),
    K("kn-exponential-equation", ["Skill"], "Exponential Equations", "指數方程", "lu-s-exponential-log", "senior",
      ["solve exponential equations"], "Solve equations where the unknown is in an exponent."),
    K("kn-sequence", ["Concept"], "Sequence", "數列", "lu-s-sequences", "senior",
      ["progression"], "An ordered list of numbers following a rule."),
    K("kn-arithmetic-sequence", ["Concept"], "Arithmetic Sequence", "等差數列", "lu-s-sequences", "senior",
      ["arithmetic progression"], "A sequence with a constant difference."),
    K("kn-geometric-sequence", ["Concept"], "Geometric Sequence", "等比數列", "lu-s-sequences", "senior",
      ["geometric progression"], "A sequence with a constant ratio."),
    K("kn-sequence-formulas", ["Formula"], "Sequence Formulas", "數列公式", "lu-s-sequences", "senior",
      ["nth term", "sum of sequence"], "Formulas for the nth term and sum of sequences."),
    K("kn-counting", ["Concept"], "Counting Principle", "計數原理", "lu-s-permutation-combination", "senior",
      ["counting"], "The multiplication and addition principles for counting."),
    K("kn-permutation", ["Concept"], "Permutation", "排列", "lu-s-permutation-combination", "senior",
      ["permutations"], "An arrangement where order matters."),
    K("kn-combination", ["Concept"], "Combination", "組合", "lu-s-permutation-combination", "senior",
      ["combinations"], "A selection where order does not matter."),
    K("kn-factorial", ["Formula"], "Factorial", "階乘", "lu-s-permutation-combination", "senior",
      ["n!"], "The product of all positive integers up to n."),
    K("kn-counting-misconception", ["Misconception"], "Order vs No Order Confusion", "排列與組合混淆", "lu-s-permutation-combination", "senior",
      ["permutation combination confusion"], "Using permutations when order does not matter, or vice versa."),

    # Senior — Measures, Shape & Space
    K("kn-straight-line", ["Concept"], "Straight Line", "直線", "lu-s-straight-lines", "senior",
      ["linear graph"], "A line in the coordinate plane."),
    K("kn-slope", ["Concept"], "Slope", "斜率", "lu-s-straight-lines", "senior",
      ["gradient"], "The steepness of a line."),
    K("kn-point-slope-form", ["Formula"], "Point-Slope Form", "點斜式", "lu-s-straight-lines", "senior",
      ["y - y1 = m(x - x1)"], "The equation of a line through a point with a given slope."),
    K("kn-parallel-perpendicular", ["Concept"], "Parallel and Perpendicular Lines", "平行線與垂直線", "lu-s-straight-lines", "senior",
      ["parallel lines", "perpendicular lines"], "Relationships between the slopes of two lines."),
    K("kn-circle-properties", ["Concept"], "Circle Properties", "圓形性質", "lu-s-circles", "senior",
      ["circle geometry"], "Properties of chords, tangents and angles in a circle."),
    K("kn-circle-theorems", ["Theorem"], "Circle Theorems", "圓形定理", "lu-s-circles", "senior",
      ["angle in semicircle", "tangent-chord"], "Theorems relating angles, chords and tangents in a circle."),
    K("kn-circle-equation", ["Formula"], "Equation of a Circle", "圓的方程", "lu-s-circles", "senior",
      ["circle equation"], "(x - h)² + (y - k)² = r²."),
    K("kn-trig-identities", ["Formula"], "Trigonometric Identities", "三角恆等式", "lu-s-trig-identities", "senior",
      ["trig identities"], "Identities such as sin²θ + cos²θ = 1."),
    K("kn-trig-equations", ["Skill"], "Trigonometric Equations", "三角方程", "lu-s-trig-identities", "senior",
      ["solve trig equations"], "Solve equations involving trigonometric functions."),
    K("kn-unit-circle", ["Representation"], "Unit Circle", "單位圓", "lu-s-trig-identities", "senior",
      ["unit circle"], "A circle of radius 1 used to define trigonometric functions."),

    # Senior — Data Handling
    K("kn-dispersion", ["Concept"], "Measures of Dispersion", "離差的度量", "lu-s-dispersion", "senior",
      ["spread"], "Measures describing how spread out data are."),
    K("kn-standard-deviation", ["Formula"], "Standard Deviation", "標準差", "lu-s-dispersion", "senior",
      ["SD"], "A measure of spread based on squared deviations from the mean."),
    K("kn-quartile", ["Concept"], "Quartile", "四分位數", "lu-s-dispersion", "senior",
      ["Q1 Q2 Q3"], "Values dividing ordered data into four parts."),
    K("kn-box-plot", ["Representation"], "Box Plot", "箱形圖", "lu-s-dispersion", "senior",
      ["box-and-whisker"], "A diagram showing median, quartiles and extremes."),
    K("kn-conditional-probability", ["Formula"], "Conditional Probability", "條件概率", "lu-s-probability", "senior",
      ["P(A|B)"], "The probability of an event given that another event occurred."),
    K("kn-independence", ["Concept"], "Independent Events", "獨立事件", "lu-s-probability", "senior",
      ["independence"], "Events whose occurrence does not affect each other."),
    K("kn-tree-diagram", ["Representation"], "Tree Diagram", "樹形圖", "lu-s-probability", "senior",
      ["probability tree"], "A diagram listing outcomes of multi-stage experiments."),

    # Bilingual terms and worked examples
    K("term-congruent", ["Term"], "Congruent", "全等", "lu-j-congruence", "junior",
      ["congruence symbol"], "Notation: ≅."),
    K("term-sss", ["Term"], "SSS", "邊邊邊", "lu-j-congruence", "junior",
      ["side-side-side"], "Written as SSS in English, 邊邊邊 in Chinese."),
    K("kn-ex-sss-proof", ["WorkedExample"], "Prove △ABC ≅ △DEF by SSS", "以 SSS 證明 △ABC ≅ △DEF", "lu-j-congruence", "junior",
      ["SSS example"], "A canonical two-column congruence proof."),
    K("kn-ex-pythagoras-3d", ["WorkedExample"], "Space Diagonal of a Cuboid", "長方體的空間對角線", "lu-j-pythagoras", "junior",
      ["3D Pythagoras example"], "Find a space diagonal by applying Pythagoras twice."),
] + EXTRA_NODES

NODE_IDS = {n["id"] for n in KNOWLEDGE_NODES}


# --------------------------------------------------------------------------- #
# Main-graph semantic edges: (from, TYPE, to, properties)
# --------------------------------------------------------------------------- #

SEMANTIC_EDGES = [
    # Number & Algebra
    ("kn-directed-number", "REPRESENTED_BY", "kn-number-line", {}),
    ("kn-sign-rules", "PART_OF", "kn-directed-number", {}),
    ("kn-directed-number", "PREREQUISITE_OF", "kn-algebraic-expression", {}),
    ("kn-variable", "PART_OF", "kn-algebraic-expression", {}),
    ("kn-like-terms", "USES", "kn-algebraic-expression", {}),
    ("kn-algebraic-expression", "PREREQUISITE_OF", "kn-linear-equation", {}),
    ("kn-equation-balance", "USES", "kn-linear-equation", {}),
    ("kn-form-equation", "USES", "kn-linear-equation", {}),
    ("kn-linear-equation", "PREREQUISITE_OF", "kn-simultaneous-equations", {}),
    ("kn-linear-equation", "PREREQUISITE_OF", "kn-inequality", {}),
    ("kn-substitution", "USES", "kn-linear-equation", {}),
    ("kn-elimination", "USES", "kn-linear-equation", {}),
    ("kn-substitution", "USES", "kn-simultaneous-equations", {}),
    ("kn-elimination", "USES", "kn-simultaneous-equations", {}),
    ("kn-index-notation", "PREREQUISITE_OF", "kn-index-laws", {}),
    ("kn-zero-negative-index", "PART_OF", "kn-index-laws", {}),
    ("kn-index-laws", "PREREQUISITE_OF", "kn-polynomial-ops", {}),
    ("kn-polynomial", "PREREQUISITE_OF", "kn-polynomial-ops", {}),
    ("kn-polynomial", "PREREQUISITE_OF", "kn-factorization", {}),
    ("kn-degree", "PART_OF", "kn-polynomial", {}),
    ("kn-common-factor", "PART_OF", "kn-factorization", {}),
    ("kn-difference-of-squares", "PART_OF", "kn-factorization", {}),
    ("kn-perfect-square", "PART_OF", "kn-factorization", {}),
    ("kn-cross-method", "PART_OF", "kn-factorization", {}),
    ("kn-factorization", "PREREQUISITE_OF", "kn-quadratic-equation", {}),
    ("kn-ratio", "PREREQUISITE_OF", "kn-proportion", {}),
    ("kn-rate", "PREREQUISITE_OF", "kn-proportion", {}),
    ("kn-percentage", "USES", "kn-ratio", {}),
    ("kn-percentage-change", "USES", "kn-percentage", {}),
    ("kn-inequality-rules", "USES", "kn-inequality", {}),
    ("kn-inequality", "REPRESENTED_BY", "kn-number-line", {}),
    ("kn-ratio", "PREREQUISITE_OF", "kn-scale-factor", {}),

    # Geometry
    ("kn-angle-at-point", "PREREQUISITE_OF", "kn-angle-sum-triangle", {}),
    ("kn-angle-straight", "PREREQUISITE_OF", "kn-angle-sum-triangle", {}),
    ("kn-vertically-opposite", "PREREQUISITE_OF", "kn-parallel-lines", {}),
    ("kn-parallel-lines", "USES", "kn-corresponding-angles", {}),
    ("kn-parallel-lines", "USES", "kn-alternate-angles", {}),
    ("kn-angle-sum-triangle", "PREREQUISITE_OF", "kn-exterior-angle", {}),
    ("kn-angle-sum-triangle", "PREREQUISITE_OF", "kn-polygon-angle-sum", {}),
    ("kn-exterior-angle", "PREREQUISITE_OF", "kn-polygon-angle-sum", {}),
    ("kn-polygon-angle-sum", "PREREQUISITE_OF", "kn-regular-polygon", {}),
    ("kn-corresponding-parts", "PART_OF", "kn-triangle-congruence", {}),
    ("kn-sss", "PROVES", "kn-triangle-congruence", {}),
    ("kn-sas", "PROVES", "kn-triangle-congruence", {}),
    ("kn-asa", "PROVES", "kn-triangle-congruence", {}),
    ("kn-aas", "PROVES", "kn-triangle-congruence", {}),
    ("kn-rhs", "PROVES", "kn-triangle-congruence", {}),
    ("kn-sss", "PART_OF", "kn-congruence-criteria", {}),
    ("kn-sas", "PART_OF", "kn-congruence-criteria", {}),
    ("kn-asa", "PART_OF", "kn-congruence-criteria", {}),
    ("kn-aas", "PART_OF", "kn-congruence-criteria", {}),
    ("kn-rhs", "PART_OF", "kn-congruence-criteria", {}),
    ("kn-congruence-criteria", "PART_OF", "kn-triangle-congruence", {}),
    ("kn-congruence-proof", "USES", "kn-congruence-criteria", {}),
    ("kn-congruence-proof", "USES", "kn-sss", {}),
    ("kn-congruence-proof", "USES", "kn-angle-sum-triangle", {}),
    ("kn-triangle-congruence", "HAS_MISCONCEPTION", "kn-ssa-misconception", {}),
    ("kn-triangle-congruence", "PREREQUISITE_OF", "kn-similar-triangles", {}),
    ("kn-triangle-congruence", "SPECIAL_CASE_OF", "kn-similar-triangles", {}),
    ("kn-aaa-sim", "PROVES", "kn-similar-triangles", {}),
    ("kn-sas-sim", "PROVES", "kn-similar-triangles", {}),
    ("kn-sss-sim", "PROVES", "kn-similar-triangles", {}),
    ("kn-aaa-sim", "PART_OF", "kn-similarity-criteria", {}),
    ("kn-sas-sim", "PART_OF", "kn-similarity-criteria", {}),
    ("kn-sss-sim", "PART_OF", "kn-similarity-criteria", {}),
    ("kn-similarity-criteria", "PART_OF", "kn-similar-triangles", {}),
    ("kn-scale-factor", "PART_OF", "kn-similar-triangles", {}),
    ("kn-similarity-proof", "USES", "kn-similarity-criteria", {}),
    ("kn-similar-triangles", "PREREQUISITE_OF", "kn-similarity-proof", {}),
    ("kn-pythagoras", "USES", "kn-square-root", {}),
    ("kn-area-formulas", "COMBINES_WITH", "kn-pythagoras", {"context": "area of a right triangle"}),
    ("kn-pythagoras", "COMBINES_WITH", "kn-quadratic-equation", {"context": "form and solve a quadratic from a right triangle"}),
    ("kn-trig-ratios", "COMBINES_WITH", "kn-pythagoras", {"context": "solve a right-angled triangle"}),
    ("kn-similar-triangles", "COMBINES_WITH", "kn-ratio", {"context": "scale factor as a ratio"}),
    ("kn-simultaneous-equations", "COMBINES_WITH", "kn-area-formulas", {"context": "geometry problem reduced to simultaneous equations"}),
    ("kn-pythagoras", "PREREQUISITE_OF", "kn-trig-ratios", {}),
    ("kn-pythagoras-3d", "USES", "kn-pythagoras", {}),
    ("kn-pythagoras-converse", "CONTRASTS_WITH", "kn-pythagoras", {}),
    ("kn-area-formulas", "PREREQUISITE_OF", "kn-volume-prism", {}),
    ("kn-volume-prism", "USES", "kn-area-formulas", {}),
    ("kn-surface-area", "USES", "kn-area-formulas", {}),
    ("kn-unit-conversion", "USES", "kn-area-formulas", {}),
    ("kn-trig-ratios", "USES", "kn-similar-triangles", {}),
    ("kn-sin-cos-tan", "PART_OF", "kn-trig-ratios", {}),
    ("kn-special-angles", "PART_OF", "kn-trig-ratios", {}),
    ("kn-trig-applications", "USES", "kn-sin-cos-tan", {}),
    ("kn-trig-applications", "USES", "kn-pythagoras", {}),
    ("kn-trig-ratios", "PREREQUISITE_OF", "kn-trig-applications", {}),
    ("kn-trig-ratios", "REPRESENTED_BY", "kn-unit-circle", {}),
    ("kn-trig-identities", "USES", "kn-trig-ratios", {}),
    ("kn-trig-equations", "USES", "kn-trig-identities", {}),
    ("kn-trig-equations", "USES", "kn-unit-circle", {}),

    # Data Handling
    ("kn-data-interpretation", "USES", "kn-bar-chart", {}),
    ("kn-data-interpretation", "USES", "kn-pie-chart", {}),
    ("kn-data-interpretation", "USES", "kn-line-graph", {}),
    ("kn-data-interpretation", "HAS_MISCONCEPTION", "kn-misleading-graph", {}),
    ("kn-misleading-graph", "CONTRASTS_WITH", "kn-data-interpretation", {}),
    ("kn-mean-median-mode", "USES", "kn-frequency-table", {}),
    ("kn-mean-median-mode", "USES", "kn-outlier", {}),
    ("kn-probability", "USES", "kn-sample-space", {}),
    ("kn-probability-rules", "USES", "kn-probability", {}),
    ("kn-probability-rules", "PREREQUISITE_OF", "kn-conditional-probability", {}),
    ("kn-sample-space", "REPRESENTED_BY", "kn-tree-diagram", {}),
    ("kn-probability", "REPRESENTED_BY", "kn-tree-diagram", {}),

    # Senior Number & Algebra
    ("kn-quadratic-equation", "USES", "kn-factorization", {}),
    ("kn-quadratic-equation", "USES", "kn-completing-square", {}),
    ("kn-quadratic-equation", "USES", "kn-quadratic-formula", {}),
    ("kn-quadratic-formula", "DERIVES_FROM", "kn-completing-square", {}),
    ("kn-discriminant", "USES", "kn-quadratic-formula", {}),
    ("kn-function", "REPRESENTED_BY", "kn-graph-of-function", {}),
    ("kn-domain-range", "PART_OF", "kn-function", {}),
    ("kn-transformation", "USES", "kn-graph-of-function", {}),
    ("kn-function", "PREREQUISITE_OF", "kn-exponential-function", {}),
    ("kn-exponential-function", "USES", "kn-index-laws", {}),
    ("kn-logarithm", "USES", "kn-exponential-function", {}),
    ("kn-log-laws", "PART_OF", "kn-logarithm", {}),
    ("kn-exponential-equation", "USES", "kn-log-laws", {}),
    ("kn-arithmetic-sequence", "PART_OF", "kn-sequence", {}),
    ("kn-geometric-sequence", "PART_OF", "kn-sequence", {}),
    ("kn-sequence-formulas", "USES", "kn-arithmetic-sequence", {}),
    ("kn-sequence-formulas", "USES", "kn-geometric-sequence", {}),
    ("kn-factorial", "PART_OF", "kn-counting", {}),
    ("kn-permutation", "PART_OF", "kn-counting", {}),
    ("kn-combination", "PART_OF", "kn-counting", {}),
    ("kn-permutation", "USES", "kn-factorial", {}),
    ("kn-combination", "USES", "kn-factorial", {}),
    ("kn-permutation", "CONTRASTS_WITH", "kn-combination", {}),
    ("kn-combination", "HAS_MISCONCEPTION", "kn-counting-misconception", {}),

    # Senior Measures, Shape & Space
    ("kn-slope", "PART_OF", "kn-straight-line", {}),
    ("kn-point-slope-form", "USES", "kn-slope", {}),
    ("kn-parallel-perpendicular", "USES", "kn-slope", {}),
    ("kn-straight-line", "PREREQUISITE_OF", "kn-circle-equation", {}),
    ("kn-circle-theorems", "PART_OF", "kn-circle-properties", {}),
    ("kn-circle-equation", "USES", "kn-completing-square", {}),

    # Senior Data Handling
    ("kn-standard-deviation", "USES", "kn-mean-median-mode", {}),
    ("kn-dispersion", "USES", "kn-quartile", {}),
    ("kn-dispersion", "REPRESENTED_BY", "kn-box-plot", {}),
    ("kn-conditional-probability", "USES", "kn-probability", {}),
    ("kn-independence", "USES", "kn-conditional-probability", {}),
    ("kn-tree-diagram", "REPRESENTED_BY", "kn-conditional-probability", {}),

    # Named terms and examples
    ("kn-triangle-congruence", "NAMED", "term-congruent", {}),
    ("kn-sss", "NAMED", "term-sss", {}),
    ("kn-congruence-proof", "ILLUSTRATED_BY", "kn-ex-sss-proof", {}),
    ("kn-pythagoras-3d", "ILLUSTRATED_BY", "kn-ex-pythagoras-3d", {}),
] + EXTRA_EDGES


# --------------------------------------------------------------------------- #
# Appendix: schools, schemes, chapters, sections
# --------------------------------------------------------------------------- #

SCHOOLS = [
    {"id": "school-a", "name_en": "Example Secondary School A", "name_zh": "示例中學 A"},
    {"id": "school-b", "name_en": "Example Secondary School B", "name_zh": "示例中學 B"},
]

SCHEMES = [
    {"id": "sow-a-2026-s1", "schoolId": "school-a", "year": 2026, "form": 1, "stream": "A"},
    {"id": "sow-a-2026-s3", "schoolId": "school-a", "year": 2026, "form": 3, "stream": "A"},
    {"id": "sow-a-2026-s4", "schoolId": "school-a", "year": 2026, "form": 4, "stream": "A"},
    {"id": "sow-b-2026-s2", "schoolId": "school-b", "year": 2026, "form": 2, "stream": "B"},
]

CHAPTERS = [
    {
        "id": "ch-a-s1-01", "schemeId": "sow-a-2026-s1", "code": "S1-01",
        "name_en": "S1 Ch.1 Directed Numbers", "name_zh": "中一 第1章 有向數",
        "term": 1, "order": 1, "track": "compulsory",
        "sections": [
            {"id": "sec-a-1-1", "number": "1.1", "title": "Directed Numbers and the Number Line"},
            {"id": "sec-a-1-2", "number": "1.2", "title": "Operations on Directed Numbers"},
        ],
        "covers": [
            ("kn-directed-number", "introduced", 2, 1, "sec-a-1-1", None),
            ("kn-number-line", "introduced", 1, 2, "sec-a-1-1", None),
            ("kn-sign-rules", "introduced", 2, 3, "sec-a-1-2", "1.2 Sign Rules"),
        ],
    },
    {
        "id": "ch-a-s1-08", "schemeId": "sow-a-2026-s1", "code": "S1-08",
        "name_en": "S1 Ch.8 Congruent Triangles", "name_zh": "中一 第8章 全等三角形",
        "term": 2, "order": 8, "track": "compulsory",
        "sections": [
            {"id": "sec-a-8-1", "number": "8.1", "title": "Congruent Figures"},
            {"id": "sec-a-8-2", "number": "8.2", "title": "Corresponding Parts"},
            {"id": "sec-a-8-3", "number": "8.3", "title": "SSS"},
            {"id": "sec-a-8-4", "number": "8.4", "title": "SAS, ASA, AAS and RHS"},
            {"id": "sec-a-8-5", "number": "8.5", "title": "Congruence Proof"},
        ],
        "covers": [
            ("kn-triangle-congruence", "introduced", 2, 1, "sec-a-8-1", "8.1 Congruent Figures"),
            ("kn-corresponding-parts", "introduced", 2, 2, "sec-a-8-2", None),
            ("kn-congruence-criteria", "introduced", 2, 3, "sec-a-8-4", None),
            ("kn-sss", "introduced", 2, 4, "sec-a-8-3", "8.3 SSS"),
            ("kn-sas", "introduced", 2, 5, "sec-a-8-4", None),
            ("kn-asa", "introduced", 2, 6, "sec-a-8-4", None),
            ("kn-aas", "introduced", 2, 7, "sec-a-8-4", None),
            ("kn-rhs", "introduced", 2, 8, "sec-a-8-4", None),
            ("kn-congruence-proof", "introduced", 3, 9, "sec-a-8-5", "8.5 Proof"),
        ],
    },
    {
        "id": "ch-a-s3-02", "schemeId": "sow-a-2026-s3", "code": "S3-02",
        "name_en": "S3 Ch.2 Similar Triangles", "name_zh": "中三 第2章 相似三角形",
        "term": 1, "order": 2, "track": "compulsory",
        "sections": [
            {"id": "sec-a-3-2-1", "number": "2.1", "title": "Similar Figures"},
            {"id": "sec-a-3-2-2", "number": "2.2", "title": "Similarity Criteria"},
            {"id": "sec-a-3-2-3", "number": "2.3", "title": "Similarity Proof"},
        ],
        "covers": [
            ("kn-similar-triangles", "introduced", 3, 1, "sec-a-3-2-1", None),
            ("kn-scale-factor", "introduced", 3, 2, "sec-a-3-2-1", None),
            ("kn-similarity-criteria", "introduced", 3, 3, "sec-a-3-2-2", None),
            ("kn-aaa-sim", "introduced", 3, 4, "sec-a-3-2-2", None),
            ("kn-sas-sim", "introduced", 3, 5, "sec-a-3-2-2", None),
            ("kn-sss-sim", "introduced", 3, 6, "sec-a-3-2-2", None),
            ("kn-similarity-proof", "introduced", 3, 7, "sec-a-3-2-3", None),
            ("kn-triangle-congruence", "assumed", 3, 8, None, "Assumed knowledge from S1"),
        ],
    },
    {
        "id": "ch-a-s3-05", "schemeId": "sow-a-2026-s3", "code": "S3-05",
        "name_en": "S3 Ch.5 Pythagoras' Theorem", "name_zh": "中三 第5章 畢氏定理",
        "term": 1, "order": 5, "track": "compulsory",
        "sections": [
            {"id": "sec-a-3-5-1", "number": "5.1", "title": "Pythagoras' Theorem"},
            {"id": "sec-a-3-5-2", "number": "5.2", "title": "Applications in 3-D"},
        ],
        "covers": [
            ("kn-pythagoras", "introduced", 2, 1, "sec-a-3-5-1", None),
            ("kn-pythagoras-converse", "introduced", 2, 2, "sec-a-3-5-1", None),
            ("kn-pythagoras-3d", "introduced", 3, 3, "sec-a-3-5-2", None),
            ("kn-square-root", "applied", 1, 4, None, None),
        ],
    },
    {
        "id": "ch-b-s2-01", "schemeId": "sow-b-2026-s2", "code": "S2-01",
        "name_en": "S2 Ch.1 Angles and Polygons", "name_zh": "中二 第1章 角與多邊形",
        "term": 1, "order": 1, "track": "compulsory",
        "sections": [
            {"id": "sec-b-2-1-1", "number": "1.1", "title": "Angles and Parallel Lines"},
            {"id": "sec-b-2-1-2", "number": "1.2", "title": "Triangles and Polygons"},
        ],
        "covers": [
            ("kn-angle-at-point", "introduced", 1, 1, "sec-b-2-1-1", None),
            ("kn-angle-straight", "introduced", 1, 2, "sec-b-2-1-1", None),
            ("kn-vertically-opposite", "introduced", 1, 3, "sec-b-2-1-1", None),
            ("kn-parallel-lines", "introduced", 2, 4, "sec-b-2-1-1", None),
            ("kn-corresponding-angles", "introduced", 2, 5, "sec-b-2-1-1", None),
            ("kn-alternate-angles", "introduced", 2, 6, "sec-b-2-1-1", None),
            ("kn-angle-sum-triangle", "introduced", 2, 7, "sec-b-2-1-2", None),
            ("kn-exterior-angle", "introduced", 2, 8, "sec-b-2-1-2", None),
            ("kn-polygon-angle-sum", "introduced", 2, 9, "sec-b-2-1-2", None),
            ("kn-regular-polygon", "introduced", 2, 10, "sec-b-2-1-2", None),
        ],
    },
    {
        "id": "ch-b-s2-03", "schemeId": "sow-b-2026-s2", "code": "S2-03",
        "name_en": "S2 Ch.3 Congruent Triangles", "name_zh": "中二 第3章 全等三角形",
        "term": 1, "order": 3, "track": "compulsory",
        "sections": [
            {"id": "sec-b-2-3-1", "number": "3.1", "title": "Congruence and SSS"},
            {"id": "sec-b-2-3-2", "number": "3.2", "title": "Other Criteria"},
        ],
        "covers": [
            ("kn-triangle-congruence", "introduced", 3, 1, "sec-b-2-3-1", None),
            ("kn-corresponding-parts", "introduced", 3, 2, "sec-b-2-3-1", None),
            ("kn-congruence-criteria", "introduced", 3, 3, "sec-b-2-3-1", None),
            ("kn-sss", "introduced", 3, 4, "sec-b-2-3-1", None),
            ("kn-sas", "introduced", 3, 5, "sec-b-2-3-2", None),
            ("kn-asa", "introduced", 3, 6, "sec-b-2-3-2", None),
            ("kn-aas", "introduced", 3, 7, "sec-b-2-3-2", None),
            ("kn-rhs", "introduced", 3, 8, "sec-b-2-3-2", None),
            ("kn-congruence-proof", "introduced", 3, 9, "sec-b-2-3-2", None),
        ],
    },
    {
        "id": "ch-b-s2-04", "schemeId": "sow-b-2026-s2", "code": "S2-04",
        "name_en": "S2 Ch.4 Pythagoras' Theorem", "name_zh": "中二 第4章 畢氏定理",
        "term": 1, "order": 4, "track": "compulsory",
        "sections": [
            {"id": "sec-b-2-4-1", "number": "4.1", "title": "Pythagoras' Theorem"},
        ],
        "covers": [
            ("kn-pythagoras", "introduced", 2, 1, "sec-b-2-4-1", None),
            ("kn-pythagoras-converse", "introduced", 2, 2, "sec-b-2-4-1", None),
            ("kn-pythagoras-3d", "introduced", 3, 3, None, None),
        ],
    },
    {
        "id": "ch-a-s4-factor-theorem", "schemeId": "sow-a-2026-s4", "code": "S4-04",
        "name_en": "S4 Ch.4 More about Polynomials: Factor Theorem",
        "name_zh": "中四 第4章 多項式的進一步認識：因式定理",
        "term": 1, "order": 4, "track": "compulsory",
        "sections": [
            {"id": "sec-a-4-4-1", "number": "4.1", "title": "Polynomial Division"},
            {"id": "sec-a-4-4-2", "number": "4.2", "title": "Remainder Theorem"},
            {"id": "sec-a-4-4-3", "number": "4.3", "title": "Factor Theorem"},
            {"id": "sec-a-4-4-4", "number": "4.4", "title": "Cubic Equations and Applications"},
        ],
        "covers": [
            ("kn-polynomial", "assumed", 2, 1, "sec-a-4-4-1", "Prerequisite: Polynomials"),
            ("kn-polynomial-division", "introduced", 3, 2, "sec-a-4-4-1", None),
            ("kn-remainder-theorem", "introduced", 3, 3, "sec-a-4-4-2", None),
            ("kn-factor-theorem", "introduced", 3, 4, "sec-a-4-4-3", None),
            ("kn-cubic-equation", "applied", 2, 5, "sec-a-4-4-4", None),
            ("kn-gcd-polynomial", "introduced", 3, 6, "sec-a-4-4-4", None),
            ("kn-factorization", "assumed", 2, 7, "sec-a-4-4-4", "Prerequisite: Factorisation"),
        ],
    },
]


# --------------------------------------------------------------------------- #
# Assessment facets, question types and combined questions
# --------------------------------------------------------------------------- #

COGNITIVE_DEMANDS = [
    {"id": "cd-recall", "name_en": "Recall", "name_zh": "回憶", "level": 1},
    {"id": "cd-routine", "name_en": "Routine Procedure", "name_zh": "常規程序", "level": 2},
    {"id": "cd-multi", "name_en": "Multi-step Problem", "name_zh": "多步問題", "level": 3},
    {"id": "cd-nonroutine", "name_en": "Non-routine Transfer", "name_zh": "非慣常遷移", "level": 4},
    {"id": "cd-proof", "name_en": "Proof / Justification", "name_zh": "證明與論證", "level": 5},
]

ITEM_FORMATS = [
    {"id": "fmt-mcq", "name_en": "MCQ", "name_zh": "選擇題"},
    {"id": "fmt-short", "name_en": "Short Answer", "name_zh": "短答題"},
    {"id": "fmt-long", "name_en": "Structured Long Question", "name_zh": "結構長題"},
    {"id": "fmt-proof", "name_en": "Proof", "name_zh": "證明題"},
    {"id": "fmt-construction", "name_en": "Construction", "name_zh": "作圖題"},
    {"id": "fmt-data", "name_en": "Data Response", "name_zh": "數據回應題"},
]

CONTEXT_TAGS = [
    {"id": "ctx-pure", "name_en": "Pure Mathematics", "name_zh": "純數學"},
    {"id": "ctx-real", "name_en": "Real-life", "name_zh": "生活情境"},
    {"id": "ctx-stem", "name_en": "STEM", "name_zh": "STEM"},
    {"id": "ctx-cross", "name_en": "Cross-strand", "name_zh": "跨範疇"},
]

ERROR_PATTERNS = [
    {"id": "ep-sign", "name_en": "Sign Error", "name_zh": "正負號錯誤"},
    {"id": "ep-wrong-criterion", "name_en": "Wrong Criterion", "name_zh": "用錯判定條件"},
    {"id": "ep-formula", "name_en": "Misapplied Formula", "name_zh": "誤用公式"},
    {"id": "ep-unit", "name_en": "Unit Error", "name_zh": "單位錯誤"},
    {"id": "ep-incomplete-proof", "name_en": "Incomplete Proof", "name_zh": "證明不完整"},
    {"id": "ep-arithmetic", "name_en": "Arithmetic Slip", "name_zh": "運算疏忽"},
]

QUESTION_TYPES = [
    {
        "id": "qt-sss-proof", "name_en": "SSS Congruence Proof", "name_zh": "SSS 全等證明",
        "assesses": [("kn-triangle-congruence", 0.6, "combined"),
                     ("kn-congruence-proof", 0.4, "combined")],
        "skill": "kn-congruence-proof",
        "demand": "cd-proof", "format": "fmt-proof", "context": "ctx-pure",
        "diagnoses": ["kn-ssa-misconception"],
    },
    {
        "id": "qt-angle-sum", "name_en": "Triangle Angle Sum", "name_zh": "三角形內角和",
        "assesses": [("kn-angle-sum-triangle", 1.0, "independent")],
        "skill": None, "demand": "cd-routine", "format": "fmt-short", "context": "ctx-pure",
        "diagnoses": [],
    },
    {
        "id": "qt-pythagoras-basic", "name_en": "Find a Side with Pythagoras", "name_zh": "用畢氏定理求邊長",
        "assesses": [("kn-pythagoras", 0.7, "combined"), ("kn-square-root", 0.3, "combined")],
        "skill": "kn-pythagoras", "demand": "cd-routine", "format": "fmt-short", "context": "ctx-real",
        "diagnoses": ["ep-arithmetic"],
    },
    {
        "id": "qt-similarity-scale", "name_en": "Similar Triangles and Scale Factor", "name_zh": "相似三角形與縮放比例",
        "assesses": [("kn-similar-triangles", 0.5, "combined"), ("kn-scale-factor", 0.5, "combined")],
        "skill": "kn-similarity-proof", "demand": "cd-multi", "format": "fmt-long", "context": "ctx-real",
        "diagnoses": [],
    },
    {
        "id": "qt-trig-ratio", "name_en": "Trigonometric Ratio", "name_zh": "三角比應用",
        "assesses": [("kn-sin-cos-tan", 0.6, "combined"), ("kn-trig-applications", 0.4, "combined")],
        "skill": "kn-trig-applications", "demand": "cd-routine", "format": "fmt-short", "context": "ctx-stem",
        "diagnoses": ["ep-formula"],
    },
    {
        "id": "qt-combined-area-pythagoras", "name_en": "Area + Pythagoras + Equation", "name_zh": "面積、畢氏定理與方程綜合題",
        "assesses": [("kn-area-formulas", 0.35, "combined"),
                     ("kn-pythagoras", 0.35, "combined"),
                     ("kn-quadratic-equation", 0.30, "combined")],
        "skill": None, "demand": "cd-nonroutine", "format": "fmt-long", "context": "ctx-real",
        "diagnoses": ["ep-formula", "ep-arithmetic"],
    },
    {
        "id": "qt-factorization", "name_en": "Factorise a Quadratic", "name_zh": "二次式因式分解",
        "assesses": [("kn-factorization", 0.6, "combined"), ("kn-cross-method", 0.4, "combined")],
        "skill": "kn-factorization", "demand": "cd-routine", "format": "fmt-short", "context": "ctx-pure",
        "diagnoses": ["ep-sign"],
    },
    {
        "id": "qt-probability-basic", "name_en": "Simple Probability", "name_zh": "簡單概率",
        "assesses": [("kn-probability", 0.5, "combined"), ("kn-sample-space", 0.5, "combined")],
        "skill": None, "demand": "cd-routine", "format": "fmt-short", "context": "ctx-real",
        "diagnoses": [],
    },
]

ERROR_LINKS = [
    ("kn-ssa-misconception", "ep-wrong-criterion"),
    ("kn-counting-misconception", "ep-arithmetic"),
    ("kn-misleading-graph", "ep-arithmetic"),
]


# --------------------------------------------------------------------------- #
# Small learner demo (mastery lives on the objective, not the chapter)
# --------------------------------------------------------------------------- #

CLASSES = [
    {"id": "class-a-s1a", "name": "S1A 2026", "schemeId": "sow-a-2026-s1", "schoolId": "school-a"},
]

STUDENTS = [
    {"id": "stu-a-01", "name": "Student 01"},
    {"id": "stu-a-02", "name": "Student 02"},
    {"id": "stu-a-03", "name": "Student 03"},
]

MASTERY = [
    ("stu-a-01", "lo-j-congruence-2", 0.92, 4),
    ("stu-a-02", "lo-j-congruence-2", 0.61, 3),
    ("stu-a-03", "lo-j-congruence-2", 0.38, 3),
    ("stu-a-01", "lo-j-congruence-3", 0.78, 2),
    ("stu-a-02", "lo-j-congruence-3", 0.45, 2),
    ("stu-a-03", "lo-j-congruence-3", 0.21, 2),
]


# --------------------------------------------------------------------------- #
# Validation helpers used by the loader
# --------------------------------------------------------------------------- #

def objective_ids() -> set[str]:
    return {o["id"] for u in UNITS for o in u["objectives"]}


def validate() -> list[str]:
    errors: list[str] = []
    known = NODE_IDS

    id_sets = {
        "knowledge node": [n["id"] for n in KNOWLEDGE_NODES],
        "learning unit": [u["id"] for u in UNITS],
        "objective": [o["id"] for u in UNITS for o in u["objectives"]],
        "chapter": [c["id"] for c in CHAPTERS],
    }
    for kind, ids in id_sets.items():
        seen: set[str] = set()
        for item_id in ids:
            if item_id in seen:
                errors.append(f"duplicate {kind} id: {item_id}")
            seen.add(item_id)

    unit_by_id = {u["id"]: u for u in UNITS}
    for u in UNITS:
        if u["id"] not in STRAND_OF_UNIT:
            errors.append(f"{u['id']} has no strand mapping")

    for n in KNOWLEDGE_NODES:
        owner = unit_by_id.get(n["ownerUnitId"])
        if owner is None:
            errors.append(f"{n['id']} has unknown ownerUnitId {n['ownerUnitId']}")
        elif owner["stage"] != n["introducedStage"]:
            errors.append(
                f"{n['id']} introducedStage {n['introducedStage']} "
                f"does not match owner unit stage {owner['stage']}"
            )

    for u in UNITS:
        for o in u["objectives"]:
            for node_id, _role, _depth in o["requires"]:
                if node_id not in known:
                    errors.append(f"{o['id']} REQUIRES unknown node {node_id}")

    for src, rel, dst, _props in SEMANTIC_EDGES:
        if src not in known:
            errors.append(f"SEMANTIC_EDGES unknown source {src}")
        if dst not in known:
            errors.append(f"SEMANTIC_EDGES unknown target {dst}")

    for ch in CHAPTERS:
        for node_id, _role, _depth, _order, _section, _label in ch["covers"]:
            if node_id not in known:
                errors.append(f"{ch['id']} COVERS unknown node {node_id}")

    for qt in QUESTION_TYPES:
        for node_id, _w, _mode in qt["assesses"]:
            if node_id not in known:
                errors.append(f"{qt['id']} ASSESSES unknown node {node_id}")

    return errors
