# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Read-only lookup of personal landing references. Never accept filesystem paths."""
import json
import re
import unicodedata
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

ROOT = Path(__file__).resolve().parents[3] / "reference" / "design"
server = FastMCP("personal-design")


def preferences():
    text = (ROOT / "landing-refs.md").read_text(encoding="utf-8")
    for section in text.split("\n## "):
        if section.startswith("직접 발견하는 랜딩 인터랙션"):
            return section.partition("\n")[2].strip()
    raise ValueError("랜딩 인터랙션 섹션을 찾을 수 없습니다.")


def words(value):
    return re.findall(r"[a-z0-9가-힣]+", unicodedata.normalize("NFKC", value).casefold())


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def get_design(query: str = "", id: str = "") -> dict[str, object]:
    """랜딩 페이지를 설계하기 전에 개인 취향과 사례를 조회한다. 업무 앱에는 적용하지 않는다. query로 검색하거나 비워서 목록을 보고, id로 디자인 토큰·원본 링크·선호를 확인한다."""
    if len(query) > 150 or len(id) > 60:
        raise ValueError("query는 150자, id는 60자 이내로 입력하세요.")
    catalog = json.loads((ROOT / "landing-catalog.json").read_text(encoding="utf-8"))
    if id.strip():
        for row in catalog:
            if row["id"] == id.strip().lower():
                return {"reference": {k: v for k, v in row.items() if k != "tags"},
                        "preferences": preferences()}
        return {"error": "unknown_id", "available": [r["id"] for r in catalog]}

    common = {"랜딩", "랜딩페이지", "페이지", "landing", "page", "디자인", "design", "ui", "참고", "추천", "레퍼런스"}
    terms = set(words(query)) - common
    ranked = []
    for row in catalog:
        name = set(words(row["id"] + " " + row["name"]))
        keywords = set(words(" ".join(row["tags"]) + " " + row["when"]))
        score = 4 * len(terms & name) + len(terms & keywords)
        if not terms or score:
            ranked.append((score, {key: row[key] for key in ("id", "name", "when")}))
    ranked.sort(key=lambda pair: -pair[0])
    return {"matches": [item for _, item in ranked],
            "next": "id로 상세 조회" if ranked else "검색어를 줄이거나 인자 없이 목록 조회"}


if __name__ == "__main__":
    server.run(transport="stdio")
