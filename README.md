# 단어 정원

중등 필수 DAY 01–50, 중등 고난도 DAY 01–40에 각각 1,200개 단어와 표현을 담은 Streamlit 앱입니다. 두 단어장의 진행 기록과 오답을 따로 저장하고, 별과 식물은 계정 전체에서 모읍니다.

## 실행

Python 3.10 이상에서 압축을 풀고 아래 명령을 실행하세요.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

기존 GitHub 저장소에 업데이트할 때는 ZIP 안의 `app.py`, `storage.py`, `essential.csv`, `words.csv`, `requirements.txt`를 같은 폴더에 올립니다. Streamlit의 메인 파일은 `app.py`입니다. gTTS 발음 기능은 서버에서 Google 음성 서비스에 접속할 수 있을 때 작동합니다.

## 계정과 저장

닉네임이 로그인 아이디입니다. 회원가입 화면에서 닉네임 중복 확인 후 비밀번호를 입력하고 가입합니다. 아이디는 영문 대소문자를 구분하지 않으며, 비밀번호는 솔트와 함께 해시로 저장합니다.

서버에 `vocab_garden.sqlite3`가 자동 생성됩니다. 운영 데이터베이스는 GitHub에 올리지 마세요. 영구 디스크가 있는 호스팅에서는 `VOCAB_DB_PATH` 환경 변수로 해당 디스크 안의 SQLite 파일 경로를 지정할 수 있습니다. Streamlit Community Cloud의 로컬 파일은 앱 재배포나 실행 환경 교체 후 유지가 보장되지 않습니다.

## 별과 정원

문제나 카드를 마칠 때 정답 또는 ‘기억했어요’는 별 2개, 오답 또는 ‘다시 보기’는 별 1개를 줍니다. 같은 화면에서 이미 채점한 문제는 중복으로 적립되지 않습니다. 새로 연습하면 다시 별을 모을 수 있습니다.

## 단어 출처

- 중등 필수 2025 개정 NE능률 공식 세트 [DAY 01–25](https://www.classcard.net/set/25665332) · [DAY 26–50](https://www.classcard.net/set/25665339)
- 중등 고난도 2025 개정 NE능률 공식 세트 [DAY 01](https://classcard.net/set/25381056) · [DAY 40](https://classcard.net/set/25381095)
