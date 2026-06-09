# LBC (Longevity Bio Care)

AI 피부·노화 진단 기반 개인화 솔루션 플랫폼 (모바일 웹) — MVP

> 전체 기획은 [`prd.md`](./prd.md), 작업 규칙은 [`CLAUDE.md`](./CLAUDE.md) 참고.

## 현재 진행 상황

- ✅ **P1 — 백엔드 스캐폴딩 + 진단 입력(기능 F1)**: 완료
- ✅ **P2 — 추천 엔진 + 화이트리스트(기능 F3)**: 완료
- ✅ **P3 — 5블록 설득 리포트(기능 F4)**: 완료
- ✅ **P4 — 화면(S-001~S-006) + 추천↔광고 분리(기능 F5)**: 완료
- ✅ **P5 — 피드백 로그·집계 + 마이페이지/재진단(기능 F6) + 단독 실행**: 완료

## P1에서 만든 것

사진을 받아 **등급("색소: 중등도(추정)") + 신뢰도**를 돌려주는 진단 API.
(절대 점수가 아님 / 추론 전용 / 가중합 융합 없음)

**진단 모델:** 이전 작업물의 학습된 **EfficientNet-B0**(NIA 피부 측정 데이터 학습)을
재사용한다. 모델은 색소·주름·탄력·수분·모공을 0~1로 출력하고, 이를 **등급 구간**으로
변환해 보여준다(점수화·합산하지 않음). 모델 파일이 없으면 임시 추론으로 자동 대체된다.
- 모델 파일 위치: `backend/ai_models/face_model/face_efficientnet_b0_ft.pt`

| API | 설명 |
| --- | --- |
| `GET /health` | 서버 상태 확인 |
| `POST /diagnosis` | 이미지+설문+환경 → 진단 등급·품질Q 반환 |
| `GET /diagnosis/{id}` | 저장된 진단 결과 조회 |
| `POST /recommendations` | diagnosis_id → 추천/참고 성분 목록 산출 |
| `GET /recommendations/{diagnosis_id}` | 저장된 추천 목록 조회 |
| `POST /reports/generate` | recommendation_id → 5블록 설득 리포트 + 납득의 다리 |
| `GET /listings?category=` | 카테고리별 광고(AdListing) 목록 — ★추천과 분리 |
| `POST /feedback` | 사용자 액션 기록(조회/클릭/구매/미션완료/만족도/재진단변화) |
| `GET /feedback/stats` | (상태→추천)별 채택률·만족도 기초 집계 |
| `GET /diagnosis/compare` | 재진단 변화추적(조건 충족 시) |

## P2에서 만든 것

진단 등급을 받아 **추천 성분(화이트리스트·근거 있음)**과 **참고 성분(근거 제한적)**을
구분해 돌려주는 추천 엔진. 광고는 순위에 개입하지 않는다.
- 성분 화이트리스트: `data/whitelist_cosmetic.csv` (색소·수분 핵심 성분 10개)

## P3에서 만든 것

Claude API로 추천 성분마다 **5블록 설득 리포트**(①진단연결 ②효능 ③원리+모식도
④근거 ⑤사용맥락)와 **"납득의 다리"** 전환 카피를 생성한다.
- ④ 근거는 **화이트리스트 출처(source_refs)만** 인용(출처 환각 차단)
- **작성 LLM ①②③⑤ / 검토 LLM(표현 점검) 분리**
- 효능 표현은 **기능성 심사품에만** 허용
- **API 키는 `.env`로 관리**(코드에 직접 안 넣음). 키가 없으면 **mock 리포트**로
  오프라인 동작 → 노트북 단독 데모 가능

### API 키 설정 (선택)

```powershell
cd "C:\kaist LBC project\backend"
copy .env.example .env       # 만들어진 .env 파일을 열어
# ANTHROPIC_API_KEY=sk-ant-... 한 줄을 채우면 실제 Claude 호출로 전환
```
`.env`는 `.gitignore`로 제외되어 Git에 올라가지 않는다.

## P4에서 만든 것

사용자가 보는 **모바일 웹 화면**(React + Vite + TypeScript)과 광고 영역 분리.
- 화면: S-001 온보딩 → S-002 촬영 → S-003 설문 → S-004 1단계 리포트(제품 없음)
  → S-005 솔루션 허브 → S-006 카테고리 상세
- **추천 영역 ↔ 광고 영역 물리 분리**: 광고는 별도 표(`AdListing`)·별도 API(`/listings`),
  화면에서 "광고" 라벨, **시술은 "정보 제공"만**
- **병원 광고는 월정액만** 저장 허용(정률 과금은 DB 저장 거부 — 의료법)
- S-006은 **2층 구조**(상층 5블록 설명 / 하층 기본 정보), 추천·참고 성분 구분,
  화장품만 충실 / 나머지 5개 카테고리는 샘플
- 키오스크 데모용 "샘플 사진으로 진행" 버튼 제공(카메라 없이 시연)

### 프론트엔드(화면) 실행 방법

```powershell
# (최초 1회) 프론트엔드 패키지 설치
cd "C:\kaist LBC project\frontend"
npm install

# 개발 서버 실행 (백엔드가 8000에서 켜져 있어야 함)
npm run dev
```
실행 후 브라우저에서 **http://localhost:5173** 접속 → 모바일 화면이 보입니다.
(백엔드는 아래 "실행 방법"으로 먼저 켜고, 성분·광고 적재 `data\seed_db.py`도 1회 실행)

## P5에서 만든 것

피드백 루프와 마무리.
- **피드백 로깅(F6)**: S-006 조회·클릭·구매·만족도(👍/👎), S-007 미션완료, S-008 재진단변화
  → `FeedbackEvent`(★Recommendation만 참조, 광고 미참조)로 기록
- **기초 집계**: `(상태→추천)별 채택률·만족도` — 마이페이지에서 확인
- **진단 모델 재학습 금지**(설계 제약 7) — 피드백은 추천·설명 개선에만 사용
- **S-007 마이페이지·미션**, **S-008 재진단 변화추적**(촬영 조건 불일치 시 비교 생략)
- **단독 실행 패키징**: `run_demo.bat`(노트북 1대, 인터넷 불필요)

### 키오스크 데모 한 번에 실행

탐색기에서 **`run_demo.bat`** 더블클릭 → 백엔드·프론트엔드가 함께 켜지고
브라우저(http://localhost:5173)가 자동으로 열립니다.

### 클라우드 배포 (선택) — 백엔드 Railway / 프론트 Vercel

- 백엔드: 서비스 Root = `backend/`, `Procfile`로 자동 실행
  (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`). DB가 비면 **자동 시드**.
  무거운 torch는 배포 의존성에서 제외 → 진단은 임시(stub)로 동작(머니퍼널 정상).
- 프론트: 서비스 Root = `frontend/`, Vite 프리셋. 환경변수 **`VITE_API_BASE`**에
  배포된 백엔드 URL을 넣는다.

## 실행 방법 (Windows · 백엔드)

```powershell
# 1) 백엔드 폴더로 이동
cd "C:\kaist LBC project\backend"

# 2) (최초 1회) 가상환경 만들고 패키지 설치
python -m venv .venv
# torch/torchvision은 CPU 전용 휠로 먼저 설치
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3) (최초 1회) 성분 화이트리스트를 DB에 적재
cd "C:\kaist LBC project"
backend\.venv\Scripts\python.exe data\seed_db.py

# 4) 서버 실행
cd "C:\kaist LBC project\backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

실행 후 브라우저에서 **http://localhost:8000/docs** 접속 →
버튼을 눌러 사진을 올리고 진단 결과를 직접 확인할 수 있습니다.

## 테스트 실행

```powershell
cd "C:\kaist LBC project\backend"
.\.venv\Scripts\python.exe -m pytest -v
```
