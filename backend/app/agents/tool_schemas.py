from typing import Any

from app.generators import list_generators


def get_tutor_tools() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "generate_question",
                "description": (
                    "Generate a verified deterministic 11+ Year 4 question for a skill. "
                    "The full question (including inline SVGs and options) is pushed directly to the learner UI."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "skill_id": {
                            "type": "string",
                            "enum": list_generators(),
                            "description": "Exact skill_id to generate a question for.",
                        },
                        "difficulty": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 3,
                            "description": "Difficulty level 1 (Foundation), 2 (Core Y4), or 3 (Stretch).",
                        },
                    },
                    "required": ["skill_id", "difficulty"],
                },
            },
        }
    ]

