# Import all generator modules so @register_generator populates the registry.
from app.generators import english as _english  # noqa: F401
from app.generators import maths as _maths  # noqa: F401
from app.generators import maths_y4b as _maths_y4b  # noqa: F401
from app.generators import nvr as _nvr  # noqa: F401
from app.generators import vr as _vr  # noqa: F401
from app.generators.base import (
    get_distractor_label,
    get_distractor_labels,
    get_generator,
    list_generators,
    validate_question,
)

__all__ = [
    "get_distractor_label",
    "get_distractor_labels",
    "get_generator",
    "list_generators",
    "validate_question",
]

