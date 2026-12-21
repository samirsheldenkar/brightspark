import pytest

from app.schemas.question import SvgBlock

GOOD = '<svg viewBox="0 0 10 10" xmlns="http://www.w3.org/2000/svg"><rect x="1" y="1" width="2" height="2" fill="url(#p)"/></svg>'


def test_generated_style_svg_is_accepted():
    assert SvgBlock(markup=GOOD).markup == GOOD


@pytest.mark.parametrize(
    "markup",
    [
        '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>',
        '<svg xmlns="http://www.w3.org/2000/svg"><a href="javascript:alert(1)"><rect/></a></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><div/></foreignObject></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(https://evil.example/x)"/></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="URL(https://evil.example/x)"/></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(#ok) url(https://evil.example/x)"/></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg"><rect style="x"/></svg>',
        '<div xmlns="http://www.w3.org/2000/svg"/>',
        '<svg><rect/></svg>',
        "not xml",
    ],
)
def test_unsafe_svg_is_rejected(markup):
    with pytest.raises(ValueError):
        SvgBlock(markup=markup)
