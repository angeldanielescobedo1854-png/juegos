"""Sintesis de todo el audio (las voces parten de grabaciones TTS). uso: gen_audio.py <dir_voz> <proyecto>"""
import sys,os,subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.signal import butter,sosfilt,fftconvolve,lfilter,resample
from scipy.io import wavfile
V,PRJ=sys.argv[1:3]; O=PRJ+'/assets/audio/'; T=V+'/tmp/'; os.makedirs(T,exist_ok=True); os.makedirs(O,exist_ok=True)
SR=44100; R=np.random.default_rng(1979); jobs=[]
def n(d): return int(d*SR)
def t(d): return np.arange(n(d))/SR
def wn(d): return R.standard_normal(n(d))
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def ex(d,k): return np.exp(-t(d)*k)
def res(x,f,q):
    w=2*np.pi*f/SR; r=np.exp(-np.pi*f/q/SR); return lfilter([1-r],[1,-2*r*np.cos(w),r*r],x)
def modal(d,fs,ds,am): return sum(a*np.sin(2*np.pi*f*t(d)+R.uniform(0,6))*np.exp(-t(d)*k) for f,k,a in zip(fs,ds,am))
def pad(x,d): return np.concatenate([x,np.zeros(max(0,n(d)-len(x)))])
def mix(d,*L):
    o=np.zeros(n(d)); 
    for at,x,g in L: i=n(at); e=min(len(o),i+len(x)); o[i:e]+=x[:e-i]*g
    return o
def ir(rt,f=3500,pre=.012,dens=1.): 
    x=wn(rt*1.3)*np.exp(-t(rt*1.3)*6.9/rt); x=lp(x,f,1); x[:n(pre)]=0; k=np.arange(len(x)); 
    for _ in range(9): i=R.integers(n(.008),n(.09)); x[i]+=R.uniform(-1,1)*4
    return x/np.sqrt((x**2).sum())
def rev(x,rt=1.6,wet=.5,f=3500,tail=None): x=pad(x,len(x)/SR+(tail or rt)); return x*(1-wet)+fftconvolve(x,ir(rt,f))[:len(x)]*wet
def lejos(x,rt=3.,f=700): return rev(lp(x,f),rt,.93,f*1.6)
def nor(x,p=.8): return x/(np.abs(x).max()+1e-9)*p
def out(name,x,p=.8,loop=False):
    if loop: # cierre sin costura
        k=n(1.2); a=np.sqrt(np.linspace(0,1,k)); x=x.copy(); x[:k]=x[:k]*a+x[-k:]*a[::-1]; x=x[:-k]
    else: k=min(400,len(x)//4); x=x.copy(); x[-k:]*=np.linspace(1,0,k); x[:40]*=np.linspace(0,1,40)
    x=nor(x-x.mean(),p); jobs.append((name,x,loop))
def tr(d,at,k): e=np.ones(n(d)); i=n(at); e[:i]=np.linspace(0,1,i); return e*np.exp(-np.maximum(t(d)-at,0)*k)
def lento(d,f,s=None): x=lp(wn(d+2),f,1)[n(1):n(1)+n(d)]; return x/np.abs(x).max()
# --- pasos
def paso(tp):
    d=.42; heel=lp(wn(d),160)*ex(d,38)*R.uniform(.8,1.2); 
    if tp=='horm': x=heel*3+bp(wn(d),700,3200)*tr(d,.004,70)*.25+pad(np.zeros(n(.07)),.07)[:0].sum()+mix(d,(.075,bp(wn(.2),500,2600)*ex(.2,48),.18))
    if tp=='loseta': x=heel*2.4+modal(d,[620*R.uniform(.9,1.1),1450,2900],[60,85,120],[.3,.2,.12])*.35+mix(d,(.08,bp(wn(.2),900,5200)*ex(.2,55),.16))+bp(wn(d),1500,6000)*ex(d,120)*.3
    if tp=='madera': x=heel*2.4+modal(d,[96*R.uniform(.9,1.1),188,310,540],[17,24,36,60],[.8,.5,.3,.15])*.5+mix(d,(.08,lp(wn(.2),1200)*ex(.2,45),.25)); x=x+mix(d,(.05,creak(.3,R.uniform(35,60),.4),.10*R.integers(0,2)))
    if tp=='moqueta': x=heel*2.6+lp(wn(d),900)*tr(d,.012,34)*.28
    if tp=='metal': x=heel*2+modal(d+.5,[211*R.uniform(.96,1.04),523,889,1480,2210],[9,11,14,20,28],[.6,.5,.35,.2,.12])[:n(d)]*.4+bp(wn(d),1200,5000)*ex(d,80)*.22
    if tp=='tierra': x=heel*1.6; 
    if tp=='tierra':
        for _ in range(22): i=R.uniform(0,.2); x=x+mix(d,(i,bp(wn(.03),1200,6500)*ex(.03,190),R.uniform(.1,.5)))
        x=x+bp(wn(d),400,2600)*tr(d,.03,20)*.22
    if tp=='agua':
        x=heel*1.2+bp(wn(d),500,4200)*tr(d,.025,15)*.45
        for _ in range(9): f=R.uniform(500,1500); q=t(.05); x=x+mix(d,(R.uniform(.03,.3),np.sin(2*np.pi*(f*q+f*5*q*q))*np.exp(-q*70),R.uniform(.1,.35)))
    return x
def creak(d,f0=70,am=1.,f1=None):
    # stick-slip: impulsos irregulares por resonancias de madera/bisagra
    f=np.interp(t(d),np.linspace(0,d,7),f0*R.uniform(.55,1.7,7)); ph=np.cumsum(f)/SR; im=np.diff(np.floor(ph+.05*np.cumsum(R.standard_normal(len(ph)))/60),prepend=0).clip(0,1)
    im=im*R.uniform(.4,1,len(im)); x=sum(res(im,q,k)*a for q,k,a in((410*R.uniform(.9,1.1),18,1),(980*R.uniform(.9,1.1),24,.9),(1730*R.uniform(.9,1.1),30,.6),(2900,22,.35)))
    e=np.interp(t(d),np.linspace(0,d,6),np.r_[0,R.uniform(.3,1,4),0]); return nor(x*e)*am
def clac(d=.25,f=1800): return bp(wn(d),f*.5,f*2)*ex(d,95)+modal(d,[f*.42,f*.95,f*1.7],[50,65,90],[.5,.4,.3])*.4
def golpe(d=.9,f=62,m=1.): return modal(d,[f,f*1.62,f*2.7,f*4.3],[9,14,22,38],[1,.6,.35,.2])+lp(wn(d),1400)*ex(d,42)*1.3*m
for tp in('horm','loseta','madera','moqueta','metal','tierra','agua'):
    for i in range(4): out(f'paso_{tp}_{i+1}',rev(paso(tp),.7 if tp not in('tierra','moqueta') else .25,.22 if tp not in('tierra','moqueta') else .08),.55)
# --- puertas
for i in(1,2):
    out(f'puerta_abrir_{i}',rev(mix(1.7,(0,clac(),.9),(.09,clac(.2,1200),.5),(.16,creak(1.25,R.uniform(45,80)),.55)),1.1,.3),.6)
    out(f'puerta_cerrar_{i}',rev(mix(1.6,(0,creak(.7,R.uniform(60,90)),.4),(.68,golpe(),.7),(.71,clac(),.8)),1.3,.35),.7)
    out(f'crujido_{i}',rev(creak(R.uniform(.9,1.6),R.uniform(22,45)),1.8,.5),.5); out(f'crujido_{i+2}',lejos(creak(1.8,R.uniform(14,26)),2.4,1100),.5)
out('puerta_golpe',rev(mix(1.3,(0,golpe(1.2,55,1.6),1),(.02,clac(.25,1300),.7)),1.9,.4),.9)
out('puerta_lejos',lejos(mix(1.3,(0,golpe(1.2,58,1.4),1),(.03,clac(),.6)),3.6,650),.7)
out('puerta_bloq',rev(mix(.8,(0,clac(.2,1500),.8),(.13,clac(.2,1250),.7),(.24,golpe(.4,120,.5),.35),(.36,clac(.2,1450),.5)),.7,.25),.6)
out('puerta_metal',rev(mix(2.,(0,clac(.25,900),1),(.15,creak(1.3,38),.5),(.1,modal(1.8,[148,263,417,731,1190],[3,4,5,7,10],[.6,.5,.4,.25,.15]),.3)),2.1,.42),.7)
out('puerta_metal_cierra',rev(mix(1.8,(0,golpe(.9,74,1.2),.9),(0,modal(1.8,[148,263,417,731,1190],[2.6,3.5,4.5,6,9],[.8,.6,.5,.3,.2]),.6),(.05,clac(.25,900),.6)),2.4,.45),.85)
# --- interaccion
out('interruptor',mix(.3,(0,clac(.12,2400),1),(.05,clac(.12,1900),.7)),.5); out('boton',clac(.15,1700),.4); out('tecla',mix(.2,(0,clac(.1,2100),.6),(.01,np.sin(2*np.pi*1180*t(.09))*np.exp(-t(.09)*9),.3)),.35)
out('error',np.sign(np.sin(2*np.pi*176*t(.45)))*.2*tr(.45,.01,3)+lp(wn(.45),900)*.05,.35); out('correcto',mix(.7,(0,clac(.2,900),1),(.1,golpe(.4,130,.6),.7)),.6)
out('papel',bp(wn(.6),1500,8500)*np.interp(t(.6),np.linspace(0,.6,12),np.abs(R.uniform(0,1,12)))*tr(.6,.05,4),.35)
out('recoger',mix(.4,(0,bp(wn(.3),600,3800)*tr(.3,.03,18),.6),(.05,clac(.2,1400),.4)),.4)
out('llaves',mix(.9,*[(R.uniform(0,.5),modal(.35,[2700*R.uniform(.8,1.3),4300*R.uniform(.8,1.2),6900],[16,20,26],[.5,.4,.3]),R.uniform(.3,1)) for _ in range(9)]),.4)
out('fusible',mix(.6,(0,clac(.25,1300),.8),(.12,golpe(.3,140,.7),.5),(.16,bp(wn(.12),2500,9000)*ex(.12,40),.5)),.55)
out('palanca',rev(mix(1.2,(0,creak(.4,90),.4),(.38,golpe(.7,88,1.4),1),(.39,modal(.8,[320,713,1290],[7,9,13],[.6,.4,.3]),.5)),1.6,.35),.8)
out('valvula',rev(mix(2.6,(0,creak(1.1,30),.7),(1.2,creak(.8,42),.6),(1.6,bp(wn(1.),200,900)*tr(1.,.5,1.5),.35)),2.,.4),.65)
out('linterna',mix(.15,(0,clac(.1,3000),1)),.35)
# --- ambiente puntual
for i in range(3):
    f=R.uniform(780,1500); q=t(.12); out(f'gota_{i+1}',rev(np.sin(2*np.pi*(f*q+f*3.2*q*q))*np.exp(-q*42)+bp(wn(.12),2000,7000)*ex(.12,200)*.2,2.3,.45,5000),.45)
    out(f'metal_lejos_{i+1}',lejos(modal(2.2,[R.uniform(90,170),R.uniform(230,380),R.uniform(420,700),R.uniform(800,1300)],[1.6,2.2,3,4.5],[1,.8,.5,.3])+golpe(.8,50)[:1].sum(),4.2,900),.6)
out('golpe_pared',rev(lp(mix(1.9,(0,golpe(.4,104,1),1),(.52,golpe(.4,101,1),.85),(1.05,golpe(.4,106,1),.95)),900),.9,.35,1400),.75)
out('golpe_pared_1',rev(lp(golpe(.5,96,1),700),1.1,.4,1200),.7)
def sup(f,d,k,g=1.): return [(i*d*R.uniform(.96,1.05),lp(golpe(.35,f*R.uniform(.93,1.07),1.),320),g*R.uniform(.7,1)) for i in range(k)]
out('pasos_arriba',rev(mix(6.,*sup(70,.72,8)),1.4,.45,700),.6); out('pasos_arriba_2',rev(mix(4.,*sup(76,.95,3)),1.4,.45,700),.55)
out('pasos_lejos',lejos(mix(5,*[(i*.61,paso('loseta'),R.uniform(.7,1)*(1-i*.09)) for i in range(8)]),3.2,1500),.4)
out('correteo',rev(lp(mix(2.2,*[(i*.19*R.uniform(.9,1.1),golpe(.18,118*R.uniform(.9,1.1),1),R.uniform(.5,1)) for i in range(9)]),500),1.2,.4,900),.5)
out('arrastre',rev(lp(mix(2.8,(0,creak(1.1,120)*.5+bp(wn(1.1),200,900)*.25*tr(1.1,.1,1),1),(1.6,creak(.7,105)*.5+bp(wn(.7),200,900)*.25*tr(.7,.1,1),.8)),800),1.5,.45,900),.55)
b=0;L=[];g=.34
while g>.03: L.append((b,modal(.12,[1900,3300],[60,80],[1,.5])+golpe(.12,240,.4)*.8,g*2.2)); b+=g; g*=.82
out('canica',rev(lp(mix(b+1.4,*L,(b,lp(wn(1.2),500)*tr(1.2,.1,2),.25)),1500),1.4,.4,1500),.45)
out('silla_mueve',rev(creak(.45,130)*.7+bp(wn(.45),300,1600)*.3*tr(.45,.05,5),1.,.3),.5)
out('columpio',rev(mix(2.4,(0,creak(.8,16),1),(1.2,creak(.7,20),.8)),.5,.1),.4)
out('cristal',rev(mix(1.4,*[(abs(R.normal(0,.12)),modal(.4,[R.uniform(2500,7500),R.uniform(3000,9000)],[14,22],[1,.6]),R.uniform(.2,1)) for _ in range(16)]),1.6,.4,7000),.5)
out('rama',rev(mix(.8,*[(R.uniform(0,.14),clac(.1,R.uniform(1100,2600)),R.uniform(.3,1)) for _ in range(6)]),.9,.3,2500),.45)
out('rafaga',bp(wn(6),180,900)*np.sin(np.pi*t(6)/6)**2*(.6+.4*lento(6,1.2)),.45)
tel=lambda:(np.sin(2*np.pi*1210*t(1.6))+np.sin(2*np.pi*1580*t(1.6))*.8)*(.5+.5*np.sign(np.sin(2*np.pi*22*t(1.6))))*tr(1.6,.02,.3)
out('telefono',lejos(mix(6.2,(0,tel(),1),(4.2,tel()[:n(.7)],1)),2.8,1800),.4)
out('campana',rev(modal(5,[392,786,1177,1571,2360,3140],[.7,.9,1.2,1.7,2.6,4],[.5,1,.6,.5,.3,.2]),3.,.35,5000),.75)
out('subgrave',(np.sin(2*np.pi*(38*t(6)+1.2*np.sin(2*np.pi*.4*t(6))))+.5*lp(wn(6),70)*3)*np.sin(np.pi*t(6)/6)**2,.8)
out('luz_muere',mix(1.6,(0,np.sin(2*np.pi*100*t(1.2))*(R.uniform(0,1,n(1.2)//900+1).repeat(900)[:n(1.2)]>.45)*.4+hp(wn(1.2),3000)*.08,1),(1.15,clac(.2,3300),1)),.4)
out('luz_enciende',mix(1.4,(0,clac(.1,3000),1),(.25,clac(.1,3300),.7),(.42,clac(.1,3100),.9),(.45,np.sin(2*np.pi*100*t(.9))*tr(.9,.05,4)+.5*np.sin(2*np.pi*300*t(.9))*tr(.9,.05,4),.4)),.4)
# caja de musica (melodia original, desafinada)
nt=[76,79,83,81,79,76,74,71,None,72,76,79,78]; L=[]
for i,m in enumerate(nt):
    if m: f=440*2**((m-69+R.normal(0,.13))/12); L.append((i*.46*(1+i*.035),modal(1.8,[f,f*2.76,f*5.4],[2.6,5,9],[1,.35,.14]),.8))
out('caja_musica',lejos(mix(11,*L),2.6,3200),.32)
# --- maquinas
def motor(d,f0): 
    f=f0*np.ones(n(d)) if np.isscalar(f0) else f0; ph=np.cumsum(f*(1+.012*lento(d,3)))/SR; return sum(np.sin(2*np.pi*ph*k+k)*a for k,a in((1,1),(2,.7),(3,.5),(4,.5),(6,.3),(9,.16)))+bp(wn(d),120,1400)*(.35+.3*np.sin(2*np.pi*ph))
d=6.; f=np.interp(t(d),[0,1.,1.6,2.4,6],[4,9,7,18,27]); out('generador_arranca',rev(mix(6.6,(0,creak(.3,60),.3),(.2,motor(d,f)*np.interp(t(d),[0,.6,1.6,2.6,6],[0,.4,.3,.9,1]),.7)),1.6,.3),.85)
out('generador',rev(motor(12,27.),1.4,.35)[n(1):n(12)],.6,True)
hum=lambda d:sum(np.sin(2*np.pi*50*k*t(d)+k)*a for k,a in((1,.3),(2,1),(4,.4),(6,.28),(8,.1),(14,.08)))
out('zumbido',hum(8)*(1+.07*lento(8,4))+hp(wn(8),4000)*.03,.35,True); out('tv_hum',hum(6)*.2+np.sin(2*np.pi*6200*t(6))*.03+hp(wn(6),2500)*.12,.25,True)
out('estatica',bp(wn(8),300,4200)*(.5+.5*np.abs(lento(8,6)))+(R.uniform(0,1,n(8))>.9997)*3,.3,True)
out('viento_ext',sum(bp(wn(20),a,b)*(.35+.65*np.abs(lento(20,.35)))*g for a,b,g in((90,300,1.6),(280,700,.8),(700,1900,.28)))+lp(wn(20),90)*.9,.5,True)
wi=wn(18); out('viento_int',res(wi,310,28)*(.3+.7*np.abs(lento(18,.4)))*2+res(wi,467,34)*np.abs(lento(18,.3))*1.4+lp(wi,120)*.5,.35,True)
out('ventilador',(bp(wn(8),150,1100)*(.6+.4*np.sin(2*np.pi*4.25*t(8))**8)+np.sin(2*np.pi*74*t(8))*.5+mix(8,*[(i*.4706,creak(.09,190),.55) for i in range(16)])*.6),.35,True)
out('tuberia',lp(wn(16),110)*2+res(wn(16),88,14)*2*(.5+.5*np.abs(lento(16,.5)))+bp(wn(16),400,900)*.06*np.abs(lento(16,.7)),.42,True)
out('sala',lp(wn(14),140,1)*1.+bp(wn(14),200,700)*.05,.16,True); out('agua',bp(wn(12),300,1700)*.12*(.6+.4*lento(12,.8))+mix(12,*[(R.uniform(0,10.5),(lambda q,f:np.sin(2*np.pi*(f*q+f*4*q*q))*np.exp(-q*50))(t(.1),R.uniform(500,1300)),R.uniform(.2,.8)) for _ in range(26)]),.35,True)
out('proyector_loop',mix(6,*[(i*.0556,clac(.05,R.uniform(1500,2300)),R.uniform(.5,1)) for i in range(107)])+bp(wn(6),200,2000)*.12,.35,True)
out('ascensor_mueve',(motor(8,31.)*.5+np.sin(2*np.pi*62*t(8))*.6+mix(8,*[(i*.88,clac(.1,700),.8) for i in range(9)])),.45,True)
out('ascensor_puerta',rev(mix(2.,(0,clac(.2,700),.9),(.1,bp(wn(1.4),150,1300)*tr(1.4,.3,1.5)+creak(1.4,48)*.35,.7),(1.55,golpe(.4,82,1),.8)),1.2,.3),.6)
out('ascensor_timbre',rev(modal(2.6,[1046,2093,3139],[1.6,2.4,4],[1,.4,.2]),1.6,.3),.4)
# --- musica (discreta)
def pad_(d,ns,sd): 
    o=np.zeros(n(d))
    for m in ns:
        f=440*2**((m-69)/12)
        for dt in(-.18,.05,.21): o+=np.sin(2*np.pi*np.cumsum(f*(1+dt/100*4*lento(d,.3)))/SR+R.uniform(0,6))*(.4+.6*np.abs(lento(d,.12)))
    return o+res(wn(d),440*2**((ns[0]-57)/12),60)*3
out('musica_a',rev(pad_(26,[33,40,45,46],1),4,.6,1200)[n(1):n(26)],.42,True); out('musica_b',rev(pad_(26,[31,37,43,54],2),4,.6,1400)[n(1):n(26)],.42,True); out('musica_fin',rev(pad_(30,[36,43,52,55,59],3),4,.6,2200)[n(1):n(30)],.45,True)
# --- voces
def carga(f): subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{V}/{f}.mp3','-ac','1','-ar',str(SR),f'{T}{f}.wav'],check=True); return wavfile.read(f'{T}{f}.wav')[1]/32768.
pa=carga('pa'); su=carga('susurro')
def mega(x):
    x=nor(x); x=bp(x,420,3000,3); x=np.tanh(x*5)*.5; w=1+.006*np.sin(2*np.pi*1.7*t(len(x)/SR)); x=np.interp(np.cumsum(w[:len(x)]),np.arange(len(x)),x); d=len(x)/SR+1.0
    return rev(mix(d,(0,clac(.15,900),.6),(.15,bp(wn(d-.4),700,3500)*.03+hum(d-.4)*.012,1),(.45,x,1),(d-.25,clac(.15,800),.6)),2.6,.38,2600)
for i,(a,b) in enumerate(((.08,4.3),(5.3,8.05),(9.1,11.5),(12.45,17.35),(17.65,19.2),(19.5,24.95),(25.72,28.08))): out(f'pa_{i+1}',mega(pa[n(a):n(b)]),.7)
def gr(x,s): return resample(x,int(len(x)*s))
for k,(a,b) in {'a':(.12,8.15),'b':(8.96,12.65),'c':(13.36,14.32)}.items(): x=su[n(a):n(b)]; y=gr(x,1.22); x=np.pad(x,(0,len(y)-len(x)))*.4+y*.8; out('susurro_'+k,rev(hp(x,180),1.8,.45,4500),.5)
# cintas: voz irreconocible (el contenido va subtitulado)
for i,(a,b,s) in enumerate(((12.45,19.2,1.55),(5.3,11.5,1.62),(.08,4.3,1.7),(17.65,28.05,1.5))):
    x=gr(pa[n(a):n(b)][::-1],s); x=lp(bp(np.tanh(nor(x)*3),160,1500),1300); d=len(x)/SR+1.2; w=1+.02*lento(len(x)/SR,2.5); x=np.interp(np.cumsum(w),np.arange(len(x)),x)
    out(f'cinta_{i+1}',mix(d,(0,clac(.2,1500),.8),(.1,bp(wn(d-.2),1000,6000)*.05+(R.uniform(0,1,n(d-.2))>.9995)*.3,1),(.6,x,.9),(d-.3,clac(.2,1400),.8)),.55)
IM='[remap]\n\nimporter="oggvorbisstr"\ntype="AudioStreamOggVorbis"\n\n[deps]\n\n[params]\n\nloop=%s\nloop_offset=0\nbpm=0\nbeat_count=0\nbar_beats=4\n'
def esc(j):
    nm,x,lo=j; wavfile.write(T+nm+'.wav',SR,(x*32767).astype('int16')); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',T+nm+'.wav','-c:a','libvorbis','-q:a','3' if not lo else '2',O+nm+'.ogg'],check=True); open(O+nm+'.ogg.import','w').write(IM%('true' if lo else 'false'))
with ThreadPoolExecutor(3) as e: list(e.map(esc,jobs))
print(len(jobs),'sonidos')
