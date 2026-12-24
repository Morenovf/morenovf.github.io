"""Surf con grabaciones reales (CC0): guitarras Gretsch y Höfner y bajo de Karoryfer Samples, batería Virtuosity Drums. Composición propia."""
import numpy as np, soundfile as sf, glob, re, subprocess
from functools import lru_cache
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
SR=44100; BPM=148; q=60/BPM; BAR=4*q; NB=28; LEN=int(SR*(NB*BAR+4)); rng=np.random.default_rng(7)
G='karoryfer.black-and-green-guitars/Samples/'; B='karoryfer.black-and-blue-basses/Samples/darkblack/reg/'; V='virtuosity_drums/Samples/'
PC='c db d eb e f gb g ab a bb b'.split()
nom=lambda m:f'{PC[m%12]}{m//12}'
def filt(x,kind,f,o=2): return sosfilt(butter(o,f,kind,fs=SR,output='sos'),x,axis=0)
def bell(x,f,db,Q=1.):
    A=10**(db/40);w=2*np.pi*f/SR;a=np.sin(w)/2/Q;c=np.cos(w);b=np.array([1+a*A,-2*c,1-a*A]);d=np.array([1+a/A,-2*c,1-a/A]);return sosfilt(np.array([[*b/d[0],1,d[1]/d[0],d[2]/d[0]]]),x,axis=0)
@lru_cache(None)
def carga(f):
    x,s=sf.read(f,dtype='float64')
    if x.ndim>1 and x.shape[1]==1:x=x[:,0]
    if s!=SR:x=resample_poly(x,SR,s,axis=0)
    return x
@lru_cache(None)
def nota(patron):                       # grabaciones de una nota, recortadas al ataque y afinadas a 440
    out=[]
    m=int(patron.split('|')[1]);
    for f in sorted(glob.glob(patron.split('|')[0])):
        x=carga(f);e=abs(x);a=np.argmax(e>e.max()*.12);x=x[max(0,a-90):].copy()
        w=x[3000:3000+22050] if len(x)>26000 else x[1500:]
        F=np.fft.irfft(abs(np.fft.rfft(w*np.hanning(len(w)),1<<18))**2);t=SR/(440*2**((m-69)/12));lo,hi=int(t*.96),int(t*1.04)+2;k=lo+int(np.argmax(F[lo:hi]))
        if 0<k<len(F)-1:p=.5*(F[k-1]-F[k+1])/(F[k-1]-2*F[k]+F[k+1]+1e-12);r=(k+p)/t;x=np.interp(np.arange(0,len(x)-1,1/r),np.arange(len(x)),x) if abs(1200*np.log2(r))<60 else x
        out.append(x/np.sqrt(np.mean(x[:6000]**2)+1e-9)*.12)
    assert out,patron
    return out
cont={}
def toca(bus,t,patron,m,dur,v=1.,vib=0,bend=0,caida=0,sigue=.03):
    r=nota(f'{patron.format(nom(m))}|{m}');k=cont.get((patron,m),0);cont[(patron,m)]=k+1;x=r[k%len(r)]
    n=int((dur+sigue)*SR);T=np.arange(n)/SR;ratio=np.ones(n)
    if vib:ratio*=2**(vib/12*np.sin(2*np.pi*5.2*T)*np.clip((T-.14)/.25,0,1))
    if bend:ratio*=2**(-bend/12*np.clip(1-T/.07,0,1))
    if caida:ratio*=2**(-caida/12*np.clip((T-.9)/1.6,0,1)**2)
    pos=np.cumsum(ratio);y=np.interp(pos,np.arange(len(x)),x,right=0);f=int(sigue*SR);y[-f:]*=np.linspace(1,0,f)**1.5
    i=int((t+rng.normal(0,.0035))*SR);i=max(0,i);y=y[:len(bus)-i];bus[i:i+len(y)]+=y*v*(1+rng.normal(0,.05))
def muelle(seg=2.4,T=(.0353,.0427),g=.62):
    n=int(seg*SR);f=np.fft.rfftfreq(n,1/SR);H=np.zeros((2,len(f)),complex)
    for j,t in enumerate(T):
        ph=2*np.pi*t*(f+1.1*4300*(f/4300)**4/4)
        for k in range(14):H[j]+=(-1)**k*g**k*np.exp(-1j*ph*(2*k+1))
    H*=1/(1+(f/4000)**10)*(f/(f+180));h=np.fft.irfft(H,n);h=np.stack([h[0]+.45*h[1],.45*h[0]+h[1]],1);return h/np.sqrt((h**2).sum(0))
MU=muelle()
sala=rng.normal(size=(int(.7*SR),2))*np.exp(-np.arange(int(.7*SR))/SR*9)[:,None];sala=filt(filt(sala,'high',250),'low',6000);sala/=np.sqrt((sala**2).sum(0))
conv=lambda x,h:np.stack([fftconvolve(x if x.ndim==1 else x[:,c],h[:,c])[:LEN] for c in(0,1)],1)
def ampli(x,k,bajo=95,alto=5200,brillo=4):
    u=resample_poly(filt(x,'high',bajo),2,1);u=np.tanh(u*k+.12)-np.tanh(.12);y=resample_poly(u,1,2)[:LEN]
    return filt(bell(bell(y,2600,brillo,.8),420,-2.5,.9),'low',alto,3)
def pan(x,p):a=(p+1)*np.pi/4;return np.stack([x*np.cos(a),x*np.sin(a)],1)*1.414
S=lambda b,s:b*BAR+s*q/2          # compás, corchea

AC=[(40,[59,64,67]),(43,[59,62,67]),(38,[57,62,66]),(45,[57,61,64])]          # Em G D A
FIN=[(40,[59,64,67]),(43,[59,62,67]),(38,[57,62,66]),(45,[57,61,64]),(40,[59,64,67]),(43,[59,62,67]),(36,[60,64,67]),(35,[59,63,66])]
ac=lambda b:FIN[b-20] if b>=20 else AC[b%4]
# ---------- Batería, con sus micros ----------
MIC={'kickmic':.6,'snaremic':.8,'oh':1.7,'room':1.1};dr={m:np.zeros((LEN,2)) for m in MIC}
def golpe(t,pieza,patron,v,rr=[0]):
    fs=sorted(glob.glob(f'{V}room/{pieza}/room_{patron}.flac'),key=lambda s:[int(z) if z.isdigit() else z for z in re.split(r'(\d+)',s)]);assert fs,(pieza,patron)
    f=fs[int(rng.integers(len(fs)))];i=max(0,int((t+rng.normal(0,.0028))*SR))
    for m in MIC:
        x=carga(f.replace('room/',m+'/',1).replace('room_',m+'_',1));x=x if x.ndim==2 else np.repeat(x[:,None],2,1);y=x[:LEN-i];dr[m][i:i+len(y)]+=y*v
K=lambda t,v=1:golpe(t,'kick','kick_snoff_vl4_rr*',v)
def C(t,v=1):golpe(t,'snare','snare_center_vl3[2-6]' if v>.8 else 'snare_center_vl2[0-8]' if v>.45 else 'snare_center_vl[5-9]',1 if v>.45 else 1.1)
HH=lambda t,v=1:golpe(t,'hh','hh_closed_vl4_rr*' if v>.7 else 'hh_closed_vl2_rr*',.95)
HA=lambda t:golpe(t,'hh','hh_half_vl3_rr*',.9)
RD=lambda t,v=1:golpe(t,'ride','ride_ride_vl3_rr*' if v>.7 else 'ride_ride_vl2_rr*',.95)
CR=lambda t,v=1:golpe(t,'crash','crash_crash_vl3_rr*',v)
TA=lambda t,v=1:golpe(t,'htom','htom_center_vl1[2-6]',v)
TB=lambda t,v=1:golpe(t,'ltom','ltom_center_vl1[2-6]',v)
for b in range(NB):
    fuerte=b>=20;relleno=b in(3,7,15,19,27)
    for s in range(8):
        if relleno and s>=4:break
        if fuerte:RD(S(b,s),1 if s%2==0 else .5)
        elif b<4:HH(S(b,s),1 if s%2==0 else .5)
        else:(HA if s==7 and b%2 else lambda t:HH(t,1 if s%2==0 else .5))(S(b,s))
    for s in(0,4)if not relleno else(0,):K(S(b,s))
    if not relleno:K(S(b,5),.85)
    if b%2 and not relleno:K(S(b,3.5) if False else S(b,7),.7)
    C(S(b,2));C(S(b,3),.7)
    if not relleno:C(S(b,6));C(S(b,4.5),.3)
    if relleno:
        r=[(4,C,1),(4.5,C,.6),(5,C,.9),(5.5,TA,.9),(6,TA,1),(6.5,TB,.9),(7,TB,1),(7.5,TB,1)] if b in(7,15,19) else [(4,C,1),(5,C,.9),(5.5,C,.7),(6,TA,1),(6.5,TA,.9),(7,TB,1),(7.5,C,1)]
        for s,f,v in r:f(S(b,s),v)
        K(S(b,4));K(S(b,6),.8)
for b in(4,8,16,20,24):CR(S(b,0),.8);K(S(b,0),.6)
CR(S(NB,0),1);K(S(NB,0));C(S(NB,0))
# ---------- Bajo ----------
bj=np.zeros(LEN);PB=B+'darkblack_{}_f_rr*.wav'
for b in range(4,NB):
    r=ac(b)[0];r=r if r<44 else r-12;n=ac(b+1)[0] if b+1<NB else 40;n=n if n<44 else n-12
    linea=[r,r,r+12,r,r+7,r+7,r+12 if r<41 else r+7,n+(1 if n<r else -1)]
    for s,m in enumerate(linea):toca(bj,S(b,s),PB,max(m,28+0),q/2*(.92 if s%2==0 else .7),1 if s%2==0 else .82,sigue=.025)
toca(bj,S(NB,0),PB,28 if glob.glob(PB.format(nom(28))) else 40,3.2,1.1,caida=0,sigue=.6)
# ---------- Rítmica a contratiempo ----------
rt=np.zeros(LEN);PS=G+'green/stac/staccato_{}_rr*.wav'
for b in range(8,NB):
    notas=ac(b)[1];notas=notas+[notas[0]+12]
    for s in([1,3,5,7]+([7.5] if b%2 else [])):
        for i,m in enumerate(notas[::-1]):toca(rt,S(b,s)+i*.009,PS,m,.16,.62 if s!=7.5 else .42,sigue=.05)
# ---------- Segunda guitarra: púa alterna en las graves ----------
tr=np.zeros(LEN);PO=G+'black/ord/twang_{}_f_rr*.wav'
for b in range(16,NB):
    r=ac(b)[0]+(12 if ac(b)[0]<40 else 0);p=[r,r,r+7,r+7,r+12,r+12,r+7,r+7,r,r,r+7,r+10 if b%2 else r+7,r+12,r+12,r+7,r+7]
    for i,m in enumerate(p):toca(tr,S(b,i/2),PO,m,q/4*.95,.95 if i%4==0 else .7,sigue=.02)
# ---------- Melodía con palanca ----------
ld=np.zeros(LEN);PL=G+'green/ord/twang_{}_f_rr*.wav'
MEL=[[(0,71,1),(1,71,1),(2,76,3),(5,74,1),(6,76,1),(7,79,1)],[(0,79,2),(2,78,1),(3,76,1),(4,74,3),(7,71,1)],[(0,74,1),(1,74,1),(2,78,3),(5,76,1),(6,74,1),(7,76,1)],[(0,73,3),(3,76,1),(4,81,4)],
[(0,83,1),(1,83,1),(2,81,1),(3,79,1),(4,76,3),(7,79,1)],[(0,78,1),(1,79,1),(2,74,3),(5,71,1),(6,74,1),(7,76,1)],[(0,79,2),(2,76,1),(3,72,1),(4,76,2),(6,79,2)],[(0,78,1),(1,75,1),(2,71,1),(3,75,1),(4,78,1),(5,81,1),(6,83,2)]]
for i,c in enumerate(MEL):
    for s,m,d in c:
        toca(ld,S(20+i,s),PL,m,d*q/2,1.05,vib=.42 if d>=3 else .2 if d==2 else 0,bend=1 if d>=3 else 0,sigue=.06)
        if d>=2:toca(ld,S(20+i,s),PL,m-12,d*q/2,.35,vib=.3 if d>=3 else 0,sigue=.06)
for m,d in((40,0),(47,.012),(52,.024),(56 if False else 55,.036),(59,.048),(64,.06)):toca(ld,S(NB,0)+d,PL,m,3.2,.75,vib=.25,caida=5,sigue=.6)
# ---------- Mezcla ----------
def bat():
    y=sum(dr[m]*g for m,g in MIC.items());return y
D=bat();ref=np.sqrt(np.mean(D[:int(4*BAR*SR)]**2));D*=.085/ref;D=bell(bell(bell(D,85,-1,.9),380,-3,.8),6500,8,.5);D=.55*D+.45*np.tanh(D*4)/2.6
def niv(x,obj):a=x[np.abs(x)>1e-4];return x*obj/np.sqrt(np.mean(a**2))
BJ=niv(filt(ampli(bj,3.2,40,2600,2)*.6+filt(np.tanh(bj*2),'low',240)*1.1,'high',38),.083)
RT=niv(ampli(rt,3.4,220,5600,5),.064);TR=niv(ampli(tr,4.2,130,5000,6),.056);trem=1-.35*(.5+.5*np.sin(2*np.pi*np.arange(LEN)/SR*(1/(q/2))));LD=niv(ampli(ld,4.4,130,6000,4),.076)
if __name__=='__main__':
    P={'bat':D+conv(D,sala)*.1,'bajo':pan(BJ,0),'ritmica':pan(RT,-.5)+conv(RT,MU)*.42,'pua':pan(TR*trem,.55)+conv(TR,MU)*.3,'melodia':pan(LD,.05)+conv(LD,MU)*.5}
    mix=sum(P.values());mix=filt(mix,'high',32);mix=bell(mix,9000,2.5,.5);mix=np.tanh(mix*1.7)/1.7
    n=int((NB*BAR+3.4)*SR);mix=mix[:n];mix[-int(.8*SR):]*=np.linspace(1,0,int(.8*SR))[:,None]**2;mix/=abs(mix).max()*1.06
    sf.write('surf.wav',mix,SR)
    for k,x in{**P,'MEZCLA':mix}.items():
        o=[]
        for a,b in((0,4),(4,8),(8,16),(16,20),(20,28),(28,29)):
            z=x[int(a*BAR*SR):int(b*BAR*SR)].mean(1);Z=abs(np.fft.rfft(z))**2;f=np.fft.rfftfreq(len(z),1/SR);T=Z.sum()+1e-12;o.append('%5.1f[%s]'%(20*np.log10(z.std()+1e-6),'/'.join('%d'%(100*Z[(f>=l)&(f<h)].sum()/T) for l,h in((0,150),(150,800),(800,4000),(4000,22050)))))
        print('%-8s'%k,*o)
    print('duracion',n/SR,'compas',BAR)
