"""Offline retrieval exercise. Uses words in the policy, no external model calls."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Passage:
    source: str
    text: str


DOCUMENTS = [
    Passage("manual-01", "주문 취소는 제조 시작 전까지 가능합니다."),
    Passage("manual-02", "하단점 영업시간은 오전 9시부터 오후 9시까지입니다."),
    Passage("manual-03", "재고가 없으면 결제 전에 품절 안내를 표시합니다."),
]


def terms(text: str) -> set[str]:
    return set(re.findall(r"[가-힣A-Za-z0-9]+", text.lower()))


def answer(question: str, documents: list[Passage]) -> dict[str, str | None]:
    query = terms(question)
    ranked = sorted(documents, key=lambda row: len(query & terms(row.text)), reverse=True)
    if not ranked or not query or len(query & terms(ranked[0].text)) == 0:
        return {"answer": "근거를 찾지 못했습니다. 담당자에게 확인해 주세요.", "source": None}
    passage = ranked[0]
    return {"answer": passage.text, "source": passage.source}


if __name__ == "__main__":
    for question in ("주문 취소는 언제 가능해요?", "하단점 영업시간은?", "주차 요금은?"):
        print(question, answer(question, DOCUMENTS))
