# 중등 고난도 영어 단어 · Streamlit

능률 VOCA 중등 고난도 2025 개정판의 DAY 01–40 단어와 표현 1,200개가 `words.csv`에 내장되어 있습니다. 단어 카드, 영어↔한국어 랜덤 퀴즈, 오답 복습, DAY별 검색을 제공합니다. 퀴즈는 정답을 확인한 뒤 직접 채점합니다. 오답과 진행 기록은 현재 브라우저 세션에 저장됩니다.

## 실행

Python 3.10 이상에서 ZIP을 풀고 `app.py`가 있는 폴더에서 실행합니다.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

터미널에 나오는 Local URL을 브라우저에서 엽니다. Streamlit Community Cloud에서 사용하려면 ZIP 안의 파일과 폴더를 GitHub 저장소에 올리고 앱의 메인 파일로 `app.py`를 지정합니다.

## 자료

- 영어 표제어 및 한국어 뜻은 클래스카드에 올라온 NE능률 공식 세트(netutor)를 바탕으로 DAY 및 항목 순서에 맞게 정리했습니다. [DAY 01](https://classcard.net/set/25381056) · [DAY 40](https://classcard.net/set/25381095)
- 첨부 MP3는 DAY별 원본 순서를 유지한 채 용량을 줄여 `day_audio/`에 포함했습니다. 앱 상단의 ‘원본 음원 듣기’에서 재생할 수 있습니다.
