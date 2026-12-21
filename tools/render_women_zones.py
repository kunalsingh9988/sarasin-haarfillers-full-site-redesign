"""Render the women's pricing-zone illustrations.

The client asked for the exact same anatomical zones as the men's
illustrations, with the short hair replaced by long hair. The zone
overlays are copied pixel-for-pixel from the original men's artwork;
the hair silhouette is extended downward into long hair and the ears
are covered, so the head reads as female while zones stay identical.
"""

from PIL import Image, ImageDraw, ImageFilter

ROOT = __file__.rsplit("/tools/", 1)[0] + "/"
SOURCES = {
    1: "da7bea1536",
    2: "849b45965c",
    3: "5b34bb13a8",
}

HAIR = (150, 150, 150, 255)
HAIR_LINE = (100, 99, 99, 255)
EXTRA = 46  # extra canvas height at the bottom for the hair tips
SS = 4      # supersampling factor for smooth edges


def bezier(points, steps=140):
    if len(points) == 3:
        (x0, y0), (x1, y1), (x2, y2) = points
        return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t ** 2 * x2,
                 (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t ** 2 * y2)
                for i in range(steps + 1) for t in [i / steps]]
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = points
    return [((1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3 * x3,
             (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3 * y3)
            for i in range(steps + 1) for t in [i / steps]]


def curtain(side):
    """Long-hair silhouette for one side, in original image coordinates."""
    cx = 100

    def X(x):
        return x if side == "l" else 2 * cx - x

    outer = bezier([(X(30), 55), (X(6), 90), (X(2), 165), (X(10), 245)])
    outer2 = bezier([(X(10), 245), (X(12), 265), (X(16), 280)])
    tip = bezier([(X(16), 280), (X(20), 291), (X(48), 289), (X(52), 276)])
    inner = bezier([(X(52), 276), (X(44), 220), (X(40), 150), (X(44), 95)])
    close = bezier([(X(44), 95), (X(40), 70), (X(30), 55)])
    return outer + outer2 + tip + inner + close


def render(zone):
    src = Image.open(f"{ROOT}assets/source/{SOURCES[zone]}.png").convert("RGBA")
    w, h = src.size
    out_h = h + EXTRA

    # Hair fill first: it doubles as the mask for hiding the covered strokes.
    big = Image.new("RGBA", (w * SS, out_h * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    for side in ("l", "r"):
        draw.polygon([(x * SS, y * SS) for x, y in curtain(side)], fill=HAIR)
    hair = big.resize((w, out_h), Image.LANCZOS)
    hair_alpha = hair.getchannel("A").load()

    mod = src.copy()
    px = mod.load()
    # Zone fills and everything touching them are protected: the zones must
    # stay pixel-identical to the men's artwork.
    fill_mask = Image.new("L", (w, h), 0)
    fm = fill_mask.load()
    spx = src.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = spx[x, y]
            if a > 200 and r > 200 and g > 220:
                fm[x, y] = 255
    protect = fill_mask.filter(ImageFilter.MaxFilter(5)).load()
    # The ears disappear beneath the long hair.
    erase_mask = Image.new("L", (w, h), 0)
    em = erase_mask.load()
    for y in range(94, 152):
        for x in list(range(0, 18)) + list(range(182, 200)):
            r, g, b, a = px[x, y]
            if a > 40 and r < 150 and not protect[x, y]:
                em[x, y] = 255
    # Jawline and temple strokes that sit beneath the hair mass. The eye
    # area (x 48-152) is never touched.
    for y in range(106, h):
        for x in range(w):
            if 48 <= x <= 152:
                continue
            r, g, b, a = px[x, y]
            if a > 60 and r < 145 and hair_alpha[x, y] > 120 and not protect[x, y]:
                em[x, y] = 255
    # Dilate the mask slightly so no anti-aliased stroke remnants survive,
    # but never into the protected zone pixels.
    erase_mask = erase_mask.filter(ImageFilter.MaxFilter(3))
    em = erase_mask.load()
    for y in range(h):
        for x in range(w):
            if protect[x, y]:
                em[x, y] = 0
    blank = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mod = Image.composite(blank, mod, erase_mask)

    # Silhouette strokes for the new hair: inner edge, tip and outer edge.
    lines = Image.new("RGBA", (w * SS, out_h * SS), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    for side in ("l", "r"):
        pts = curtain(side)
        ld.line([(x * SS, y * SS) for x, y in pts], fill=HAIR_LINE,
                width=max(1, SS // 2), joint="curve")
    lines = lines.resize((w, out_h), Image.LANCZOS)

    canvas = Image.new("RGBA", (w, out_h), (0, 0, 0, 0))
    canvas.alpha_composite(hair)
    canvas.alpha_composite(lines)
    # The original artwork goes on last so the zone overlays (and every
    # other original detail) stay pixel-identical to the men's version.
    canvas.alpha_composite(mod, (0, 0))
    return canvas


def main():
    for zone in (1, 2, 3):
        img = render(zone)
        img.save(f"{ROOT}assets/women/pricing-zone-{zone}.png")
    print("rendered women's pricing zones 1-3")


if __name__ == "__main__":
    main()
