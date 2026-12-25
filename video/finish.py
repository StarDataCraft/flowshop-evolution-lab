import json,subprocess,numpy as np,soundfile as sf,cv2,sys
sys.argv=["x","none"]; import render as R
L=R.L; sr=48000; t=0; st={}
for n,_,_ in L: st[n]=t; t+=round(R.DUR[n]*30)/30
N=int(t*sr); v=np.zeros(N)
for n,_,_ in L:
    a,r=sf.read(f"work/{n}.wav"); a=np.interp(np.arange(int(len(a)*sr/r))*r/sr,np.arange(len(a)),a); i=int((st[n]+R.LEAD)*sr); v[i:i+len(a)]+=a[:N-i]
# quiet synthesized pad: four slow chords
T=np.arange(N)/sr; m=np.zeros(N); CH=[(110,164.81,220,277.18),(92.5,138.59,185,277.18),(73.42,146.83,220,293.66),(82.41,164.81,246.94,329.63)]; B=8.0
for k in range(int(t/B)+1):
    e=np.clip((T-k*B+1.5)/3,0,1)*np.clip(((k+1)*B+1.5-T)/3,0,1)
    for q,f in enumerate(CH[k%4]): m+=e*(np.sin(2*np.pi*f*T)+.35*np.sin(2*np.pi*f*1.003*T+q)+.12*np.sin(4*np.pi*f*T))/(q+2)
m*=np.clip(T/2,0,1)*np.clip((t-T)/3,0,1); m/=abs(m).max(); mix=v/abs(v).max()*.8+m*.055; sf.write("work/mix.wav",mix,sr)
open("work/list.txt","w").write("".join(f"file '{n}.mp4'\n" for n,_,_ in L))
subprocess.run("ffmpeg -y -loglevel error -f concat -safe 0 -i work/list.txt -i work/mix.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=9 -ar 48000 -c:a aac -b:a 192k -shortest -movflags +faststart out/evolved-algorithms.mp4",shell=True,check=True)
ts=lambda x:f"{int(x//3600):02}:{int(x%3600//60):02}:{int(x%60):02},{int(x%1*1000):03}"
import re
for q,(lang,sep) in enumerate((("en",r"(?<=[.?!])\s+"),("zh",r"(?<=[。？！])"))):
    o=[];k=1
    for w in L:
        n=w[0]; P=[p for p in re.split(sep,w[1+q]) if p.strip()]; d=R.DUR[n]-(.5 if n!="end" else 2); tot=sum(map(len,P)); a=st[n]+R.LEAD
        for p in P: b=a+(d-R.LEAD)*len(p)/tot; o.append(f"{k}\n{ts(a)} --> {ts(b-.04)}\n{p.strip()}\n"); a=b;k+=1
    open(f"out/subtitles-{lang}.srt","w",encoding="utf-8").write("\n".join(o))
# thumbnail
s=R.cairo.ImageSurface(R.cairo.FORMAT_RGB24,1920,1080); c=R.cairo.Context(s); c.set_source_rgb(*R.COB); c.paint()
r=R.random.Random(1)
for k in range(64*36):
    bad=r.random()<.141; c.set_source_rgba(*(R.OR if bad else R.WH),.9 if bad else .16); c.arc((k%64)*30+15,(k//64)*30+15,8 if bad else 4,0,7); c.fill()
R.rect(c,110,250,1700,590,R.COB,.95,24); R.text(c,"250,000 algorithms.",960,470,168,R.WH,"c"); R.text(c,"No referee? They cheat.",960,700,146,R.OR,"c"); s.flush()
cv2.imwrite("out/thumbnail.png",cv2.resize(np.frombuffer(s.get_data(),np.uint8).reshape(1080,-1,4)[:,:,:3],(1280,720),interpolation=cv2.INTER_AREA)); print(round(t,2))
