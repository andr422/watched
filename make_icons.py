#!/usr/bin/env python3
"""Генерирует иконки приложения (PNG + SVG) без внешних зависимостей.

Запуск из корня репозитория:  python3 tools/make_icons.py
Результат кладётся в ./icons
"""
import math, os, struct, zlib

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")
BG_TOP    = (124, 92, 255)    # --accent
BG_BOTTOM = (176, 96, 240)
WHITE     = (255, 255, 255)
SS        = 3                 # сглаживание: сэмплов на пиксель по каждой оси


# ---------- геометрия (координаты 0..1 внутри «арт-бокса») ----------
def rounded_rect(x, y, x0, y0, x1, y1, r):
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def rotate(x, y, cx, cy, deg):
    a = math.radians(deg)
    dx, dy = x - cx, y - cy
    return cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)


def clapper(x, y):
    """Хлопушка: True — белый пиксель."""
    # нижняя часть (доска)
    if rounded_rect(x, y, 0.14, 0.44, 0.86, 0.82, 0.05):
        return True
    # верхняя планка, повёрнутая на 9°, с косыми прорезями
    rx, ry = rotate(x, y, 0.5, 0.33, -9)
    if rounded_rect(rx, ry, 0.14, 0.20, 0.86, 0.40, 0.03):
        band = (rx + (ry - 0.20) * 0.55) % 0.20
        return band > 0.085          # прорези «прозрачные» -> цвет фона
    return False


def art(x, y, scale):
    """scale<1 ужимает рисунок к центру (для maskable-иконки)."""
    x = (x - 0.5) / scale + 0.5
    y = (y - 0.5) / scale + 0.5
    return clapper(x, y)


# ---------- растеризация ----------
def render_rgba(size, radius=0.22, art_scale=1.0):
    """Возвращает список строк RGBA-пикселей."""
    rows = []
    inv = 1.0 / (size * SS)
    n = SS * SS
    for py in range(size):
        row = bytearray()
        for px in range(size):
            rs = gs = bs = 0.0
            cov = 0
            for sy in range(SS):
                for sx in range(SS):
                    ux = (px * SS + sx + 0.5) * inv
                    uy = (py * SS + sy + 0.5) * inv
                    if radius > 0 and not rounded_rect(ux, uy, 0, 0, 1, 1, radius):
                        continue
                    cov += 1
                    if art(ux, uy, art_scale):
                        cr, cg, cb = WHITE
                    else:
                        cr = BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * uy
                        cg = BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * uy
                        cb = BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * uy
                    rs += cr; gs += cg; bs += cb
            if cov == 0:
                row += b"\x00\x00\x00\x00"
            else:
                row += bytes((int(rs / cov), int(gs / cov), int(bs / cov), int(255 * cov / n)))
        rows.append(bytes(row))
    return rows


def write_png(path, size, radius=0.22, art_scale=1.0):
    rows = render_rgba(size, radius, art_scale)
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    print("  %-28s %5d байт" % (os.path.basename(path), len(png)))


SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#7c5cff"/><stop offset="1" stop-color="#b060f0"/>
  </linearGradient></defs>
  <rect width="100" height="100" rx="22" fill="url(#g)"/>
  <g fill="#fff">
    <rect x="14" y="44" width="72" height="38" rx="5"/>
    <g transform="rotate(-9 50 33)">
      <rect x="14" y="20" width="72" height="20" rx="3"/>
    </g>
  </g>
  <g fill="url(#g)" transform="rotate(-9 50 33)">
    <path d="M20 20 L28 20 L22 40 L14 40 Z"/>
    <path d="M36 20 L44 20 L38 40 L30 40 Z"/>
    <path d="M52 20 L60 20 L54 40 L46 40 Z"/>
    <path d="M68 20 L76 20 L70 40 L62 40 Z"/>
  </g>
</svg>
'''

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("Рисую иконки в", OUT)
    write_png(os.path.join(OUT, "icon-192.png"), 192)
    write_png(os.path.join(OUT, "icon-512.png"), 512)
    write_png(os.path.join(OUT, "icon-maskable-512.png"), 512, radius=0.0, art_scale=0.66)
    write_png(os.path.join(OUT, "apple-touch-icon.png"), 180, radius=0.0)
    write_png(os.path.join(OUT, "favicon-32.png"), 32, radius=0.18)
    with open(os.path.join(OUT, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(SVG)
    print("  favicon.svg")
    print("Готово.")
