# 괴담출근 LLM Wiki — 과제 B

나무위키 문서 5개의 사용자 제공 RAW를 바탕으로 사건 흐름·인물 관계·세계관과 괴담을 정리한 과제입니다. 전체 스포일러를 포함합니다.

**브라우저에서 읽으려면 [위키_열기.html](위키_열기.html)을 더블클릭하세요.** ZIP을 받았다면 압축을 푼 뒤 엽니다. 첫 화면은 흰색과 회색의 메모장 기록장입니다.

## 웹소설 기록장

첫 화면에서 작품과 회차별 감상을 기록합니다. VS Code식 탐색기와 편집 탭, Wiki 패널을 배치했고 글꼴은 프로젝트에 포함한 림굴(Limgul12)을 사용합니다. 기존 회차 감상은 미리 넣지 않았습니다. 메모는 현재 브라우저의 로컬 저장소에 저장됩니다.

기록장 오른쪽의 **Wiki 검색**에 질문을 입력하면 조사와 말끝을 정리해 `wiki_search` 도구로 관련 문서를 찾습니다. 서버를 사용하면 Solar가 위키 근거로 짧게 답하고 참고 파일을 표시합니다. 서버가 없으면 짧은 근거 발췌만 표시합니다. 저장한 감상 메모는 전송하지 않습니다.

메모를 저장하고 Solar 모델 연결을 사용하려면 프로젝트 루트의 `.env.example`을 `.env`로 복사하고 `UPSTAGE_API_KEY`를 채운 뒤 [`python scripts/serve_viewer.py`](scripts/serve_viewer.py)를 실행하세요. 로컬 `.env`는 `.gitignore`에 있어 저장소에 올라가지 않습니다. Vercel 배포에서는 프로젝트의 **Settings → Environment Variables**에 `UPSTAGE_API_KEY`와 필요하면 `WIKI_MODEL=solar-mini-4-5`를 등록하세요. 키를 코드나 저장소에 넣지 않습니다.

Vercel용 진입점은 [`app.py`](app.py)이며 `requirements.txt`의 FastAPI와 OpenAI SDK를 사용합니다. 이 진입점은 `site/` 화면과 `/api/ask-wiki`를 함께 제공합니다. Vercel의 Environment Variables에 키를 등록한 후 배포하면 `.env` 파일은 필요하지 않습니다.

상단 검색창에 `이강헌`처럼 인물·사건·설정 용어를 입력하고 검색합니다. 문서의 작은 각주 번호를 누르면 근거 설명으로 이동하고, 각주의 자료 ID를 누르면 원문이 열립니다. 각주의 행 번호를 ‘근거 행으로 이동’에 입력하여 대조할 수 있습니다. 검색은 정리 문서 3개의 키워드 검색이며, 검증 질문 화면은 준비된 질문 3개의 답변·근거를 보여 줍니다.

원래 Markdown 문서는 [위키 목차](wiki/index.md)에서 확인합니다. VS Code에서 `Ctrl+Shift+V`로 미리 볼 수도 있습니다.

## 웹 서버와 문서 갱신

로컬 웹 주소로 열려면 작업 폴더에서 `python scripts/serve_viewer.py`를 실행하고 표시되는 `http://127.0.0.1:포트/` 주소를 엽니다. 빈 포트를 자동으로 선택하며 `site/` 폴더만 제공합니다.

Markdown을 수정한 뒤 브라우저 화면을 갱신하려면 `python scripts/build_viewer.py`를 실행합니다. 재생성 도구에 필요한 패키지는 `requirements-viewer.txt`에 기록했습니다. 이미 만들어진 화면을 읽는 데에는 Python이나 패키지 설치가 필요하지 않습니다.

## 구성

- `AGENTS.md`: 분류·문서 형식·출처 규칙.
- `.agents/skills/`: 자료 추가·검색·점검 스킬 3개.
- `raw/`: 기본 원문 5개와 추가 괴담 하위 문서 3개(어둠·재난·권능), [자료 목록](raw/sources.md). 권능은 사용자 채팅 수신 형태 그대로 저장했고 웹 원문 바이트 대조는 하지 않았습니다.
- `wiki/`: 사건 흐름·인물 관계·세계관과 괴담, 목차·변경 기록. 목차에 답이 있는 질문 2개와 답이 없는 질문 1개 및 기대 답변을 수록했습니다.
- [출처 수집기](scripts/collect_source_metadata.py): 승인된 공개 문서 5개의 라이선스·수정 시각을 수집하는 Python 표준 라이브러리 스크립트.
- [수집 기록](outputs/source_metadata.json): HTTP 응답·확인 시각·추출한 라이선스·수정 시각.
- `site/`: 원문·요약 데이터가 포함된 오프라인 브라우저 보기.
- `site/fonts/`: 림굴(Limgul12) 웹폰트와 제작자 제공 SIL OFL 1.1 라이선스.
- `app.py`, `requirements.txt`: Vercel에서 화면과 Solar Wiki API를 제공하는 진입점 및 패키지 목록.
- [브라우저 테스트 기록](outputs/browser-test-report.json): 화면에서 직접 실행한 사용 흐름 13개의 결과.
- `outputs/screenshots/`: 첫 화면·검색·원문 이동·검증 질문의 실제 캡처.
- `tests/test_viewer.py`: 중복 각주 ID, 링크 연결, 원문 보존과 답 없음 표시 회귀 검사. `python -m unittest discover -s tests -v`로 실행합니다.

## 검증과 범위

기본 RAW 본문 5개와 추가 첨부 본문 2개는 사용자 제공 파일과 바이트 단위로 일치합니다. 권능 RAW는 사용자 채팅에 붙여넣은 형태로 저장했으며 웹 페이지와 바이트 단위 대조는 하지 않았습니다. 요약에 출처 각주를 연결하고, 원문의 빈 구간·추측·상충된 설명을 구분했습니다. 소설 플랫폼의 본문과 미수집 하위 문서를 추가 자료로 사용하지 않았습니다.

기본 라이선스와 수정 시각은 5개 페이지의 공개 HTML에서 직접 확인했습니다. 별도의 RAW 주소·일부 버전 고정 주소·외부 인용과 삽화의 개별 조건은 확인이 남아 있으며, 세부 상태는 자료 목록에 기록했습니다. 웹 본문과 보관 RAW의 전체 일치·최신성을 확인한 것으로 표시하지 않습니다.

나무위키 해당 문서 기여자들에게 출처를 표시합니다. 저장소 규칙에 따른 요약 배포 조건은 CC BY-NC-SA 2.0 KR이며, 원문에 표시된 별도 라이선스·인용 조건은 구분해 확인해야 합니다.

## 화면과 백엔드 배포

- [검색 화면 · Vercel](https://hw-llmwiki-front.vercel.app/)
- [백엔드 상태 확인 · Google Compute Engine](http://8.230.24.131:8002/health)

### 실행 화면

![소원권 검색 결과와 note-02 원문 출처](outputs/screenshots/07-vercel-wiki-search.jpg)

### 검색 요청 경로

브라우저는 Vercel의 Next.js 서버에 검색어를 보냅니다. Next.js 서버가 환경 변수에서 서비스 키를 읽고 `X-API-Key` 헤더를 붙여 VM의 FastAPI에 요청합니다. 이 구조로 인증 키를 서버에만 보관하고, 브라우저에는 검색 결과와 출처만 전달합니다.

### 이력서 한 줄

Next.js와 FastAPI로 개발한 위키 검색 서비스를 Vercel과 Google Compute Engine에 분리 배포하고, 서버 간 API 키 인증과 검색 결과의 원문 출처 표시를 구현했습니다.
