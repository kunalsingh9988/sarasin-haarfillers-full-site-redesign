"""Render two short, schematic follicle animations using hand-modelled 3D geometry.

Requires Pillow, NumPy and ffmpeg. The clips explain anatomy and contain no patient data.
"""
from math import cos, pi, sin
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "hair-education"
WIDTH, HEIGHT, FPS, SECONDS = 768, 480, 24, 9
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
TITLE = ImageFont.truetype(FONT_BOLD, 25)
LABEL = ImageFont.truetype(FONT, 18)
ANGLES = np.linspace(0, 2 * pi, 33)[:-1]
LIGHT = np.array([-0.5, 0.65, 0.57])
LIGHT /= np.linalg.norm(LIGHT)


def tube(centerline, radii, color):
    centers = np.asarray(centerline)
    direction = np.gradient(centers, axis=0)
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)
    first = np.cross(direction, [0, 0, 1])
    first /= np.linalg.norm(first, axis=1, keepdims=True)
    second = np.cross(direction, first)
    rings = centers[:, None, :] + np.asarray(radii)[:, None, None] * (
        first[:, None, :] * np.cos(ANGLES)[None, :, None] +
        second[:, None, :] * np.sin(ANGLES)[None, :, None]
    )
    faces = np.stack((rings[:-1], np.roll(rings, -1, axis=1)[:-1],
                      np.roll(rings, -1, axis=1)[1:], rings[1:]), axis=2)
    return faces.reshape(-1, 4, 3), color


def plane(y0, y1, x0, x1, back):
    # Front slice set apart from the live model to keep the cutaway visible.
    top = np.array([[x0, y1, back], [x1, y1, back], [x1, y1, -.47], [x0, y1, -.47]])
    side = np.array([[x1, y0, back], [x1, y0, -.47], [x1, y1, -.47], [x1, y1, back]])
    front = np.array([[x0, y0, -.47], [x1, y0, -.47], [x1, y1, -.47], [x0, y1, -.47]])
    return top, side, front


def frame(mode, progress):
    phase = min(2, int(progress * 3))
    amount = progress * 3 - phase
    ease = amount * amount * (3 - 2 * amount)
    a = .23 + .05 * sin(pi * progress)
    turn = np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
    tilt = -.17
    camera = np.array([[1, 0, 0], [0, cos(tilt), -sin(tilt)], [0, sin(tilt), cos(tilt)]]) @ turn
    # The cutaway uses a warm clinical palette rather than the colours of living tissue.
    img = Image.new("RGB", (WIDTH, HEIGHT), "#e8efe9")
    draw = ImageDraw.Draw(img)
    draw.ellipse((222, 345, 553, 362), fill="#ccdcd0")
    faces = []
    for y0, y1, palette in [
        (-1.45, -1.07, ("#e5c881", "#c49a58", "#d7b371")),
        (-1.07, -.05, ("#deaa94", "#c9907b", "#e9bda9")),
        (-.05, .13, ("#ebcdb8", "#d7ae99", "#f5d7c1")),
    ]:
        for vertices, color in zip(plane(y0, y1, -1.1, 1.1, -.95), palette, strict=True):
            xyz = vertices @ camera.T
            faces.append((np.mean(xyz[:, 2]), xyz, color))
    lengths = (.92, .92, .92) if mode == "cycle" else (.94, .72, .51)
    widths = (.049, .049, .049) if mode == "cycle" else (.051, .036, .022)
    reach = lengths[phase]
    width = widths[phase]
    if phase < 2 and mode == "thinning":
        reach += (lengths[phase + 1] - reach) * ease
        width += (widths[phase + 1] - width) * ease
    root = -1.25
    tip = reach
    if mode == "cycle":
        if phase == 0:
            tip = .37 + reach * ease * .73
        elif phase == 1:
            root = -1.25 + .52 * ease
        else:
            root = -.73 + .65 * ease
            tip += .65 * ease
    fy = np.linspace(-1.43 if mode == "thinning" else min(-.48, root - .15), .13, 24)
    fx = .19 * (fy - .13) ** 2 - .1
    hair_y = np.linspace(root, tip, 32)
    hair_x = .19 * (hair_y - .13) ** 2 - .1 + .24 * np.maximum(hair_y - .13, 0)
    sheath_radius = ((.16 if mode == "cycle" else .13 + width) * (
        .64 + .32 * np.exp(-((fy - fy[0] - .21) / .18)**2))
    )
    shapes = [
        tube(np.column_stack((fx, fy, np.full_like(fy, .11))), sheath_radius, [162, 88, 91]),
        tube(np.column_stack((hair_x, hair_y, np.full_like(hair_y, .195))),
             width * (1 - .60 * np.maximum((hair_y - tip + .25) / .25, 0)), [69, 49, 47]),
    ]
    for vertices, base in shapes:
        original_normals = np.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 3] - vertices[:, 0])
        norms = np.maximum(1e-8, np.linalg.norm(original_normals, axis=1, keepdims=True))
        normals = original_normals / norms
        if np.mean(normals[:, 0] * vertices[:, 0, 0] + normals[:, 2] * (vertices[:, 0, 2] - .14)) < 0:
            normals *= -1
        shade = .76 + .44 * np.maximum(0, normals @ LIGHT)
        colors = np.clip(shade[:, None] * np.asarray(base), 0, 255).astype(np.uint8)
        rotated = vertices @ camera.T
        faces.extend(zip(rotated[:, :, 2].mean(axis=1), rotated, map(tuple, colors), strict=True))
    for _, vertices, color in sorted(faces, key=lambda face: face[0]):
        draw.polygon([(384 + x * 131, 212 - y * 125) for x, y, _ in vertices], fill=color)
    phases = ("Groeifase", "Overgang naar rust", "Rust en uitval") if mode == "cycle" else (
        "Een dikkere haar", "De haar wordt fijner", "Een fijnere haar"
    )
    title = phases[phase]
    draw.rounded_rectangle((18, 16, 292, 57), radius=19, fill="#173d32")
    draw.text((33, 25), title, font=TITLE, fill="#ffffff")
    draw.text((WIDTH - 19, 31), "Schematische doorsnede", font=LABEL, fill="#315249", anchor="rm")
    return img


def render(mode, filename):
    frame(mode, .08).save(OUTPUT / f"{filename}.webp", quality=86)
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-an",
               "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
               str(OUTPUT / f"{filename}.mp4")]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as writer:
        for number in range(SECONDS * FPS):
            writer.stdin.write(frame(mode, number / (SECONDS * FPS)).tobytes())
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError(f"Could not render {filename}")


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    render("cycle", "haargroeicyclus")
    render("thinning", "folliculaire-miniaturisatie")
