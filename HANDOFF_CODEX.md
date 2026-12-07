# DEV LAB Codex Handoff

## 목적

DEV LAB은 초보자가 실생활 문제를 직접 자동화하거나 웹·서비스·AI 제품을 만들면서 개발 역량을 쌓는 맞춤형 교육 플랫폼이다. 핵심 원칙은 Zero Friction UX이며, 목표 선택 → 첫 실습 → 자동 저장 → 이해도 확인 → 24주 최종 프로젝트로 이어진다.

## 먼저 읽을 파일

1. `PRD.md` — 제품 요구사항과 전체 아키텍처
2. `README.md` — 실행 방법과 현재 범위
3. `final_projects.json` — 6개 과정별 최종 제품·24주 산출물·통과 기준
4. `server.py` — 인증·API·SQLite·권한·AI 멘토
5. `app.js`, `style.css`, `index.html` — 화면·상태·모바일 UX

## 6개 최종 프로젝트

- `web`: DEV LAB Portfolio & Lead Inbox
- `auto`: FileFlow 업무 자동화 파이프라인
- `ops`: Service Care Console
- `cafe`: CafeFlow 매장 운영 도구
- `professional`: OrderHub 멀티매장 주문 플랫폼
- `ai`: Knowledge Copilot 운영형 RAG

각 프로젝트는 1~6주 제품 골격, 7~12주 데이터·서버, 13~18주 품질·운영, 19~24주 캡스톤·인계로 구성된다. 매 주차에는 작은 제품 변경, 실행 증거, 실패·복구 기록이 있어야 한다.

## 현재 구현된 기능

- 6개 목표 기반 학습 경로
- 과정별 14일 초기 실습
- 과정별 24주 수업과 144개 주차 코드 체크포인트
- 선택형 이해도 평가와 XP·레벨·랭킹
- 차시·코드·작업 기록·주차 노트 자동 저장
- 사용자·과정별 데이터 분리
- 게스트 학습 후 회원 계정 연결
- 선택형 AI 멘토와 로컬 힌트 폴백
- 커뮤니티와 관리자 콘텐츠·과제 검토
- DEV LAB 로봇 캐릭터와 모바일 하단 내비게이션
- 과정별 실행 키트·교재 다운로드

## 실행

```bash
python server.py
```

브라우저에서 `http://127.0.0.1:8000`을 연다. Python 3.11 이상이 필요하며 기본 학습에는 외부 API 키가 필요하지 않다.

## 검증

```bash
node --check app.js
python verify.py
python verify_kits.py
python verify_week_labs.py
python -m compileall -q server.py
```

## 작업 원칙

- 기존 사용자별 진도·자동 저장·권한·모바일 UX를 깨뜨리지 않는다.
- 새 기능은 화면 → API → 서버 검증 → DB → 응답 → 화면 상태까지 연결한다.
- 주차 코드는 완성 제품이 아니라 최종 프로젝트로 확장하는 작은 계약이다.
- Java·Spring·AWS·Kubernetes·실제 AI API의 실환경 검증은 별도 단계다.
- 외부 계정 연결, 유료 API, 공개 배포는 사용자 확인 후 진행한다.
