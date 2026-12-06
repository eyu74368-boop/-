"""「행(行) – 12연기 2편」 30컷을 흑백 낙서체 선화로 그리는 스크립트.

사용법:
    python3 draw_haeng.py <출력폴더>

결과:
    <출력폴더>/cut01.png ~ cut30.png (720x1280)
    <출력폴더>/sheet_1.jpg ~ sheet_3.jpg (휴대폰 확인용 10컷 모음)
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- 기본 설정
W, H = 1440, 2560              # 2배 크기로 그린 뒤 절반으로 줄임
BOX = (40, 420, 1400, 2140)    # 그림이 들어가는 영역
INK = (25, 25, 25, 255)
GRAY = (150, 150, 150, 255)
PAPER = (253, 253, 253, 255)
LW = 5

FONT_PEN = "/usr/share/fonts/truetype/nanum/NanumPen.ttf"
FONT_GOTHIC = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"


def font(path, size):
    """폰트를 불러온다. 없으면 기본 폰트로 대체한다."""
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        print(f"[경고] 폰트 없음: {path} → 기본 폰트 사용")
        return ImageFont.load_default()


PEN = font(FONT_PEN, 96)
PEN_S = font(FONT_PEN, 64)
GOTH = font(FONT_GOTHIC, 58)
GOTH_B = font(FONT_GOTHIC, 64)


# ---------------------------------------------------------------- 선 도구
class Pen:
    """손떨림이 들어간 선을 그리는 도구."""

    def __init__(self, img, seed):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.rng = np.random.default_rng(seed)

    def wobble(self, pts, amp=2.2, step=10):
        """점 목록을 촘촘히 나누고 부드러운 흔들림을 더한다."""
        pts = np.asarray(pts, dtype=float)
        if len(pts) < 2:
            return [tuple(p) for p in pts]
        dense = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(1, int(np.hypot(*(b - a)) / step))
            for t in np.linspace(0, 1, n + 1)[1:]:
                dense.append(a + (b - a) * t)
        dense = np.array(dense)
        noise = self.rng.normal(0, amp, dense.shape)
        k = np.ones(7) / 7
        if len(dense) >= 7:
            for i in range(2):
                noise[:, i] = np.convolve(noise[:, i], k, mode="same")
        noise[0] = noise[-1] = 0
        return [tuple(p) for p in dense + noise * 1.6]

    def line(self, pts, w=LW, color=INK, amp=2.2):
        self.d.line(self.wobble(pts, amp), fill=color, width=w, joint="curve")

    def poly(self, pts, fill=None, w=LW, color=INK, amp=2.2):
        """닫힌 도형. fill이 있으면 먼저 채운다."""
        pts = list(pts) + [pts[0]]
        wp = self.wobble(pts, amp)
        if fill is not None:
            self.d.polygon(wp, fill=fill)
        self.d.line(wp, fill=color, width=w, joint="curve")

    def oval(self, cx, cy, rx, ry, fill=None, w=LW, a0=0, a1=360, color=INK, n=64):
        pts = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
               for a in np.linspace(a0, a1, n)]
        if a1 - a0 >= 360:
            self.poly(pts[:-1], fill=fill, w=w, color=color)
        else:
            self.line(pts, w=w, color=color)

    def dot(self, x, y, r=6, color=INK):
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def text(self, x, y, s, f=PEN, color=INK, anchor="mm", spacing=14):
        self.d.multiline_text((x, y), s, font=f, fill=color, anchor=anchor,
                              align="center", spacing=spacing)


# ---------------------------------------------------------------- 말풍선·글
def bubble(p, cx, cy, s, tail=None, f=PEN):
    """손글씨 말풍선. tail은 꼬리 끝 좌표."""
    l, t, r, b = p.d.multiline_textbbox((cx, cy), s, font=f, anchor="mm",
                                        align="center", spacing=14)
    rx, ry = (r - l) / 2 + 60, (b - t) / 2 + 55
    if tail:
        ang = math.atan2(tail[1] - cy, tail[0] - cx)
        da = 0.16
        p1 = (cx + rx * math.cos(ang - da), cy + ry * math.sin(ang - da))
        p2 = (cx + rx * math.cos(ang + da), cy + ry * math.sin(ang + da))
        p.d.polygon([p1, tail, p2], fill=PAPER)
        p.line([p1, tail])
        p.line([p2, tail])
        p.d.polygon([p1, tail, p2], fill=PAPER)
        p.line([p1, tail], amp=1)
        p.line([p2, tail], amp=1)
        # 꼬리 쪽 테두리 끊기
        deg0, deg1 = math.degrees(ang + da), math.degrees(ang - da) + 360
        p.oval(cx, cy, rx, ry, fill=None, a0=deg0, a1=deg1)
        p.d.ellipse((cx - rx + 6, cy - ry + 6, cx + rx - 6, cy + ry - 6), fill=PAPER)
    else:
        p.oval(cx, cy, rx, ry, fill=PAPER)
    p.text(cx, cy, s, f=f)


def label(p, x, y, s):
    """'다음날' 같은 네모 장면 글자."""
    l, t, r, b = p.d.textbbox((x, y), s, font=PEN_S, anchor="lt")
    p.poly([(l - 18, t - 16), (r + 18, t - 16), (r + 18, b + 16), (l - 18, b + 16)],
           fill=PAPER, w=4)
    p.text(x, y, s, f=PEN_S, anchor="lt")


# ---------------------------------------------------------------- 물건
def phone(p, x, y, w=70, h=120, ang=0, screen=True, face_down=False):
    """휴대폰. 화면은 회색(강조색)."""
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def rot(px, py):
        return (x + px * c - py * sn, y + px * sn + py * c)

    outer = [rot(-w / 2, -h / 2), rot(w / 2, -h / 2), rot(w / 2, h / 2), rot(-w / 2, h / 2)]
    p.poly(outer, fill=PAPER, w=4, amp=1)
    if face_down:
        cx, cy = rot(-w / 4, -h / 3)
        p.oval(cx, cy, w / 9, w / 9, w=3)
    elif screen:
        m = w * 0.1
        inner = [rot(-w / 2 + m, -h / 2 + m * 1.4), rot(w / 2 - m, -h / 2 + m * 1.4),
                 rot(w / 2 - m, h / 2 - m * 1.4), rot(-w / 2 + m, h / 2 - m * 1.4)]
        p.d.polygon(inner, fill=GRAY)


def play(p, x, y, r, color=INK):
    p.d.polygon([(x - r * 0.5, y - r * 0.7), (x - r * 0.5, y + r * 0.7), (x + r * 0.8, y)],
                fill=color)


def thumb_rect(p, x, y, w, h, kind=0):
    """영상 썸네일 네모 + 재생 표시."""
    p.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill=PAPER, w=4, amp=1)
    cx, cy = x + w / 2, y + h / 2
    if kind == 1:      # 먹방: 그릇과 젓가락
        p.oval(cx, cy + h * 0.05, w * 0.28, h * 0.18, a0=0, a1=180, w=4)
        p.line([(cx - w * 0.28, cy + h * 0.05), (cx + w * 0.28, cy + h * 0.05)], w=4)
        p.line([(cx + w * 0.05, cy - h * 0.3), (cx + w * 0.2, cy + h * 0.02)], w=4)
        p.line([(cx + w * 0.15, cy - h * 0.32), (cx + w * 0.26, cy + h * 0.0)], w=4)
    elif kind == 2:    # 쇼핑: 가방
        p.poly([(cx - w * .22, cy - h * .1), (cx + w * .22, cy - h * .1),
                (cx + w * .26, cy + h * .3), (cx - w * .26, cy + h * .3)], w=4)
        p.oval(cx, cy - h * .1, w * .1, h * .16, a0=180, a1=360, w=4)
    elif kind == 3:    # 웃음 영상
        p.text(cx, cy, "ㅋㅋㅋ", f=PEN)
    else:
        play(p, cx, cy, min(w, h) * 0.18)
    if kind:
        play(p, x + w - 26, y + h - 26, 12)


def table(p, y, x0=40, x1=1400, tilt=0):
    """테이블 윗면 선. 아래를 종이색으로 덮어 다리를 가린다."""
    p.d.polygon([(x0, y), (x1, y + tilt), (x1, BOX[3]), (x0, BOX[3])], fill=PAPER)
    p.line([(x0, y), (x1, y + tilt)])


def hand(p, x, y, s=1.0, flip=False, grip=False):
    """손(손등이 보이는 벙어리장갑 모양). (x,y)는 손등 중심."""
    sx = -1 if flip else 1
    # 손가락 4개(둥근 막대)
    for i in range(4):
        fx = x + (-36 + i * 24) * s * sx
        ln = (34 if grip else 58) * s + (8 if i in (1, 2) else 0) * s
        fy = y - 40 * s - ln / 2
        p.oval(fx, fy, 13 * s, ln / 2 + 6 * s, fill=PAPER, w=4)
    # 손등
    p.oval(x, y, 58 * s, 50 * s, fill=PAPER)
    # 엄지
    tx = x - 58 * s * sx
    p.oval(tx - 8 * s * sx, y - 18 * s, 14 * s, 30 * s, fill=PAPER, w=4)
    # 손목
    p.line([(x - 38 * s, y + 46 * s), (x - 44 * s, y + 140 * s)], w=4)
    p.line([(x + 38 * s, y + 46 * s), (x + 44 * s, y + 140 * s)], w=4)


def sweat(p, x, y, s=1.0):
    for i in range(3):
        p.line([(x + i * 14 * s, y - i * 6 * s), (x + i * 14 * s + 6 * s, y - 28 * s - i * 6 * s)], w=3)


def chair(p, x, y, s=1.0):
    """빈 의자(정면)."""
    p.poly([(x - 90 * s, y - 260 * s), (x + 90 * s, y - 260 * s),
            (x + 90 * s, y), (x - 90 * s, y)], w=4)
    p.line([(x - 70 * s, y - 220 * s), (x + 70 * s, y - 220 * s)], w=3)


# ---------------------------------------------------------------- 사람
def person(p, x, hy, s=1.0, hair="short", motif=None, face="neutral", look=(0, 0),
           arms="down", back=False, side=0):
    """서 있는 사람 한 명. hy는 머리 중심 y."""
    rx, ry = 58 * s, 68 * s
    # 몸통
    ny = hy + ry - 4 * s
    sh_y = ny + 60 * s
    shoulder = 120 * s
    bot = hy + 470 * s
    lx, rx2 = x - shoulder, x + shoulder
    body = [(x - 26 * s, ny), (lx + 30 * s, sh_y - 8 * s), (lx, sh_y + 40 * s),
            (lx + 10 * s, bot), (rx2 - 10 * s, bot), (rx2, sh_y + 40 * s),
            (rx2 - 30 * s, sh_y - 8 * s), (x + 26 * s, ny)]
    p.d.polygon(body, fill=PAPER)
    p.line(body[:4])
    p.line(body[4:])
    p.line([body[3], body[4]], amp=1)
    p.line([(x - 26 * s, ny - 20 * s), (x - 26 * s, ny + 6 * s)])
    p.line([(x + 26 * s, ny - 20 * s), (x + 26 * s, ny + 6 * s)])
    # 다리
    p.line([(x - 60 * s, bot), (x - 66 * s, bot + 240 * s)])
    p.line([(x - 8 * s, bot), (x - 10 * s, bot + 240 * s)])
    p.line([(x + 8 * s, bot), (x + 10 * s, bot + 240 * s)])
    p.line([(x + 60 * s, bot), (x + 66 * s, bot + 240 * s)])
    # 무늬
    if motif == "heart" and not back:
        hx, hyy = x, sh_y + 110 * s
        p.oval(hx - 22 * s, hyy, 24 * s, 22 * s, a0=150, a1=360, w=4)
        p.oval(hx + 22 * s, hyy, 24 * s, 22 * s, a0=180, a1=390, w=4)
        p.line([(hx - 44 * s, hyy + 10 * s), (hx, hyy + 60 * s), (hx + 44 * s, hyy + 10 * s)], w=4)
    if motif == "tag" and not back:
        p.poly([(x + 34 * s, ny + 20 * s), (x + 56 * s, ny + 20 * s),
                (x + 56 * s, ny + 70 * s), (x + 34 * s, ny + 70 * s)], fill=PAPER, w=4, amp=1)
    # 팔
    la = (lx + 8 * s, sh_y + 30 * s)
    ra = (rx2 - 8 * s, sh_y + 30 * s)
    if arms == "down":
        for side_x, d in ((lx, -1), (rx2, 1)):
            p.line([(side_x - 2 * s * d, sh_y + 40 * s), (side_x + 22 * s * d, hy + 400 * s)])
            p.line([(side_x + 10 * s * d, sh_y + 20 * s), (side_x + 40 * s * d, hy + 396 * s)])
            p.oval(side_x + 31 * s * d, hy + 418 * s, 20 * s, 18 * s, fill=PAPER, w=4)
    elif arms == "phone":
        p.line([la, (lx + 10 * s, hy + 330 * s), (x - 10 * s, hy + 300 * s)])
        p.line([ra, (rx2 + 6 * s, hy + 400 * s)])
        p.oval(rx2 + 6 * s, hy + 415 * s, 18 * s, 16 * s, fill=PAPER, w=4)
        phone(p, x + 10 * s, hy + 255 * s, 62 * s, 104 * s, ang=-12)
        p.oval(x - 4 * s, hy + 300 * s, 26 * s, 20 * s, fill=PAPER, w=4)
    elif arms in ("wave", "thumb"):
        p.line([la, (lx - 70 * s, sh_y - 30 * s), (lx - 40 * s, hy - 30 * s)])
        p.line([ra, (rx2 + 6 * s, hy + 400 * s)])
        p.oval(rx2 + 6 * s, hy + 415 * s, 18 * s, 16 * s, fill=PAPER, w=4)
        if arms == "wave":
            phone(p, lx - 40 * s, hy - 90 * s, 58 * s, 96 * s, ang=10)
        else:
            p.line([(lx - 40 * s, hy - 50 * s), (lx - 44 * s, hy - 100 * s)], w=5)
        p.oval(lx - 40 * s, hy - 30 * s, 26 * s, 24 * s, fill=PAPER, w=4)
        for i in range(3):
            p.line([(lx - 92 * s - i * 6 * s, hy - 60 * s + i * 30 * s),
                    (lx - 110 * s - i * 6 * s, hy - 56 * s + i * 30 * s)], w=3)
    elif arms == "table":
        p.line([la, (lx + 4 * s, hy + 330 * s), (x - 40 * s, hy + 350 * s)])
        p.line([ra, (rx2 - 4 * s, hy + 330 * s), (x + 40 * s, hy + 350 * s)])
    # 머리
    head(p, x, hy, s, hair=hair, face=face, look=look, back=back, side=side)


def head(p, x, hy, s=1.0, hair="short", face="neutral", look=(0, 0), back=False, side=0):
    """머리와 얼굴. side는 고개 돌림(-1 왼쪽, 1 오른쪽)."""
    rx, ry = 58 * s, 68 * s
    if hair == "long":
        p.d.polygon([(x - rx - 8 * s, hy - 10 * s), (x - rx - 16 * s, hy + 150 * s),
                     (x + rx + 16 * s, hy + 150 * s), (x + rx + 8 * s, hy - 10 * s)], fill=PAPER)
        for i in range(-3, 4):
            xx = x + i * (rx / 3.2)
            if abs(i) >= 2 or back:
                p.line([(xx, hy - ry + 6 * s), (xx + i * 6 * s, hy + 150 * s)], w=3)
        p.line([(x - rx - 6 * s, hy - 10 * s), (x - rx - 16 * s, hy + 150 * s)])
        p.line([(x + rx + 6 * s, hy - 10 * s), (x + rx + 16 * s, hy + 150 * s)])
    p.oval(x, hy, rx, ry, fill=PAPER)
    # 귀
    if not back:
        p.oval(x - rx - 2 * s, hy + 6 * s, 10 * s, 18 * s, a0=90, a1=270, w=4)
        p.oval(x + rx + 2 * s, hy + 6 * s, 10 * s, 18 * s, a0=-90, a1=90, w=4)
    # 머리카락
    if back:
        for i in range(14):
            a = math.radians(200 + i * 10)
            p.line([(x + rx * 0.95 * math.cos(a), hy + ry * 0.95 * math.sin(a)),
                    (x + rx * 0.5 * math.cos(a), hy + ry * 0.2 + ry * 0.6 * math.sin(a))], w=3)
        return
    if hair == "short":
        for i in range(9):
            xx = x - rx * 0.8 + i * rx * 0.2 + side * 10 * s
            p.line([(xx, hy - ry * 0.92 + abs(i - 4) * 3 * s), (xx + 6 * s, hy - ry * 0.45)], w=3)
    elif hair == "spiky":
        pts = []
        for i in range(10):
            xx = x - rx + i * rx * 0.22
            pts.append((xx, hy - ry * (0.55 if i % 2 else 0.95)))
        p.line(pts, w=4)
    elif hair == "long":
        p.line([(x - rx * 0.85, hy - ry * 0.5), (x + rx * 0.85, hy - ry * 0.5)], w=3)
        for i in range(6):
            xx = x - rx * 0.7 + i * rx * 0.28
            p.line([(xx, hy - ry * 0.95), (xx, hy - ry * 0.5)], w=3)
    # 얼굴
    ex = 22 * s
    fx, fy = x + look[0] * 14 * s + side * 22 * s, hy + 6 * s + look[1] * 10 * s
    if face in ("neutral", "down", "sad"):
        p.dot(fx - ex, fy, 6 * s)
        p.dot(fx + ex, fy, 6 * s)
    if face == "flat":
        p.line([(fx - ex - 9 * s, fy), (fx - ex + 9 * s, fy)], w=4)
        p.line([(fx + ex - 9 * s, fy), (fx + ex + 9 * s, fy)], w=4)
        p.line([(fx - 10 * s, fy + 36 * s), (fx + 10 * s, fy + 36 * s)], w=4)
    elif face == "neutral":
        p.line([(fx - 8 * s, fy + 34 * s), (fx + 8 * s, fy + 34 * s)], w=4)
    elif face == "smile":
        p.oval(fx - ex, fy + 4 * s, 9 * s, 7 * s, a0=180, a1=360, w=4)
        p.oval(fx + ex, fy + 4 * s, 9 * s, 7 * s, a0=180, a1=360, w=4)
        p.oval(fx, fy + 26 * s, 16 * s, 12 * s, a0=10, a1=170, w=4)
    elif face in ("sad", "down"):
        p.line([(fx - ex - 12 * s, fy - 14 * s), (fx - ex + 8 * s, fy - 22 * s)], w=3)
        p.line([(fx + ex + 12 * s, fy - 14 * s), (fx + ex - 8 * s, fy - 22 * s)], w=3)
        p.oval(fx, fy + 42 * s, 12 * s, 8 * s, a0=200, a1=340, w=4)
    elif face == "shock":
        p.oval(fx - ex, fy, 9 * s, 11 * s, w=4)
        p.oval(fx + ex, fy, 9 * s, 11 * s, w=4)
        p.oval(fx, fy + 38 * s, 9 * s, 13 * s, w=4)
        sweat(p, x + rx + 14 * s, hy - 30 * s, s)
    elif face == "serious":
        p.dot(fx - ex, fy, 6 * s)
        p.dot(fx + ex, fy, 6 * s)
        p.line([(fx - ex - 12 * s, fy - 16 * s), (fx - ex + 10 * s, fy - 12 * s)], w=4)
        p.line([(fx + ex + 12 * s, fy - 16 * s), (fx + ex - 10 * s, fy - 12 * s)], w=4)
        p.line([(fx - 10 * s, fy + 36 * s), (fx + 10 * s, fy + 34 * s)], w=4)


def mosaic(p, x, hy, s, seed=0, density=1.0):
    """썸네일 조각들로 사람 모양을 만든다(단짝의 정체)."""
    rng = np.random.default_rng(seed)
    cells = []
    for gy in np.arange(hy - 60 * s, hy + 470 * s, 46 * s):
        if gy < hy + 70 * s:
            half = 58 * s * math.sqrt(max(0.0, 1 - ((gy - hy) / (70 * s)) ** 2))
        elif gy < hy + 120 * s:
            half = 28 * s
        else:
            half = 120 * s
        for gx in np.arange(x - half, x + half - 20 * s, 56 * s):
            if rng.random() < density:
                cells.append((gx + rng.normal(0, 4 * s), gy + rng.normal(0, 4 * s)))
    for i, (cx, cy) in enumerate(cells):
        thumb_rect(p, cx, cy, 50 * s, 38 * s, kind=0)


def ghost(base, draw_fn, alpha, seed):
    """흐린 레이어에 그린 뒤 투명도를 적용해 합친다."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gp = Pen(layer, seed)
    gp_paper = PAPER
    draw_fn(gp)
    a = np.array(layer)
    a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
    base.alpha_composite(Image.fromarray(a))


# ---------------------------------------------------------------- 컷 정의
def me(p, x, hy, s, **k):
    person(p, x, hy, s, hair="short", **k)


def f1(p, x, hy, s, **k):
    person(p, x, hy, s, hair="long", motif="heart", **k)


def f2(p, x, hy, s, **k):
    person(p, x, hy, s, hair="spiky", motif="tag", **k)


def back_head(p, x, y, s):
    """화면 앞쪽에 걸친 뒤통수와 어깨."""
    p.d.polygon([(x - 200 * s, y + 120 * s), (x + 200 * s, y + 120 * s),
                 (x + 240 * s, y + 500 * s), (x - 240 * s, y + 500 * s)], fill=PAPER)
    p.line([(x - 240 * s, y + 500 * s), (x - 200 * s, y + 130 * s), (x - 60 * s, y + 70 * s)])
    p.line([(x + 240 * s, y + 500 * s), (x + 200 * s, y + 130 * s), (x + 60 * s, y + 70 * s)])
    head(p, x, y, s * 1.0, back=True)


def cut01(p):
    me(p, 400, 1180, 0.85, arms="wave", face="smile")
    f1(p, 820, 1180, 0.85, face="flat")
    f2(p, 1140, 1180, 0.85, face="flat")
    p.text(170, 1180, "추천", f=PEN_S)
    p.line([(220, 1150), (300, 1060)], w=3)
    bubble(p, 560, 760, "넌 왜 아직도\n추천을 안 믿어?", tail=(430, 1000))


def cut02(p):
    me(p, 500, 1380, 1.5, arms="thumb", face="smile")
    f1(p, 1240, 1500, 1.3, face="flat", look=(-1, 0))
    bubble(p, 560, 800, "알고리즘이\n내 취향을 다 알아", tail=(520, 1180))
    bubble(p, 1170, 1050, "그래서?", tail=(1200, 1290))


def cut03(p):
    me(p, 580, 1360, 1.55, arms="phone", face="smile", side=1)
    f1(p, 1260, 1500, 1.3, face="flat", look=(-1, 0))
    sweat(p, 1100, 1350, 1.4)
    bubble(p, 620, 800, "밥 메뉴도, 옷도\n다 골라 줘", tail=(600, 1170))


def cut04(p):
    phone(p, 720, 1240, 560, 940, ang=-4)
    p.text(720, 1100, "오늘 당신이\n좋아할 것 ▶", f=PEN, color=(255, 255, 255, 255))
    for i in range(3):
        thumb_rect(p, 540 + i * 125, 1330, 100, 76, kind=0)
    hand(p, 860, 1900, 1.8, grip=True)
    p.line([(1120, 1600), (1120, 1380)], w=5)
    p.line([(1090, 1420), (1120, 1380), (1150, 1420)], w=5)


def cut05(p):
    me(p, 720, 1420, 1.7, arms="phone", face="neutral", look=(0, 1.4))
    bubble(p, 720, 820, "나보다 나를\n더 잘 안다니까", tail=(700, 1220))


def cut06(p):
    f1(p, 460, 1400, 1.4, face="sad", look=(1.2, 0), side=1)
    f2(p, 1000, 1400, 1.4, face="serious", look=(-1.2, 0), side=-1)
    bubble(p, 1000, 840, "그거 진짜\n네 취향 맞아?", tail=(1000, 1220))


def cut07(p):
    f1(p, 760, 1300, 1.05, face="serious")
    f2(p, 1120, 1300, 1.05, face="serious")
    back_head(p, 330, 1650, 1.7)
    bubble(p, 360, 1080, "응?", tail=(340, 1430))


def cut08(p):
    f1(p, 720, 1520, 2.2, face="serious")
    bubble(p, 720, 800, "그거 네 취향이 아니라\n길들여진 거야", tail=(720, 1270))


def cut09(p):
    me(p, 720, 1420, 1.6, arms="phone", face="flat", look=(0, 1.2))
    bubble(p, 720, 840, "그래도\n편하잖아", tail=(720, 1220))


def cut10(p):
    f1(p, 640, 1350, 0.95, back=True)
    f2(p, 960, 1350, 0.95, back=True)
    bubble(p, 1040, 860, "너나 많이\n넘겨라", tail=(980, 1200))
    bubble(p, 330, 1720, "잠깐만!!", tail=(60, 1900))


def cut11(p):
    me(p, 400, 1320, 1.0, arms="table", face="neutral", side=1)
    person(p, 1040, 1320, 1.0, hair="short", arms="table", face="smile", side=-1)
    table(p, 1680)
    phone(p, 720, 1780, 70, 120, ang=70)
    label(p, 90, 500, "다음날")


def cut12(p):
    person(p, 1080, 1400, 1.5, hair="short", arms="phone", face="smile", side=-1)
    bubble(p, 560, 900, "오늘은 뭐 볼까?\n추천 틀어 줄게", tail=(920, 1240))


def cut13(p):
    me(p, 520, 1380, 1.5, arms="table", face="down", look=(0, 1.2))
    table(p, 1900)
    back_head(p, 1200, 1600, 1.6)
    bubble(p, 470, 820, "나 사실…\n할 말 있어", tail=(500, 1170))
    bubble(p, 1130, 1050, "뭔데?", tail=(1170, 1380))


def cut14(p):
    me(p, 720, 1520, 2.2, face="sad", look=(0, 0.8))
    bubble(p, 720, 800, "내가 뭘 좋아하는지\n모르겠어", tail=(720, 1270))


def cut15(p):
    table(p, 1350, tilt=-40)
    phone(p, 720, 1620, 260, 440, ang=-8, face_down=True)
    hand(p, 760, 1700, 2.0)
    p.text(1060, 1150, "탁!", f=font(FONT_PEN, 150))
    for i in range(4):
        a = math.radians(-160 + i * 25)
        p.line([(720 + 360 * math.cos(a), 1600 + 320 * math.sin(a)),
                (720 + 460 * math.cos(a), 1600 + 400 * math.sin(a))], w=4)


def cut16(p):
    person(p, 720, 1450, 1.6, hair="short", arms="down", face="shock")
    bubble(p, 720, 820, "자…잠깐!\n그거 뒤집으면 안 돼!!", tail=(720, 1230))


def _pov_table(p):
    table(p, 1760, tilt=0)
    hand(p, 400, 2020, 1.5, flip=True)
    hand(p, 1040, 2020, 1.5)
    phone(p, 720, 1900, 150, 240, ang=0, face_down=True)


def cut17(p):
    ghost(p.img, lambda g: person(g, 720, 1250, 1.3, hair="short", arms="table",
                                  face="neutral"), 0.7, 17)
    _pov_table(p)
    p.text(720, 820, "어?", f=font(FONT_PEN, 110))


def cut18(p):
    ghost(p.img, lambda g: person(g, 720, 1250, 1.3, hair="short", arms="table",
                                  face="shock"), 0.38, 18)
    ghost(p.img, lambda g: mosaic(g, 720, 1250, 1.3, seed=18, density=0.45), 0.8, 181)
    _pov_table(p)
    bubble(p, 720, 800, "뭐…뭐야…?", tail=(720, 1150))


def cut19(p):
    ghost(p.img, lambda g: person(g, 720, 1520, 2.2, hair="short", face="sad"), 0.45, 19)
    ghost(p.img, lambda g: mosaic(g, 720, 1520, 2.2, seed=19, density=0.6), 0.85, 191)
    bubble(p, 720, 800, "화면 끄지\n말랬잖아…", tail=(720, 1260))


def cut20(p):
    me(p, 720, 1520, 2.2, face="shock")
    bubble(p, 720, 800, "너…너…\n설마…", tail=(720, 1260))


def cut21(p):
    ghost(p.img, lambda g: person(g, 720, 1450, 1.6, hair="short", face="sad"), 0.4, 21)
    ghost(p.img, lambda g: mosaic(g, 720, 1450, 1.6, seed=21, density=0.8), 0.9, 211)
    bubble(p, 720, 840, "응…\n맞아", tail=(720, 1230))


def cut22(p):
    me(p, 400, 1450, 0.95, arms="table", face="shock", side=1)
    mosaic(p, 1040, 1450, 0.95, seed=22, density=1.0)
    table(p, 1800)
    phone(p, 720, 1900, 70, 120, ang=70, face_down=True)
    p.text(720, 820, "나는 네가 넘긴\n영상들로 만들어진\n너야", f=PEN)


def cut23(p):
    thumb_rect(p, 120, 760, 560, 420, kind=1)
    thumb_rect(p, 760, 980, 560, 420, kind=2)
    thumb_rect(p, 440, 1480, 560, 420, kind=3)


def cut24(p):
    ghost(p.img, lambda g: person(g, 860, 1420, 1.5, hair="short", face="serious",
                                  side=-1), 0.45, 24)
    ghost(p.img, lambda g: mosaic(g, 860, 1420, 1.5, seed=24, density=0.8), 0.9, 241)
    back_head(p, 300, 1750, 1.6)
    bubble(p, 800, 800, "나랑 계속 지내려면\n조건이 있어", tail=(860, 1200))
    bubble(p, 320, 1300, "뭔데…?", tail=(300, 1560))


def cut25(p):
    ghost(p.img, lambda g: person(g, 1000, 1320, 1.05, hair="short", face="smile"), 0.55, 25)
    ghost(p.img, lambda g: mosaic(g, 1000, 1320, 1.05, seed=25, density=0.7), 0.7, 251)
    p.text(720, 820, "한 번도\n멈추지 않기.", f=PEN)


def cut26(p):
    table(p, 1650, tilt=-30)
    phone(p, 720, 1300, 300, 500, ang=6)
    hand(p, 700, 1600, 2.0, grip=True)
    for i in range(7):
        a = math.radians(-180 + i * 30)
        p.line([(720 + 330 * math.cos(a), 1300 + 360 * math.sin(a)),
                (720 + 420 * math.cos(a), 1300 + 450 * math.sin(a))], w=4)


def cut27(p):
    me(p, 430, 1360, 1.0, arms="phone", face="down", look=(0, 1.5))
    chair(p, 1040, 1680, 1.1)
    table(p, 1720)
    p.d.line([(40, 1720), (1400, 1720)], fill=INK, width=5)


def _end(p, txt=None, last=False):
    table(p, 1560, tilt=60)
    phone(p, 720, 1700, 220, 360, ang=-70)
    if last:
        play(p, 720, 1700, 40, color=(255, 255, 255, 255))
        p.line([(940, 1560), (940, 1440)], w=4)
        p.line([(915, 1470), (940, 1440), (965, 1470)], w=4)
    if txt:
        p.text(720, 980, txt, f=GOTH)


def cut28(p):
    _end(p, "무명 속에서\n되풀이한 행위가")


def cut29(p):
    _end(p, "나를 만드는\n두 번째 원인이다.")


def cut30(p):
    _end(p, None, last=True)


CUTS = [globals()[f"cut{i:02d}"] for i in range(1, 31)]


# ---------------------------------------------------------------- 실행
def render(i, fn):
    """컷 하나를 그린다. 그림 영역 밖은 잘라낸다."""
    art = Image.new("RGBA", (W, H), PAPER)
    fn(Pen(art, 1000 + i))
    frame = Image.new("RGBA", (W, H), PAPER)
    frame.paste(art.crop(BOX), BOX[:2])
    if i == 1:  # 상단 검은 띠
        d = ImageDraw.Draw(frame)
        d.rectangle((80, 150, 1360, 370), fill=(10, 10, 10, 255))
        d.multiline_text((720, 260), "숏폼을 넘기는 당신이\n꼭 보아야 할 영상", font=GOTH_B,
                         fill=(255, 255, 255, 255), anchor="mm", align="center", spacing=16)
    return frame.convert("RGB").resize((W // 2, H // 2), Image.LANCZOS)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
    out.mkdir(parents=True, exist_ok=True)
    imgs = []
    for i, fn in enumerate(CUTS, 1):
        try:
            im = render(i, fn)
        except Exception as e:  # 한 컷 실패가 전체를 멈추지 않게
            print(f"[오류] cut{i:02d}: {e}")
            im = Image.new("RGB", (W // 2, H // 2), (255, 255, 255))
        im.save(out / f"cut{i:02d}.png", optimize=True)
        imgs.append(im)
    # 10컷씩 모음(5x2)
    for k in range(3):
        sheet = Image.new("RGB", (5 * 360, 2 * 640), (255, 255, 255))
        for j, im in enumerate(imgs[k * 10:(k + 1) * 10]):
            t = im.resize((360, 640))
            d = ImageDraw.Draw(t)
            d.text((10, 8), f"{k * 10 + j + 1:02d}", fill=(200, 0, 0), font=font(FONT_GOTHIC, 26))
            d.rectangle((0, 0, 359, 639), outline=(220, 220, 220))
            sheet.paste(t, ((j % 5) * 360, (j // 5) * 640))
        sheet.save(out / f"sheet_{k + 1}.jpg", quality=88)
    print(f"완료: {out}")


if __name__ == "__main__":
    main()
