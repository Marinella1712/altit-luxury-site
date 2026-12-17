#!/usr/bin/env python3
"""Éléments graphiques du montage : écrans animés (début / fin) et frise des mois.

python3 design.py intro  <fond.png> <sortie.mp4>
python3 design.py outro  <fond.png> <sortie.mp4> [final]
python3 design.py dots   <mois 1..12> <sortie.png>
"""
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS = 720, 1280, 30
PINK = (251, 185, 192)
F_SCRIPT = 'fonts/CormorantGaramond-SemiBoldItalic.ttf'
F_SERIF = 'fonts/CormorantGaramond-Medium.ttf'
F_SANS = 'fonts/Montserrat-Regular.ttf'


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def spaced(draw, xy, text, font, fill, spacing, anchor='ms'):
    """Texte centré avec espacement des lettres."""
    widths = [draw.textlength(c, font=font) for c in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = xy[0] - total / 2
    for c, w in zip(text, widths):
        draw.text((x, xy[1]), c, font=font, fill=fill, anchor='ls')
        x += w + spacing


def background(path):
    im = Image.open(path).convert('RGB').resize((W, H))
    im = im.filter(ImageFilter.GaussianBlur(14))
    im = ImageEnhance.Brightness(im).enhance(0.42)
    return im


def card(bg, lines, dur, out, fade_out=False):
    """lines : liste de (texte, police, taille, couleur, y, début_anim, espacement)."""
    fonts = {}
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for i in range(n):
        t = i / FPS
        z = 1.0 + 0.05 * t / dur                      # zoom lent du fond
        zw, zh = int(W * z), int(H * z)
        frame = bg.resize((zw, zh)).crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for text, fpath, size, color, y, start, sp in lines:
            k = ease((t - start) / 0.9)
            if k <= 0:
                continue
            font = fonts.setdefault((fpath, size), ImageFont.truetype(fpath, size))
            col = color + (int(255 * k),)
            yy = y + (1 - k) * 22
            if sp:
                spaced(d, (W / 2, yy), text, font, col, sp)
            elif text == '—':
                d.line((W / 2 - 40 * k, yy, W / 2 + 40 * k, yy), fill=col, width=1)
            else:
                d.text((W / 2, yy), text, font=font, fill=col, anchor='ms')
        frame = Image.alpha_composite(frame.convert('RGBA'), layer).convert('RGB')
        if fade_out and t > dur - 1.0:
            frame = ImageEnhance.Brightness(frame).enhance(max(0, (dur - t) / 1.0))
        p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()


def dots(month, out):
    """Frise de 12 points en bas de l'écran : les mois passés en rose."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gap, y = 34, 1212
    x0 = W / 2 - gap * 5.5
    for i in range(1, 13):
        x = x0 + (i - 1) * gap
        if i < month:
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=PINK + (230,))
        elif i == month:
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=PINK + (255,))
        else:
            d.ellipse((x - 4, y - 4, x + 4, y + 4), outline=(255, 255, 255, 150), width=1)
    # signature discrète en haut
    f = ImageFont.truetype(F_SANS, 15)
    spaced(d, (W / 2, 78), 'ELLA  ·  MY FIRST YEAR', f, (255, 255, 255, 190), 4)
    im.save(out)


if __name__ == '__main__':
    kind = sys.argv[1]
    if kind == 'dots':
        dots(int(sys.argv[2]), sys.argv[3])
    elif kind == 'intro':
        card(background(sys.argv[2]), [
            ('MY FIRST YEAR', F_SANS, 20, (255, 255, 255), 520, 0.2, 7),
            ('Ella', F_SCRIPT, 210, PINK, 700, 0.5, 0),
            ('—', F_SANS, 10, PINK, 770, 1.1, 0),
            ('17 · 12 · 2025', F_SERIF, 34, (255, 255, 255), 830, 1.3, 0),
        ], 4.0, sys.argv[3])
    elif kind == 'outro':
        final = len(sys.argv) > 4 and sys.argv[4] == 'final'
        if final:   # après la vidéo des 1 an
            lines = [('HAPPY 1ST BIRTHDAY', F_SANS, 20, (255, 255, 255), 520, 0.2, 7),
                     ('Ella', F_SCRIPT, 210, PINK, 700, 0.5, 0),
                     ('—', F_SANS, 10, PINK, 770, 1.1, 0),
                     ('17 · 12 · 2026', F_SERIF, 34, (255, 255, 255), 830, 1.3, 0)]
        else:       # en attendant demain
            lines = [('TO BE CONTINUED', F_SANS, 20, (255, 255, 255), 560, 0.2, 7),
                     ('1 Year', F_SCRIPT, 150, PINK, 720, 0.5, 0),
                     ('—', F_SANS, 10, PINK, 780, 1.1, 0),
                     ('17 · 12 · 2026', F_SERIF, 34, (255, 255, 255), 840, 1.3, 0)]
        card(background(sys.argv[2]), lines, 4.5, sys.argv[3], fade_out=True)
