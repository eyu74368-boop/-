"""AI가 그린 컷 그림에 한글 말풍선·문구를 얹고 애니매틱까지 만드는 스크립트.

그림 AI는 한글을 잘 못 쓰므로, 그림은 글자 없이 받고 글은 여기서 얹는다.

사용법:
    python3 compose_ai.py <prompts.json> <AI그림폴더> <출력폴더> [--fallback <선화폴더>]

- AI그림폴더 안의 cut01.png ~ cut30.png(jpg/webp도 됨)를 읽는다.
- 그림이 없는 컷은 --fallback 폴더의 선화를 그대로 쓴다.
- 출력: <출력폴더>/cutNN.png, <출력폴더>/애니매틱.mp4 (무음)
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import draw_haeng as dh  # noqa: E402

W, H = dh.W, dh.H


def load_ai(folder, n):
    """cutNN 그림을 찾아 9:16 크기(2배)로 맞춘다. 없으면 None."""
    for ext in ("png", "jpg", "jpeg", "webp"):
        f = Path(folder) / f"cut{n:02d}.{ext}"
        if f.exists():
            try:
                im = Image.open(f).convert("RGBA")
            except OSError as e:
                print(f"[경고] {f.name} 열기 실패: {e}")
                return None
            # 비율 유지하며 가운데 맞춤, 남는 곳은 흰색
            im.thumbnail((W, H), Image.LANCZOS)
            if im.width < W * 0.9:
                im = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
            canvas = Image.new("RGBA", (W, H), dh.PAPER)
            canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2), im)
            return canvas
    return None


def overlay(img, c):
    """한 컷의 글 요소를 얹는다."""
    p = dh.Pen(img, 5000 + c["cut"])
    for b in c.get("bubbles", []):
        dh.bubble(p, b["x"], b["y"], b["t"], tail=tuple(b["tail"]) if b.get("tail") else None)
    if c.get("label"):
        dh.label(p, 90, 500, c["label"])
    if c.get("caption"):
        p.text(720, 820, c["caption"], f=dh.PEN)
    if c.get("sfx"):
        p.text(1060, 1150, c["sfx"], f=dh.font(dh.FONT_PEN, 150))
    if c.get("end_text"):
        p.text(720, 980, c["end_text"], f=dh.GOTH)
    if c.get("band"):
        d = ImageDraw.Draw(img)
        d.rectangle((80, 150, 1360, 370), fill=(10, 10, 10, 255))
        d.multiline_text((720, 260), c["band"], font=dh.GOTH_B, fill=(255, 255, 255, 255),
                         anchor="mm", align="center", spacing=16)
    return img


def animatic(out, n, dur=3.5, xf=0.5):
    """컷 이미지들을 디졸브로 이어 무음 mp4를 만든다."""
    args = ["ffmpeg", "-y", "-v", "error"]
    for i in range(1, n + 1):
        args += ["-loop", "1", "-t", str(dur), "-framerate", "30", "-i", str(out / f"cut{i:02d}.png")]
    f, prev = [], "0:v"
    for i in range(1, n):
        f.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={xf}:offset={i * (dur - xf):.2f}[v{i}]")
        prev = f"v{i}"
    f.append(f"[{prev}]format=yuv420p[o]")
    args += ["-filter_complex", ";".join(f), "-map", "[o]", "-r", "30", "-c:v", "libx264",
             "-crf", "20", "-movflags", "+faststart", str(out / "애니매틱.mp4")]
    try:
        subprocess.run(args, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"[오류] 애니매틱 실패: {e}")


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__)
        sys.exit(1)
    spec = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    ai_dir, out = Path(a[1]), Path(a[2])
    fb = Path(a[a.index("--fallback") + 1]) if "--fallback" in a else None
    out.mkdir(parents=True, exist_ok=True)
    used_ai = 0
    for c in spec["cuts"]:
        n = c["cut"]
        img = load_ai(ai_dir, n)
        if img is None:
            if fb and (fb / f"cut{n:02d}.png").exists():
                Image.open(fb / f"cut{n:02d}.png").save(out / f"cut{n:02d}.png")
            else:
                print(f"[경고] cut{n:02d}: 그림 없음")
            continue
        used_ai += 1
        overlay(img, c).convert("RGB").resize((W // 2, H // 2), Image.LANCZOS).save(out / f"cut{n:02d}.png")
    print(f"AI 그림 {used_ai}컷, 나머지는 선화 사용")
    animatic(out, len(spec["cuts"]))
    print(f"완료: {out}")


if __name__ == "__main__":
    main()
