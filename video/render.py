"""Renders the film from real lab data. python3 render.py sheet | all | <scene>"""
import json,sys,math,random,subprocess,os,numpy as np,cairocffi as cairo,cv2,soundfile as sf
from multiprocessing import Pool
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[ROOT,ROOT+"/solver/src"]
from ael.instances import gen
import flowshop_solver as fs
W,H,FPS=1920,1080,30; COB=(18/255,64/255,224/255); WH=(1,1,1); OR=(1,.56,.24); DK=(.04,.05,.10); PALE=(.80,.86,1)
L=json.load(open("lines.json")); D=json.load(open(ROOT+"/lab/lab.json"))
DUR={n:sf.info(f"work/{n}.wav").duration+(.35 if n in("problem","rule") else .75) for n,_,_ in L}; DUR["end"]+=1.6; LEAD=.25
ease=lambda x:(lambda x:x*x*(3-2*x))(min(1,max(0,x))); seg=lambda t,a,b:ease((t-a)/(b-a)); lerp=lambda a,b,k:a+(b-a)*k
def text(c,s,x,y,z,col=WH,al="l",bold=True,a=1,font="Inter Display"):
    c.select_font_face(font,0,1 if bold else 0); c.set_font_size(z); e=c.text_extents(s); c.set_source_rgba(*col,a); c.move_to(x-(e[4]/2 if al=="c" else e[4] if al=="r" else 0),y); c.show_text(s); return e[4]
def rect(c,x,y,w,h,col,a=1,r=0):
    c.set_source_rgba(*col,a)
    if r and w>2*r and h>2*r:
        c.new_sub_path(); [c.arc(px,py,r,s,s+math.pi/2) for px,py,s in((x+w-r,y+r,-math.pi/2),(x+w-r,y+h-r,0),(x+r,y+h-r,math.pi/2),(x+r,y+r,math.pi))]; c.close_path()
    else: c.rectangle(x,y,w,h)
    c.fill()
# ---- data
T8=[[int(v) for v in r] for r in gen("uniform",8,5,np.random.default_rng(21))]; BEST=fs.solve(T8,.6).order
rr=random.Random(4); cand=[rr.sample(range(8),8) for _ in range(400)]; cand.sort(key=lambda o:-fs.makespan(T8,o)); ORD=[cand[0],cand[120],cand[300],BEST]
SHADE=[WH,PALE,(.62,.73,1),(.92,.95,1)]
def tl(o): return {(j,i):(s,e) for j,i,s,e in fs.timeline(T8,o)}
TL=[tl(o) for o in ORD]; MK=[fs.makespan(T8,o) for o in ORD]
def gantt(c,pos,mx,x0,y0,w,rh,alpha=lambda j:1,lab=True):
    for i in range(5): text(c,f"Machine {i+1}",x0-24,y0+i*rh+rh*.62,30,WH,"r",False,.85)
    for (j,i),(s,e) in pos.items():
        a=alpha(j)
        if a<=0 or e<=s: continue
        x=x0+s/mx*w; ww=(e-s)/mx*w; rect(c,x+1.5,y0+i*rh+6,max(1,ww-3),rh-12,SHADE[j%4],a,6)
        if ww>38 and lab: text(c,str(j+1),x+ww/2,y0+i*rh+rh*.62,30,COB,"c",True,a)
def find_tie():
    """Real case: one job, two positions, same makespan, very different slack."""
    b=None
    for s in range(4000):
        T=gen("uniform",6,4,np.random.default_rng([77,s])).tolist(); seq=[0,1,2,3,4]; job=5; m=4; R=[]
        for k in range(6):
            h=[0]*m; H1={}
            for j in seq[:k]:
                t=0
                for i in range(m): st=max(t,h[i]); t=h[i]=st+T[j][i]; H1[j,i]=(st,t)
            t=0; f=[0]*m; F={}
            for i in range(m): st=max(t,h[i]); t=f[i]=st+T[job][i]; F[job,i]=(st,t)
            q=[0]*m; Q={}
            for j in reversed(seq[k:]):
                t=0
                for i in reversed(range(m)): st=max(t,q[i]); t=q[i]=st+T[j][i]; Q[j,i]=(st,t)
            C=max(f[i]+q[i] for i in range(m)); R.append((C,k,sum(C-f[i]-q[i] for i in range(m)),H1,F,{a:(C-v[1],C-v[0]) for a,v in Q.items()},f,q))
        lo=min(r[0] for r in R); Z=sorted([r for r in R if r[0]==lo and 1<=r[1]<=4],key=lambda r:r[2])
        if len(Z)>1 and (b is None or Z[-1][2]-Z[0][2]>b[0]): b=(Z[-1][2]-Z[0][2],Z[0],Z[-1])
    return b
TIE=find_tie()
# ---- scenes (t = seconds since scene start, d = duration)
def hook(c,t,d):
    r=random.Random(1); cols,rows=64,36
    for k in range(cols*rows):
        bad=r.random()<.141; ap=r.random()*2.0; a=seg(t,ap,ap+.4)
        if a: 
            o=bad and seg(t,4.4,5.0); c.set_source_rgba(*(OR if o else WH),a*(lerp(.16,.95,o) if bad else .16)); c.arc((k%cols)*30+15,(k//cols)*30+15,lerp(4,7,o) if bad else 4,0,7); c.fill()
    rect(c,300,360,1320,330,COB,.93,20); n=int(253803*seg(t,.1,2.4)); text(c,f"{n:,}",960,520,170,WH,"c"); text(c,"algorithms competed",960,610,56,WH,"c",False);
    k=seg(t,4.6,5.1)
    if k: rect(c,250,740,1420,130,COB,.95*k,20); text(c,"No referee? The winners cheat.",960,828,70,OR,"c",True,k)
def problem(c,t,d):
    text(c,"8 jobs. 5 machines. One order.",170,150,76)
    gantt(c,TL[0],MK[0]*1.04,330,240,1420,118,lambda j:seg(t,.5+ORD[0].index(j)*.55,.9+ORD[0].index(j)*.55))
    k=seg(t,5.1,5.6); x=330+MK[0]/(MK[0]*1.04)*1420; c.set_source_rgba(*OR,k); c.set_line_width(6); c.move_to(x,225); c.line_to(x,840); c.stroke(); text(c,f"finish {MK[0]}",x-14,890,44,OR,"r",True,k)
def problem2(c,t,d):
    s=min(2,int(max(0,t-.3)/1.0)); k=ease(((t-.3)-s*1.0)/.75) if t>.3 else 0; A,B=TL[s],TL[s+1]; mx=MK[0]*1.04; pos={q:(lerp(A[q][0],B[q][0],k),lerp(A[q][1],B[q][1],k)) for q in A}; m=lerp(MK[s],MK[s+1],k)
    text(c,"Change the order, the finish moves.",170,150,76); gantt(c,pos,mx,330,240,1420,118); x=330+m/mx*1420; c.set_line_width(6)
    c.set_source_rgba(*OR,1); c.move_to(x,225); c.line_to(x,840); c.stroke(); text(c,f"finish {m:.0f}",x-14,890,44,OR,"r")
    a=seg(t,3.6,4.1)
    if a: rect(c,0,0,W,H,COB,.93*a); text(c,"30 jobs",960,400,90,WH,"c",True,a); text(c,f"{math.factorial(30):,}",960,540,78,OR,"c",True,a); text(c,"possible orders",960,640,56,WH,"c",False,a)
PA=[.8,.5,.65,.9,.4,.7]; PB=[.55,.85,.45,.6,.75]
def card(c,x,y,b,col,a=1,hl=()):
    rect(c,x,y,330,60+44*len(b),WH,a,16)
    for i,(w,q) in enumerate(b): rect(c,x+30,y+32+44*i,270*w,24,OR if i in hl else q,a,8)
B1,B2=COB,(.45,.60,.98)
def cheat(c,t,d):
    a=1-seg(t,3.9,4.3)
    if a>0:
        text(c,"Programs breed.",960,170,84,WH,"c",True,a); k=seg(t,1.0,1.9); m=seg(t,2.1,2.5); card(c,330,300,[(w,B1) for w in PA],B1,a*seg(t,0,.4)); card(c,1260,300,[(w,B2) for w in PB],B2,a*seg(t,.2,.6)); child=[(w,B1) for w in PA[:3]]+[(w,B2) for w in PB[2:]]
        if k: card(c,795,lerp(300,470,k),child,B1,a*k,(4,) if m>.5 else ()); text(c,"copy   mutate   combine",960,900,48,PALE,"c",False,a*k)
    b=seg(t,4.3,4.7)
    if b:
        text(c,"No referee: 10 searches, 10 cheaters",960,150,76,WH,"c",True,b)
        for i in range(10):
            z=seg(t,4.9+i*.22,5.2+i*.22); x=330+(i//5)*660; y=250+(i%5)*92; rect(c,x,y,600,74,WH,.14*z,12); text(c,f"Search {i+1}",x+26,y+50,38,WH,"l",False,z); text(c,"jobs done 0",x+330,y+50,34,PALE,"c",False,z); text(c,"time 0",x+574,y+50,40,OR,"r",True,z)
        q=seg(t,9.0,9.4); text(c,"Finish time: 0",960,850,100,OR,"c",True,q)
def gate(c,t,d):
    text(c,"Recompute every answer.",960,170,84,WH,"c"); x0,w=420,1100/400
    a=seg(t,.3,.8); text(c,"Claimed",390,392,46,WH,"r",False,a); rect(c,x0,340,354*w*a,80,PALE,1,8); text(c,"354",x0+354*w+24,398,56,WH,"l",True,a)
    b=seg(t,1.0,1.8); text(c,"True",390,522,46,WH,"r",False,b); rect(c,x0,470,400*w*b,80,OR,1,8); text(c,"400",x0+400*w+24,528,56,OR,"l",True,b)
    k=seg(t,2.6,3.1)
    if k: text(c,f"{int(35770*seg(t,2.6,4.0)):,} rejected",960,770,120,WH,"c",True,k); text(c,"of 253,803 programs",960,850,48,PALE,"c",False,k)
LN=[q["fitness"] for q in reversed(D["line"])]
def evolve(c,t,d):
    text(c,"One winner's family line",170,150,76); X=lambda i:300+1450*i/(len(LN)-1); Y=lambda v:270+(.12-v)*2650; c.set_line_width(4); c.set_source_rgba(*OR,1); c.move_to(300,Y(0)); c.line_to(1750,Y(0)); c.stroke(); text(c,"best human version I could tune",1750,Y(0)-20,38,OR,"r",False)
    for v in(.1,.05,-.05): c.set_source_rgba(1,1,1,.22); c.set_line_width(2); c.move_to(300,Y(v)); c.line_to(1750,Y(v)); c.stroke()
    for v in(.1,.05,0,-.05): text(c,f"{v:+.2f}%" if v else "0",280,Y(v)+12,32,WH,"r",False,.85)
    n=1+seg(t,1.4,6.8)*(len(LN)-1); P=[(X(i),Y(v)) if v is not None else None for i,v in enumerate(LN)]; c.set_source_rgba(1,1,1,1); c.set_line_width(6); st=False
    for i in range(min(len(LN),int(n)+1)):
        if P[i] is None: continue
        c.line_to(*P[i]) if st else c.move_to(*P[i]); st=True
    c.stroke()
    for i in range(min(len(LN),int(n)+1)):
        p=P[i] or (X(i),Y(LN[i-1])); c.set_source_rgba(*(WH if P[i] else OR),1); c.arc(p[0],p[1],11,0,7); c.fill()
    text(c,"published method",330,Y(LN[0])-26,38,WH,"l",False,seg(t,.8,1.3)); text(c,f"change {min(36,int(n)-1 if n<37 else 36)} of 36",1750,880,50,WH,"r"); text(c,"lower is better",300,880,38,PALE,"l",False)
def tiep(c,r,x,y,w,a,g,ttl,sel=0):
    C,k,sl,H1,F,Q,f,q=r; rh=92; sc=w/C; text(c,ttl,x,y-28,46,WH,"l",True,a)
    if sel: c.set_source_rgba(*OR,sel); c.set_line_width(8); c.rectangle(x-24,y-88,w+48,4*rh+224); c.stroke()
    for S,col in((H1,PALE),(Q,PALE),(F,OR)):
        for (j,i),(s,e) in S.items():
            if e>s: rect(c,x+s*sc+1.5,y+i*rh+6,(e-s)*sc-3,rh-12,col,a,6)
    if g:
        for i in range(4):
            if C-f[i]-q[i]>0:
                gx=x+f[i]*sc; gw=(C-f[i]-q[i])*sc; c.save(); c.rectangle(gx+2,y+i*rh+8,gw-4,rh-16); c.clip(); c.set_source_rgba(1,1,1,.95*g); c.set_line_width(4)
                for z in range(-100,int(gw)+100,18): c.move_to(gx+z,y+i*rh+rh); c.line_to(gx+z+rh,y+i*rh)
                c.stroke(); c.restore()
    c.set_source_rgba(1,1,1,a); c.set_line_width(6); c.move_to(x+w,y-12); c.line_to(x+w,y+4*rh+12); c.stroke()
def rule(c,t,d):
    text(c,"One small rule",960,140,84,WH,"c",True,seg(t,.2,.7)); a=seg(t,3.2,3.7); b=seg(t,4.2,4.7); tiep(c,TIE[1],130,330,780,a,0,"Position A"); tiep(c,TIE[2],1010,330,780,b,0,"Position B"); k=seg(t,6.2,6.7); text(c,f"finish {TIE[1][0]}",520,790,60,WH,"c",True,k); text(c,f"finish {TIE[2][0]}",1400,790,60,WH,"c",True,k); text(c,"Same finish. Coin toss?",960,910,56,OR,"c",True,seg(t,7.9,8.4))
def rule2(c,t,d):
    text(c,"Keep the most slack",960,140,84,WH,"c"); g=seg(t,.6,1.3); s=seg(t,1.7,2.2); tiep(c,TIE[1],130,330,780,1-.45*s,g,"Position A"); tiep(c,TIE[2],1010,330,780,1,g,"Position B",s); text(c,f"slack {int(TIE[1][2]*g)}",520,790,64,WH,"c",True,g*(1-.45*s)); text(c,f"slack {int(TIE[2][2]*g)}",1400,790,64,OR if s>.5 else WH,"c",True,g); text(c,"Nothing gained now. More room for the next move.",960,910,52,WH,"c",False,seg(t,3.2,3.7))
def result(c,t,d):
    h=D["hidden"]["arpd"]; text(c,"234 problems it never saw",170,150,76); text(c,"average distance from the best known schedule",170,215,42,PALE,"l",False)
    for i,(n,k,col) in enumerate((("Published 2007","IG_RS (2007)",PALE),("Published 2017","IG_ALL (2017)",PALE),("Evolved","evolved",OR))):
        a=seg(t,.5+i*.9,1.4+i*.9); y=310+i*180; v=h[k]["all"]; text(c,n,560,y+84,50,WH,"r",i==2); rect(c,600,y+10,1000*v/.9*a,116,col,1,10); text(c,f"{v:.2f}%",620+1000*v/.9*a+10,y+86,60,WH,"l",True,a)
RP=json.load(open(ROOT+"/results/replicate.json"))
def honest(c,t,d):
    text(c,"Against the best human tuning",170,150,76); r=RP["tests"]["300"][0]
    for i,(at,h1,h2,col) in enumerate(((1.6,f"{-r['diff']:.3f}% shorter",f"{r['n']:,} fresh problems, second blind test",OR),(4.2,"No difference","110 classic public problems",WH),(7.6,"Not a new idea","similar rules were published by 2014",WH))):
        a=seg(t,at,at+.5); y=250+i*210; rect(c,170,y,1580,176,WH,.12*a,18); text(c,h1,220,y+82,68,col,"l",True,a); text(c,h2,220,y+140,40,PALE,"l",False,a)
def end(c,t,d):
    text(c,"It found the experts' footsteps,",960,330,80,WH,"c",True,seg(t,.8,1.4)); text(c,"and took one small step more.",960,430,80,OR,"c",True,seg(t,3.3,3.9)); k=seg(t,6.0,6.5)
    rect(c,560,560,800,120,DK,k,16); text(c,"flowshop times.csv",960,638,56,WH,"c",False,k,"DejaVu Sans Mono"); text(c,"Solver, data and every failure: links below",960,790,52,WH,"c",False,seg(t,7.0,7.5))
S=dict(hook=hook,problem=problem,problem2=problem2,cheat=cheat,gate=gate,evolve=evolve,rule=rule,rule2=rule2,result=result,honest=honest,end=end)
def frame(n,t):
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(s); c.set_source_rgb(*COB); c.paint(); S[n](c,t,DUR[n]); s.flush()
    return cv2.cvtColor(np.frombuffer(s.get_data(),np.uint8).reshape(H,s.get_stride()//4,4),cv2.COLOR_BGRA2RGB)
FADE=.2
def render(n):
    N=round(DUR[n]*FPS); tmp=f"work/{n}.tmp.mp4"; p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-preset","fast","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-vf","scale=out_color_matrix=bt709","-g","60",tmp],stdin=subprocess.PIPE)
    last=None
    for f in range(N): p.stdin.write(frame(n,f/FPS-LEAD).tobytes())
    p.stdin.close(); assert p.wait()==0; os.replace(tmp,f"work/{n}.mp4"); return n,N
if __name__=="__main__":
    a=sys.argv[1]
    if a=="sheet":
        pts=[("hook",4.8),("problem",4),("problem",6.4),("problem2",1.6),("problem2",6),("cheat",3),("cheat",10.5),("gate",5),("evolve",4),("evolve",8.4),("rule",9.8),("rule2",5.5),("result",5.5),("honest",10.5),("end",10)]
        im=[cv2.resize(frame(n,t),(640,360),interpolation=cv2.INTER_AREA) for n,t in pts]; im+=[np.zeros_like(im[0])]*(-len(im)%3); cv2.imwrite("work/sheet.jpg",cv2.cvtColor(np.vstack([np.hstack(im[i:i+3]) for i in range(0,len(im),3)]),cv2.COLOR_RGB2BGR)); print("tie",TIE[0],TIE[1][:3],TIE[2][:3],"mk",MK,"optimal?",sum(DUR.values()))
    else:
        with Pool(2) as P:
            for r in P.imap_unordered(render,list(S) if a=="all" else sys.argv[1:]): print(*r,flush=True)
