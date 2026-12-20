from typing import Any, Literal, Union

from pydantic import BaseModel, Field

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

