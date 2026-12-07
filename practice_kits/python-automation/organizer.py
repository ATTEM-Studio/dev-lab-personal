"""Safe planning exercise. Prints actions; never moves files."""
import csv
from pathlib import Path
import sys


def classify(name: str) -> str:
    extension = Path(name).suffix.lower()
    if extension in {".jpg", ".jpeg", ".png", ".webp"}:
        return "사진"
    if extension in {".pdf", ".txt", ".csv", ".xlsx"}:
        return "문서"
    return "확인 필요"


def plan(names: list[str]) -> list[tuple[str, str]]:
    return [(name, classify(name)) for name in names if name.strip()]


def spreadsheet_safe(value: str) -> str:
    """Keep file names as text when the CSV is opened in a spreadsheet."""
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


if __name__ == "__main__":
    example = ["여행.JPG", "영수증.pdf", "이름없음", "보고서.csv"]
    names = sys.argv[1:] or example
    writer = csv.writer(sys.stdout)
    writer.writerow(["파일 이름", "예상 폴더"])
    writer.writerows((spreadsheet_safe(name), folder) for name, folder in plan(names))
