"""Frame composition for rollout videos (PIL only). Evaluation-side: never imported by
perception or controller code."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WHITE, CYAN, GREY = (240, 240, 240), (0, 200, 255), (150, 150, 150)
ORANGE, PURPLE = (255, 160, 0), (190, 130, 255)
GREEN, RED, DARK = (60, 200, 90), (230, 70, 70), (24, 26, 30)
ANGLE_RANGE = (-0.5, 0.5)  # rad


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # old Pillow
        return ImageFont.load_default()


def _polyline(draw, xs, ys, color, width=1):
    pts = []
    for x, y in zip(xs, ys):
        if np.isfinite(y):
            pts.append((x, y))
        else:
            if len(pts) > 1:
                draw.line(pts, fill=color, width=width)
            pts = []
    if len(pts) > 1:
        draw.line(pts, fill=color, width=width)


def _strip(rows, width, height, peak, window):
    """Angle trace of the right ankle (true / estimated / measured) + both exo commands."""
    img = Image.new("RGB", (width, height), DARK)
    d = ImageDraw.Draw(img)
    f = _font(max(9, height // 9))
    top_h = int(height * 0.62)
    last = rows[-window:]
    n = len(last)
    xs = np.linspace(4, width - 4, window)[window - n:] if n else []

    def ya(v):
        lo, hi = ANGLE_RANGE
        return 4 + (1 - (np.clip(v, lo, hi) - lo) / (hi - lo)) * (top_h - 8)

    d.line([(4, ya(0)), (width - 4, ya(0))], fill=(60, 60, 66))
    if n:
        meas = [r["measured_angle"][0] for r in last]
        true = [r["true_angle"][0] for r in last]
        est = [r["est_angle"][0] for r in last]
        for x, m in zip(xs, meas):
            if np.isfinite(m):
                y = ya(m)
                d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=GREY)
        _polyline(d, xs, [ya(v) for v in true], WHITE, 2)
        _polyline(d, xs, [ya(v) for v in est], CYAN, 2)
        base = height - 6
        scale = (height - top_h - 14) / max(peak, 1e-6)
        _polyline(d, xs, [base + r["applied_ctrl"][0] * scale for r in last], ORANGE, 2)
        _polyline(d, xs, [base + r["applied_ctrl"][1] * scale for r in last], PURPLE, 2)
    x = 6
    for text, color in (("R ankle:", GREY), ("true", WHITE), ("estimate", CYAN), ("measured", GREY)):
        d.text((x, 3), text, fill=color, font=f)
        x += int(d.textlength(text, font=f)) + 8
    x = 6
    for text, color in (("exo cmd:", GREY), ("R", ORANGE), ("L", PURPLE)):
        d.text((x, top_h + 1), text, fill=color, font=f)
        x += int(d.textlength(text, font=f)) + 8
    return np.asarray(img)


def compose_frame(frame, rows, title, subtitle, peak, strip_height, window=90):
    """frame: (H, W, 3) uint8 render. Returns (H + strip_height, W, 3)."""
    h, w, _ = frame.shape
    img = Image.fromarray(frame)
    d = ImageDraw.Draw(img, "RGBA")
    ft, fs = _font(max(12, h // 14)), _font(max(10, h // 20))
    d.rectangle([0, 0, w, int(h * 0.20)], fill=(0, 0, 0, 150))
    d.text((8, 4), title, fill=WHITE, font=ft)
    d.text((8, 4 + int(h * 0.105)), subtitle, fill=(200, 200, 200), font=fs)
    if rows:
        r = rows[-1]
        s = int(h * 0.09)
        for i, name in enumerate(("R", "L")):
            x0 = w - (2 - i) * (s + 8) - 4
            est, true = bool(r["est_stance"][i]), bool(r["true_foot_force"][i] >= 10.0)
            d.rectangle([x0, 6, x0 + s, 6 + s], fill=GREEN if est else (70, 70, 70, 255),
                        outline=GREEN if true == est else RED, width=3)
            d.text((x0 + s // 3, 6 + s // 6), name, fill=(0, 0, 0), font=fs)
        d.text((w - 2 * (s + 8) - 4, 10 + s), "stance est.", fill=(210, 210, 210), font=_font(max(8, h // 28)))
    strip = _strip(rows, w, strip_height, peak, window)
    return np.concatenate([np.asarray(img.convert("RGB")), strip], axis=0)


def _fell_frame(frame, label="FELL"):
    """The last frame of an episode that ended early: dimmed, with a red banner."""
    img = Image.fromarray((np.asarray(frame, dtype=float) * 0.55).astype(np.uint8))
    d = ImageDraw.Draw(img)
    w, h = img.size
    f = _font(max(14, h // 12))
    box = d.textbbox((0, 0), label, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    x0, y0 = (w - tw) // 2 - 12, int(h * 0.12)
    d.rectangle([x0, y0, x0 + tw + 24, y0 + th + 16], fill=RED)
    d.text((x0 + 12, y0 + 6), label, fill=WHITE, font=f)
    return np.asarray(img)


def tile_grid(frames_by_cell, layout):
    """layout: list of rows, each a list of cell keys (None = empty black tile).
    The video is as long as the LONGEST episode: a tile whose episode ended early (a fall) holds its last
    frame, dimmed and marked FELL, so one early fall does not cut every other cell short."""
    n = max(len(v) for v in frames_by_cell.values())
    sample = next(iter(frames_by_cell.values()))[0]
    fell = {}

    def tile(k, t):
        if k is None:
            return np.zeros_like(sample)
        frames = frames_by_cell[k]
        if t < len(frames):
            return frames[t]
        if k not in fell:
            fell[k] = _fell_frame(frames[-1])
        return fell[k]

    return [np.concatenate([np.concatenate([tile(k, t) for k in row], axis=1) for row in layout], axis=0)
            for t in range(n)]
