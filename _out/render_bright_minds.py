"""전구 머리 인형이 불이 켜지고 학사모를 쓰는 9:16 애니메이션 렌더러."""
import math, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 10.0
N = int(FPS * DUR)
S = 2  # 슈퍼샘플링 배율
OUT = "/tmp/claude-0/s/232984900184/scratchpad/frames"
SCENE_T, SCENE_B = 640, 1600
random.seed(3); rng = np.random.default_rng(3)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ftitle = ImageFont.truetype(FB, 58)
fcap = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)

def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def seg(t, a, b): return ease((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k

# 배경(종이 질감 + 비네트) 미리 생성
bh = SCENE_B - SCENE_T
yy, xx = np.mgrid[0:bh, 0:W]
vig = 1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - bh / 2) / (bh / 2)) ** 2) / 2
base = (rng.normal(0, 1, (bh // 8 + 1, W // 8 + 1)))
base = np.array(Image.fromarray(((base + 3) * 40).clip(0, 255).astype(np.uint8)).resize((W, bh), Image.BICUBIC)) / 255.0
bg = np.stack([92 + 25 * base, 88 + 22 * base, 76 + 18 * base], -1) * vig[..., None]
bg[bh - 120:] *= 0.55  # 바닥
grain_tile = rng.normal(0, 10, (bh + 64, W + 64)).astype(np.float32)

BONE = (214, 210, 196); EDGE = (40, 38, 32)

def limb(d, p, q, w):
    """둥근 끝 굵은 선(외곽선 포함)."""
    for col, ww in ((EDGE, w + 6), (BONE, w)):
        d.line([p, q], fill=col, width=int(ww * S))
        for c in (p, q):
            r = ww * S / 2
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col)

def P(x, y): return (x * S, (y - SCENE_T) * S)

def figure(d, glow_d, x, hunch, lit, flick, cap, tassel, t):
    """의자에 앉은 전구머리 인물 하나와 모자를 그린다."""
    seat_y = 1330
    # 의자
    d.line([P(x - 70, 1100), P(x - 60, 1560)], fill=(30, 28, 24), width=14 * S)
    d.line([P(x - 70, seat_y + 10), P(x + 90, seat_y + 10)], fill=(30, 28, 24), width=16 * S)
    d.line([P(x + 85, seat_y + 10), P(x + 90, 1560)], fill=(30, 28, 24), width=10 * S)
    # 책상
    d.polygon([P(x + 170, 1225), P(x + 330, 1205), P(x + 330, 1235), P(x + 170, 1255)], fill=(28, 26, 22))
    d.line([P(x + 300, 1235), P(x + 305, 1560)], fill=(28, 26, 22), width=10 * S)
    d.rounded_rectangle([*P(x + 200, 1188), *P(x + 290, 1214)], 4 * S, fill=(150, 160, 160), outline=EDGE, width=3 * S)
    bob = 3 * math.sin(t * 2.2 + x)
    hip = (x, seat_y - 10)
    sh = (x + lerp(10, 75, hunch), 1110 + lerp(0, 40, hunch) + bob)
    knee = (x + 140, seat_y)
    foot = (x + 135, 1550)
    limb(d, P(*hip), P(*knee), 26); limb(d, P(*knee), P(*foot), 22)
    d.polygon([P(foot[0] - 10, foot[1] - 8), P(foot[0] + 45, foot[1] + 6), P(foot[0] - 10, foot[1] + 12)], fill=BONE, outline=EDGE)
    # 갈비뼈 몸통
    limb(d, P(*hip), P(*sh), 30)
    for i in range(1, 5):
        k = i / 5; cx = lerp(hip[0], sh[0], k); cy = lerp(hip[1], sh[1], k)
        d.arc([*P(cx - 28, cy - 14), *P(cx + 34, cy + 14)], 200, 340, fill=EDGE, width=3 * S)
    elbow = (sh[0] + 70, sh[1] + 110); hand = (x + 215, 1215 + (0 if hunch > .5 else -5))
    limb(d, P(*sh), P(*elbow), 20); limb(d, P(*elbow), P(*hand), 18)
    # 목(전구 소켓)
    nk = (sh[0] + lerp(0, 25, hunch), sh[1] - 40)
    d.rounded_rectangle([*P(nk[0] - 22, nk[1] - 10), *P(nk[0] + 22, nk[1] + 40)], 6 * S, fill=(120, 118, 108), outline=EDGE, width=3 * S)
    for j in range(3):
        d.line([P(nk[0] - 22, nk[1] + j * 12), P(nk[0] + 22, nk[1] + j * 12 + 4)], fill=EDGE, width=3 * S)
    # 전구 머리
    hc = (nk[0] + lerp(0, 18, hunch), nk[1] - 75)
    R = 62
    on = lit * flick
    fill = tuple(int(lerp(a, b, on)) for a, b in ((95, 255), (95, 236), (88, 150)))
    d.ellipse([*P(hc[0] - R, hc[1] - R), *P(hc[0] + R, hc[1] + R)], fill=fill, outline=EDGE, width=5 * S)
    d.polygon([P(hc[0] - 30, hc[1] + 45), P(hc[0] + 30, hc[1] + 45), P(hc[0] + 22, nk[1] - 8), P(hc[0] - 22, nk[1] - 8)], fill=fill)
    d.line([P(hc[0] - 30, hc[1] + 45), P(hc[0] - 22, nk[1] - 8)], fill=EDGE, width=5 * S)
    d.line([P(hc[0] + 30, hc[1] + 45), P(hc[0] + 22, nk[1] - 8)], fill=EDGE, width=5 * S)
    fc = (255, 255, 230) if on > .5 else (60, 58, 50)
    d.line([P(hc[0] - 14, hc[1] + 35), P(hc[0] - 8, hc[1]), P(hc[0], hc[1] + 12), P(hc[0] + 8, hc[1]), P(hc[0] + 14, hc[1] + 35)], fill=fc, width=4 * S)
    d.arc([*P(hc[0] - 42, hc[1] - 42), *P(hc[0] - 6, hc[1] - 6)], 190, 260, fill=(255, 255, 255), width=5 * S)
    if on > 0:
        gr = 190 * on
        glow_d.ellipse([*P(hc[0] - gr, hc[1] - gr), *P(hc[0] + gr, hc[1] + gr)], fill=(int(255 * on), int(210 * on), int(90 * on)))
        for i in range(12):
            a = i * math.pi / 6 + t * 0.6
            r1, r2 = R + 25, R + 25 + 55 * on * (0.8 + 0.2 * math.sin(t * 8 + i))
            d.line([P(hc[0] + r1 * math.cos(a), hc[1] + r1 * math.sin(a)), P(hc[0] + r2 * math.cos(a), hc[1] + r2 * math.sin(a))],
                   fill=(255, 235, 140), width=6 * S)
    return hc, R

def draw_cap(d, cx, cy, tilt, tassel):
    """학사모(사각판 + 모자 + 술)."""
    c, s = math.cos(tilt), math.sin(tilt)
    def rot(px, py): return P(cx + px * c - py * s, cy + px * s + py * c)
    d.polygon([rot(-48, 0), rot(48, 0), rot(42, 34), rot(-42, 34)], fill=(22, 22, 26), outline=(70, 70, 80))
    d.polygon([rot(-95, -6), rot(0, -32), rot(95, -6), rot(0, 20)], fill=(18, 18, 22), outline=(90, 90, 100))
    d.ellipse([*rot(-6, -12), *rot(6, 0)], fill=(230, 190, 60))
    tip = (55 + 10 * math.sin(tassel), 55 + 8 * math.cos(tassel))
    d.line([rot(0, -6), rot(70, -8), rot(70 + tip[0] * .2, tip[1])], fill=(230, 190, 60), width=4 * S)
    tx, ty = 70 + tip[0] * .2, tip[1]
    d.polygon([rot(tx - 8, ty), rot(tx + 8, ty), rot(tx + 10, ty + 34), rot(tx - 10, ty + 34)], fill=(240, 200, 70))

def arm(d, x, ext, open_):
    """천장에서 내려오는 기계팔."""
    top = SCENE_T - 10
    y = lerp(top + 40, 860, ext)
    d.line([P(x, top), P(x, y)], fill=(225, 222, 210), width=12 * S)
    d.line([P(x, top), P(x, y)], fill=(80, 78, 70), width=4 * S)
    d.ellipse([*P(x - 16, y - 16), *P(x + 16, y + 16)], fill=(60, 58, 52), outline=(210, 205, 190), width=3 * S)
    for sgn in (-1, 1):
        a = math.radians(90 + sgn * (25 + 35 * open_))
        ex, ey = x + 70 * math.cos(a) * -1 * -1, y + 70 * math.sin(a)
        ex = x - sgn * 60 * (0.6 + open_)
        d.line([P(x, y), P(ex, y + 45)], fill=(210, 205, 190), width=8 * S)
        d.line([P(ex, y + 45), P(ex + sgn * 15, y + 75)], fill=(210, 205, 190), width=8 * S)
    return y

XS = [250, 640]
STAG = [0.0, 0.55]
for f in range(N):
    t = f / FPS
    sc = Image.new("RGB", (W * S, bh * S))
    sc.paste(Image.fromarray(bg.clip(0, 255).astype(np.uint8)).resize((W * S, bh * S)))
    glow = Image.new("RGB", (W * S, bh * S)); gd = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(sc)
    for i, x in enumerate(XS):
        o = STAG[i]
        lit = seg(t, 1.6 + o * .5, 2.6 + o * .5)
        flick = 1.0
        if 1.6 + o * .5 < t < 2.6 + o * .5:
            flick = 1.0 if random.random() > 0.35 else 0.15
        hunch = 1 - seg(t, 7.0 + o * .3, 7.9 + o * .3)
        # 팔: 3.2~4.4 하강, 4.4~4.8 놓기, 4.8~5.8 복귀 (오른쪽은 지연)
        a0 = 3.2 + o
        ext = seg(t, a0, a0 + 1.2) * (1 - seg(t, a0 + 1.6, a0 + 2.6))
        open_ = seg(t, a0 + 1.2, a0 + 1.5)
        hc, R = figure(d, gd, x, hunch, lit, flick, None, 0, t)
        ay = arm(d, hc[0], ext, open_) if t > a0 - .1 and t < a0 + 2.8 else None
        placed = t >= a0 + 1.2
        target = (hc[0] + 4, hc[1] - R - 4)
        if ay is not None and not placed:
            draw_cap(d, hc[0], ay + 95, 0.0, t * 3)
        elif placed:
            k = seg(t, a0 + 1.2, a0 + 1.35)
            # 놓는 순간 살짝 튕김
            bounce = -14 * math.sin(min(1, (t - a0 - 1.2) / .35) * math.pi) * (1 - k * .3)
            draw_cap(d, target[0], target[1] + bounce, -0.12, t * 4 + math.sin(t * 6) * (1 - seg(t, a0 + 1.2, a0 + 3)))
    # 반짝이
    if t > 7.6:
        for i in range(26):
            rr = random.Random(i * 7 + int(t * 6))
            px, py = rr.uniform(80, 1000), rr.uniform(SCENE_T + 40, 1250)
            sz = rr.uniform(6, 16) * seg(t, 7.6, 8.2)
            d.line([P(px - sz, py), P(px + sz, py)], fill=(255, 240, 170), width=3 * S)
            d.line([P(px, py - sz), P(px, py + sz)], fill=(255, 240, 170), width=3 * S)
    glow = glow.filter(ImageFilter.GaussianBlur(70 * S))
    sc = sc.resize((W, bh), Image.LANCZOS)
    arr = np.asarray(sc).astype(np.float32) + np.asarray(glow.resize((W, bh))).astype(np.float32) * 0.75
    ox, oy = rng.integers(0, 64, 2)
    arr += grain_tile[oy:oy + bh, ox:ox + W, None]
    arr *= 1 + 0.03 * math.sin(t * 23)  # 옛 필름 깜빡임
    frame = Image.new("RGB", (W, H), (0, 0, 0))
    frame.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8)), (0, SCENE_T))
    fd = ImageDraw.Draw(frame)
    # 제목 (노란 강조 단어)
    for ln, words in enumerate([[("How ", 0), ("Bright Minds", 1)], [("Are ", 0), ("Made", 1)]]):
        tw = sum(fd.textlength(w, font=ftitle) for w, _ in words); cx = (W - tw) / 2
        for w, hl in words:
            fd.text((cx, 470 + ln * 76), w, font=ftitle, fill=(255, 238, 80) if hl else (255, 255, 255))
            cx += fd.textlength(w, font=ftitle)
    a = seg(t, 8.0, 8.8)
    if a > 0:
        col = tuple(int(255 * a) for _ in range(3))
        for ln, s_ in enumerate(["Light up the ones who think,", "then crown them."]):
            tw = fd.textlength(s_, font=fcap)
            fd.text(((W - tw) / 2, 1680 + ln * 58), s_, font=fcap, fill=col)
    frame.save(f"{OUT}/f{f:04d}.png")

# 효과음: 전구 켜짐(띵) + 모자 착(퐁)
sr = 44100; audio = np.zeros(int(sr * DUR))
def add(at, sig):
    i = int(at * sr); audio[i:i + len(sig)] += sig[:len(audio) - i]
def ding(fq, d=1.2):
    tt = np.arange(int(sr * d)) / sr
    return 0.25 * np.exp(-tt * 3) * (np.sin(2 * np.pi * fq * tt) + .4 * np.sin(2 * np.pi * fq * 2.01 * tt))
def pop():
    tt = np.arange(int(sr * .25)) / sr
    return 0.35 * np.exp(-tt * 18) * np.sin(2 * np.pi * (300 - 500 * tt) * tt * 2)
for i, o in enumerate(STAG):
    add(2.6 + o * .5, ding(880 + 220 * i)); add(4.4 + o, pop())
for k, fq in enumerate([523, 659, 784, 1047]):
    add(7.7 + k * .12, ding(fq, 1.5) * .7)
audio = (audio / max(1, np.abs(audio).max()) * 0.8 * 32767).astype(np.int16)
with wave.open(OUT + "/a.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(audio.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{OUT}/f%04d.png", "-i", OUT + "/a.wav",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-shortest",
                "/home/user/-/_out/bright_minds.mp4"], check=True)
print("done")
