"""Timing mix: 1948 line, song, narrator. Song is placed so its bass drop lands exactly on DROP_FRAME.
Usage: python3 mix.py SONG VOICE.wav VOICE.json OUT.mp3 [--cues cues.json]"""
import sys, json, subprocess, os, numpy as np
from scipy.ndimage import gaussian_filter1d
SR, FPS, BPM = 48000, 24, 80.99
DROP_FRAME, SONG_DROP = 805, 23.80              # film frame; seconds into the song
DROP = DROP_FRAME/FPS; BEAT = 60/BPM; KICK = DROP+28*BEAT; END = KICK+2.2
song, vw, vj, out = sys.argv[1:5]; here = os.path.dirname(os.path.abspath(__file__))
def rd(p): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()
rms = lambda a: np.sqrt((a[np.abs(a) > .01]**2).mean())
n = int(END*SR); bus = np.zeros((n,2)); talk = np.zeros(n)
def put(a, t, dst=bus):
    i = int(t*SR); a = a[:n-i]; dst[i:i+len(a)] += a
old = rd(here+'/assets/cold-open-1948.mp4'); put(old*(.09/rms(old)), 0)
v = rd(vw); cues = json.load(open(vj)); dur = [c['end']-c['start'] for c in cues]
# before the drop: lines 1-11 spread over the 8-bar intro, "And this," finishing just ahead of it
pre = range(11); weight = np.array([.35,.7,.35,.6,.8,.3,.3,.8,.6,.6]); t = DROP-23.80+.75
free = (DROP-.30)-t-sum(dur[i] for i in pre); gaps = weight/weight.sum()*free
if free < 1.5: print(f'WARNING: intro is tight, {free:.2f}s of pauses')
at = []
for i in pre: at.append(t); t += dur[i]+(gaps[i] if i < 10 else 0)
at += [DROP+b*BEAT for b in (1, 8, 14, 17, 21, 24)]
for c, a, d in zip(cues, at, dur):
    s = v[int(c['start']*SR):int(c['end']*SR)]; put(s*(.11/rms(s)), a); talk[int(max(0,a-.08)*SR):int((a+d+.12)*SR)] = 1
m = rd(song); i0 = int((SONG_DROP-(DROP-9.7417))*SR); bed = np.zeros((n,2)); put(m[max(0,i0):], 9.7417, bed)
bed[int(KICK*SR)+int(.09*SR):] = 0                # one kick on the cream frame, then silence
g = 10**(-18*np.clip(gaussian_filter1d(talk, .05*SR), 0, 1)/20); g[int(DROP*SR):int((DROP+.6)*SR)] = 1
bed *= (.20/rms(bed))*g[:,None]
# small hits on the exact action frame, made from noise and sine: (time, kind, level)
rng = np.random.default_rng(5)
def hit(kind):
    x = np.arange(int(.18*SR))/SR; nz = rng.normal(size=len(x)); hp = np.diff(nz, prepend=0)
    if kind == 'click': return hp*np.exp(-x*900)*.5+np.sin(6.283*2100*x)*np.exp(-x*420)*.35
    if kind == 'glitch': return hp*(np.sign(np.sin(6.283*61*x)) > 0)*np.exp(-x*38)*.35
    return np.sin(6.283*(70*x+18*(1-np.exp(-x*60))/60*10))*np.exp(-x*26)*.9+hp*np.exp(-x*500)*.25   # thock
for at_, kind, lv in ((.04,'thock',.16),(9.75,'glitch',.07),(12.59,'click',.16),(12.68,'click',.09),(20.875,'click',.18),(22.417,'glitch',.07),(29.375,'glitch',.06),(49.667,'thock',.34),(49.96,'click',.10)):
    h = hit(kind)*lv; put(np.dstack([h,h])[0], at_)
mix = bus+bed
def enc(gain):                                    # fixed gain and a limiter, so the drop keeps its punch
    p = subprocess.Popen(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af',f'volume={gain:.2f}dB,alimiter=limit=0.84:level=false:attack=2:release=60','-b:a','320k',out],stdin=subprocess.PIPE)
    p.communicate(mix.astype(np.float32).tobytes())
    r = subprocess.run(['ffmpeg','-hide_banner','-i',out,'-af','ebur128=framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr
    return float(r.split('I:')[-1].split()[0])
gain = 0.
for _ in range(3):
    lufs = enc(gain)
    if abs(lufs+14) < .2: break
    gain += -14-lufs
print(f'loudness {lufs:.1f} LUFS')
res = [dict(text=c['text'], start=round(a,2), end=round(a+d,2)) for c,a,d in zip(cues,at,dur)]
if '--timing' in sys.argv: json.dump(dict(fps=FPS,bpm=BPM,drop_frame=DROP_FRAME,kick_frame=round(KICK*FPS),end=round(END,2),lines=res), open(here+'/timing.json','w'), indent=1)
print('drop %.3fs frame %d | kick %.2fs | end %.2fs | pauses %.1fs'%(DROP,DROP_FRAME,KICK,END,free))
for r in res: print('%6.2f - %5.2f  %s'%(r['start'],r['end'],r['text']))
