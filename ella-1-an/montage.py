#!/usr/bin/env python3
"""Montage « Ella 1 an » : enchaîne clips/01..NN dans l'ordre avec un fondu enchaîné.

Ajouter la vidéo des 1 an : la copier dans clips/12-an.mp4 (ou .mov), puis :
    python3 montage.py                      # sans titre ajouté
    python3 montage.py --titre12 "1 Year"   # + titre même police/couleur que les autres
Un fichier title-NN.png (créé avec make_title.py) est incrusté sur la vidéo NN.
"""
import argparse, glob, os, subprocess, json

os.chdir(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--titre12'); ap.add_argument('--out', default='Ella-1-an.mp4')
ap.add_argument('--fondu', type=float, default=0.5)
a = ap.parse_args()
if a.titre12:
    subprocess.run(['python3', 'make_title.py', a.titre12, 'title-12.png'], check=True)

def probe(f):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
        'format=duration:stream=codec_type', '-of', 'json', f]))
    return float(j['format']['duration']), any(s['codec_type'] == 'audio' for s in j['streams'])

clips = sorted(glob.glob('clips/*'))
args, parts, idx = [], [], 0
vlabels, alabels, durs = [], [], []
for k, f in enumerate(clips):
    num = os.path.basename(f)[:2]
    dur, has_audio = probe(f)
    args += ['-i', f]; vin = idx; idx += 1
    parts.append(f'[{vin}:v]scale=720:1280:force_original_aspect_ratio=decrease,'
                 f'pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1,format=yuv420p,'
                 f'trim=0:{dur},setpts=PTS-STARTPTS[v{k}]')
    v = f'v{k}'
    if os.path.exists(f'title-{num}.png'):
        args += ['-i', f'title-{num}.png']; t = idx; idx += 1
        parts.append(f'[{v}][{t}:v]overlay=0:0[v{k}t]'); v = f'v{k}t'
    if has_audio:
        parts.append(f'[{vin}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{dur},asetpts=PTS-STARTPTS[a{k}]')
    else:
        parts.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{dur}[a{k}]')
    vlabels.append(v); alabels.append(f'a{k}'); durs.append(dur)

pv, pa, total = vlabels[0], alabels[0], durs[0]
for k in range(1, len(clips)):
    off = total - a.fondu
    parts.append(f'[{pv}][{vlabels[k]}]xfade=transition=fade:duration={a.fondu}:offset={off:.3f}[x{k}]')
    parts.append(f'[{pa}][{alabels[k]}]acrossfade=d={a.fondu}[y{k}]')
    pv, pa, total = f'x{k}', f'y{k}', off + durs[k]
end = total - 0.8
parts.append(f'[{pv}]fade=t=in:d=0.4,fade=t=out:st={end:.3f}:d=0.8[vout]')
parts.append(f'[{pa}]afade=t=in:d=0.4,afade=t=out:st={end:.3f}:d=0.8[aout]')

cmd = ['ffmpeg', '-v', 'error', '-y', *args, '-filter_complex', ';'.join(parts),
       '-map', '[vout]', '-map', '[aout]', '-c:v', 'libx264', '-crf', '18', '-preset', 'slow',
       '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out]
subprocess.run(cmd, check=True)
print(f'OK -> {a.out} ({total:.1f} s, {len(clips)} vidéos)')
