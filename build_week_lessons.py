"""Attach the runnable 24-week checkpoints to the six course JSON files.

Run after content_builder.py and before export_coursebooks.py.
"""
import ast
import json
import re
from pathlib import Path
from week_labs.teaching_notes import NOTES

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "web": ("web.js", "javascript", "node week_labs/web.js {week}"),
    "auto": ("auto.py", "python", "python -m week_labs.auto {week}"),
    "ops": ("ops.py", "python", "python -m week_labs.ops {week}"),
    "cafe": ("cafe.py", "python", "python -m week_labs.cafe {week}"),
    "professional": ("Professional.java", "java", "java week_labs/Professional.java {week}"),
    "ai": ("ai.py", "python", "python -m week_labs.ai {week}"),
}
PROJECT_FILES = {
    "web": "practice_kits/web-portfolio/index.html",
    "auto": "practice_kits/python-automation/organizer.py",
    "ops": "practice_kits/service-ops/backup.py",
    "cafe": "practice_kits/cafe-orders/cafe.py",
    "professional": "practice_kits/java-orders/Main.java",
    "ai": "practice_kits/python-ai/mentor.py",
}


def examples(source, language):
    lines = source.splitlines()
    if language == "python":
        tree = ast.parse(source)
        return {int(node.name[1:]): "\n".join(lines[node.lineno - 1:node.end_lineno])
                for node in tree.body if isinstance(node, ast.FunctionDef) and re.fullmatch(r"w\d\d", node.name)}
    prefix = r"^function w(\d\d)\(" if language == "javascript" else r"^  static void w(\d\d)\("
    starts = [(i, int(m.group(1))) for i, line in enumerate(lines) if (m := re.match(prefix, line))]
    result = {}
    for pos, (start, week) in enumerate(starts):
        end = starts[pos+1][0] if pos+1 < len(starts) else len(lines)
        block = "\n".join(lines[start:end]).strip()
        if week == 24:
            block = block.split("\nconst week=", 1)[0].split("\n  public static void main", 1)[0].strip()
        result[week] = block
    return result


for track, (source_name, language, command) in SOURCES.items():
    path = ROOT / ("weeks.json" if track == "cafe" else f"{track}.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    weeks = document if isinstance(document, list) else document["weeks"]
    source = (ROOT / "week_labs" / source_name).read_text(encoding="utf-8")
    code = examples(source, language)
    if len(weeks) != 24 or set(code) != set(range(1, 25)):
        raise ValueError(f"{track}: 24 distinct runnable labs required")
    for n, week in enumerate(weeks, 1):
        chapter = week["lesson"]
        steps = chapter["walkthrough"]
        chapter["lab"] = {
            "language": language,
            "command": command.format(week=n),
            "source": f"week_labs/{source_name}",
            "projectFile": PROJECT_FILES[track],
            "code": code[n],
            "expected": f"WEEK {n:02d}: 정상·실패 경계 확인 통과",
            "experiment": f"코드를 실행하기 전에 {steps[0]} 결과를 예상해 보세요. 실행 후 {steps[-1]}에 해당하는 값이나 입력 하나를 바꾸고 다시 실행하세요. assert/check가 실패하는 이유와 수정 후 출력을 기록하세요.",
            "failure": chapter["pitfall"],
            "scope": f"로컬에서 하나의 계약을 확인하는 축소 실습입니다. 다음으로 {PROJECT_FILES[track]}에 이번 주 결과물을 구현하고 실제 화면·DB·환경에서 다시 검증하세요.",
        }
        chapter["deepDive"] = (
            NOTES[track][n-1] + " "
            f"이번 주의 문제는 ‘{week['outcome']}’입니다. 먼저 입력과 결과를 구분하세요. "
            f"{chapter['body']} 코드에서는 정상 입력에 대한 확인과 잘못된 상태를 막는 확인을 찾습니다. "
            f"실행 전에는 예상 출력과 실패할 입력을 기록하고, 실행 후에는 어떤 조건문 또는 자료 구조가 결과를 바꿨는지 한 줄씩 추적하세요. "
            f"{chapter['pitfall']} 이 실패가 생기면 원본 데이터를 보존하고 입력값·재현 단계·수정 후 결과를 남깁니다. "
            f"마지막에는 ‘{chapter['mastery']}’라는 통과 기준을 자신의 결과물에 적용해 보세요. 제공된 코드는 한 가지 계약의 출발점이며 완성 제품은 아닙니다."
        )
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print("Integrated 144 runnable checkpoints and guided explanations into course JSON.")
