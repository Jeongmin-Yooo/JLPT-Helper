import json
import os
import random
from datetime import datetime
from typing import Dict, List, Any, Optional

import streamlit as st

WORDS_FILE = "words.json"
GRAMMAR_FILE = "grammar.json"
PROGRESS_FILE = "progress.json"
WRONG_FILE = "wrong_note.json"
FAVORITES_FILE = "favorites.json"

DEFAULT_WORDS = [
    {"word": "検討", "reading": "けんとう", "meaning": "검토하다", "year": "sample", "part": "sample"},
    {"word": "崇高", "reading": "すうこう", "meaning": "숭고", "year": "sample", "part": "sample"},
    {"word": "仲裁", "reading": "ちゅうさい", "meaning": "중재", "year": "sample", "part": "sample"},
    {"word": "余白", "reading": "よはく", "meaning": "여백", "year": "sample", "part": "sample"},
]

DEFAULT_GRAMMAR = [
    {"grammar": "～が早いか", "meaning": "~하자마자", "number": "001", "category": "시간표현"},
    {"grammar": "～そばから", "meaning": "~하는 족족", "number": "002", "category": "시간표현"},
    {"grammar": "～にかかわる", "meaning": "~에 관계되는", "number": "134", "category": "관계"},
    {"grammar": "～てしかるべきだ", "meaning": "~해야 마땅하다", "number": "150", "category": "べき 표현"},
]

DEFAULT_PROGRESS = {
    "total_answered": 0,
    "total_correct": 0,
    "mode_stats": {},
    "mastered": [],
    "history": [],
}

QUIZ_MODES = ["한자 → 읽기", "읽기 → 뜻", "뜻 → 일본어", "문법 → 뜻", "뜻 → 문법"]


def load_json(filename: str, default_data: Any) -> Any:
    if not os.path.exists(filename):
        save_json(filename, default_data)
        return default_data
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default_data


def save_json(filename: str, data: Any) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def now_string() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalize_words(raw_words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized = []
    for idx, item in enumerate(raw_words):
        word = item.get("word") or item.get("vocab") or item.get("japanese") or item.get("term") or item.get("어휘") or ""
        reading = item.get("reading") or item.get("furigana") or item.get("kana") or item.get("후리가나") or ""
        meaning = item.get("meaning") or item.get("mean") or item.get("korean") or item.get("뜻") or ""
        year = str(item.get("year") or item.get("연도") or "")
        part = str(item.get("part") or item.get("section") or item.get("파트") or "")
        word, reading, meaning = str(word).strip(), str(reading).strip(), str(meaning).strip()
        if not word or not meaning:
            continue
        normalized.append({
            "id": f"word_{idx}_{word}", "kind": "word", "word": word,
            "reading": reading, "meaning": meaning, "year": year, "part": part,
        })
    return normalized


def normalize_grammar(raw_grammar: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized = []
    for idx, item in enumerate(raw_grammar):
        grammar = item.get("grammar") or item.get("pattern") or item.get("문법") or item.get("term") or ""
        meaning = item.get("meaning") or item.get("mean") or item.get("korean") or item.get("뜻") or ""
        number = str(item.get("number") or item.get("no") or item.get("번호") or "")
        category = str(item.get("category") or item.get("theme") or item.get("분류") or "")
        example = str(item.get("example") or item.get("예문") or "")
        example_meaning = str(item.get("example_meaning") or item.get("예문뜻") or "")
        grammar, meaning = str(grammar).strip(), str(meaning).strip()
        if not grammar or not meaning:
            continue
        normalized.append({
            "id": f"grammar_{idx}_{grammar}", "kind": "grammar", "grammar": grammar,
            "meaning": meaning, "number": number, "category": category,
            "example": example, "example_meaning": example_meaning,
        })
    return normalized

raw_words = load_json(WORDS_FILE, DEFAULT_WORDS)
raw_grammar = load_json(GRAMMAR_FILE, DEFAULT_GRAMMAR)
WORDS = normalize_words(raw_words)
GRAMMAR = normalize_grammar(raw_grammar)
progress = load_json(PROGRESS_FILE, DEFAULT_PROGRESS)
wrong_note = load_json(WRONG_FILE, [])
favorites = load_json(FAVORITES_FILE, [])


def save_all_state() -> None:
    save_json(PROGRESS_FILE, progress)
    save_json(WRONG_FILE, wrong_note)
    save_json(FAVORITES_FILE, favorites)


def item_key(item: Dict[str, Any]) -> str:
    if item.get("kind") == "word":
        return f"word::{item.get('word', '')}::{item.get('reading', '')}::{item.get('meaning', '')}"
    return f"grammar::{item.get('grammar', '')}::{item.get('meaning', '')}"


def is_mastered(item: Dict[str, Any]) -> bool:
    return item_key(item) in progress.get("mastered", [])


def is_favorite(item: Dict[str, Any]) -> bool:
    return item_key(item) in favorites


def toggle_mastered(item: Dict[str, Any]) -> None:
    key = item_key(item)
    mastered = progress.setdefault("mastered", [])
    if key in mastered:
        mastered.remove(key)
    else:
        mastered.append(key)
    save_all_state()


def toggle_favorite(item: Dict[str, Any]) -> None:
    key = item_key(item)
    if key in favorites:
        favorites.remove(key)
    else:
        favorites.append(key)
    save_all_state()


def record_answer(mode: str, is_correct: bool, question: str, correct: str, selected: str, extra: str) -> None:
    progress["total_answered"] = progress.get("total_answered", 0) + 1
    if is_correct:
        progress["total_correct"] = progress.get("total_correct", 0) + 1
    mode_stats = progress.setdefault("mode_stats", {})
    if mode not in mode_stats:
        mode_stats[mode] = {"answered": 0, "correct": 0}
    mode_stats[mode]["answered"] += 1
    if is_correct:
        mode_stats[mode]["correct"] += 1
    progress.setdefault("history", []).append({
        "time": now_string(), "mode": mode, "question": question,
        "correct": correct, "selected": selected,
        "result": "correct" if is_correct else "wrong",
    })
    progress["history"] = progress["history"][-500:]
    if not is_correct:
        wrong_note.append({
            "time": now_string(), "mode": mode, "question": question,
            "correct": correct, "selected": selected, "extra": extra,
        })
    save_all_state()


def make_choices(correct: str, all_values: List[str], n: int = 4) -> List[str]:
    clean_values = []
    for value in all_values:
        value = str(value).strip()
        if value and value not in clean_values:
            clean_values.append(value)
    wrong_values = [v for v in clean_values if v != correct]
    choices = [correct] + random.sample(wrong_values, min(n - 1, len(wrong_values)))
    random.shuffle(choices)
    return choices


def make_question(mode: str, pool_words: Optional[List[Dict[str, Any]]] = None, pool_grammar: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    pool_words = pool_words if pool_words is not None else WORDS
    pool_grammar = pool_grammar if pool_grammar is not None else GRAMMAR
    if mode == "한자 → 읽기":
        item = random.choice(pool_words)
        correct = item["reading"] if item["reading"] else item["meaning"]
        return {"kind": "word", "mode": mode, "item": item, "question": item["word"], "prompt": "다음 일본어의 읽기를 고르세요.", "correct": correct, "choices": make_choices(correct, [w["reading"] for w in WORDS if w.get("reading")]), "extra": f"뜻: {item['meaning']}"}
    if mode == "읽기 → 뜻":
        item = random.choice(pool_words)
        question = item["reading"] if item["reading"] else item["word"]
        return {"kind": "word", "mode": mode, "item": item, "question": question, "prompt": "다음 읽기/표현의 뜻을 고르세요.", "correct": item["meaning"], "choices": make_choices(item["meaning"], [w["meaning"] for w in WORDS]), "extra": f"단어: {item['word']}"}
    if mode == "뜻 → 일본어":
        item = random.choice(pool_words)
        return {"kind": "word", "mode": mode, "item": item, "question": item["meaning"], "prompt": "다음 뜻에 해당하는 일본어를 고르세요.", "correct": item["word"], "choices": make_choices(item["word"], [w["word"] for w in WORDS]), "extra": f"읽기: {item['reading']}"}
    if mode == "문법 → 뜻":
        item = random.choice(pool_grammar)
        extra = []
        if item.get("category"): extra.append(f"분류: {item['category']}")
        if item.get("example"): extra.append(f"예문: {item['example']}")
        if item.get("example_meaning"): extra.append(f"예문 뜻: {item['example_meaning']}")
        return {"kind": "grammar", "mode": mode, "item": item, "question": item["grammar"], "prompt": "다음 문법의 의미를 고르세요.", "correct": item["meaning"], "choices": make_choices(item["meaning"], [g["meaning"] for g in GRAMMAR]), "extra": " / ".join(extra)}
    if mode == "뜻 → 문법":
        item = random.choice(pool_grammar)
        extra = []
        if item.get("category"): extra.append(f"분류: {item['category']}")
        if item.get("example"): extra.append(f"예문: {item['example']}")
        return {"kind": "grammar", "mode": mode, "item": item, "question": item["meaning"], "prompt": "다음 뜻에 해당하는 문법을 고르세요.", "correct": item["grammar"], "choices": make_choices(item["grammar"], [g["grammar"] for g in GRAMMAR]), "extra": " / ".join(extra)}
    return make_question(random.choice(QUIZ_MODES), pool_words, pool_grammar)

st.set_page_config(page_title="JLPT N1 MASTER", page_icon="📝", layout="centered", initial_sidebar_state="expanded")
st.markdown("""
<style>
.main-title {font-size:2.2rem;font-weight:800;margin-bottom:0.2rem;}
.question-card {font-size:2.4rem;font-weight:800;text-align:center;padding:2rem 1rem;border:1px solid #ddd;border-radius:1rem;margin:1rem 0;background:rgba(250,250,250,0.6);word-break:keep-all;}
.small-card {padding:1rem;border:1px solid #ddd;border-radius:0.8rem;margin:0.6rem 0;}
</style>
""", unsafe_allow_html=True)
st.markdown('<div class="main-title">JLPT N1 MASTER</div>', unsafe_allow_html=True)
st.caption("단어 · 문법 · 오답노트 · 시험모드 · 암기완료 체크")


def init_session() -> None:
    defaults = {
        "current_question": None, "checked": False, "exam_questions": [], "exam_index": 0,
        "exam_score": 0, "exam_started": False, "exam_finished": False, "exam_results": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
init_session()

with st.sidebar:
    st.header("메뉴")
    page = st.radio("페이지 선택", ["홈", "단어 퀴즈", "문법 퀴즈", "랜덤 시험", "오답노트", "즐겨찾기", "암기완료", "통계", "데이터 확인"])
    st.divider()
    total_answered = progress.get("total_answered", 0)
    total_correct = progress.get("total_correct", 0)
    rate = (total_correct / total_answered * 100) if total_answered else 0
    st.write(f"단어: **{len(WORDS)}개**")
    st.write(f"문법: **{len(GRAMMAR)}개**")
    st.write(f"오답: **{len(wrong_note)}개**")
    st.write(f"암기완료: **{len(progress.get('mastered', []))}개**")
    st.write(f"전체 정답률: **{rate:.1f}%**")


def render_question(q: Dict[str, Any], key_prefix: str = "normal") -> None:
    st.subheader(q["mode"])
    st.write(q["prompt"])
    st.markdown(f'<div class="question-card">{q["question"]}</div>', unsafe_allow_html=True)
    selected = st.radio("정답을 선택하세요.", q["choices"], index=None, key=f"{key_prefix}_radio")
    col1, col2, col3 = st.columns(3)
    with col1:
        check_button = st.button("정답 확인", key=f"{key_prefix}_check")
    with col2:
        fav_label = "★ 즐겨찾기 해제" if is_favorite(q["item"]) else "☆ 즐겨찾기"
        fav_button = st.button(fav_label, key=f"{key_prefix}_favorite")
    with col3:
        mastered_label = "암기완료 해제" if is_mastered(q["item"]) else "암기완료"
        mastered_button = st.button(mastered_label, key=f"{key_prefix}_mastered")
    if fav_button:
        toggle_favorite(q["item"]); st.rerun()
    if mastered_button:
        toggle_mastered(q["item"]); st.rerun()
    if check_button:
        if selected is None:
            st.warning("보기를 먼저 선택해."); return
        correct_flag = selected == q["correct"]
        if correct_flag:
            st.success("정답!")
        else:
            st.error(f"오답! 정답은 **{q['correct']}**")
            if q.get("extra"): st.info(q["extra"])
        record_answer(q["mode"], correct_flag, q["question"], q["correct"], selected, q.get("extra", ""))
        st.session_state.checked = True
    if st.session_state.checked:
        st.write(f"정답: **{q['correct']}**")
        if q.get("extra"): st.write(q["extra"])


def filter_word_pool(year_filter: str, part_filter: str, hide_mastered: bool) -> List[Dict[str, Any]]:
    pool = WORDS[:]
    if year_filter != "전체": pool = [w for w in pool if str(w.get("year", "")) == year_filter]
    if part_filter != "전체": pool = [w for w in pool if str(w.get("part", "")) == part_filter]
    if hide_mastered: pool = [w for w in pool if not is_mastered(w)]
    return pool


def filter_grammar_pool(category_filter: str, hide_mastered: bool) -> List[Dict[str, Any]]:
    pool = GRAMMAR[:]
    if category_filter != "전체": pool = [g for g in pool if str(g.get("category", "")) == category_filter]
    if hide_mastered: pool = [g for g in pool if not is_mastered(g)]
    return pool

if page == "홈":
    st.header("오늘 공부 시작")
    st.markdown("""
- **단어 퀴즈**: 한자 → 읽기, 읽기 → 뜻, 뜻 → 일본어
- **문법 퀴즈**: 문법 → 뜻, 뜻 → 문법
- **랜덤 시험**: 단어/문법 섞어서 시험
- **오답노트**: 틀린 문제 자동 저장
- **즐겨찾기**: 헷갈리는 것 따로 모으기
- **암기완료**: 외운 항목 제외 가능
""")
    c1, c2, c3 = st.columns(3)
    c1.metric("단어", len(WORDS)); c2.metric("문법", len(GRAMMAR)); c3.metric("오답", len(wrong_note))
    st.info("Streamlit Cloud에서는 파일 저장이 서버 재시작 때 초기화될 수 있어. 개인용으로는 로컬 실행이 가장 안정적이고, 웹 배포는 가볍게 공부용으로 쓰면 좋아.")

elif page == "단어 퀴즈":
    st.header("단어 퀴즈")
    years = sorted(list({str(w.get("year", "")) for w in WORDS if str(w.get("year", "")).strip()}))
    parts = sorted(list({str(w.get("part", "")) for w in WORDS if str(w.get("part", "")).strip()}))
    col_a, col_b = st.columns(2)
    with col_a: mode = st.selectbox("문제 유형", ["한자 → 읽기", "읽기 → 뜻", "뜻 → 일본어"])
    with col_b: hide_mastered = st.checkbox("암기완료 제외", value=False)
    col_c, col_d = st.columns(2)
    with col_c: year_filter = st.selectbox("연도 필터", ["전체"] + years)
    with col_d: part_filter = st.selectbox("파트 필터", ["전체"] + parts)
    pool = filter_word_pool(year_filter, part_filter, hide_mastered)
    st.write(f"현재 출제 가능 단어: **{len(pool)}개**")
    if not pool: st.warning("조건에 맞는 단어가 없어.")
    else:
        if st.button("새 단어 문제"):
            st.session_state.current_question = make_question(mode, pool_words=pool)
            st.session_state.checked = False
            st.rerun()
        if st.session_state.current_question and st.session_state.current_question["kind"] == "word":
            render_question(st.session_state.current_question, "word_quiz")

elif page == "문법 퀴즈":
    st.header("문법 퀴즈")
    categories = sorted(list({str(g.get("category", "")) for g in GRAMMAR if str(g.get("category", "")).strip()}))
    col_a, col_b = st.columns(2)
    with col_a: mode = st.selectbox("문제 유형", ["문법 → 뜻", "뜻 → 문법"])
    with col_b: hide_mastered = st.checkbox("암기완료 제외", value=False)
    category_filter = st.selectbox("분류 필터", ["전체"] + categories)
    pool = filter_grammar_pool(category_filter, hide_mastered)
    st.write(f"현재 출제 가능 문법: **{len(pool)}개**")
    if not pool: st.warning("조건에 맞는 문법이 없어.")
    else:
        if st.button("새 문법 문제"):
            st.session_state.current_question = make_question(mode, pool_grammar=pool)
            st.session_state.checked = False
            st.rerun()
        if st.session_state.current_question and st.session_state.current_question["kind"] == "grammar":
            render_question(st.session_state.current_question, "grammar_quiz")

elif page == "랜덤 시험":
    st.header("랜덤 시험")
    if not st.session_state.exam_started:
        question_count = st.number_input("문제 수", min_value=5, max_value=100, value=20, step=5)
        selected_modes = st.multiselect("포함할 문제 유형", QUIZ_MODES, default=QUIZ_MODES)
        hide_mastered = st.checkbox("암기완료 제외", value=False)
        if st.button("시험 시작"):
            if not selected_modes: st.warning("문제 유형을 하나 이상 선택해야 해.")
            else:
                word_pool = [w for w in WORDS if not hide_mastered or not is_mastered(w)]
                grammar_pool = [g for g in GRAMMAR if not hide_mastered or not is_mastered(g)]
                questions = []
                for _ in range(int(question_count)):
                    safe_modes = selected_modes[:]
                    if not word_pool: safe_modes = [m for m in safe_modes if m not in ["한자 → 읽기", "읽기 → 뜻", "뜻 → 일본어"]]
                    if not grammar_pool: safe_modes = [m for m in safe_modes if m not in ["문법 → 뜻", "뜻 → 문법"]]
                    if not safe_modes: break
                    questions.append(make_question(random.choice(safe_modes), pool_words=word_pool, pool_grammar=grammar_pool))
                if not questions: st.warning("출제 가능한 문제가 없어.")
                else:
                    st.session_state.exam_questions = questions; st.session_state.exam_index = 0; st.session_state.exam_score = 0
                    st.session_state.exam_started = True; st.session_state.exam_finished = False; st.session_state.exam_results = []
                    st.rerun()
    else:
        questions = st.session_state.exam_questions; idx = st.session_state.exam_index
        if st.session_state.exam_finished:
            total = len(questions); score = st.session_state.exam_score; rate = score / total * 100 if total else 0
            st.success("시험 종료!"); st.metric("점수", f"{score} / {total}"); st.metric("정답률", f"{rate:.1f}%")
            with st.expander("결과 자세히 보기"):
                for i, r in enumerate(st.session_state.exam_results, start=1):
                    mark = "⭕" if r["correct_flag"] else "❌"
                    st.write(f"{i}. {mark} [{r['mode']}] {r['question']}")
                    st.write(f"- 내 선택: {r['selected']}"); st.write(f"- 정답: {r['correct']}")
            if st.button("시험 다시 설정"):
                st.session_state.exam_questions = []; st.session_state.exam_index = 0; st.session_state.exam_score = 0
                st.session_state.exam_started = False; st.session_state.exam_finished = False; st.session_state.exam_results = []
                st.rerun()
        else:
            q = questions[idx]
            st.write(f"문제 **{idx + 1} / {len(questions)}**"); st.progress((idx + 1) / len(questions))
            st.subheader(q["mode"]); st.write(q["prompt"]); st.markdown(f'<div class="question-card">{q["question"]}</div>', unsafe_allow_html=True)
            selected = st.radio("정답 선택", q["choices"], index=None, key=f"exam_radio_{idx}")
            if st.button("제출", key=f"exam_submit_{idx}"):
                if selected is None: st.warning("보기를 먼저 선택해.")
                else:
                    correct_flag = selected == q["correct"]
                    if correct_flag: st.session_state.exam_score += 1
                    record_answer(q["mode"], correct_flag, q["question"], q["correct"], selected, q.get("extra", ""))
                    st.session_state.exam_results.append({"mode": q["mode"], "question": q["question"], "selected": selected, "correct": q["correct"], "correct_flag": correct_flag})
                    if idx + 1 >= len(questions): st.session_state.exam_finished = True
                    else: st.session_state.exam_index += 1
                    st.rerun()

elif page == "오답노트":
    st.header("오답노트")
    if not wrong_note: st.info("아직 오답이 없어.")
    else:
        st.write(f"총 오답: **{len(wrong_note)}개**")
        for i, item in enumerate(reversed(wrong_note), start=1):
            with st.expander(f"{i}. [{item.get('mode', '')}] {item.get('question', '')}"):
                st.write(f"시간: {item.get('time', '')}"); st.write(f"내 선택: {item.get('selected', '')}")
                st.write(f"정답: **{item.get('correct', '')}**")
                if item.get("extra"): st.write(item["extra"])
        if st.button("오답노트 초기화"):
            wrong_note.clear(); save_all_state(); st.rerun()

elif page == "즐겨찾기":
    st.header("즐겨찾기")
    favorite_items = [w for w in WORDS if is_favorite(w)] + [g for g in GRAMMAR if is_favorite(g)]
    if not favorite_items: st.info("즐겨찾기가 비어 있어.")
    else:
        st.write(f"총 즐겨찾기: **{len(favorite_items)}개**")
        for item in favorite_items:
            if item["kind"] == "word":
                with st.expander(f"[단어] {item['word']}"):
                    st.write(f"읽기: **{item['reading']}**"); st.write(f"뜻: **{item['meaning']}**")
                    st.write(f"연도: {item.get('year', '')} / 파트: {item.get('part', '')}")
            else:
                with st.expander(f"[문법] {item['grammar']}"):
                    st.write(f"뜻: **{item['meaning']}**"); st.write(f"번호: {item.get('number', '')} / 분류: {item.get('category', '')}")
                    if item.get("example"): st.write(f"예문: {item['example']}")

elif page == "암기완료":
    st.header("암기완료 목록")
    mastered_keys = set(progress.get("mastered", []))
    mastered_items = [w for w in WORDS if item_key(w) in mastered_keys] + [g for g in GRAMMAR if item_key(g) in mastered_keys]
    st.write(f"암기완료: **{len(mastered_items)}개**")
    if not mastered_items: st.info("아직 암기완료 항목이 없어.")
    else:
        for item in mastered_items:
            if item["kind"] == "word":
                with st.expander(f"[단어] {item['word']}"):
                    st.write(f"읽기: {item['reading']}"); st.write(f"뜻: {item['meaning']}")
                    if st.button(f"암기완료 해제 - {item_key(item)}"):
                        toggle_mastered(item); st.rerun()
            else:
                with st.expander(f"[문법] {item['grammar']}"):
                    st.write(f"뜻: {item['meaning']}")
                    if st.button(f"암기완료 해제 - {item_key(item)}"):
                        toggle_mastered(item); st.rerun()

elif page == "통계":
    st.header("학습 통계")
    total_answered = progress.get("total_answered", 0); total_correct = progress.get("total_correct", 0)
    total_rate = total_correct / total_answered * 100 if total_answered else 0
    c1, c2, c3 = st.columns(3)
    c1.metric("누적 풀이", total_answered); c2.metric("누적 정답", total_correct); c3.metric("정답률", f"{total_rate:.1f}%")
    st.subheader("유형별 정답률")
    mode_stats = progress.get("mode_stats", {})
    if not mode_stats: st.info("아직 풀이 기록이 없어.")
    else:
        for mode, stat in mode_stats.items():
            answered = stat.get("answered", 0); correct = stat.get("correct", 0); rate = correct / answered * 100 if answered else 0
            st.write(f"**{mode}**: {correct} / {answered} ({rate:.1f}%)"); st.progress(rate / 100)
    st.subheader("최근 기록")
    history = progress.get("history", [])[-20:]
    if not history: st.info("최근 기록이 없어.")
    else:
        for h in reversed(history):
            mark = "⭕" if h.get("result") == "correct" else "❌"
            st.write(f"{mark} {h.get('time', '')} / {h.get('mode', '')} / {h.get('question', '')}")
    if st.button("통계 초기화"):
        progress.clear(); progress.update(DEFAULT_PROGRESS); save_all_state(); st.rerun()

elif page == "데이터 확인":
    st.header("데이터 확인")
    tab1, tab2 = st.tabs(["단어", "문법"])
    with tab1:
        st.write(f"단어 총 {len(WORDS)}개")
        search_word = st.text_input("단어 검색", placeholder="일본어 / 읽기 / 뜻 검색")
        filtered = WORDS
        if search_word:
            filtered = [w for w in WORDS if search_word in w.get("word", "") or search_word in w.get("reading", "") or search_word in w.get("meaning", "")]
        st.write(f"검색 결과: {len(filtered)}개")
        for w in filtered[:200]:
            with st.expander(f"{w['word']} / {w['reading']}"):
                st.write(f"뜻: **{w['meaning']}**"); st.write(f"연도: {w.get('year', '')}"); st.write(f"파트: {w.get('part', '')}")
        if len(filtered) > 200: st.info("검색 결과가 많아서 200개까지만 표시했어.")
    with tab2:
        st.write(f"문법 총 {len(GRAMMAR)}개")
        search_grammar = st.text_input("문법 검색", placeholder="문법 / 뜻 검색")
        filtered_g = GRAMMAR
        if search_grammar:
            filtered_g = [g for g in GRAMMAR if search_grammar in g.get("grammar", "") or search_grammar in g.get("meaning", "") or search_grammar in g.get("category", "")]
        st.write(f"검색 결과: {len(filtered_g)}개")
        for g in filtered_g[:200]:
            title = f"{g.get('number', '')} {g['grammar']}" if g.get("number") else g["grammar"]
            with st.expander(title):
                st.write(f"뜻: **{g['meaning']}**")
                if g.get("category"): st.write(f"분류: {g['category']}")
                if g.get("example"): st.write(f"예문: {g['example']}")
                if g.get("example_meaning"): st.write(f"예문 뜻: {g['example_meaning']}")
