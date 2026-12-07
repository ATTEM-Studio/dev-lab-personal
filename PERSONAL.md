# DEV LAB Personal 0.1
## Windows 첫 실행
Python 3.11 이상을 설치한 뒤 ZIP을 풀고 `start-personal-windows.bat`를 열어요. 혹은 로컬 Codex에서 소스 폴더를 열고 이렇게 말하세요.
> AGENTS.md에 따라 DEV LAB을 내 PC에서 실행하고 첫 수업을 시작해줘. 목적은 고객사 데이터를 다루는 AX 실무이고, 하루 20분씩 할 거야.
별도 API 키나 pip 설치가 필요 없는 첫 단계예요. 브라우저가 안 열리면 실행 창이 알려준 주소를 여세요. macOS/Linux에서는 `python3 personal_start.py`를 실행하세요. 포트가 사용 중이면 `--port 8001`을 붙이세요. 포트, 브라우저 프로필이 달라지면 별도의 학습 기록으로 표시될 수 있어요.
[첫 수업 가이드](personal/labs/FIRST-SESSION.md)에서 20·45·90분 선택과 도구 실험을 확인하세요.

## 포함 범위
- 생활·업무 자동화 8주, 정통 풀스택·DevOps 24주, AX 업무혁신 12주. 기존 앱의 6개 경로도 그대로 접근 가능.
- 과정별 첫 주 로컬 스타터와 실패 입력 검증. 첫 실행: `python personal/labs/starter.py automation` (또는 `fullstack`, `ax`). 독립 검증: `python personal/labs/test_labs.py`.
- 이후 주차는 개념·실습·실패 진단·통과 증거로 구성한 안내형 교육. 캡스톤 완성 코드, 모든 도구 실계정 연동 및 전문학원 시간·숙련도 등가 보장은 포함하지 않음.
- 실무 도구 13종 실습 안내. Java/Maven, Docker, Playwright 등 후속 과제에 필요한 도구는 해당 주차에서만 설치. 외부 서비스 과제는 로컬·가상 데이터 실습을 먼저 수행.
- 브라우저 자체 점검과 Codex 진행 노트는 자동 동기화되지 않음. 실제 고객 데이터·외부 발송 금지. 기존 앱에 포함된 외부 AI 브리지는 선택 기능이며 개인용 화면에는 자동 전송이 없음.
