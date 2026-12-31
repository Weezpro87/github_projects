"""Finish every frame in parallel and encode. Usage: python3 assemble.py FRAME_DIR AUDIO OUT.mp4"""
import sys, subprocess, cv2
from multiprocessing import Pool
from finish import finish
D, AUD, OUT = sys.argv[1:4]; N = 1356
h, w = cv2.imread(f'{D}/f0000.png').shape[:2]
def one(i): return finish(cv2.imread(f'{D}/f{i:04d}.png')[..., ::-1], i).tobytes()
if __name__ == '__main__':
    p = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-i',AUD,'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:a','aac','-b:a','256k','-movflags','+faststart','-t',str(N/24),OUT], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(one, range(N), chunksize=4): p.stdin.write(b)
    p.stdin.close(); sys.exit(p.wait())
