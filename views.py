import csv
import hmac
import io
import os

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
    st.caption("두 단어장의 누적 획득 별 기준 · 5초마다 갱신")
    st.button("지금 새로고침", key="refresh_rank")
    rows = storage.leaderboard()
    if not rows:
        st.info("아직 별을 모은 학생이 없어요. 첫 문제를 풀어 보세요!")
        return
    st.dataframe([{"순위": rank, "닉네임": name, "누적 별": stars}
                  for rank, name, stars in rows], hide_index=True, width="stretch")


def show_garden(handle, stars):
    st.subheader("🌱 내 정원")
    st.caption(f"사용 가능한 별 {stars}개")
    tab = st.pills("정원 메뉴", ["화단", "식물 상점"], default="화단", key="garden_tab") or "화단"
    if tab == "식물 상점":
        for species, (icon, name, price) in storage.PLANTS.items():
            with st.container(border=True):
                st.write(f"{icon} **{name}** · 별 {price}개")
                if st.button(f"{name} 구매", key=f"buy_{species}", disabled=stars < price):
                    if storage.buy_plant(handle, species):
                        st.session_state.reward_message = f"{name}을(를) 보관함에 담았어요."
                    else:
                        st.session_state.reward_message = "별이 부족해요."
                    st.rerun()
        return

    plants = storage.garden(handle)
    occupying = {slot: species for _, species, slot in plants if slot is not None}
    labels = {}
    for plant_id, species, slot in plants:
        icon, name, _ = storage.PLANTS[species]
        location = "보관함" if slot is None else f"화단 {slot + 1}번"
        labels[plant_id] = f"{icon} {name} · {location}"
    picked = st.pills("심거나 옮길 식물", labels.keys(), format_func=labels.__getitem__,
                      key="garden_plant") if labels else None
    st.caption("식물을 고른 뒤 비어 있는 화단을 눌러 심거나 옮겨요." if labels
               else "식물 상점에서 별로 꽃을 사면 여기에 심을 수 있어요.")
    for start in range(0, storage.GARDEN_SIZE, 3):
        for slot, column in zip(range(start, start + 3), st.columns(3)):
            species = occupying.get(slot)
            icon = storage.PLANTS[species][0] if species else "▫️"
            name = storage.PLANTS[species][1] if species else "빈 화단"
            if column.button(f"{icon} {slot + 1}", key=f"plot_{slot}", width="stretch",
                             help=name, disabled=picked is None or species is not None):
                if not storage.place_plant(handle, picked, slot):
                    st.session_state.reward_message = "다른 빈 화단을 골라 주세요."
                st.rerun()
    if picked is not None and any(i == picked and slot is not None for i, _, slot in plants):
        if st.button("선택한 식물을 보관함으로"):
            storage.place_plant(handle, picked, None)
            st.rerun()
