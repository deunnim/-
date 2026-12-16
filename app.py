import csv
import io
import random
from collections import defaultdict
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent

@st.cache_data
def load_words():
    days = defaultdict(list)
    with (ROOT / "words.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            days[row["day"]].append((int(row["number"]), row["word"], row["meaning"]))
    return dict(days)

@st.cache_data(max_entries=256, show_spinner=False)
def pronunciation(word):
    from gtts import gTTS, gTTSError

    output = io.BytesIO()
    try:
        gTTS(text=word, lang="en", timeout=(3, 6)).write_to_fp(output)
    except gTTSError as error:
        raise RuntimeError("Pronunciation service unavailable") from error
    return output.getvalue()

st.set_page_config(page_title="중등 고난도 영어 단어", page_icon="📚")
days = load_words()
words = {(day, number): (word, meaning)
         for day, entries in days.items() for number, word, meaning in entries}
session = st.session_state
if "records" not in session:
    session.records = {}

st.markdown("""
<style>
:root {
    color-scheme: light;
}
.stApp {
    background: radial-gradient(ellipse at 5% 0%, #fce5ef 0%, transparent 42%),
                radial-gradient(ellipse at 95% 22%, #e7ddff 0%, transparent 44%), #fffbf8;
    color: #302544;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 810px; padding: 3rem 1.15rem 3rem; }
.hero {
    position: relative; overflow: hidden; padding: 1.6rem 1.65rem;
    background: linear-gradient(112deg, #ffe2ee, #efe3ff 73%, #e0e7ff);
    border: 1px solid #fff; border-radius: 30px;
    box-shadow: 0 9px 26px #886eb318;
}
.hero h1 { color: #36264c; font-size: clamp(1.55rem, 5.5vw, 2.55rem); margin: 0; padding: 0; }
.hero p { color: #644e78; margin: .4rem 0 0; }
.hero-art { position: absolute; right: 1.5rem; bottom: .35rem; font-size: 3.4rem; transform: rotate(-10deg); }
.st-key-mode_picker button, .st-key-day_picker button, .st-key-range_picker button,
.st-key-direction_picker button, .st-key-review_picker button {
    border: 1px solid #e4d5f0 !important; border-radius: 14px !important;
    background: #fffafc !important; color: #503869 !important; min-height: 44px;
    box-shadow: 0 2px 0 #e8dbf1;
}
.stButton button:hover, [data-testid="stButtonGroup"] button:hover {
    filter: brightness(.96);
}
[data-testid="stButtonGroup"] button[aria-pressed="true"],
[data-testid="stButtonGroup"] button[class*="Active"],
.st-key-mode_picker button[kind*="Active"], .st-key-day_picker button[kind*="Active"],
.st-key-range_picker button[kind*="Active"], .st-key-direction_picker button[kind*="Active"],
.st-key-review_picker button[kind*="Active"] {
    background: #6944a1 !important; color: #fff !important; border-color: #6944a1 !important;
}
.st-key-study_card {
    background: #fff9f3; border: 1px solid #f2dccc; border-radius: 26px;
    box-shadow: 0 8px 24px #8d5c9220; padding: clamp(.8rem, 3vw, 1.5rem);
}
.word-panel { padding: 1rem .65rem; text-align: center; overflow-wrap: anywhere; }
.word-panel small { color: #735889; font-weight: 700; }
.word-panel h2 { color: #3e285e; margin: .35rem 0 0; font-size: clamp(1.5rem, 6vw, 2.8rem); padding: 0; }
.answer-panel { background: #f0e8ff; color: #39275a; border-radius: 15px; padding: .85rem 1rem; }
.answer-panel p { margin: .15rem 0 0; }
.stButton button, .stDownloadButton button { border-radius: 14px; min-height: 44px; font-weight: 650; }
.stButton button[kind="primary"] { background: #6944a1; border-color: #6944a1; color: white; }
[data-testid="stMetric"] { border: 1px solid #e9d9ef; background: #fff7fc; color: #422e59;
    padding: .65rem .8rem; border-radius: 16px; }
[data-testid="stMetricValue"] { font-size: 1.45rem; }
[data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"] p,
[data-testid="stMetricLabel"] p { color: #614973; }
[data-testid="stExpander"] details { background: #fff9fb; color: #49355e; border-color: #ebd9ef; border-radius: 14px; }
@media (max-width: 500px) {
    .block-container { padding-top: 2.4rem; }
    .hero { padding: 1.2rem; }
    .hero-art { display: none; }
}
</style>
<section class="hero">
  <h1>중등 고난도 영어 단어</h1>
  <p>능률 VOCA · 2025 개정</p>
  <span class="hero-art" aria-hidden="true">📚</span>
</section>
""", unsafe_allow_html=True)

modes = {"단어 카드": "🌷 단어 카드", "랜덤 퀴즈": "✨ 랜덤 퀴즈",
         "오답 복습": "🍑 오답 복습", "단어 목록": "📒 단어 목록"}
mode = st.pills("학습 모드", modes.keys(), default="단어 카드",
                format_func=modes.__getitem__, key="mode_picker") or "단어 카드"

ranges = [list(days)[start:start + 10] for start in range(0, len(days), 10)]
range_index = st.pills(
    "DAY 구간", range(len(ranges)), default=0, key="range_picker",
    format_func=lambda index: f"{ranges[index][0]}–{ranges[index][-1]}",
)
range_index = 0 if range_index is None else range_index
if session.get("active_range") != range_index:
    session.active_range = range_index
    session.day_picker = ranges[range_index][0]
day = st.pills("학습 DAY", ranges[range_index], key="day_picker",
               format_func=lambda value: f"DAY {value}") or ranges[range_index][0]
with st.expander("학습 자료"):
    st.caption("기억 여부와 오답은 현재 접속 중에 저장돼요.")
    st.download_button("전체 단어 CSV 받기", (ROOT / "words.csv").read_bytes(),
                       "words.csv", mime="text/csv")

day_cards = [(day, number) for number, _, _ in days[day]]
metrics = st.columns(3)
metrics[0].metric("DAY 단어", len(day_cards))
metrics[1].metric("기억함", sum(session.records.get(card) == "known" for card in day_cards))
metrics[2].metric("다시 볼 단어", sum(session.records.get(card) == "retry" for card in day_cards))

if mode == "단어 목록":
    session.pop("context", None)
    query = st.text_input("영어 또는 한국어로 검색").strip().casefold()
    results = [{"번호": number, "영어": word, "한국어 뜻": meaning}
               for number, word, meaning in days[day]
               if query in word.casefold() or query in meaning.casefold()]
    if results:
        st.dataframe(results, hide_index=True, width="stretch")
    else:
        st.info("검색 결과가 없어요.")
    st.stop()

all_days = False
if mode == "오답 복습":
    review_scope = st.pills("복습 범위", ["선택 DAY", "전체 DAY"], default="선택 DAY",
                           key="review_picker")
    all_days = review_scope == "전체 DAY"
direction = "영어 → 한국어"
if mode == "랜덤 퀴즈":
    direction = st.pills("퀴즈 방향", ["영어 → 한국어", "한국어 → 영어"],
                         default=direction, key="direction_picker") or direction
context = (day, mode, all_days, direction)
if session.get("context") != context:
    scope = day_cards
    if mode == "오답 복습":
        scope = [card for card, status in sorted(session.records.items())
                 if status == "retry" and (all_days or card[0] == day)]
    session.context = context
    session.queue = random.sample(scope, len(scope)) if mode == "랜덤 퀴즈" else scope
    session.index = 0
    session.run = session.get("run", 0) + 1
    session.revealed = False
    session.correct = 0

queue = session.queue
index = session.index
if not queue:
    st.info("복습할 오답이 없어요. ‘다시 보기’를 선택한 단어가 여기에 모여요.")
    st.stop()

if index == len(queue):
    st.progress(1.0)
    st.success(f"{mode} 완료 · {session.correct}/{len(queue)}개를 기억했어요.")
    if st.button("한 번 더", type="primary", width="stretch"):
        del session.context
        st.rerun()
    st.stop()

card = queue[index]
card_day, number = card
word, meaning = words[card]
to_english = direction == "한국어 → 영어"
st.progress(index / len(queue), text=f"{index + 1} / {len(queue)}")

with st.container(key="study_card"):
    prompt = meaning if to_english else word
    st.markdown(
        f'<div class="word-panel"><small>DAY {card_day} · {number:02}</small>'
        f'<h2>{escape(prompt)}</h2></div>',
        unsafe_allow_html=True,
    )
    if mode == "랜덤 퀴즈":
        st.text_input("영어 철자" if to_english else "한국어 뜻",
                      key=f"answer-{session.run}-{index}")
    label = "정답 확인" if mode == "랜덤 퀴즈" else "뜻 보기"
    if not session.revealed and st.button(label, type="primary", width="stretch"):
        session.revealed = True
        st.rerun()
    if session.revealed:
        answer = word if to_english else meaning
        st.markdown(
            f'<div class="answer-panel"><strong>정답</strong><p>{escape(answer)}</p></div>',
            unsafe_allow_html=True,
        )
    if mode != "랜덤 퀴즈" or session.revealed:
        audio_key = (session.run, index)
        if st.button("🔊 발음 듣기", key="pronounce_word"):
            try:
                with st.spinner("발음을 불러오는 중이에요…"):
                    audio_data = pronunciation(word)
            except ImportError:
                st.error("배포 환경의 requirements.txt에 gTTS가 필요해요.")
            except (RuntimeError, OSError):
                st.warning("발음을 불러오지 못했어요. 잠시 뒤 버튼을 다시 눌러 주세요.")
            else:
                session.pronunciation_result = (audio_key, audio_data)
        audio_result = session.get("pronunciation_result")
        if audio_result and audio_result[0] == audio_key:
            st.audio(audio_result[1], format="audio/mpeg", autoplay=True)


if session.revealed:
    st.caption("떠올린 답을 확인하고 표시하면 다음 카드로 넘어가요.")
    actions = st.columns(2)
    remembered = actions[0].button("기억했어요", type="primary", width="stretch")
    missed = actions[1].button("다시 보기", width="stretch")
    if remembered or missed:
        session.records[card] = "known" if remembered else "retry"
        session.correct += int(remembered)
        session.index += 1
        session.revealed = False
        st.rerun()
