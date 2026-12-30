"""Esculpe por SDF la presencia (3 poses) y el oso de felpa. uso: gen_figuras.py <salida_glb>"""
import sys,numpy as np,trimesh
from skimage.measure import marching_cubes
from concurrent.futures import ProcessPoolExecutor
O=sys.argv[1]
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def cap(p,a,b,r0,r1=None):
    a=np.array(a,float);b=np.array(b,float); r1=r0 if r1 is None else r1; ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); return np.linalg.norm(p-a-t[...,None]*ab,axis=-1)-(r0+(r1-r0)*t)
def eli(p,c,r): q=(p-np.array(c))/np.array(r); l=np.linalg.norm(q,axis=-1); return (l-1)*min(r)
def malla(f,lo,hi,s,name,tris,col):
    ax=[np.arange(l,h+s,s) for l,h in zip(lo,hi)]; p=np.stack(np.meshgrid(*ax,indexing='ij'),-1); d=f(p)
    v,fa,nn,_=marching_cubes(d,0,spacing=(s,)*3); v+=np.array(lo); m=trimesh.Trimesh(v,fa[:,::-1]); 
    m=max(m.split(only_watertight=False),key=lambda q:len(q.faces)) if name.startswith('figura') else m
    m=m.simplify_quadric_decimation(face_count=tris); trimesh.smoothing.filter_taubin(m,iterations=4)
    if m.volume<0: m.invert()
    uv=np.stack([np.arctan2(m.vertices[:,0],m.vertices[:,2])/6.283*2,m.vertices[:,1]],-1)
    m.visual=trimesh.visual.TextureVisuals(uv=uv,material=trimesh.visual.material.PBRMaterial(name=name,baseColorFactor=col)); _=m.vertex_normals
    m.export(f'{O}/{name}.glb'); print(name,len(m.faces),m.bounds.round(2).tolist())
def figura(p,pose):
    x,y,z=p[...,0],p[...,1],p[...,2]; sent=pose=='sentada'; H=-.46 if sent else 0. # altura del torso
    bow={'pared':.09,'pie':.035,'sentada':.10}[pose]
    # abrigo
    def abrigo(y0,y1,r0,r1,dz=0):
        t=np.clip((y-y0)/(y1-y0),0,1); th=np.arctan2(x,z-dz); r=r0+(r1-r0)*t**.8; fold=.022*(1-t)**1.3*np.sin(th*9+3*np.sin(y*3))+.010*np.sin(th*5-y*6)
        q=np.hypot(x/1.12,(z-dz)/.82)-(r+fold)*1.; return np.maximum(q*.8,np.maximum(y0-y,y-y1))
    sh=1.60+H
    if sent:
        d=abrigo(.50,1.12,.19,.165); d=smin(d,cap(p,[.1,.54,.02],[.13,.55,.46],.10,.085),.06); d=smin(d,cap(p,[-.1,.54,.02],[-.13,.55,.46],.10,.085),.06)
        for s in(1,-1): d=smin(d,cap(p,[.13*s,.53,.46],[.13*s,.08,.48],.075,.05),.04); d=smin(d,cap(p,[.13*s,.05,.46],[.135*s,.035,.62],.045,.038),.03)
    else:
        d=abrigo(.34,1.55,.245,.165)
        for s in(1,-1): d=smin(d,cap(p,[.09*s,.5,0],[.095*s,.08,-.01],.062,.045),.03); d=smin(d,cap(p,[.095*s,.045,-.03],[.105*s,.035,.14],.045,.036),.03)
    d=smin(d,cap(p,[-.19,sh-.06,-.01],[.19,sh-.06,-.01],.075),.10); d=smin(d,cap(p,[0,sh-.1,-.01],[0,sh+.12,bow*.7],.075,.052),.07)
    hc=np.array([0,sh+.30,bow*1.6]); head=eli(p,hc,[.092,.150,.108]); head=smin(head,eli(p,hc+[0,-.085,.022],[.062,.07,.07]),.05); d=smin(d,head,.03)
    for s in(1,-1):
        S0=[.215*s,sh-.07,0]
        if pose=='pared': E=[.27*s,sh-.03,.27]; W=[.075*s,sh+.27,.25]; F=[.02*s,sh+.35,.215]
        elif pose=='pie': E=[.285*s,sh-.50,-.01]; W=[.27*s,sh-.93,.05]; F=[.262*s,sh-1.10,.07]
        else: E=[.27*s,sh-.40,.08]; W=[.13*s,.665,.36]; F=[.12*s,.65,.50]
        d=smin(d,cap(p,S0,E,.068,.052),.05); d=smin(d,cap(p,E,W,.056,.040),.03)
        W=np.array(W);F=np.array(F); dr=(F-W)/np.linalg.norm(F-W); d=smin(d,cap(p,W,W+dr*.09,.033,.036),.02); side=np.array([1,0,0]) if pose!='pared' else np.array([.75,.6*s,0])
        for k in range(4): b=W+dr*.08+side*(k-1.5)*.02; d=smin(d,cap(p,b,b+dr*(.13+.015*(k in(1,2)))+side*(k-1.5)*.006,.0115,.0075),.008)
    return d
def oso(p):
    d=eli(p,[0,.145,0],[.095,.12,.08]); d=smin(d,eli(p,[.008,.315,.01],[.082,.076,.074]),.02); d=smin(d,eli(p,[.008,.295,.075],[.036,.028,.034]),.015)
    for s in(1,-1):
        d=smin(d,eli(p,[.068*s+.008,.385,.0],[.03,.032,.016]),.012); d=smin(d,cap(p,[.075*s,.21,.01],[.125*s,.12,.06],.034,.030),.02); d=smin(d,cap(p,[.05*s,.055,.03],[.085*s,.042,.15],.042,.036),.02)
    x,y,z=p[...,0],p[...,1],p[...,2]; d=np.minimum(d,np.linalg.norm(p-np.array([.042,.332,.076]),axis=-1)-.011); return d+.0022*np.sin(x*160+2*np.sin(y*70))*np.sin(y*150)*np.sin(z*170)
def job(j):
    if j=='oso': malla(oso,[-.2,-.02,-.12],[.2,.44,.22],.0052,'oso',3600,[120,88,58,255])
    else: malla(lambda p:figura(p,j),[-.45,-.03,-.4],[.45,2.12 if j!='sentada' else 1.7,.72],.0105,'figura_'+j,6500,[14,13,13,255])
if __name__=='__main__':
    with ProcessPoolExecutor(3) as e: list(e.map(job,['pared','pie','sentada','oso']))
