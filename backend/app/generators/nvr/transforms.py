from app.generators.nvr.state import DOT_CORNERS, FILL_KINDS, SHAPE_KINDS, ShapeState


def rotate_cw(state: ShapeState, steps: int = 1) -> ShapeState:
    return state.with_changes(rotation_deg=(state.rotation_deg + 90 * steps) % 360)


def rotate_ccw(state: ShapeState, steps: int = 1) -> ShapeState:
    return state.with_changes(rotation_deg=(state.rotation_deg - 90 * steps) % 360)


def cycle_fill(state: ShapeState, steps: int = 1) -> ShapeState:
    idx = FILL_KINDS.index(state.fill)
    return state.with_changes(fill=FILL_KINDS[(idx + steps) % len(FILL_KINDS)])


def invert_fill(state: ShapeState) -> ShapeState:
    mapping = {"empty": "solid", "solid": "empty", "striped": "dotted", "dotted": "striped"}
    return state.with_changes(fill=mapping[state.fill])


def cycle_count(state: ShapeState, delta: int = 1) -> ShapeState:
    new_count = ((state.count - 1 + delta) % 4) + 1
    return state.with_changes(count=new_count)


def orbit_dot_cw(state: ShapeState, steps: int = 1) -> ShapeState:
    if state.inner_dot == "none":
        return state.with_changes(inner_dot=DOT_CORNERS[0])
    idx = DOT_CORNERS.index(state.inner_dot)
    return state.with_changes(inner_dot=DOT_CORNERS[(idx + steps) % len(DOT_CORNERS)])


def orbit_dot_ccw(state: ShapeState, steps: int = 1) -> ShapeState:
    return orbit_dot_cw(state, steps=-steps)


def toggle_scale(state: ShapeState) -> ShapeState:
    return state.with_changes(scale=0.7 if state.scale >= 0.95 else 1.0)


def flip_horizontal(state: ShapeState) -> ShapeState:
    return state.with_changes(flipped_x=not state.flipped_x)


def cycle_shape(state: ShapeState, steps: int = 1) -> ShapeState:
    idx = SHAPE_KINDS.index(state.kind)
    return state.with_changes(kind=SHAPE_KINDS[(idx + steps) % len(SHAPE_KINDS)])

