"""Create readable offline books from the exact lessons served by the web app."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'coursebooks';OUT.mkdir(exist_ok=True)
TRACKS=[('web','01-web','웹 제작'),('auto','02-automation','생활 자동화'),
        ('ops','03-operations','AI 서비스 운영'),('cafe','04-cafe','카페 업무 도구'),
        ('professional','05-professional','전문 개발자'),('ai','06-ai','AI 개발자')]
for course,slug,title in TRACKS:
    raw=json.loads((ROOT/('weeks.json' if course=='cafe' else course+'.json')).read_text(encoding='utf-8'))
    weeks=raw if isinstance(raw,list) else raw['weeks']
    lines=[f'# DEV LAB · {title} 24주 실습 교재','',
           '이 교재는 웹앱의 주차 수업과 같은 본문입니다. 각 주에 개념을 읽고 파일/화면을 만든 다음 정상·실패 입력을 직접 시험하세요.',
           '완료는 자기 기록에 해당하며, 실제 역량 검증에는 코드 리뷰와 독립 프로젝트 평가가 필요합니다.','',
           '## 학습 방법','','1. 주차의 개념을 읽고 실행 전 예상 결과를 적습니다.',
           '2. 따라 할 순서대로 만들고 샘플을 최소 한 번 변경합니다.',
           '3. 실패 사례를 고의로 만들고 통과 기준을 증거로 확인합니다.',
           '4. 만든 파일·명령·입력·출력·수정 내역을 웹앱의 주차 기록에 남깁니다.','']
    for n,w in enumerate(weeks,1):
        a=w['lesson'];lines += [f'## {n:02}주 · {w["title"]}','','### 목표',w['outcome'],'',
            '### 개념',a['explanation'],'',a['body'],'','### 실습 순서','']
        lines += [f'{i}. {step}' for i,step in enumerate(a['walkthrough'],1)]
        lines += ['','### 결과물',a['deliverable'],'']
        if a.get('example'):lines += ['### 예제', '```text',a['example'],'```','']
        if a.get('deepDive'):
            lines += ['### 자세히 읽기',a['deepDive'],'']
        if a.get('lab'):
            lab=a['lab']
            lines += ['### 실행 가능한 주차 코드','',
                      '프로젝트 폴더에서 아래 명령을 실행합니다. Windows에서는 `python`/`node`/`java`가 PATH에 있어야 합니다.',
                      '```sh',lab['command'],'```','',
                      f'예상 출력: `{lab["expected"]}`','',
                      f'원본 파일: `{lab["source"]}`. 아래 코드는 해당 파일의 이번 주차 부분입니다.',
                      f'```{lab["language"]}',lab['code'],'```','',
                      '### 고의로 실패시키기',lab['experiment'],'',
                      '### 이 코드로 확인할 수 있는 범위',lab['scope'],'']
        lines += ['### 흔한 실패',a['pitfall'],'','### 스스로 확인할 기준',a['mastery'],'',
                  '### 기록할 것','실행한 명령·입력·예상 결과·실제 결과·오류와 수정 후 재실행 결과를 적습니다.','']
    (OUT/(slug+'.md')).write_text('\n'.join(lines),encoding='utf-8')
print('Exported six 24-week offline coursebooks.')
