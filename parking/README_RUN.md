# 주차장 찾기 도우미 실행 가이드

## 1) 이 폴더에 있어야 하는 파일

- `app.py`
- `requirements.txt`
- `run_app.bat`
- `서울특별시_강남구_공영주차장 정보_20230531 (3).csv`
- `강남구도시관리공단_공영주차장 전기차 충전시설 설치 현황_20251203.csv`

CSV 파일 2개는 `app.py`와 **같은 폴더**에 있어야 합니다.

---

## 2) 가장 쉬운 실행 방법 (원클릭)

1. `run_app.bat` 더블클릭
2. 처음 실행 시 자동으로:
   - 가상환경(`.venv`) 생성
   - 패키지 설치
3. 설치가 끝나면 앱이 실행됩니다.

---

## 3) Cursor에서 수동 실행 방법

Cursor 터미널에서 아래 순서로 실행:

```powershell
cd "c:\Users\01037\OneDrive\Desktop\csv\app.py"
py -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

다음부터는 보통 아래만 하면 됩니다:

```powershell
cd "c:\Users\01037\OneDrive\Desktop\csv\app.py"
.\.venv\Scripts\activate
streamlit run app.py
```

---

## 4) 나중에 그대로 보관/백업하는 방법

아래를 통째로 보관하면 언제든 동일하게 다시 실행 가능합니다:

- 프로젝트 폴더 전체 (`app.py`가 있는 폴더)
- 특히 `app.py`, `requirements.txt`, CSV 2개는 필수

PC를 옮길 때도 폴더째 복사 후 `run_app.bat` 실행하면 됩니다.

---

## 5) 자주 생기는 문제

- `No module named ...`
  - `pip install -r requirements.txt` 다시 실행
- CSV 관련 에러
  - CSV 파일명이 정확한지 확인
  - CSV 파일이 `app.py`와 같은 폴더인지 확인
- 브라우저가 자동으로 안 열림
  - 터미널에 나온 `http://localhost:8501` 주소를 직접 열기
