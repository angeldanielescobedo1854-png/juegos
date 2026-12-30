"""Convierte las texturas de origen (Poly Haven, CC0) y genera las procedurales.
uso: gen_texturas.py <raw_props> <raw_superficies> <fuentes_npm> <proyecto>"""
import sys,os,json,random,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageChops
from scipy.ndimage import gaussian_filter
from fontTools.ttLib import TTFont
RAW,SURF,NPM,PRJ=sys.argv[1:5]
A=PRJ+'/assets/'; rng=np.random.default_rng(17); random.seed(17)
for d in ('props','tex','ui','fonts','papel'): os.makedirs(A+d,exist_ok=True)
IMP='''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

[params]

compress/mode=%d
compress/high_quality=false
compress/lossy_quality=0.8
compress/normal_map=2
compress/channel_pack=0
mipmaps/generate=%s
mipmaps/limit=-1
process/fix_alpha_border=true
process/premult_alpha=false
process/normal_map_invert_y=false
detect_3d/compress_to=0
'''
def save(im,path,vram=True,mip=True,q=90):
    p=A+path
    if im.mode=='RGB': im.save(p+'.jpg',quality=q); p+='.jpg'
    else: im.save(p+'.png',optimize=True); p+='.png'
    if not os.path.exists(p+'.import'):
        open(p+'.import','w').write(IMP%(2 if vram else 0,'true' if mip else 'false'))
def nrm(npath,rpath,size,rmul=1.0):
    n=Image.open(npath).convert('RGB').resize((size,size),Image.LANCZOS)
    r=Image.open(rpath).convert('RGB').resize((size,size),Image.LANCZOS) if rpath else Image.new('RGB',(size,size),(200,200,200))
    ch=r.split(); g=ch[1]
    x,y,_=n.split(); return Image.merge('RGB',(x,y,g))
# ---------- props
info=json.load(open(RAW+'/info.json')); mats={}
BIG={'auto','silla_ruedas','sofa','cama','comoda','reja_i'}
for k,v in info.items():
    for m in v['mats']:
        key=m['key']; s=512
        c=m['color']
        e={'rough':round(m['rough'],2),'metal':round(m['metal'],2),'alpha':m['alpha'],'color':c,'tex':0,'ntex':0}
        if 'd' in m:
            im=Image.open(f"{RAW}/{m['d']}")
            if m['alpha']=='MASK': im=im.convert('RGBA').resize((s,s),Image.LANCZOS)
            else: im=im.convert('RGB').resize((s,s),Image.LANCZOS)
            save(im,f'props/{key}_c'); e['tex']=2 if m['alpha']=='MASK' else 1
        if 'n' in m:
            save(nrm(f"{RAW}/{m['n']}",f"{RAW}/{m['r']}" if 'r' in m else None,256),f'props/{key}_n'); e['ntex']=1
            if 'r' in m:
                mt=np.asarray(Image.open(f"{RAW}/{m['r']}").convert('RGB').resize((64,64)))[...,2].mean()/255; e['metal']=round(float(mt)*m['metal'],2)
        mats[key]=e
json.dump({'mats':mats,'dims':{k:[v['min'],v['max'],v['tris']] for k,v in info.items()}},open(A+'props/info.json','w'))
# ---------- superficies
SU={'yeso':'painted_plaster_wall','yeso_roto':'damaged_plaster','hormigon':'concrete_wall_008','ladrillo':'factory_brick','suelo_damero':'floor_tiles_06','suelo_lino':'old_linoleum_flooring_01','suelo_lino2':'linoleum_brown',
'moqueta':'dirty_carpet','suelo_horm':'concrete_floor_worn_001','suelo_loseta':'worn_tile_floor','madera':'old_wood_floor','tablas':'wood_planks_grey','asfalto':'asphalt_02','bosque':'forest_leaves_02','metal_verde':'green_metal_rust','metal_oxido':'rusty_metal_02','chapa':'metal_plate','corteza':'bark_brown_02','techo':'ceiling_interior'}
for k,s in SU.items():
    im=Image.open(f'{SURF}/{s}_d.jpg').convert('RGB')
    if k=='hormigon': im=ImageOps.autocontrast(ImageOps.grayscale(im),cutoff=1).convert('RGB'); im=Image.blend(im,Image.new('RGB',im.size,(128,126,120)),.55)
    if k=='yeso': # base clara, se tinta por sala
        g=np.asarray(ImageOps.grayscale(im)).astype(float); g=g/g.mean()*205; im=Image.fromarray(np.clip(g,0,255).astype('uint8')).convert('RGB')
    if k=='bosque':
        a=np.asarray(im).astype(float); g=a.mean(2,keepdims=True); a=(a*.45+g*.55)*np.array([.62,.6,.55]); im=Image.fromarray(a.clip(0,255).astype('uint8'))
    if k=='suelo_lino2': im=ImageOps.grayscale(im).convert('RGB')
    save(im.resize((1024 if k in('yeso_roto','ladrillo','suelo_damero','suelo_lino','suelo_loseta','bosque','asfalto','madera','suelo_horm') else 512,)*2,Image.LANCZOS),f'tex/{k}_c',q=88)
    save(nrm(f'{SURF}/{s}_n.jpg',f'{SURF}/{s}_r.jpg',512),f'tex/{k}_n',q=92)
def tnoise(n,cut,seed,ax=(1,1)):
    r=np.random.default_rng(seed); f=np.fft.fft2(r.standard_normal((n,n)))
    ky=np.fft.fftfreq(n)*n*ax[0]; kx=np.fft.fftfreq(n)*n*ax[1]; k=np.hypot(ky[:,None],kx[None,:])
    a=np.fft.ifft2(f*np.where(k>0,1/(1+(k/cut)**2.2),0)).real; a-=a.min(); return a/a.max()
def eq(a):
    o=a.ravel().argsort().argsort().reshape(a.shape); return o/o.max()
n=512
G=np.stack([eq(tnoise(n,3,1)+.35*tnoise(n,20,2)),eq(tnoise(n,7,3,(.18,1.6))+.25*tnoise(n,30,4,(.2,1.5))),eq(tnoise(n,8,5)+.55*tnoise(n,34,6)),eq(tnoise(n,60,7))],-1)
save(Image.fromarray((G*255).astype('uint8'),'RGBA'),'tex/suciedad',vram=False)
# azulejo blanco 10x10 cm (tile 1 m)
def h2n(h,s): 
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; l=np.sqrt(gx**2+gy**2+1); return -gx/l*.5+.5, gy/l*.5+.5
n=512;c=7;yy,xx=np.mgrid[0:n,0:n]; cell=n/c; u=(xx%cell)/cell; v=(yy%cell)/cell
e=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))*cell; h=np.clip(e/5,0,1); h=h*h*(3-2*h)
ids=(np.floor(xx/cell)+np.floor(yy/cell)*c).astype(int); jit=rng.uniform(.9,1.03,c*c); g=tnoise(n,20,9)
col=np.array([214,212,200.])*jit[ids][...,None]*(.92+.1*g[...,None]); col=col*h[...,None]+np.array([92,86,74.])*(1-h[...,None])
crk=rng.choice(c*c,4,replace=False); col[np.isin(ids,crk)&(h>.9)]*=.86
save(Image.fromarray(col.clip(0,255).astype('uint8')),'tex/azulejo_c'); a,b=h2n(gaussian_filter(h,1,mode='wrap')*3+tnoise(n,12,10)*.8,1)
save(Image.fromarray((np.stack([a,b,.16+.6*(1-h)+.12*g],-1)*255).clip(0,255).astype('uint8')),'tex/azulejo_n')
# papel pintado años 70 (tile 1 m, 4 repeticiones)
k=8; u=(xx/n*k)%1-.5; v=(yy/n*k)%1-.5; d1=np.hypot(u,v*.8); d2=np.hypot((u+1)%1-.5,((v+1)%1-.5)*.8)
pat=((np.sin(d1*26)>0)&(d1<.46)); pat2=(np.abs(np.abs(u)-.5)+np.abs(np.abs(v)-.5)<.16)
base=np.full((n,n,3),[176,160,124.]); base[pat]=[150,120,78]; base[pat2]=[112,104,72]
base*= (.86+.2*tnoise(n,16,12))[...,None]; w=tnoise(n,5,13,(.3,1.2)); base=base*(1-.28*eq(w)[...,None]**3)
save(Image.fromarray(base.clip(0,255).astype('uint8')),'tex/papel_c'); a,b=h2n(tnoise(n,60,14)*2.5+pat*.15,1); save(Image.fromarray((np.stack([a,b,np.full((n,n),.82)],-1)*255).astype('uint8')),'tex/papel_n')
# placa de techo registrable 60x60 (tile 1.2 m)
u=(xx%256);v=(yy%256);e=np.minimum(np.minimum(u,255-u),np.minimum(v,255-v)); fr=e<7
sp=(tnoise(n,150,15)>.62)*1.; col=np.full((n,n,3),[176,173,162.])*(1-.35*sp[...,None])*(.9+.14*tnoise(n,6,16)[...,None]); col[fr]=[120,118,112]
hh=np.where(fr,1.4,1.-np.clip((10-e)/4,0,1)*.8)-sp*.5
save(Image.fromarray(col.clip(0,255).astype('uint8')),'tex/placa_c'); a,b=h2n(gaussian_filter(hh,.8,mode='wrap'),1.2); save(Image.fromarray((np.stack([a,b,np.where(fr,.5,.93)],-1)*255).clip(0,255).astype('uint8')),'tex/placa_n')
# rama de conifera
im=Image.new('RGBA',(512,512),(30,36,28,0)); d=ImageDraw.Draw(im)
def rama(x,y,an,L,w,dep):
    st=int(L/5); 
    for i in range(st):
        t=i/st; x2=x+math.cos(an)*5; y2=y+math.sin(an)*5+.25*t; g=random.randint(-7,10)
        d.line((x,y,x2,y2),fill=(52,42,32,255),width=max(1,int(w*(1-t))))
        if dep==0 or t>.1:
            for s in(-1,1):
                for _ in range(2):
                    a2=an+s*random.uniform(.5,1.1); l=random.uniform(13,24)*(1-.5*t); d.line((x,y,x+math.cos(a2)*l,y+math.sin(a2)*l),fill=(46+g,60+g,46+g//2,255),width=2)
        if dep and i>2 and i%5==0:
            for s in(-1,1): rama(x,y,an+s*random.uniform(.7,1.),L*.5*(1-t*.75),w*.5,dep-1)
        x,y=x2,y2; an+=random.uniform(-.04,.04)
rama(256,508,-math.pi/2,480,9,1); save(im,'tex/rama')
# hierba alta
im=Image.new('RGBA',(256,256),(70,68,48,0)); d=ImageDraw.Draw(im)
for _ in range(120):
    x=random.uniform(20,236); hh=random.uniform(70,240); b=random.uniform(-50,50); g=random.randint(-18,18); pts=[(x+b*(t/10)**2,255-hh*t/10) for t in range(11)]
    for i in range(10): d.line((*pts[i],*pts[i+1]),fill=(96+g,90+g,58+g,255),width=3 if i<6 else 1)
save(im,'tex/hierba')
# vidrio sucio (alpha = opacidad de mugre), mancha, charco, grieta
g=eq(tnoise(256,5,21)+.4*tnoise(256,40,22)); ey=np.abs(np.mgrid[0:256,0:256]/128-1).max(0); al=.24+.42*g**2+.34*ey**6
save(Image.fromarray((np.stack([.42+.1*g,.44+.1*g,.42+.08*g,al.clip(0,1)],-1)*255).astype('uint8'),'RGBA'),'tex/vidrio')
r=np.hypot(*(np.mgrid[0:256,0:256]/128-1)); t=tnoise(256,5,23)+.3*tnoise(256,30,24); t/=t.max(); m=np.clip((t*1.3-r*.95)*3,0,1)
save(Image.fromarray((np.stack([.2+0*m,.15+0*m,.1+0*m,m*.75*(.6+.4*g)],-1)*255).astype('uint8'),'RGBA'),'tex/mancha')
w=np.zeros((256,256)); w[:]=np.clip(1-np.abs((np.mgrid[0:256,0:256][1]-128)/110)**3,0,1)*np.clip(1-np.mgrid[0:256,0:256][0]/250,0,1)*eq(tnoise(256,9,25,(.12,1.7)))
save(Image.fromarray((np.stack([.17+0*w,.13+0*w,.08+0*w,(w*1.1).clip(0,.85)],-1)*255).astype('uint8'),'RGBA'),'tex/chorreo')
# haz de luz / niebla
f=np.exp(-(r*2.1)**2)*(.55+.45*tnoise(256,6,26)); f*=np.clip((1-r)*4,0,1); save(Image.fromarray((np.stack([np.ones_like(f)]*3+[f],-1)*255).clip(0,255).astype('uint8'),'RGBA'),'tex/bruma',vram=False)
# ---------- fuentes
F={}
for k,(pk,fl) in {'titulo':('barlow-condensed','barlow-condensed-latin-600-normal'),'texto':('barlow-condensed','barlow-condensed-latin-400-normal'),'maquina':('special-elite','special-elite-latin-400-normal'),'mano':('reenie-beanie','reenie-beanie-latin-400-normal'),'nino':('gochi-hand','gochi-hand-latin-400-normal'),'pluma':('nothing-you-could-do','nothing-you-could-do-latin-400-normal'),'mano2':('caveat','caveat-latin-500-normal')}.items():
    q=f'{NPM}/{pk}/files/{fl}.woff2'
    if not os.path.exists(q): print('falta',q); q=q.replace('500','400')
    t=TTFont(q); t.flavor=None; o=A+f'fonts/{k}.ttf'; t.save(o); F[k]=o
def fo(k,s): return ImageFont.truetype(F[k],s)
# ---------- papeles
def papel(w,h,col=(206,196,168),age=1.0,seed=0,alpha=False,torn=None):
    r=np.random.default_rng(seed); nn=max(w,h); a=tnoise(512,5,seed+50); b=tnoise(512,90,seed+51)
    a=np.asarray(Image.fromarray((eq(a)*255).astype('uint8')).resize((w,h)))/255; b=np.asarray(Image.fromarray((b*255).astype('uint8')).resize((w,h)))/255
    y,x=np.mgrid[0:h,0:w]; e=np.minimum(np.minimum(x,w-x)/w,np.minimum(y,h-y)/h); ed=np.exp(-e*16)
    c=np.array(col,float)*(1-.15*age*a[...,None]**2-.3*age*ed[...,None]*np.array([.7,1,1.35])-.1*b[...,None])
    return Image.fromarray(c.clip(0,255).astype('uint8'))
def rasgar(im,lado='b',amp=26,seed=1):
    im=im.convert('RGBA'); w,h=im.size; r=random.Random(seed); m=Image.new('L',(w,h),255); d=ImageDraw.Draw(m)
    if lado in 'bt':
        y=h-amp*2.0 if lado=='b' else amp*2.; pts=[]; 
        for x in range(0,w+8,8): y+=r.uniform(-7,7); y=min(max(y,h-amp*3.2 if lado=='b' else amp),h-amp if lado=='b' else amp*3.2); pts.append((x,y))
        d.polygon(pts+([(w,h),(0,h)] if lado=='b' else [(w,0),(0,0)]),fill=0)
    else:
        x=w-amp*2.; pts=[]
        for y in range(0,h+8,8): x+=r.uniform(-7,7); x=min(max(x,w-amp*3.2),w-amp); pts.append((x,y))
        d.polygon(pts+[(w,h),(w,0)],fill=0)
    im.putalpha(m); return im
def txt(d,xy,s,f,fill,anchor='la',**k): d.text(xy,s,font=f,fill=fill,anchor=anchor,stroke_width=1 if 'pluma' in f.path or 'nino' in f.path else 0,stroke_fill=fill,**k)
def tinta(im,layer_fn,op=.88):
    L=Image.new('RGBA',im.size,(0,0,0,0)); layer_fn(ImageDraw.Draw(L)); a=np.asarray(L).astype(float); nn=tnoise(512,60,99); nn=np.asarray(Image.fromarray((nn*255).astype('uint8')).resize(im.size))/255
    a[...,3]*=op*(.72+.5*nn).clip(0,1); return Image.alpha_composite(im.convert('RGBA'),Image.fromarray(a.clip(0,255).astype('uint8'),'RGBA')).convert(im.mode)
TIN=(38,36,34,255); ROJ=(138,40,30,255); AZ=(40,52,88,255)
def simbolo(d,x,y,r,c,w=5): # la ventana con alguien detras
    d.arc((x-r,y-r,x+r,y+r),8,352,fill=c,width=w); d.line((x+r*.06,y-r*1.25,x-r*.04,y+r*1.2),fill=c,width=w)
# carteles de señalizacion
def cartel(nom,w,h,fn,col=(196,190,166),seed=1,age=1.2,alpha=False):
    im=papel(w,h,col,age,seed); im=tinta(im,fn,.94); save(im,'papel/'+nom,q=88); return im
def c_act(d):
    d.rectangle((14,14,w-14,h-14),outline=TIN,width=5); txt(d,(w/2,70),'AVISO A LAS FAMILIAS',fo('titulo',44),ROJ,'mm'); d.line((60,108,w-60,108),fill=TIN,width=3)
    txt(d,(w/2,178),'LAS ACTIVIDADES',fo('titulo',84),TIN,'mm'); txt(d,(w/2,262),'TERMINAN A LAS 19:00.',fo('titulo',84),TIN,'mm'); txt(d,(w/2+90,356),'¿Y después?',fo('mano',88),AZ,'mm')
w,h=768,432; cartel('c_actividades',w,h,c_act)
w,h=512,768
def c_sect(f):
    def g(d):
        d.rectangle((0,0,w,96),fill=(58,74,66,255)); txt(d,(30,48),'LAS INSTALACIONES',fo('titulo',56),(214,208,184,255),'lm')
        L=[('A','RECEPCIÓN'),('B','DORMITORIOS'),('C','RECREO'),('D','MEDICINA'),('E','TÉCNICO')]
        if f: L.append(('F','FAMILIAS'))
        for i,(a,b) in enumerate(L):
            y=170+i*98; d.rectangle((30,y-36,102,y+36),fill=(58,74,66,255) if a!='F' else (120,40,32,255)); txt(d,(66,y),a,fo('titulo',62),(214,208,184,255),'mm'); txt(d,(128,y),b,fo('titulo',58),TIN,'lm')
        if not f:
            for i in range(26): x=36+random.random()*300; d.line((x,630+random.random()*66,x+random.uniform(40,140),630+random.random()*66),fill=(120,112,96,230),width=random.randint(2,6))
    return g
cartel('c_sectores',w,h,c_sect(False),seed=2); cartel('c_sectores_f',w,h,c_sect(True),seed=2)
w,h=512,720
def silueta(d,x,y,s,c,brazos=True):
    d.ellipse((x-.11*s,y-s,x+.11*s,y-.77*s),fill=c); d.polygon([(x-.17*s,y-.72*s),(x+.17*s,y-.72*s),(x+.2*s,y-.2*s),(x-.2*s,y-.2*s)],fill=c); d.rectangle((x-.13*s,y-.25*s,x-.02*s,y),fill=c); d.rectangle((x+.02*s,y-.25*s,x+.13*s,y),fill=c)
def c_slog(d):
    d.rectangle((0,0,w,430),fill=(188,132,62,255)); d.ellipse((140,60,372,292),fill=(208,176,104,255)); 
    for x,s in((110,230),(200,260),(290,150),(350,120),(430,250)): silueta(d,x,430,s,(52,66,62,255))
    silueta(d,250,330,96,(150,112,60,255))
    txt(d,(w/2,500),'AQUÍ TODOS',fo('titulo',86),(52,66,62,255),'mm'); txt(d,(w/2,580),'NOS CONOCEMOS',fo('titulo',78),(52,66,62,255),'mm'); txt(d,(w/2,660),'INSTITUTO CÁRCAVA · 1964',fo('titulo',30),ROJ,'mm')
cartel('c_conocemos',w,h,c_slog,seed=3)
def c_silb(d):
    d.rectangle((16,16,w-16,h-16),outline=(58,74,66,255),width=8); txt(d,(w/2,120),'SI OYE SU NOMBRE',fo('titulo',68),TIN,'mm'); txt(d,(w/2,200),'POR MEGAFONÍA',fo('titulo',74),TIN,'mm'); d.line((70,250,w-70,250),fill=ROJ,width=6)
    txt(d,(w/2,330),'ACUDA AL PUNTO',fo('titulo',62),TIN,'mm'); txt(d,(w/2,400),'DE REUNIÓN.',fo('titulo',62),TIN,'mm'); txt(d,(w/2,520),'si oye el de otro,',fo('mano',62),AZ,'mm'); txt(d,(w/2,590),'no conteste',fo('mano',74),AZ,'mm')
cartel('c_nombre',w,h,c_silb,seed=4)
w,h=640,360
def c_lav(d): txt(d,(w/2,90),'SILENCIO',fo('titulo',150),TIN,'mm'); txt(d,(w/2,220),'ZONA DE OBSERVACIÓN',fo('titulo',60),TIN,'mm'); txt(d,(w/2,300),'No golpee el cristal. Puede contestarle.',fo('maquina',26),ROJ,'mm')
cartel('c_silencio',w,h,c_lav,seed=5)
def c_brk(d):
    txt(d,(w/2,42),'SECUENCIA DE ARRANQUE',fo('titulo',46),TIN,'mm'); d.line((30,72,w-30,72),fill=TIN,width=3)
    for i,(n_,up) in enumerate((('B',1),('C',0),('D',1),('F',1),('PATIO',0))):
        x=82+i*119; d.rectangle((x-32,100,x+32,250),outline=TIN,width=5); y=138 if up else 212; d.rectangle((x-22,y-26,x+22,y+26),fill=TIN if up else (120,112,96,255)); txt(d,(x,276),n_,fo('titulo',38),TIN if n_!='F' else ROJ,'mm'); txt(d,(x,318),'SÍ' if up else 'NO',fo('titulo',34),TIN,'mm')
cartel('c_arranque',w,h,c_brk,seed=6)
def c_pel(d): d.rectangle((0,0,w,h),fill=(196,150,44,255)); d.polygon([(110,60),(200,230),(20,230)],fill=TIN); d.polygon([(118,100),(92,160),(112,160),(100,214),(140,144),(118,144),(134,100)],fill=(196,150,44,255)); txt(d,(230,110),'ALTA TENSIÓN',fo('titulo',80),TIN,'lm'); txt(d,(230,190),'SÓLO PERSONAL TÉCNICO',fo('titulo',44),TIN,'lm'); txt(d,(w/2,300),'NO TRABAJE SOLO. CUENTE A SUS COMPAÑEROS.',fo('titulo',32),TIN,'mm')
cartel('c_tension',w,h,c_pel,seed=7)
w,h=512,720
def c_ali(d):
    txt(d,(w/2,70),'MENÚ',fo('titulo',90),TIN,'mm'); 
    for i,(a,b) in enumerate((('LUN','Sopa de fideos · Carne'),('MAR','Lentejas · Manzana'),('MIÉ','Sopa de fideos · Carne'),('JUE','Sopa de fideos · Carne'),('VIE','Sopa de fideos · Carne'),('SÁB','Sopa de fideos · Carne'),('DOM','Sopa de fideos · Carne'))): txt(d,(40,160+i*62),a,fo('titulo',40),ROJ,'lm'); txt(d,(120,160+i*62),b,fo('maquina',24),TIN,'lm')
    txt(d,(w/2,630),'Raciones: 212',fo('maquina',34),TIN,'mm'); d.line((300,632,376,626),fill=AZ,width=5); txt(d,(410,672),'213',fo('mano',70),AZ,'mm')
cartel('c_menu',w,h,c_ali,seed=8)
def cal(d):
    txt(d,(w/2,60),'NOVIEMBRE',fo('titulo',84),ROJ,'mm'); txt(d,(w/2,122),'1979',fo('titulo',50),TIN,'mm')
    for i,n_ in enumerate('LMXJVSD'): txt(d,(62+i*65,176),n_,fo('titulo',36),TIN,'mm')
    st=3
    for q in range(30):
        c=(q+st)%7; r_=(q+st)//7; x=62+c*65; y=236+r_*78; txt(d,(x,y),str(q+1),fo('titulo',44),TIN,'mm')
        if q+1 in(2,5,7,9,11,12,13): simbolo(d,x,y,26,AZ,4)
        if q+1==14:
            for k_ in range(3): simbolo(d,x+random.uniform(-3,3),y+random.uniform(-3,3),29+k_*2,ROJ,5)
        if q+1>14: d.line((x-24,y-20,x+24,y+20),fill=(90,84,74,190),width=3)
    txt(d,(w/2,680),'todos los días es catorce',fo('mano',52),AZ,'mm')
cartel('c_calendario',w,h,cal,seed=9)
# rotulos de puerta
PL='1 2 3 4 5 6 7 8 9 10 11 12'.split()
def placa(nom,t,col=(64,78,70),w=256,h=96,fs=54):
    im=papel(w,h,col,.8,hash(nom)%97 if 0 else len(nom)*7); im=tinta(im,lambda d:(d.rectangle((5,5,w-6,h-6),outline=(206,200,176,255),width=3),txt(d,(w/2,h/2),t,fo('titulo',fs),(214,208,184,255),'mm')),.95); save(im,'papel/'+nom,q=88)
for p in PL: placa('p_'+p,p,w=128,h=128,fs=92)
for k_,t in {'oficina':'OFICINA','aseos':'ASEOS','comedor':'COMEDOR','cocina':'COCINA','dormitorios':'B · DORMITORIOS','recreo':'C · RECREO','medicina':'D · MEDICINA','tecnico':'E · TÉCNICO','salida':'SALIDA','lavanderia':'LAVANDERÍA','estar':'SALA COMÚN','obs1':'OBSERVACIÓN 1','obs2':'OBSERVACIÓN 2','consulta':'CONSULTA','enfermeria':'ENFERMERÍA','archivo':'ARCHIVO','farmacia':'FARMACIA','radiologia':'RADIOLOGÍA','generadores':'GENERADORES','cuadro':'CUADRO ELÉCTRICO','aljibe':'ALJIBE','taller':'TALLER','dibujo':'DIBUJO','juegos':'JUEGOS','siesta':'SIESTA','juguetes':'JUGUETES','teatro':'SALÓN DE ACTOS','recuento':'RECUENTO','caseta':'CONTROL','duchas':'DUCHAS'}.items():
    placa('p_'+k_,t,w=320 if len(t)<14 else 416,h=80,fs=52,col=(64,78,70) if k_!='recuento' else (110,40,32))
# escritos en pared (alpha)
def pintada(nom,ls,f='mano',fs=120,col=(30,28,26),w=1024,h=256,op=.8,al='mm'):
    im=Image.new('RGBA',(w,h),(*col,0)); L=Image.new('L',(w,h),0); d=ImageDraw.Draw(L)
    while max(d.textlength(t,font=fo(f,fs)) for t in ls)>w*.88: fs-=6
    for i,t in enumerate(ls): d.text((w/2+random.uniform(-9,9),h/(len(ls)+1)*(i+1)),t,font=fo(f,fs),fill=255,anchor=al,stroke_width=1)
    nn=np.asarray(Image.fromarray((eq(tnoise(512,70,len(nom)))*255).astype('uint8')).resize((w,h)))/255; a=np.asarray(L)/255*(.35+.75*nn).clip(0,1)*op
    im.putalpha(Image.fromarray((a*255).astype('uint8'))); save(im,'papel/'+nom)
pintada('w_puerta',['cuenta siempre desde la puerta'],fs=150); pintada('w_numero',['no digas','tu número'],fs=170,h=384,w=768,col=(70,24,20))
pintada('w_ventana',['¿quién es el de la ventana?'],f='nino',fs=88,col=(40,52,92)); pintada('w_nohabia',['aquí no había puerta'],fs=170); pintada('w_todavia',['TODAVÍA NO'],f='mano',fs=300,h=384)
pintada('w_213',['213'],f='mano',fs=300,w=512,h=320,col=(74,24,20)); pintada('w_pasillo',['no lo construimos nosotros'],f='pluma',fs=66); pintada('w_teveo',['19 · 19 · 19 · 19 · 19'],fs=130)
pintada('w_quieto',['quieto cuando cuente'],f='nino',fs=100,col=(110,44,30))
im=Image.new('RGBA',(1024,512),(36,32,30,0)); d=ImageDraw.Draw(im); cnt=0
for r_ in range(6):
    x=20+random.uniform(0,30)
    while x<980 and cnt<213:
        for j in range(4):
            if cnt<213: d.line((x+j*11,r_*80+16+random.uniform(-4,4),x+j*11+random.uniform(-4,4),r_*80+66+random.uniform(-5,5)),fill=(36,32,30,210),width=4); cnt+=1
        if cnt<213: d.line((x-9,r_*80+54,x+44,r_*80+24),fill=(36,32,30,210),width=4); cnt+=1
        x+=66
save(im,'papel/w_palotes')
# notas
def nota(nom,ls,f='pluma',fs=34,w=512,h=360,col=(212,204,178),ink=AZ,tear=None,seed=1,lh=None,head=None):
    im=papel(w,h,col,1.1,seed)
    def fn(d):
        y=46
        if head: txt(d,(w/2,y),head,fo('titulo',34),TIN,'mm'); y+=52
        for l in ls: txt(d,(36,y),l,fo(f,fs),ink,'lm'); y+=lh or fs*1.45
    im=tinta(im,fn); im=rasgar(im,tear,seed=seed) if tear else im; save(im,'papel/'+nom,q=88)
nota('n_pasillo',['NO UTILIZAR EL','PASILLO'],f='titulo',fs=74,tear='b',ink=TIN,seed=3,h=330)
nota('n_fusible',['El fusible del panel lo guardé yo.','En JUGUETES, donde ellos ya no','entran desde lo del telón.','','Los globos del mural, en orden.'],fs=26,seed=4)
nota('n_archivo',['El archivo se abre con el día','que nadie quiere apuntar.','','Día y mes. Está en la consulta.'],fs=28,seed=5)
nota('n_ronda',['RONDA NOCTURNA','21:00  hab. 1 a 12: todos.','23:00  hab. 1 a 12: todos.','01:00  hab. 1 a 12: todos.','           (la 9 está vacía','            desde marzo)'],f='maquina',fs=25,ink=TIN,seed=6)
nota('n_gemelos',['Mamá:','anoche Hugo durmió en mi cama','y también en la suya.'],f='nino',fs=30,seed=7)
nota('n_visitas',['14/11  Sra. Ibarra      17:10','14/11  Dr. Salvat        18:20','14/11  ...........        19:00','         (sin firma)','','HOY    ...........'],f='maquina',fs=27,ink=TIN,head='REGISTRO DE VISITAS',seed=8,h=400)
nota('n_visitas2',['14/11  Sra. Ibarra      17:10','14/11  Dr. Salvat        18:20','14/11  ...........        19:00','','','HOY    213                 19:01'],f='maquina',fs=27,ink=TIN,head='REGISTRO DE VISITAS',seed=8,h=400)
nota('n_carta',['Le devolvemos la llave que','dejó aquí de niño.','Su habitación sigue lista.','','          Las Instalaciones'],f='maquina',fs=29,ink=TIN,seed=9)
nota('n_ficha',['Residente:  213','Edad:       6','Llegó con:  nadie','Lo recuerdan:  todos'],f='maquina',fs=34,ink=TIN,head='FICHA DE INGRESO',seed=10)
nota('n_dieta',['No le den la espalda por miedo.','Sólo mira hacia la pared','porque está contando.'],fs=30,seed=11)
nota('n_valvula',['Antes de arrancar:','1. válvula del aljibe','2. interruptores como el cartel','3. palanca','','4. subir sin mirar el túnel'],f='mano2',fs=38,seed=12,h=400,ink=TIN)
nota('n_uno',['Si falta uno, se le busca.','¿Y si sobra?'],fs=36,seed=13,h=240)
# pizarra
im=Image.new('RGBA',(768,512),(0,0,0,0)); L=ImageDraw.Draw(im); C=(214,214,204,220)
txt(L,(40,50),'RECUENTO  14 / 11',fo('mano',82),C,'lm')
for i,(a,b) in enumerate((('17:00','212'),('18:00','212'),('18:30','212'),('19:00','213'),('19:05','213'),('19:10','2'))): txt(L,(60,130+i*58),a,fo('mano',66),C,'lm'); txt(L,(250,130+i*58),b,fo('mano',66),C,'lm')
txt(L,(420,220),'¿quién',fo('mano',84),C,'lm'); txt(L,(420,300),'cuenta?',fo('mano',84),C,'lm')
a=np.asarray(im).astype(float); a[...,3]*=(.45+.6*np.asarray(Image.fromarray((eq(tnoise(512,50,31))*255).astype('uint8')).resize((768,512)))/255).clip(0,1); save(Image.fromarray(a.clip(0,255).astype('uint8'),'RGBA'),'papel/w_pizarra')
# ---------- dibujos infantiles a cera
def cera(im,pts,c,w=7,j=2.2,rep=3):
    L=Image.new('L',im.size,0); d=ImageDraw.Draw(L)
    for _ in range(rep):
        q=[]; 
        for i in range(len(pts)-1):
            (x0,y0),(x1,y1)=pts[i],pts[i+1]; k=max(2,int(math.hypot(x1-x0,y1-y0)/14))
            for t in range(k): q.append((x0+(x1-x0)*t/k+random.uniform(-j,j),y0+(y1-y0)*t/k+random.uniform(-j,j)))
        q.append(pts[-1]); d.line(q,fill=255,width=w,joint='curve')
    a=np.asarray(L)/255.; g=NC[:im.size[1],:im.size[0]]; a=a*np.clip((g-.28)*3.2,0,1)*.93
    o=np.asarray(im).astype(float); o=o*(1-a[...,None])+np.array(c)*a[...,None]; im.paste(Image.fromarray(o.clip(0,255).astype('uint8')))
NC=np.tile(eq(tnoise(512,110,77)),(4,4))
def relleno(im,poly,c,paso=9,an=None):
    x0=min(p[0] for p in poly);x1=max(p[0] for p in poly);y0=min(p[1] for p in poly);y1=max(p[1] for p in poly); T=im.copy(); 
    pts=[]; y=y0
    while y<y1+ (x1-x0)*.4: pts+= [(x0-4,y),(x1+4,y-(x1-x0)*.4)]; y+=paso
    cera(T,pts,c,6,2.5,1); m=Image.new('L',im.size,0); ImageDraw.Draw(m).polygon(poly,fill=255); im.paste(T,(0,0),m)
def circ(x,y,r,k=1.): return [(x+r*math.cos(t/16*2*math.pi)*k,y+r*math.sin(t/16*2*math.pi)) for t in range(18)]
NE=(34,32,36);RO=(178,44,38);AM=(214,168,44);VE=(62,116,62);AL=(50,84,150);NA=(206,110,40);MA=(110,72,42);RS=(206,130,130)
def nino(im,x,y,s,c,cara=True,tri=False,br=(-.3,-.55,.3,-.55)):
    cera(im,circ(x,y-s*.82,s*.17),NE,5); 
    if cara: cera(im,[(x-.06*s,y-.86*s),(x-.055*s,y-.84*s)],NE,5); cera(im,[(x+.06*s,y-.86*s),(x+.055*s,y-.84*s)],NE,5); cera(im,[(x-.07*s,y-.77*s),(x,y-.74*s),(x+.07*s,y-.77*s)],RO,4)
    b=[(x,y-.65*s),(x-.17*s,y-.25*s),(x+.17*s,y-.25*s)] if tri else [(x-.12*s,y-.64*s),(x+.12*s,y-.64*s),(x+.13*s,y-.28*s),(x-.13*s,y-.28*s)]
    relleno(im,b,c); cera(im,b+[b[0]],c,5); cera(im,[(x-.08*s,y-.26*s),(x-.09*s,y)],NE,5); cera(im,[(x+.08*s,y-.26*s),(x+.09*s,y)],NE,5)
    cera(im,[(x-.1*s,y-.58*s),(x+br[0]*s,y+br[1]*s)],NE,5); cera(im,[(x+.1*s,y-.58*s),(x+br[2]*s,y+br[3]*s)],NE,5)
def alto(im,x,y,s,frente=False):
    relleno(im,[(x-.1*s,y-.8*s),(x+.1*s,y-.8*s),(x+.13*s,y),(x-.13*s,y)],NE,5); relleno(im,circ(x,y-s*.88,s*.1),NE,4); cera(im,circ(x,y-s*.88,s*.1),NE,6)
    cera(im,[(x-.09*s,y-.75*s),(x-.17*s,y-.2*s)],NE,8); cera(im,[(x+.09*s,y-.75*s),(x+.17*s,y-.2*s)],NE,8)
def sol(im,x,y): cera(im,circ(x,y,34),AM,7); relleno(im,circ(x,y,34),AM); [cera(im,[(x+46*math.cos(t),y+46*math.sin(t)),(x+76*math.cos(t),y+76*math.sin(t))],AM,6) for t in np.arange(0,6.2,.7)]
def hoja(seed): return papel(640,480,(220,214,196),.8,seed)
def firma(im,t='A.'): d=ImageDraw.Draw(im); d.text((590,440),t,font=fo('nino',44),fill=(60,58,66),anchor='mm')
D=[]
im=hoja(21); cera(im,[(0,410),(640,404)],VE,9); cera(im,[(130,400),(130,150),(520,146),(522,400)],MA,8); cera(im,[(110,152),(325,60),(545,148)],RO,8)
for x in(190,300,410): cera(im,[(x-32,190),(x+32,190),(x+32,250),(x-32,250),(x-32,190)],AL,6); cera(im,[(x,190),(x,250)],AL,4)
relleno(im,circ(410,212,13),NE,4); relleno(im,[(396,226),(424,226),(428,250),(392,250)],NE,4)
for x,s,c,t in((80,150,AL,0),(170,140,RO,1),(262,96,NA,0),(350,104,AM,1),(470,150,VE,0),(580,130,MA,1)): nino(im,x,440,s,c,tri=t)
sol(im,70,70); D.append(im)
im=hoja(22); cera(im,[(320,20),(320,460)],MA,10); nino(im,250,440,150,RO,cara=False,br=(.36,-.86,.38,-.7)); 
for x,y in((70,440),(130,300)): nino(im,x,y,100,AM,tri=True)
alto(im,420,440,330); im2=ImageDraw.Draw(im); im2.text((150,70),'1 2 3 4 5 6 7',font=fo('nino',50),fill=AL,anchor='mm'); im2.text((520,70),'8',font=fo('nino',90),fill=NE,anchor='mm'); D.append(im)
im=hoja(23); cera(im,[(0,0),(220,170),(420,170),(640,0)],MA,7); cera(im,[(0,480),(220,320),(420,320),(640,480)],MA,7); cera(im,[(220,170),(220,320)],MA,5); cera(im,[(420,170),(420,320)],MA,5)
for (x0,y0a,y0b,x1,y1a,y1b),c in(((30,75,460,95,120,412),RO),((130,150,386,180,186,350),AM),((610,75,460,545,120,412),AL),((510,150,386,462,186,350),VE)):
    q=[(x0,y0b),(x0,y0a),(x1,y1a),(x1,y1b)]; relleno(im,q,c); cera(im,q+[q[0]],c,6)
cera(im,[(290,320),(290,205),(350,205),(350,320)],NE,7); [cera(im,[(random.uniform(294,346),random.uniform(210,318)) for _ in range(12)],NE,7) for _ in range(5)]; D.append(im)
im=hoja(24); 
for x,c in((60,AL),(350,RO)): cera(im,[(x,250),(x,390),(x+10,340),(x+230,340),(x+230,390),(x+230,300)],MA,8); relleno(im,[(x+60,290),(x+226,290),(x+226,336),(x+60,336)],c); cera(im,circ(x+36,290,26),NE,6)
cera(im,[(86,284),(88,287)],NE,6);cera(im,[(102,284),(104,287)],NE,6); d=ImageDraw.Draw(im); d.text((320,100),'9',font=fo('nino',150),fill=NE,anchor='mm'); d.text((175,430),'yo',font=fo('nino',54),fill=AL,anchor='mm'); d.text((465,430),'yo',font=fo('nino',54),fill=RO,anchor='mm'); D.append(im)
im=hoja(25)
for i in range(13):
    t=i/13*2*math.pi; x=320+230*math.cos(t);y=250+150*math.sin(t); c=[RO,AM,VE,AL,NA][i%5]; cera(im,[(x-16,y-34),(x-16,y+24)],MA,6); cera(im,[(x-16,y),(x+16,y),(x+16,y+24)],MA,6)
    if i!=3: cera(im,circ(x,y-30,12),NE,5); relleno(im,[(x-10,y-16),(x+10,y-16),(x+10,y+4),(x-10,y+4)],c)
alto(im,320,300,130); D.append(im)
im=hoja(26); pts=[(20,60)]; 
for i in range(9): pts+=[(20+(i+1)*46,60+i*36),(20+(i+1)*46,60+(i+1)*36)]
cera(im,pts,MA,9); relleno(im,[(0,390),(640,390),(640,480),(0,480)],NE,8); cera(im,[(470,390),(470,250),(610,250),(610,390)],VE,8); cera(im,circ(540,310,32),VE,7); cera(im,[(500,250),(500,170),(620,170)],VE,8); nino(im,90,96+34,90,RO); alto(im,410,392,120); D.append(im)
im=hoja(27); relleno(im,[(0,0),(640,0),(640,150),(0,150)],AL,16); 
for x in(40,120,200,500,580): cera(im,[(x,330),(x,150)],MA,7); [cera(im,[(x-38+i*5,190+i*34-30),(x,150+i*34-30),(x+38-i*5,190+i*34-30)],VE,8) for i in range(3)]
cera(im,[(0,336),(640,330)],VE,8); cera(im,[(300,480),(330,330)],MA,7); cera(im,[(440,480),(370,330)],MA,7); nino(im,368,455,120,MA,cara=False); d=ImageDraw.Draw(im); d.text((180,410),'ya viene',font=fo('nino',66),fill=RO,anchor='mm'); D.append(im)
for i,im in enumerate(D): firma(im); save(im,f'papel/d_{i+1}',q=90)
# mural de globos: rojo, azul, amarillo, verde  (orden de la cerradura)
def pared(w,h): return Image.fromarray((np.array([206,200,176.])*(.9+.12*np.asarray(Image.fromarray((tnoise(512,8,33)*255).astype('uint8')).resize((w,h)))[...,None]/255)).clip(0,255).astype('uint8'))
im=pared(1536,768); relleno(im,[(0,560),(400,520),(900,570),(1536,530),(1536,768),(0,768)],VE,13); cera(im,[(0,560),(400,520),(900,570),(1536,530)],VE,16); sol(im,130,120)
for i,c in enumerate((RO,AL,AM,VE)):
    x=330+i*290; nino(im,x,700,230-i*12,[MA,NA,RS,AL][i],tri=i%2,br=(-.3,-.4,.28,-.95)); cera(im,[(x+66,480),(x+90,300)],NE,4); relleno(im,circ(x+96,210,74),c,10); cera(im,circ(x+96,210,74),c,12)
cera(im,[(1450,768),(1450,330)],MA,26); [relleno(im,circ(1450+a,300+b,70),VE,12) for a,b in((0,0),(-60,50),(50,60),(10,-70))]
save(im,'papel/mural_globos',q=88)
im=pared(1536,768); cera(im,[(0,640),(1536,640)],MA,14)
for i in range(11): nino(im,90+i*136,660,random.uniform(170,240),[RO,AM,VE,AL,NA][i%5],tri=i%2,cara=i!=7)
for x in range(60,1536,210): cera(im,circ(x+random.uniform(-30,30),130,44,1.6),AL,9)
save(im,'papel/mural_manos',q=88)
im=pared(1024,768)
for i in range(4):
    x=130+i*250; cera(im,[(x-80,700),(x-80,300),(x+80,300),(x+80,700)],[RO,AM,AL,VE][i],16); relleno(im,[(x-78,304),(x+78,304),(x+78,700),(x-78,700)],[RO,AM,AL,VE][i],14); cera(im,circ(x+52,510,8),NE,8)
d=ImageDraw.Draw(im); d.text((512,150),'¿Quién vive aquí?',font=fo('nino',120),fill=(70,60,60),anchor='mm'); save(im,'papel/mural_puertas',q=88)
# lomo de telon, etiqueta de botones, icono app
im=Image.new('RGB',(512,512),(23,26,24)); d=ImageDraw.Draw(im); d.rectangle((26,26,486,486),outline=(150,146,122),width=8); simbolo(d,256,256,132,(196,188,150),22); save(im,'ui/icono',vram=False,mip=False)
im=Image.new('RGBA',(256,256),(0,0,0,0)); d=ImageDraw.Draw(im); simbolo(d,128,128,84,(196,188,150,255),13); im.save(A+'ui/simbolo.png')
r=np.hypot(*(np.mgrid[0:256,0:256]/128-1)); v=np.clip((r-.55)/.85,0,1)**1.8; Image.fromarray((np.stack([0*v,0*v,0*v,v*.85],-1)*255).astype('uint8'),'RGBA').save(A+'ui/vineta.png')
g=rng.integers(0,255,(256,256)); Image.fromarray(np.stack([g,g,g,np.full_like(g,255)],-1).astype('uint8'),'RGBA').save(A+'ui/grano.png')
print('ok')
