import csv
import random
from collections import defaultdict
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

st.set_page_config(page_title="중등 고난도 영어 단어", page_icon="📚")
days = load_words()
words = {(day, number): (word, meaning)
         for day, entries in days.items() for number, word, meaning in entries}
session = st.session_state
if "records" not in session:
    session.records = {}

st.title("📚 중등 고난도 영어 단어")
st.caption("능률 VOCA · 2025 개정 · DAY 01–40")
controls = st.columns(2)
day = controls[0].selectbox("학습 범위", days, format_func=lambda value: f"DAY {value}")
mode = controls[1].selectbox("학습 모드", ["단어 카드", "랜덤 퀴즈", "오답 복습", "단어 목록"])
with st.sidebar:
    st.caption("기억 여부와 오답은 현재 접속 중에 저장돼요.")
    st.download_button(
        "전체 단어 CSV 받기", "\ufeff" + (ROOT / "words.csv").read_text(encoding="utf-8"),
        "words.csv", mime="text/csv",
    )

with st.expander(f"DAY {day} 원본 음원 듣기"):
    st.audio((ROOT / "day_audio" / f"{day}.mp3").read_bytes(), format="audio/mpeg")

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

all_days = mode == "오답 복습" and st.checkbox("전체 DAY 오답 모으기")
direction = "영어 → 한국어"
if mode == "랜덤 퀴즈":
    direction = st.radio("퀴즈 방향", ["영어 → 한국어", "한국어 → 영어"], horizontal=True)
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

with st.container(border=True):
    st.caption(f"DAY {card_day} · {number:02}")
    if to_english:
        st.write(meaning)
    else:
        st.subheader(word)
    if mode == "랜덤 퀴즈":
        st.text_input("영어 철자" if to_english else "한국어 뜻",
                      key=f"answer-{session.run}-{index}")
    label = "정답 확인" if mode == "랜덤 퀴즈" else "뜻 보기"
    if not session.revealed and st.button(label, type="primary", width="stretch"):
        session.revealed = True
        st.rerun()
    if session.revealed:
        if to_english:
            st.subheader(word)
        else:
            st.write(meaning)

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
