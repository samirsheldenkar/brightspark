import math

from app.generators.nvr.state import InnerDot, ShapeState
from app.schemas.question import SvgBlock

STROKE = "#1e293b"
ACCENT = "#334155"


def _pattern_defs(prefix: str, fill: str) -> tuple[str, str]:
    """Return (defs_markup, fill_attr) with unique DOM-safe pattern IDs."""
    if fill == "empty":
        return "", "#ffffff"
    if fill == "solid":
        return "", STROKE
    if fill == "striped":
        pid = f"pat-{prefix}-striped"
        defs = (
            f'<defs><pattern id="{pid}" width="8" height="8" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)">'
            f'<rect width="8" height="8" fill="#ffffff"/>'
            f'<line x1="0" y1="0" x2="0" y2="8" stroke="{STROKE}" stroke-width="2.5"/>'
            f"</pattern></defs>"
        )
        return defs, f"url(#{pid})"
    if fill == "dotted":
        pid = f"pat-{prefix}-dotted"
        defs = (
            f'<defs><pattern id="{pid}" width="9" height="9" patternUnits="userSpaceOnUse">'
            f'<rect width="9" height="9" fill="#ffffff"/>'
            f'<circle cx="4.5" cy="4.5" r="1.9" fill="{STROKE}"/>'
            f"</pattern></defs>"
        )
        return defs, f"url(#{pid})"
    return "", "#ffffff"


def _shape_primitive(kind: str, radius: float, fill_attr: str) -> str:
    r = radius
    if kind == "circle":
        return f'<circle cx="0" cy="0" r="{r:.1f}" fill="{fill_attr}" stroke="{STROKE}" stroke-width="2.6"/>'
    if kind == "square":
        s = r * 1.65
        h = s / 2
        return (
            f'<rect x="{-h:.1f}" y="{-h:.1f}" width="{s:.1f}" height="{s:.1f}" '
            f'fill="{fill_attr}" stroke="{STROKE}" stroke-width="2.6" stroke-linejoin="round"/>'
        )
    if kind == "triangle":
        pts = f"0,{-r * 1.05:.1f} {r * 0.95:.1f},{r * 0.8:.1f} {-r * 0.95:.1f},{r * 0.8:.1f}"
        return f'<polygon points="{pts}" fill="{fill_attr}" stroke="{STROKE}" stroke-width="2.6" stroke-linejoin="round"/>'
    if kind == "pentagon":
        pts_list = []
        for i in range(5):
            angle = math.radians(-90 + i * 72)
            pts_list.append(f"{r * math.cos(angle):.1f},{r * math.sin(angle):.1f}")
        pts = " ".join(pts_list)
        return f'<polygon points="{pts}" fill="{fill_attr}" stroke="{STROKE}" stroke-width="2.6" stroke-linejoin="round"/>'
    if kind == "arrow":
        # Points right at rot=0
        pts = (
            f"{-r * 0.9:.1f},{-r * 0.36:.1f} "
            f"{r * 0.1:.1f},{-r * 0.36:.1f} "
            f"{r * 0.1:.1f},{-r * 0.85:.1f} "
            f"{r * 0.98:.1f},0 "
            f"{r * 0.1:.1f},{r * 0.85:.1f} "
            f"{r * 0.1:.1f},{r * 0.36:.1f} "
            f"{-r * 0.9:.1f},{r * 0.36:.1f}"
        )
        return f'<polygon points="{pts}" fill="{fill_attr}" stroke="{STROKE}" stroke-width="2.6" stroke-linejoin="round"/>'
    if kind == "l_shape":
        # Clearly asymmetric L-shape (~1.8:1 long vertical stem vs short horizontal foot)
        # so 90° rotations are visually unmistakable from horizontal/vertical mirror reflections.
        pts = (
            f"{-r * 0.52:.1f},{-r * 0.95:.1f} "
            f"{-r * 0.02:.1f},{-r * 0.95:.1f} "
            f"{-r * 0.02:.1f},{r * 0.45:.1f} "
            f"{r * 0.52:.1f},{r * 0.45:.1f} "
            f"{r * 0.52:.1f},{r * 0.95:.1f} "
            f"{-r * 0.52:.1f},{r * 0.95:.1f}"
        )
        return f'<polygon points="{pts}" fill="{fill_attr}" stroke="{STROKE}" stroke-width="2.6" stroke-linejoin="round"/>'
    raise ValueError(f"Unsupported shape kind: {kind}")


def _centres_for_count(count: int) -> tuple[list[tuple[float, float]], float]:
    if count == 1:
        return [(60.0, 60.0)], 31.0
    if count == 2:
        return [(36.0, 60.0), (84.0, 60.0)], 19.5
    if count == 3:
        return [(60.0, 35.0), (35.0, 82.0), (85.0, 82.0)], 17.5
    return [(37.0, 37.0), (83.0, 37.0), (37.0, 83.0), (83.0, 83.0)], 16.5


def _dot_markup(dot: InnerDot) -> str:
    if dot == "none":
        return ""
    coords = {
        "top_left": (16, 16),
        "top_right": (104, 16),
        "bottom_right": (104, 104),
        "bottom_left": (16, 104),
    }
    cx, cy = coords[dot]
    return f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="{STROKE}"/>'


def render_shape_svg(state: ShapeState, pattern_prefix: str) -> SvgBlock:
    """Pure function: ShapeState -> SvgBlock with guaranteed DOM-isolated pattern IDs."""
    defs, fill_attr = _pattern_defs(pattern_prefix, state.fill)
    centres, base_r = _centres_for_count(state.count)
    r = base_r * state.scale
    primitive = _shape_primitive(state.kind, r, fill_attr)

    # Note: apply flip_x in screen coordinates AFTER rotation so visual_canonical_key() matches
    # exact left-right reflection of the rotated shape!
    sx = -1 if state.flipped_x else 1
    shapes_svg = []
    for cx, cy in centres:
        transform = f"translate({cx:.1f},{cy:.1f}) scale({sx},1) rotate({state.rotation_deg})"
        shapes_svg.append(f'<g transform="{transform}">{primitive}</g>')

    dot = _dot_markup(state.inner_dot)
    markup = (
        '<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">'
        f"{defs}"
        '<rect x="2" y="2" width="116" height="116" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
        f"{''.join(shapes_svg)}"
        f"{dot}"
        "</svg>"
    )
    alt = f"{state.count} {state.fill} {state.kind} rotated {state.rotation_deg} degrees"
    return SvgBlock(view_box="0 0 120 120", markup=markup, alt_text=alt)


def render_chiral_grid_svg(
    cells: list[tuple[int, int, str]],
    marker_cell: tuple[int, int],
    pattern_prefix: str,
    mirror_line: str | None = None,
) -> SvgBlock:
    """Render a 4x4 chiral tile motif (used for Spatial Reflection & 2D Rotation).

    cells: list of (row, col, fill_type) where row, col in 0..3 and fill_type in ('solid', 'striped', 'empty').
    marker_cell: (row, col) with a bright accent dot so orientation is unmistakably clear.
    mirror_line: optional 'vertical' (right edge dashed line) or 'horizontal' (bottom edge dashed line).
    """
    pid = f"pat-{pattern_prefix}-gridstripe"
    defs = (
        f'<defs><pattern id="{pid}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="6" height="6" fill="#ffffff"/>'
        f'<line x1="0" y1="0" x2="0" y2="6" stroke="{STROKE}" stroke-width="2"/>'
        f"</pattern></defs>"
    )

    origin_x, origin_y, cell_s = 20, 20, 20
    elems = [
        '<rect x="2" y="2" width="116" height="116" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
    ]

    # Subtle 4x4 guide frame
    elems.append(
        f'<rect x="{origin_x}" y="{origin_y}" width="{cell_s * 4}" height="{cell_s * 4}" '
        f'fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
    )

    for r, c, ftype in cells:
        x = origin_x + c * cell_s
        y = origin_y + r * cell_s
        fill = STROKE if ftype == "solid" else (f"url(#{pid})" if ftype == "striped" else "#e2e8f0")
        elems.append(
            f'<rect x="{x}" y="{y}" width="{cell_s}" height="{cell_s}" '
            f'fill="{fill}" stroke="{STROKE}" stroke-width="1.8"/>'
        )

    mr, mc = marker_cell
    mx = origin_x + mc * cell_s + cell_s / 2
    my = origin_y + mr * cell_s + cell_s / 2
    elems.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="5.2" fill="#f59e0b" stroke="{STROKE}" stroke-width="1.5"/>')

    if mirror_line == "vertical":
        elems.append(
            '<line x1="110" y1="10" x2="110" y2="110" stroke="#2563eb" stroke-width="3" stroke-dasharray="6 4"/>'
        )
    elif mirror_line == "horizontal":
        elems.append(
            '<line x1="10" y1="110" x2="110" y2="110" stroke="#2563eb" stroke-width="3" stroke-dasharray="6 4"/>'
        )

    markup = f'<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">{defs}{"".join(elems)}</svg>'
    return SvgBlock(view_box="0 0 120 120", markup=markup, alt_text="Spatial tile figure")

