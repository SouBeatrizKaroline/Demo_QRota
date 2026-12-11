"""Gera o logotipo SVG, favicon PNG e ícones Android (mipmap) do QRota."""

from __future__ import annotations

import os
from PIL import Image, ImageDraw


def _cubic_bezier(p0, p1, p2, p3, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
        y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def _draw_thick_curve(draw, pts, width, color):
    r = width / 2.0
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=color, width=int(round(width)))
        x, y = pts[i]
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    x, y = pts[-1]
    draw.ellipse([x - r, y - r, x + r, y + r], fill=color)


def render_qrota_icon(size: int, round_mask: bool = False) -> Image.Image:
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(s * 0.03)
    radius = int(s * 0.24) if not round_mask else s // 2
    if round_mask:
        draw.ellipse([pad, pad, s - pad, s - pad], fill="#FAF8F5", outline="#DCE6DD", width=max(4, s // 64))
    else:
        draw.rounded_rectangle(
            [pad, pad, s - pad, s - pad],
            radius=radius,
            fill="#FAF8F5",
            outline="#DCE6DD",
            width=max(4, s // 64),
        )

    scale = (s * 0.78) / 120.0
    ox = (s - 120.0 * scale) / 2.0
    oy = (s - 96.0 * scale) / 2.0 + s * 0.01

    def pt(x, y):
        return (ox + x * scale, oy + y * scale)

    cloud_pts = (
        _cubic_bezier(pt(29, 73), pt(14, 73), pt(7, 62), pt(9, 50), 32)
        + _cubic_bezier(pt(9, 50), pt(11, 39), pt(19, 32), pt(30, 32), 24)
        + _cubic_bezier(pt(30, 32), pt(35, 16), pt(50, 8), pt(66, 11), 32)
        + _cubic_bezier(pt(66, 11), pt(80, 14), pt(91, 24), pt(93, 38), 28)
        + _cubic_bezier(pt(93, 38), pt(104, 40), pt(111, 49), pt(109, 60), 24)
        + _cubic_bezier(pt(109, 60), pt(107, 68), pt(99, 73), pt(88, 73), 20)
        + [pt(74, 73), pt(29, 73)]
    )

    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).polygon(cloud_pts, fill=255)
    grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    x0, x1 = int(ox + 8 * scale), int(ox + 112 * scale)
    for x in range(x0, x1 + 1):
        t = max(0.0, min(1.0, (x - x0) / max(1, x1 - x0)))
        r = int(246 + (186 - 246) * t)
        g = int(249 + (214 - 249) * t)
        b = int(246 + (196 - 246) * t)
        gdraw.line([(x, 0), (x, s)], fill=(r, g, b, 255))
    img.paste(grad, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    stroke_w = 5.4 * scale
    forest = "#1A5E4E"

    path_left = (
        _cubic_bezier(pt(28, 89), pt(30, 75), pt(47, 72), pt(52, 63), 28)
        + _cubic_bezier(pt(52, 63), pt(56, 55), pt(43, 49), pt(48, 42), 24)
        + _cubic_bezier(pt(48, 42), pt(52, 36), pt(62, 35), pt(71, 34), 20)
    )
    path_right = (
        _cubic_bezier(pt(72, 89), pt(67, 80), pt(57, 78), pt(63, 69), 24)
        + _cubic_bezier(pt(63, 69), pt(69, 61), pt(81, 58), pt(79, 49), 24)
        + _cubic_bezier(pt(79, 49), pt(78, 44), pt(73, 41), pt(66, 39), 18)
    )

    draw.polygon(path_left + list(reversed(path_right)), fill="#FAF8F5")
    _draw_thick_curve(draw, cloud_pts[:-1], stroke_w, forest)
    _draw_thick_curve(draw, path_left, 5.1 * scale, forest)
    _draw_thick_curve(draw, path_right, 5.1 * scale, forest)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    os.makedirs("assets", exist_ok=True)
    render_qrota_icon(192, round_mask=False).save("assets/favicon.png")
    render_qrota_icon(512, round_mask=False).save("assets/icon-512.png")

    mipmaps = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, px in mipmaps.items():
        out_dir = os.path.join("android", "app", "src", "main", "res", folder)
        os.makedirs(out_dir, exist_ok=True)
        render_qrota_icon(px, round_mask=False).save(os.path.join(out_dir, "ic_launcher.png"))
        render_qrota_icon(px, round_mask=True).save(os.path.join(out_dir, "ic_launcher_round.png"))


if __name__ == "__main__":
    main()
