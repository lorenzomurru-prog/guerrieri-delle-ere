import wave,numpy as np,sys
from PIL import Image
rows=[]
for f in sys.argv[2:]:
    w=wave.open(f);x=np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768.;sr=w.getframerate()
    n=512;h=96;fr=[np.abs(np.fft.rfft(x[i:i+n]*np.hanning(n)))[:160] for i in range(0,len(x)-n,h)]
    S=np.log1p(np.array(fr).T*20);S=(S/S.max()*255)[::-1].astype(np.uint8)
    print(f, f"dur={len(x)/sr:.2f}s peak={np.abs(x).max():.2f} active={np.mean(np.abs(x)>0.02):.2f}")
    rows.append(Image.fromarray(S).resize((400,110)))
out=Image.new('L',(400,115*len(rows)))
for i,r in enumerate(rows): out.paste(r,(0,i*115))
out.save(sys.argv[1])
