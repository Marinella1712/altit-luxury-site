"""Génère un PNG transparent 720x1280 avec un titre dans la même police/couleur/position que les vidéos."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
text, out = sys.argv[1], sys.argv[2]
font = ImageFont.truetype(sys.argv[3] if len(sys.argv) > 3 else 'fonts/CormorantGaramond-SemiBoldItalic.ttf', 73)
im = Image.new('RGBA', (720, 1280), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
# ligne de base mesurée sur les titres d'origine : bas du texte à y≈661, centré à x≈361
d.text((361, 661), text, font=font, fill=(251, 185, 192, 255), anchor='ms')
im.filter(ImageFilter.GaussianBlur(0.4)).save(out)
