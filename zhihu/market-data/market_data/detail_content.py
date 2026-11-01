from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup


RESPONSIBILITY_HEADINGS = (
    "工作职责",
    "岗位职责",
    "职位职责",
    "主要职责",
    "工作内容",
    "岗位内容",
    "职位描述",
)
REQUIREMENT_HEADINGS = (
    "任职要求",
    "任职资格",
    "岗位要求",
    "职位要求",
    "任职条件",
    "资格要求",
)
BENEFIT_HEADINGS = ("福利待遇", "薪酬福利", "我们提供", "岗位福利")
ALL_HEADINGS = RESPONSIBILITY_HEADINGS + REQUIREMENT_HEADINGS + BENEFIT_HEADINGS


def clean_detail_text(value: Any) -> str:
    text = str(value or "").replace("\u00a0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def html_to_detail_text(html: str) -> str:
    """Convert captured rendered HTML into conservative visible source text."""

    soup = BeautifulSoup(str(html or ""), "html.parser")
    for node in soup.select("script,style,noscript,svg,template"):
        node.decompose()
    return clean_detail_text(soup.get_text("\n", strip=True))


def _section_pattern() -> re.Pattern[str]:
    headings = "|".join(re.escape(item) for item in sorted(ALL_HEADINGS, key=len, reverse=True))
    return re.compile(rf"(?P<heading>{headings})\s*[:\uff1a]?\s*", re.IGNORECASE)


SECTION_PATTERN = _section_pattern()


def split_detail_sections(detail_text: str) -> dict[str, str]:
    """Split only explicit source headings; never infer facts absent from the page."""

    text = clean_detail_text(detail_text)
    matches = list(SECTION_PATTERN.finditer(text))
    if not matches:
        return {}
    sections: dict[str, list[str]] = {}
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        value = clean_detail_text(text[start:end]).strip(" -\uff0d|\uff5c")
        if not value:
            continue
        heading = match.group("heading")
        if heading in RESPONSIBILITY_HEADINGS:
            key = "responsibilities"
        elif heading in REQUIREMENT_HEADINGS:
            key = "requirements"
        else:
            key = "benefits"
        sections.setdefault(key, []).append(value)
    return {key: "\n".join(values) for key, values in sections.items() if values}


DETAIL_BOILERPLATE_PATTERNS = (
    r"ICP备", r"公网安备", r"Copyright", r"©", r"版权所有", r"隐私政策", r"Powered By",
    r"^首页$", r"^社会招聘$", r"^校园招聘$", r"^实习招聘$", r"^Q&A$", r"^收藏$", r"^分享$",
    r"^登录$", r"^注册$", r"^立即投递$", r"^投递简历$", r"^返回$", r"关注公众号", r"招聘早知道",
    r"^相似职位$", r"温馨提示", r"兼容模式", r"浏览器获得最佳体验", r"Chrome \| ", r"^登录/注册$", r"^实习生招聘$", r"^推荐职位$", r"^热门职位$", r"^English$", r"^中文$",
)
_DETAIL_BOILERPLATE_RE = re.compile("|".join(DETAIL_BOILERPLATE_PATTERNS), re.I)

def strip_detail_boilerplate(text: str) -> str:
    """Drop navigation/footer/filing lines and the trailing 'similar jobs' block."""

    lines: list[str] = []
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.fullmatch(r"(?:相似职位|推荐职位|热门职位|其他职位)", line):
            break
        if _DETAIL_BOILERPLATE_RE.search(line):
            continue
        lines.append(line)
    return "\n".join(lines)
