"""Génère un PNG transparent 720x1280 avec un titre dans la même police/couleur/position que les vidéos.
Usage : python3 make_title.py "<texte>" <sortie.png> [--ombre]   (--ombre : halo sombre très doux pour fond clair)
"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
text, out = sys.argv[1], sys.argv[2]
shadow = '--ombre' in sys.argv
font = ImageFont.truetype('fonts/CormorantGaramond-SemiBoldItalic.ttf', 73)
POS = (361, 661)   # ligne de base mesurée sur les titres d'origine : bas du texte à y≈661, centré à x≈361
im = Image.new('RGBA', (720, 1280), (0, 0, 0, 0))
if shadow:
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((POS[0] + 1, POS[1] + 2), text, font=font, fill=(0, 0, 0, 150), anchor='ms',
                            stroke_width=3, stroke_fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(7)))
txt = Image.new('RGBA', im.size, (0, 0, 0, 0))
ImageDraw.Draw(txt).text(POS, text, font=font, fill=(251, 185, 192, 255), anchor='ms')
im = Image.alpha_composite(im, txt.filter(ImageFilter.GaussianBlur(0.4)))
im.save(out)
