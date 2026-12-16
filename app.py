import csv
import io
import random
from collections import defaultdict
from html import escape
from pathlib import Path
from uuid import uuid4

import streamlit as st

import storage
import views

ROOT = Path(__file__).resolve().parent
DECKS = {"essential": "중등 필수", "advanced": "중등 고난도"}
FILES = {"essential": "essential.csv", "advanced": "words.csv"}
@st.cache_data
def load_words(deck):
    days = defaultdict(list)
    with (ROOT / FILES[deck]).open(encoding="utf-8-sig", newline="") as file:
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

st.set_page_config(page_title="단어 정원", page_icon="🌷")
session = st.session_state
storage.initialize()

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
    position: relative; overflow: hidden; padding: 1rem 1.35rem;
    background: linear-gradient(112deg, #ffe2ee, #efe3ff 73%, #e0e7ff);
    border: 1px solid #fff; border-radius: 30px;
    box-shadow: 0 9px 26px #886eb318;
}
.hero h1 { color: #36264c; font-size: clamp(1.2rem, 3.8vw, 1.95rem); margin: 0; padding: 0; }
.hero p { color: #644e78; margin: .3rem 0 0; font-size: .85rem; }
.hero-art { position: absolute; right: 1.5rem; bottom: .35rem; font-size: 2.5rem; transform: rotate(-10deg); }
.st-key-mode_picker button, [class*="st-key-day_picker_"] button, .st-key-quiz_type_picker button,
.st-key-deck_picker button, .st-key-account_mode button,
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
.st-key-mode_picker button[kind*="Active"], [class*="st-key-day_picker_"] button[kind*="Active"],
.st-key-deck_picker button[kind*="Active"], .st-key-account_mode button[kind*="Active"],
.st-key-quiz_type_picker button[kind*="Active"], .st-key-direction_picker button[kind*="Active"],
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
.day-stats { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.6rem; }
.day-stat { border:1px solid #e9d9ef; background:#fff7fc; color:#422e59;
    padding:.45rem .7rem; border-radius:14px; display:flex; align-items:center;
    justify-content:space-between; gap:.25rem; }
.day-stat span { font-size:.85rem; }
.day-stat strong { font-size:1.2rem; }
[class*="st-key-plot_"] button {
    background:#e5f3d9; border:1px solid #a7c28e; min-height:62px;
    color:#345432; font-size:1.25rem; border-radius:16px;
}
[class*="st-key-plot_"] button:disabled {
    background:#e5f3d9; border-color:#bbd4a8; color:#345432; opacity:1;
}
[data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"] p,
[data-testid="stMetricLabel"] p { color: #614973; }
[data-testid="stExpander"] details { background: #fff9fb; color: #49355e; border-color: #ebd9ef; border-radius: 14px; }
@media (max-width: 500px) {
    .block-container { padding: 2rem .8rem 2rem; }
    .hero { padding: .65rem .9rem; border-radius: 18px; }
    .hero h1 { font-size: 1.2rem; line-height: 1.25; }
    .hero p { font-size: .76rem; margin-top: .18rem; }
    [class*="st-key-day_picker_"] button { min-height: 42px; padding-inline: .55rem; }
    .hero-art { display: none; }
    .day-stats { gap:.25rem; }
    .day-stat { padding:.2rem .34rem; border-radius:9px; }
    .day-stat span { font-size:.69rem; line-height:1.1; }
    .day-stat strong { font-size:.88rem; }
}
</style>
<section class="hero">
  <h1>단어 정원</h1>
  <p>중등 필수 · 중등 고난도</p>
  <span class="hero-art" aria-hidden="true">🌷</span>
</section>
""", unsafe_allow_html=True)

if session.get("teacher"):
    views.teacher_dashboard(DECKS, load_words)
    st.stop()

if "account" not in session:
    account_mode = st.pills("시작하기", ["로그인", "회원가입", "교사용"], default="로그인",
                            key="account_mode") or "로그인"
    if account_mode == "교사용":
        views.teacher_login()
        st.stop()
    with st.container(key="study_card"):
        with st.form(f"account_{account_mode}", clear_on_submit=False):
            nickname = st.text_input("닉네임(아이디)", max_chars=20)
            password = st.text_input("비밀번호", type="password", max_chars=128)
            check = False
            if account_mode == "회원가입":
                st.caption("닉네임은 2~20자, 비밀번호는 6자 이상으로 만들어 주세요.")
                check = st.form_submit_button("아이디 중복 확인", width="stretch")
            submit = st.form_submit_button(account_mode, type="primary", width="stretch")
        try:
            if check:
                _, checked_handle = storage.nickname_key(nickname)
                if storage.available(nickname):
                    session.checked_handle = checked_handle
                    st.success("사용할 수 있는 닉네임이에요.")
                else:
                    session.pop("checked_handle", None)
                    st.error("이미 사용 중인 닉네임이에요.")
            if submit and account_mode == "회원가입":
                _, handle = storage.nickname_key(nickname)
                if handle != session.get("checked_handle"):
                    st.warning("가입할 닉네임의 중복 확인을 먼저 해 주세요.")
                else:
                    session.account = storage.register(nickname, password)
                    st.rerun()
            if submit and account_mode == "로그인":
                account = storage.authenticate(nickname, password)
                if account:
                    session.account = account
                    st.rerun()
                else:
                    st.error("닉네임이나 비밀번호를 다시 확인해 주세요.")
        except ValueError as error:
            st.error(str(error))
    st.stop()

handle, nickname = session.account
profile_column, logout_column = st.columns([3, 1])
profile_column.write(f"**{nickname}**님의 정원")
if logout_column.button("로그아웃", width="stretch"):
    session.clear()
    st.rerun()

if "reward_message" in session:
    st.toast(session.pop("reward_message"), icon="⭐")

section = st.pills("메뉴", ["학습", "랭킹", "내 정원"], default="학습", key="student_section") or "학습"
if section == "랭킹":
    views.show_leaderboard()
    st.stop()
if section == "내 정원":
    stars, _ = storage.profile(handle, "essential")
    views.show_garden(handle, stars)
    st.stop()

deck = st.pills("단어장", DECKS.keys(), default="essential",
                format_func=DECKS.__getitem__, key="deck_picker") or "essential"
days = load_words(deck)
words = {(day, number): (word, meaning)
         for day, entries in days.items() for number, word, meaning in entries}
stars, records = storage.profile(handle, deck)
st.caption(f"⭐ 사용 가능한 별 {stars}개")

modes = {"단어 카드": "🌷 단어 카드", "랜덤 퀴즈": "✨ 랜덤 퀴즈",
         "오답 복습": "🍑 오답 복습", "단어 목록": "📒 단어 목록"}
mode = st.pills("학습 모드", modes.keys(), default="단어 카드",
                format_func=modes.__getitem__, key="mode_picker") or "단어 카드"

first_day = next(iter(days))
day_key = f"day_picker_{deck}"
last_day_key = f"last_day_{deck}"
day = session.get(day_key) or session.get(last_day_key, first_day)
session[last_day_key] = day
with st.expander(f"DAY 선택 · 현재 DAY {day}", expanded=False):
    st.pills("학습 DAY", days, default=day, key=day_key,
             label_visibility="collapsed", format_func=lambda value: f"DAY {value}")
with st.expander("학습 자료"):
    st.caption("기억 여부와 오답은 닉네임별로 저장돼요.")
    st.download_button("선택 단어장 CSV 받기", (ROOT / FILES[deck]).read_bytes(),
                       f"{deck}_words.csv", mime="text/csv")

day_cards = [(day, number) for number, _, _ in days[day]]
stats = [
    ("DAY 단어", len(day_cards)),
    ("기억함", sum(records.get(card) == "known" for card in day_cards)),
    ("다시 볼 단어", sum(records.get(card) == "retry" for card in day_cards)),
]
st.markdown(
    '<div class="day-stats">' + "".join(
        f'<div class="day-stat"><span>{label}</span><strong>{count}</strong></div>'
        for label, count in stats
    ) + '</div>', unsafe_allow_html=True,
)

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
quiz_type = None
if mode == "랜덤 퀴즈":
    quiz_type = st.pills("문제 유형", ["객관식", "주관식"], default="객관식",
                         key="quiz_type_picker") or "객관식"
    direction = st.pills("퀴즈 방향", ["영어 → 한국어", "한국어 → 영어"],
                         default=direction, key="direction_picker") or direction
context = (deck, day, mode, all_days, direction, quiz_type)
if session.get("context") != context:
    scope = day_cards
    if mode == "오답 복습":
        scope = [card for card, status in sorted(records.items())
                 if status == "retry" and (all_days or card[0] == day)]
    session.context = context
    session.queue = random.sample(scope, len(scope)) if mode == "랜덤 퀴즈" else scope
    session.index = 0
    session.run = uuid4().hex
    session.revealed = False
    session.correct = 0

queue = session.queue
index = session.index
if not queue:
    st.info("복습할 오답이 없어요. ‘다시 보기’를 선택한 단어가 여기에 모여요.")
    st.stop()

if index == len(queue):
    st.progress(1.0)
    result = "개를 맞혔어요." if quiz_type == "객관식" else "개를 기억했어요."
    st.success(f"{mode} 완료 · {session.correct}/{len(queue)}{result}")
    if st.button("한 번 더", type="primary", width="stretch"):
        del session.context
        st.rerun()
    st.stop()

card = queue[index]
card_day, number = card
word, meaning = words[card]
to_english = direction == "한국어 → 영어"
answer = word if to_english else meaning
multiple_choice = quiz_type == "객관식"
question_key = f"{session.run}-{index}"
st.progress(index / len(queue), text=f"{index + 1} / {len(queue)}")

with st.container(key="study_card"):
    prompt = meaning if to_english else word
    st.markdown(
        f'<div class="word-panel"><small>DAY {card_day} · {number:02}</small>'
        f'<h2>{escape(prompt)}</h2></div>',
        unsafe_allow_html=True,
    )
    if multiple_choice and not session.revealed:
        answer_column = 1 if to_english else 2
        prompt_column = 2 if to_english else 1
        entries = days[card_day]
        choices = list(dict.fromkeys(
            entry[answer_column] for entry in entries
            if entry[answer_column].casefold() != answer.casefold()
            and entry[prompt_column].casefold() != prompt.casefold()
        ))
        rng = random.Random(f"{question_key}-{card_day}-{number}-{direction}")
        options = [answer, *rng.sample(choices, min(3, len(choices)))]
        rng.shuffle(options)
        for option_number, option in enumerate(options, 1):
            if st.button(f"{option_number}. {option}", key=f"choice-{question_key}-{option_number}",
                         width="stretch"):
                session.selected_answer = option
                earned = storage.record_practice(handle, deck, card, option == answer, question_key, mode)
                if earned:
                    session.reward_message = f"별 +{earned}"
                session.revealed = True
                st.rerun()
    elif not multiple_choice:
        if quiz_type == "주관식":
            st.text_input("영어 철자" if to_english else "한국어 뜻",
                          key=f"answer-{question_key}", disabled=session.revealed)
        label = "정답 확인" if quiz_type == "주관식" else "뜻 보기"
        if not session.revealed and st.button(label, type="primary", width="stretch"):
            session.revealed = True
            st.rerun()
    if session.revealed:
        if multiple_choice:
            if session.selected_answer == answer:
                st.success("정답이에요!")
            else:
                st.error(f"선택한 답 · {session.selected_answer}")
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
    if multiple_choice:
        if st.button("다음 문제" if index + 1 < len(queue) else "결과 보기",
                     type="primary", width="stretch"):
            remembered = session.selected_answer == answer
        else:
            st.stop()
    else:
        st.caption("떠올린 답을 확인하고 표시하면 다음 카드로 넘어가요.")
        actions = st.columns(2)
        remembered = actions[0].button("기억했어요", type="primary", width="stretch")
        missed = actions[1].button("다시 보기", width="stretch")
        if not (remembered or missed):
            st.stop()
    if not multiple_choice:
        earned = storage.record_practice(handle, deck, card, remembered, question_key, mode)
        if earned:
            session.reward_message = f"별 +{earned}"
    session.correct += int(remembered)
    session.index += 1
    session.revealed = False
    st.rerun()
