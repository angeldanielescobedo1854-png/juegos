// Edificios con "interior mapping" (habitaciones con profundidad real tras cada ventana), casas con tejado y luminarias.
import * as THREE from 'three';
import { fx, surf } from '../core/fx.js';
/** Geometrías y materiales compartidos: el flujo de trozos sólo rellena las instancias. */
export async function cityKit(as) {
  const [brick, plaster] = await Promise.all(['brick', 'plaster'].map(n => as.pbr(n)));
  const box = new THREE.BoxGeometry(1, 1, 1).translate(0, .5, 0);
  const mat = surf({ map: plaster.map, roughness: .9 });
  const sc = document.createElement('canvas'); sc.width = 1024; sc.height = 1024; { const g = sc.getContext('2d'), W = ['Farmacia', 'Café Central', 'Panadería', 'Librería', 'Óptica', 'Florería', 'Zapatería', 'Banco', 'Ferretería', 'Relojería', 'Peluquería', 'La Esquina', 'Moda', 'Joyería', 'Música', 'Mercado'], K = ['#123b2c', '#23180f', '#6e1f1a', '#142a47', '#26292d', '#3a2140', '#8a6a24', '#1d3f55']; g.textAlign = 'center'; g.textBaseline = 'middle'; W.forEach((w, i) => { const x = (i % 2) * 512, y = (i >> 1) * 128; g.fillStyle = K[(i * 5) % 8]; g.fillRect(x, y, 512, 128); g.fillStyle = '#f3ede0'; g.font = `600 ${i % 3 ? 76 : 70}px Saira,sans-serif`; g.fillText(i % 3 ? w : w.toUpperCase(), x + 256, y + 68, 470); }); }
  const st = new THREE.CanvasTexture(sc); st.colorSpace = THREE.SRGBColorSpace; st.anisotropy = 8;
  fx(mat, {
    key: 'bld', lamps: true, uniforms: { tBrick: { value: brick.map }, tSign: { value: st } }, vPars: 'attribute vec3 iS; attribute vec2 iD; varying vec3 vL,vLD; flat varying vec3 vLN,vS; flat varying vec2 vD;',
    vMain: 'vS=iS; vD=iD; vL=position*iS; vLN=normal; { vec3 wp=(instanceMatrix*vec4(position,1.)).xyz-cameraPosition; mat3 r=mat3(normalize(instanceMatrix[0].xyz),normalize(instanceMatrix[1].xyz),normalize(instanceMatrix[2].xyz)); vLD=wp*r; }',
    fPars: 'varying vec3 vL,vLD; flat varying vec3 vLN,vS; flat varying vec2 vD; uniform sampler2D tBrick,tSign; float gGl; vec3 gEm;',
    fMap: /* glsl */`
      gGl=0.; gEm=vec3(0.); vec3 c; float seed=vD.y*97.; bool sx=abs(vLN.x)>.5; vec2 st=vec2(sx?vL.z:vL.x,vL.y); vec3 ld=normalize(vLD); vec3 rd=vec3(sx?ld.z:ld.x,ld.y,max(-dot(ld,vLN),.02));
      float dist=length(vLD);
      if(vLN.y>.5){ c=vec3(.16)*mix(.7,1.2,vnoise(vL.xz*.6)); }
      else { float sty=vD.x; float W=sx?vS.z:vS.x; bool big=vS.y>9.; bool shop=st.y<4.2&&sty<1.9&&big; float fh=shop?4.2:(sty>1.5?3.6:3.3); float y=shop?st.y:st.y-(big?4.2*step(sty,1.5):vS.y-3.2*floor(vS.y/3.2+.02)); float bw=sty>1.5?1.55:(sty>.5?2.9:3.4); float nb=max(1.,floor(W/bw+.5)); bw=W/nb; if(shop) {nb=max(1.,floor(W/5.+.5)); bw=W/nb;}
        vec2 cell=vec2(floor((st.x+W*.5)/bw),floor(y/fh)+(shop?-7.:0.)); vec2 p=vec2(mod(st.x+W*.5,bw),mod(y,fh)); float face=sx?sign(vLN.x)*3.:sign(vLN.z)*5.; float r1=hash12(cell+seed+face*11.),r2=hash12(cell*1.7+seed*2.+face*3.);
        vec4 w=shop?vec4(.25,.35,bw-.25,3.25):sty>1.5?vec4(.05,.55,bw-.05,fh-.05):sty>.5?vec4(.35,.85,bw-.35,2.75):vec4(bw*.5-.75,.85,bw*.5+.75,2.6);
        vec3 wall=sty>1.5?mix(vec3(.10,.11,.13),vec3(.33,.35,.38),step(.5,fract(seed))):sty>.5?texture2D(map,st*.16).rgb*mix(vec3(.95,.90,.80),vec3(.62,.66,.70),fract(seed*1.3)):texture2D(tBrick,st*.28).rgb*mix(vec3(1.05,.95,.9),vec3(.75,.72,.7),fract(seed*1.7));
        float ew=fwidth(p.x)+.001, eh=fwidth(p.y)+.001; float g=smoothstep(w.x-ew,w.x+ew,p.x)*smoothstep(w.z+ew,w.z-ew,p.x)*smoothstep(w.y-eh,w.y+eh,p.y)*smoothstep(w.w+eh,w.w-eh,p.y); if(st.y>vS.y-(big?1.2:.25)||y<0.) g=0.;
        float fr=shop?.07:.05; vec2 mp=vec2((p.x-w.x)/(w.z-w.x),(p.y-w.y)/(w.w-w.y)); float bar=max(max(step(p.x,w.x+fr),step(w.z-fr,p.x)),max(step(p.y,w.y+fr),step(w.w-fr,p.y))); if(sty<1.5) bar=max(bar,step(abs(mp.x-.5)*(w.z-w.x),.025)); if(dist>220.) bar*=.4;
        float sill=smoothstep(.12,.0,abs(p.y-w.y+.07))*step(w.x-.1,p.x)*step(p.x,w.z+.1)*(sty<1.5&&!shop?1.:0.); wall=mix(wall,wall*1.35+.05,sill); float sh=smoothstep(.35,.0,p.y-w.w)*step(w.w,p.y); wall*=1.-.25*sh; if(sty<1.5) wall*=mix(.72,1.,smoothstep(0.,1.2,abs(fract(st.y/ (vS.y+.01))-.0)*vS.y));
        // habitación con paralaje
        if(g>0.){ float dep=shop?6.:4.2; vec3 q0=vec3(p,0.); vec3 iv=1./max(abs(rd),1e-3); float tx=(rd.x>0.?bw-p.x:p.x)*iv.x, ty=(rd.y>0.?fh-p.y:p.y)*iv.y, tz=dep*iv.z; float tm=min(tx,min(ty,tz)); vec3 h=q0+rd*tm; vec3 pal=mix(vec3(.72,.62,.48),vec3(.52,.60,.66),r2); vec3 rc=tm==tz?pal*(.55+.35*step(.45,fract(h.x/bw*2.+r1))*step(h.y,fh*.55)):tm==ty?(rd.y>0.?vec3(.8):pal*.35):pal*.75; rc*=1.-.35*h.z/dep; 
        float on=step(shop?.12:.62-.12*step(1.5,sty),r1); vec3 lc=r2>.6?vec3(.75,.88,1.):vec3(1.,.72,.42); float lamp=tm==ty&&rd.y>0.?1.+3.*smoothstep(.5,.2,length(h.xz-vec2(bw*.5,dep*.5))):1.; float cur=step(1.-r2*.55,mp.y)*(shop?0.:1.); vec3 inside=mix(rc*lamp,lc*.5,cur*.8);
        gEm=inside*lc*on*uNight*(shop?1.5:.85)*g*(1.-bar)+inside*uSkyCol*.05*g*(1.-bar); }
        if(shop){ float sgn=step(3.4,st.y)*step(st.y,4.05)*step(.25,p.x)*step(p.x,bw-.25); float si=floor(hash12(cell*3.1+seed)*16.); vec2 su=vec2(mod(si,2.),7.-floor(si*.5)); float sw=bw-.5; float sx2=sx?-sign(vLN.x):sign(vLN.z); vec2 sp=vec2(clamp((p.x-bw*.5)*sx2/2.6+.5,.004,.996),clamp((st.y-3.4)/.65,.01,.99)); vec3 sg=textureGrad(tSign,(su+sp)*vec2(.5,.125),vec2(dFdx(st.x)/5.2,0.),vec2(0.,dFdy(st.y)*.19)).rgb; wall=mix(wall,sg*.8,sgn); gEm+=sgn*sg*uNight*.9*step(.25,r1); }
        gGl=g*(1.-bar); c=mix(wall,vec3(.03,.035,.04),g); c=mix(c,vec3(.12),g*bar); if(sty>1.5) c=mix(c,mix(vec3(.05,.07,.09),vec3(.10,.12,.12),fract(seed*3.1)),gGl); }
      c*=mix(1.,.65,uWet*(1.-gGl)); diffuseColor.rgb=c;`,
    fRough: 'float roughnessFactor=mix(mix(.92,.6,uWet),.06,gGl);', fEmissive: 'totalEmissiveRadiance+=gEm;', fLights: 'reflectedLight.indirectSpecular*=1.+gGl*(vD.x>1.5?3.2:1.4); reflectedLight.indirectDiffuse*=.55+.45*smoothstep(0.,14.,vL.y);', fLite: 'vec3 vw=normalize(vFogW),rw=reflect(vw,normalize(geometryNormal*mat3(viewMatrix))); float F=.05+.95*pow(1.-max(dot(geometryNormal,geometryViewDir),0.),5.); reflectedLight.indirectSpecular+=gGl*uSkyCol*(F+(vD.x>1.5?.28:.06))*(1.5-.8*clamp(rw.y,0.,1.));',
  });
  const pole = new THREE.CylinderGeometry(.06, .10, 8.6, 6, 1, true).translate(0, 4.3, 0), arm = new THREE.CylinderGeometry(.045, .055, 2.5, 5, 1, true).rotateX(Math.PI / 2 - .10).translate(0, 8.68, 1.2), head = new THREE.BoxGeometry(.32, .1, .8).translate(0, 8.80, 2.35), glow = new THREE.PlaneGeometry(.26, .7).rotateX(Math.PI / 2).translate(0, 8.74, 2.35);
  const em = new THREE.MeshBasicMaterial({ color: 0xffffff }); fx(em, { key: 'lampE', fMap: 'diffuseColor.rgb=mix(vec3(.5),vec3(7.,5.,2.9),smoothstep(.05,.4,uNight));' }); const dark = surf({ color: 0x23282b, roughness: .5, metalness: .6 }); fx(dark, { key: 'pole', lamps: false });
  // tejado a dos aguas con alero
  const rg = new THREE.BufferGeometry(), v = [[-.54, 0, .56], [.54, 0, .56], [.54, 1, 0], [-.54, 1, 0], [-.54, 0, -.56], [.54, 0, -.56]], P = [], N = []; for (const [f, n] of [[[0, 1, 2, 0, 2, 3], [0, .8, .6]], [[5, 4, 3, 5, 3, 2], [0, .8, -.6]], [[1, 5, 2], [1, 0, 0]], [[4, 0, 3], [-1, 0, 0]], [[0, 4, 5, 0, 5, 1], [0, -1, 0]]]) for (const i of f) { P.push(...v[i]); N.push(...n); } rg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); rg.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); rg.setAttribute('uv', new THREE.Float32BufferAttribute(P.length / 3 * 2, 2));
  const roof = surf({ color: 0x8a4a34, roughness: .9 }); fx(roof, { key: 'roof', world: true, lamps: true, vPars: 'varying vec3 vRf;', vMain: '{ vec3 sc=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz)); vRf=vec3(position.x*sc.x,(1.-position.y)*length(vec2(sc.y,sc.z*.5)),normal.y); }', fPars: 'varying vec3 vRf;', fMap: 'float rw=vRf.y*3.2,rc=vRf.x*4.+step(1.,mod(rw,2.))*.5; float tl=mix(1.,.62,smoothstep(.75,1.,fract(rw)))*mix(.82,1.08,vnoise(vec2(floor(rc),floor(rw))*3.7)); diffuseColor.rgb*=(abs(vRf.z)>.5?tl:1.3)*mix(.75,1.15,vnoise(vWP.xz*.35)); diffuseColor.rgb*=mix(1.,.6,uWet);' });
  return { box, mat, roofG: rg, roof, lamp: [[pole, dark], [arm, dark], [head, dark], [glow, em]] };
}
