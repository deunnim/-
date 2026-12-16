# 단어 정원

중등 기본 DAY 01–50(1,000개), 중등 필수 DAY 01–50(1,200개), 중등 고난도 DAY 01–40(1,200개)의 단어와 표현을 담은 Streamlit 앱입니다. 단어장별로 진행 기록과 오답을 따로 저장하고, 획득한 별은 같은 계정에서 함께 사용합니다.

## 실행

Python 3.10 이상에서 압축을 풀고 아래 명령을 실행하세요.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

기존 GitHub 저장소에 업데이트할 때는 ZIP 안의 `app.py`, `storage.py`, `views.py`, `basic.csv`, `essential.csv`, `words.csv`, `requirements.txt`와 `garden_art/` 폴더를 같은 위치에 올립니다. Streamlit의 메인 파일은 `app.py`입니다. gTTS 발음 기능은 서버에서 Google 음성 서비스에 접속할 수 있을 때 작동합니다.

## 계정과 저장

닉네임이 로그인 아이디입니다. 회원가입 화면에서 닉네임 중복 확인 후 비밀번호를 입력하고 가입합니다. 아이디는 영문 대소문자를 구분하지 않으며, 비밀번호는 솔트와 함께 해시로 저장합니다.

서버에 `vocab_garden.sqlite3`가 자동 생성됩니다. 운영 데이터베이스는 GitHub에 올리지 마세요. 영구 디스크가 있는 호스팅에서는 `VOCAB_DB_PATH` 환경 변수로 해당 디스크 안의 SQLite 파일 경로를 지정할 수 있습니다. Streamlit Community Cloud의 로컬 파일은 앱 재배포나 실행 환경 교체 후 유지가 보장되지 않습니다.

## 교사용 화면

Streamlit Community Cloud의 앱 설정에서 Secrets에 아래 항목을 추가합니다. 예시 문구를 교사만 아는 비밀번호로 바꿉니다. 로컬에서는 같은 이름의 환경 변수로 설정할 수 있습니다.

```toml
VOCAB_TEACHER_PASSWORD = "교사용-비밀번호로-변경"
```

첫 화면에서 **교사용**을 선택해 로그인합니다. 단어장과 DAY를 선택하면 학습 단어, 기억한 단어, 복습 필요 단어, 학습 횟수, 최근 학습 시각을 볼 수 있습니다. 학생별 상세 단어 기록과 전체 요약 CSV를 제공합니다. 예전 DB의 단어별 기록은 그대로 읽을 수 있으며, 풀이 횟수와 최근 시각은 이 버전부터 해당 단어장과 DAY에 연결해 기록합니다.

## 별, 랭킹과 정원

정답 또는 ‘기억했어요’는 별 2개, 오답 또는 ‘다시 보기’는 별 1개를 줍니다. **랭킹**에는 전체 단어장에서 지금까지 획득한 별과 닉네임이 표시됩니다. 5초마다 갱신되고, 별을 사용해도 누적 획득 별 순위는 유지됩니다.

**내 정원 → 식물 상점**에서 원하는 식물을 구매합니다. **화단**에서 보관 중인 식물을 골라 12칸에 심을 수 있습니다. 심긴 식물을 직접 눌러 선택한 뒤, 표시된 빈 흙 칸을 눌러 옮기거나 보관함에 다시 넣을 수 있습니다. 구매와 배치는 모두 계정에 저장됩니다.

## 단어 출처

- 중등 기본 2025 개정 NE능률 세트 [DAY 01–27](https://www.classcard.net/set/25769255) · [DAY 21–50](https://www.classcard.net/set/26733616)

- 중등 필수 2025 개정 NE능률 공식 세트 [DAY 01–25](https://www.classcard.net/set/25665332) · [DAY 26–50](https://www.classcard.net/set/25665339)
- 중등 고난도 2025 개정 NE능률 공식 세트 [DAY 01](https://classcard.net/set/25381056) · [DAY 40](https://classcard.net/set/25381095)
