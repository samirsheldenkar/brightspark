import re
import xml.etree.ElementTree as ET
from typing import Any, Literal, Union

from pydantic import BaseModel, Field, field_validator

SVG_NS = "{http://www.w3.org/2000/svg}"
_URL_REF_RE = re.compile(r"url\s*\(([^)]*)\)", re.IGNORECASE)
ALLOWED_SVG_TAGS = frozenset(
    {"svg", "defs", "pattern", "g", "rect", "line", "circle", "ellipse", "polygon",
     "polyline", "path", "text", "tspan"}
)


def validate_svg_markup(markup: str) -> str:
    """Allow-list check: SVG is injected into the DOM as raw HTML by the frontend."""
    try:
        root = ET.fromstring(markup)
    except ET.ParseError as exc:
        raise ValueError(f"SVG markup is not well-formed: {exc}") from exc
    for el in root.iter():
        tag = el.tag
        if not isinstance(tag, str) or not tag.startswith(SVG_NS):
            raise ValueError(f"SVG element outside the SVG namespace: {tag!r}")
        local = tag[len(SVG_NS):]
        if local not in ALLOWED_SVG_TAGS:
            raise ValueError(f"SVG element <{local}> is not allowed")
        for name, value in el.attrib.items():
            attr = name.rsplit("}", 1)[-1].lower()
            if attr.startswith("on") or attr in ("href", "style"):
                raise ValueError(f"SVG attribute '{attr}' is not allowed")
            if "javascript:" in value.lower():
                raise ValueError(f"SVG attribute '{attr}' has a disallowed value")
            for target in _URL_REF_RE.findall(value):
                cleaned = target.strip().strip("'\"")
                if not cleaned.startswith("#"):
                    raise ValueError(f"SVG attribute '{attr}' has a disallowed external url()")
    if root.tag != f"{SVG_NS}svg":
        raise ValueError("SVG markup must have an <svg> root element")
    return markup

YearBand = Literal["Y4", "Y5", "Y6"]
Subject = Literal["maths", "english", "vr", "nvr"]
SessionMode = Literal["learn", "practice", "sprint", "mock"]
InteractionType = Literal["mcq", "short_input", "numeric"]


class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    content: str


class PassageBlock(BaseModel):
    type: Literal["passage"] = "passage"
    title: str
    paragraphs: list[str]
    numbered_lines: bool = True
    highlight_lines: list[int] = Field(default_factory=list)


class SvgBlock(BaseModel):
    type: Literal["svg"] = "svg"
    view_box: str = "0 0 120 120"
    markup: str
    alt_text: str = ""

    @field_validator("markup")
    @classmethod
    def _safe_markup(cls, v: str) -> str:
        return validate_svg_markup(v)


class MatrixCell(BaseModel):
    row: int
    col: int
    content: TextBlock | SvgBlock | None = None


class MatrixBlock(BaseModel):
    type: Literal["matrix"] = "matrix"
    rows: int
    cols: int
    cells: list[MatrixCell]


ContentBlock = Union[TextBlock, PassageBlock, SvgBlock, MatrixBlock]


class Option(BaseModel):
    id: str
    content: TextBlock | SvgBlock
    distractor_tag: str | None = None


class Question(BaseModel):
    id: str
    skill_id: str
    subject: Subject
    year_band: YearBand
    difficulty: int = Field(ge=1, le=3)
    seed: int | None = None
    interaction: InteractionType
    prompt: list[ContentBlock]
    options: list[Option] = Field(default_factory=list)
    answer: str
    accepted_answers: list[str] = Field(default_factory=list)
    unit_label: str | None = None
    hints: list[str] = Field(min_length=2)
    explanation: str
    rule_summary: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    def sanitize_for_client(self) -> dict[str, Any]:
        data = self.model_dump(exclude={"answer", "accepted_answers"})
        for opt in data.get("options", []):
            opt.pop("distractor_tag", None)
        return data

