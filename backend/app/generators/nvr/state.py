from dataclasses import dataclass, replace
from typing import Literal

ShapeKind = Literal["triangle", "square", "circle", "arrow", "pentagon", "l_shape"]
FillKind = Literal["empty", "solid", "striped", "dotted"]
InnerDot = Literal["none", "top_left", "top_right", "bottom_right", "bottom_left"]

SHAPE_KINDS: tuple[ShapeKind, ...] = ("triangle", "square", "circle", "arrow", "pentagon", "l_shape")
FILL_KINDS: tuple[FillKind, ...] = ("empty", "solid", "striped", "dotted")
ROTATIONS: tuple[int, ...] = (0, 90, 180, 270)
DOT_CORNERS: tuple[InnerDot, ...] = ("top_left", "top_right", "bottom_right", "bottom_left")

# Shapes whose 90-degree rotations are all visually distinct
ROTATABLE_SHAPES: tuple[ShapeKind, ...] = ("triangle", "arrow", "pentagon", "l_shape")
# Shapes whose horizontal reflection produces a visibly different silhouette at rot=0
REFLECTABLE_SHAPES: tuple[ShapeKind, ...] = ("arrow", "l_shape")


@dataclass(frozen=True)
class ShapeState:
    kind: ShapeKind = "triangle"
    rotation_deg: int = 0
    fill: FillKind = "empty"
    scale: float = 1.0
    count: int = 1
    flipped_x: bool = False
    inner_dot: InnerDot = "none"

    def with_changes(self, **kwargs) -> "ShapeState":
        if "rotation_deg" in kwargs:
            kwargs["rotation_deg"] = kwargs["rotation_deg"] % 360
        return replace(self, **kwargs)

    def visual_canonical_key(self) -> tuple:
        """Return a symmetry-normalized key representing exact rendered visual appearance.

        Two ShapeStates produce the same visual_canonical_key() if and only if they render
        identically on screen (accounting for rotational and reflectional symmetries).
        """
        rot = self.rotation_deg % 360
        fx = self.flipped_x

        if self.kind in ("circle", "square"):
            # Both are invariant under 90-degree rotations and horizontal reflections
            rot = 0
            fx = False
        elif self.kind in ("triangle", "pentagon"):
            # At rot=0 (pointing up) and rot=180 (pointing down), shape is symmetric across Y axis.
            # At rot=90 (pointing right), flipping horizontally produces rot=270 (pointing left).
            if fx:
                if rot in (0, 180):
                    fx = False
                elif rot == 90:
                    rot = 270
                    fx = False
                elif rot == 270:
                    rot = 90
                    fx = False
        elif self.kind == "arrow":
            # Arrow points right at rot=0 (symmetric across X axis, NOT Y axis).
            # At rot=90 (pointing down) and rot=270 (pointing up), symmetric across Y axis.
            # Flipping horizontally at rot=0 yields rot=180 (pointing left).
            if fx:
                if rot in (90, 270):
                    fx = False
                elif rot == 0:
                    rot = 180
                    fx = False
                elif rot == 180:
                    rot = 0
                    fx = False
        # l_shape is chiral: all 8 (rot, flipped_x) combinations are visually distinct!

        return (self.kind, rot, self.fill, round(self.scale, 2), self.count, fx, self.inner_dot)

