import base64
import csv
import hmac
import io
import os
from pathlib import Path

import streamlit as st

import storage


def teacher_password():
    value = os.environ.get("VOCAB_TEACHER_PASSWORD")
    if value:
        return value
    try:
        return st.secrets.get("VOCAB_TEACHER_PASSWORD")
    except FileNotFoundError:
        return None


def teacher_login():
    configured = teacher_password()
    if not configured:
        st.info("교사용 화면을 열려면 앱 설정에 교사 비밀번호를 등록해 주세요.")
        return
    with st.form("teacher_login", clear_on_submit=True):
        password = st.text_input("교사 비밀번호", type="password", max_chars=256)
        submit = st.form_submit_button("교사용 로그인", type="primary", width="stretch")
    if submit:
        if hmac.compare_digest(password.encode("utf-8"), str(configured).encode("utf-8")):
            st.session_state.teacher = True
            st.rerun()
        st.error("교사 비밀번호가 맞지 않아요.")


def teacher_dashboard(decks, load_words):
    st.subheader("교사용 학습기록")
    if st.button("교사용 로그아웃"):
        st.session_state.clear()
        st.rerun()
    deck = st.pills("단어장", decks.keys(), default="essential",
                    format_func=decks.__getitem__) or "essential"
    days = load_words(deck)
    day = st.selectbox("기록 범위", ["", *days], format_func=lambda value: f"DAY {value}" if value else "전체 DAY")
    if st.button("기록 새로고침"):
        st.rerun()
    columns = ["닉네임", "학습 단어", "기억함", "복습 필요", "풀이·학습 횟수", "최근 학습(UTC)"]
    rows = storage.teacher_summary(deck, day)
    if not rows:
        st.info("가입한 학생이 아직 없어요.")
        return
    st.dataframe([dict(zip(columns, row)) for row in rows], hide_index=True, width="stretch")
    csv_data = io.StringIO()
    csv.writer(csv_data).writerows([columns, *rows])
    st.download_button("학습기록 CSV 받기", "\ufeff" + csv_data.getvalue(), "learning_records.csv",
                       mime="text/csv")
    st.caption("이 버전부터 풀이 횟수와 최근 학습 시간을 기록해요.")
    selected = st.selectbox("학생별 단어 기록", [row[0] for row in rows], index=None,
                            placeholder="닉네임 선택")
    if selected is None:
        return
    lookup = {(key, number): (word, meaning)
              for key, entries in days.items() for number, word, meaning in entries}
    result = [
        {"DAY": key, "영어": lookup[key, number][0], "뜻": lookup[key, number][1],
         "학습 상태": "기억함" if status == "known" else "복습 필요"}
        for key, number, status in storage.teacher_cards(deck, day, selected)
    ]
    if result:
        st.dataframe(result, hide_index=True, width="stretch")
    else:
        st.info("해당 범위의 기록이 없어요.")


@st.fragment(run_every="5s")
def show_leaderboard():
    st.subheader("🏆 실시간 랭킹")
    st.caption("전체 단어장의 누적 획득 별 기준 · 5초마다 갱신")
    st.button("지금 새로고침", key="refresh_rank")
    rows = storage.leaderboard()
    if not rows:
        st.info("아직 별을 모은 학생이 없어요. 첫 문제를 풀어 보세요!")
        return
    st.dataframe([{"순위": rank, "닉네임": name, "누적 별": stars}
                  for rank, name, stars in rows], hide_index=True, width="stretch")


GARDEN_CSS = """
<style>
.st-key-garden_scene {
  padding: .85rem; border: 2px solid #bddb91; border-radius: 24px;
  background:
    radial-gradient(circle at 7px 8px, #fff5b5 0 1.5px, transparent 2.5px) 0 0/29px 27px,
    repeating-linear-gradient(132deg,#d2ecac 0 16px,#d9f0b9 16px 32px);
  box-shadow: inset 0 -5px #8fae5d35, 0 8px 22px #445e2930;
}
.st-key-garden_scene [data-testid="stVerticalBlock"] { gap: .55rem; }
.st-key-garden_scene [data-testid="stHorizontalBlock"] {
  display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: .55rem;
}
.st-key-garden_scene [data-testid="stColumn"] { width: 100%; min-width: 0; }
.garden-board-label {
  background: #fcf5da; color: #3d4c2e; padding: .32rem .7rem;
  border: 1px solid #b9a773; border-radius: 11px; font-weight: 750;
  display: inline-block; font-size: .85rem;
}
.st-key-garden_scene [class*="st-key-bed_"] button {
  position: relative; isolation: isolate; display: grid; align-content: end;
  min-height: clamp(86px,25vw,126px); width:100%; padding:.2rem .15rem .38rem;
  border: 2px solid #c3976f; border-radius: 15px; color: #65432e;
  background:
    radial-gradient(circle at 4px 5px, #d1a478 0 1.3px, transparent 2px) 0 0/16px 13px,
    radial-gradient(ellipse at 50% 50%, #efd2a8,#e8bc8c 75%,#dfad7e);
  box-shadow: inset 0 -5px #ac795936, 0 3px 0 #9fb86a80;
}
.st-key-garden_scene [class*="st-key-bed_"] button p {
  font-size: clamp(.68rem,2.55vw,.87rem); font-weight: 750; margin:0;
}
.st-key-garden_scene [class*="st-key-bed_"] button::before {
  content:""; position:absolute; pointer-events:none; top:3%;
  left:12%; width:76%; height:75%; background: var(--plant-art) center/contain no-repeat;
  filter: drop-shadow(0 3px 2px #633b3925);
}
.st-key-garden_scene [class*="_empty_"] button::before {
  content: "＋"; display:grid; place-items:center; color:#835f44; font-size:1.4rem;
}
.st-key-garden_scene [class*="_idle_"] button:disabled {
  color:#6d4d36; opacity:1; cursor:default;
}
.st-key-garden_scene [class*="_target_"] button {
  border-style:dashed; border-color:#778649; box-shadow:inset 0 0 0 2px #fff4c2;
}
.st-key-garden_scene [class*="_selected_"] button {
  border-color:#794b9f; box-shadow:inset 0 0 0 2px #fff4ff,0 0 0 2px #d8b2eb;
}
.st-key-garden_scene [class*="_selected_"] button::before { animation: garden-lift .4s ease both; }
.st-key-garden_scene [class*="st-key-bed_"] button:focus-visible { outline:3px solid #623994; outline-offset:2px; }
@keyframes garden-lift { 0% { transform:translateY(3px) scale(.94); } 70% { transform:translateY(-4px) scale(1.06); } }
.garden-shop-art { display:flex; align-items:center; gap:.75rem; color:#503869; }
.garden-shop-art img { width:70px; height:68px; object-fit:contain; background:#f4ebff; border-radius:15px; }
.garden-shop-art p { margin:0; font-size:.9rem; }
@media(max-width:500px) {
  .st-key-garden_scene { padding:.55rem; border-radius:18px; }
  .st-key-garden_scene [data-testid="stHorizontalBlock"] { gap:.32rem; }
  .st-key-garden_scene [class*="st-key-bed_"] button { border-radius:10px; }
}
@media(prefers-reduced-motion:reduce) {
  .st-key-garden_scene [class*="_selected_"] button::before { animation:none; }
}
</style>
"""


@st.cache_data
def plant_art():
    root = Path(__file__).resolve().with_name("garden_art")
    return {
        species: "data:image/png;base64," + base64.b64encode((root / f"{species}.png").read_bytes()).decode()
        for species in storage.PLANTS
    }


def select_garden_plant(plant_id):
    st.session_state.garden_plant = plant_id


def show_garden(handle, stars):
    art = plant_art()
    image_styles = "".join(
        f'[class*="_plant_{species}_"] {{ --plant-art: url("{source}"); }}'
        for species, source in art.items()
    )
    st.markdown(GARDEN_CSS + f"<style>{image_styles}</style>", unsafe_allow_html=True)
    st.subheader("🌱 내 정원")
    st.caption(f"사용 가능한 별 {stars}개")
    tab = st.pills("정원 메뉴", ["화단", "식물 상점"], default="화단", key="garden_tab") or "화단"
    if tab == "식물 상점":
        for species, (_, name, price) in storage.PLANTS.items():
            with st.container(border=True):
                st.markdown(
                    f'<div class="garden-shop-art"><img src="{art[species]}" alt="">'
                    f'<div><strong>{name}</strong><p>별 {price}개</p></div></div>',
                    unsafe_allow_html=True,
                )
                if st.button(f"{name} 구매", key=f"buy_{species}", disabled=stars < price):
                    if storage.buy_plant(handle, species):
                        st.session_state.reward_message = f"{name}을(를) 보관함에 담았어요."
                    else:
                        st.session_state.reward_message = "별이 부족해요."
                    st.rerun()
        return

    plants = storage.garden(handle)
    occupying = {slot: (plant_id, species) for plant_id, species, slot in plants if slot is not None}
    labels = {}
    for plant_id, species, slot in plants:
        icon, name, _ = storage.PLANTS[species]
        location = "보관함" if slot is None else f"화단 {slot + 1}번"
        labels[plant_id] = f"{icon} {name} · {location}"
    picked = st.pills("심거나 옮길 식물", labels.keys(), format_func=labels.__getitem__,
                      key="garden_plant") if labels else None
    if picked is not None:
        st.caption("테두리가 표시된 빈 흙 칸을 눌러 심거나 옮겨요.")
    elif labels:
        st.caption("보관함에서 식물을 고르거나 화단에 심긴 식물을 눌러 보세요.")
    else:
        st.caption("식물 상점에서 별로 식물을 사면 여기에 심을 수 있어요.")

    with st.container(key="garden_scene"):
        st.markdown(f'<div class="garden-board-label">🌿 화단 · {len(occupying)}/{storage.GARDEN_SIZE}</div>',
                    unsafe_allow_html=True)
        for start in range(0, storage.GARDEN_SIZE, 3):
            for slot, column in zip(range(start, start + 3), st.columns(3)):
                plant = occupying.get(slot)
                if plant:
                    plant_id, species = plant
                    _, name, _ = storage.PLANTS[species]
                    state = "selected" if picked == plant_id else "planted"
                    column.button(f"{slot + 1} · {name}", key=f"bed_plant_{species}_{state}_{slot}",
                                  width="stretch", on_click=select_garden_plant, args=(plant_id,))
                    continue
                state = "target" if picked is not None else "idle"
                if column.button(f"{slot + 1} · 빈 흙", key=f"bed_empty_{state}_{slot}",
                                 width="stretch", disabled=picked is None):
                    if storage.place_plant(handle, picked, slot):
                        st.session_state.reward_message = f"{slot + 1}번 화단에 심었어요."
                    else:
                        st.session_state.reward_message = "다른 빈 화단을 골라 주세요."
                    st.rerun()
    if picked is not None and any(i == picked and slot is not None for i, _, slot in plants):
        if st.button("선택한 식물을 보관함으로"):
            storage.place_plant(handle, picked, None)
            st.rerun()
