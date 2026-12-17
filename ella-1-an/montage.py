#!/usr/bin/env python3
"""Montage « Ella 1 an » : écran titre, mois 1..N sans le son d'origine, frise des mois,
transitions douces, écran de fin et berceuse (music.py).

Demain : copier la vidéo des 1 an dans clips/12-an.mp4 (ou .mov), puis
    ./prep_hdr_bw.sh IMG.mov clips/12-an.mp4 [--garder-rendu] && python3 make_title.py "1 an" title-12.png --ombre && python3 montage.py
Dès que 12 vidéos sont présentes, l'écran de fin devient « Happy Birthday Ella ».
"""
import argparse, glob, os, subprocess, json

os.chdir(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--titre12', help='titre à incruster sur la vidéo des 1 an, ex. "1 Year"')
ap.add_argument('--out', default='Ella-1-an.mp4')
ap.add_argument('--musique', help='fichier audio à utiliser à la place de la berceuse')
a = ap.parse_args()
os.makedirs('build', exist_ok=True)
run = lambda *c: subprocess.run(list(c), check=True)

if a.titre12:
    run('python3', 'make_title.py', a.titre12, 'title-12.png')

clips = sorted(glob.glob('clips/*'))
final = len(clips) >= 12

def duration(f):
    return float(json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', f]))['format']['duration'])

# --- éléments graphiques
run('ffmpeg', '-v', 'error', '-y', '-ss', '3.5', '-i', clips[0], '-frames:v', '1', 'build/bg-intro.png')
run('ffmpeg', '-v', 'error', '-y', '-ss', '3.0', '-i', clips[-1], '-frames:v', '1', 'build/bg-outro.png')
run('python3', 'design.py', 'intro', 'build/bg-intro.png', 'build/intro.mp4')
run('python3', 'design.py', 'outro', 'build/bg-outro.png', 'build/outro.mp4', *(['final'] if final else []))
for k in range(1, len(clips) + 1):
    run('python3', 'design.py', 'dots', str(k), f'build/dots-{k:02d}.png')

# --- graphe ffmpeg
FADE_IN, FADE, FADE_OUT = 0.8, 0.5, 0.8
args, parts, idx = [], [], 0
seq = [('build/intro.mp4', None)] + [(f, k + 1) for k, f in enumerate(clips)] + [('build/outro.mp4', None)]
labels, durs = [], []
for j, (f, month) in enumerate(seq):
    dur = duration(f)
    args += ['-i', f]; vin = idx; idx += 1
    chain = (f'[{vin}:v]scale=720:1280:force_original_aspect_ratio=decrease,'
             f'pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1,trim=0:{dur:.3f},setpts=PTS-STARTPTS')
    if month:   # zoom très lent + vignette + léger grain de film
        chain += (f",scale=w='2*trunc(360*(1+0.04*t/{dur:.3f}))':h=-2:eval=frame:flags=bicubic,"
                  f'crop=720:1280,vignette=PI/5,noise=alls=5:allf=t')
    parts.append(chain + f',format=yuv420p[v{j}]')
    v = f'v{j}'
    if month:
        overlays = [f'build/dots-{month:02d}.png']
        if os.path.exists(f'title-{month:02d}.png'):
            overlays.append(f'title-{month:02d}.png')
        for o in overlays:
            args += ['-i', o]; t = idx; idx += 1
            parts.append(f'[{v}][{t}:v]overlay=0:0:format=auto[{v}o]'); v += 'o'
    labels.append(v); durs.append(dur)

pv, total = labels[0], durs[0]
for j in range(1, len(seq)):
    if j == 1:
        tr, d = 'fade', FADE_IN                # titre -> 1 mois
    elif j == len(seq) - 1:
        tr, d = 'fadeblack', FADE_OUT          # dernier mois -> écran de fin
    else:
        tr, d = 'fadewhite', FADE              # mois -> mois : petit flash blanc doux
    off = total - d
    parts.append(f'[{pv}][{labels[j]}]xfade=transition={tr}:duration={d}:offset={off:.3f},format=yuv420p[x{j}]')
    pv, total = f'x{j}', off + durs[j]
parts.append(f'[{pv}]fade=t=in:d=0.5[vout]')

# --- musique (le son d'origine des vidéos n'est pas utilisé)
music = a.musique
if not music:
    music = 'build/music.wav'
    run('python3', 'music.py', f'{total:.2f}', music)
args += ['-i', music]; m = idx
parts.append(f'[{m}:a]atrim=0:{total:.3f},afade=t=out:st={total - 2.5:.3f}:d=2.5,'
             f'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[aout]')

run('ffmpeg', '-v', 'error', '-y', *args, '-filter_complex', ';'.join(parts),
    '-map', '[vout]', '-map', '[aout]', '-t', f'{total:.3f}',
    '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out)
print(f'OK -> {a.out} ({total:.1f} s, {len(clips)} vidéos)')
