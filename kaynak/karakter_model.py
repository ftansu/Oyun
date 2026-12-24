# Deniz, Limon ve fenerli el: python kar.py cikti olcek ornek poz...
import bpy,sys,math,os,json,bmesh
import numpy as np
from mathutils import Vector as V,Matrix
out,SC,SPP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]);os.makedirs(out,exist_ok=True)
D=bpy.data;pi=math.pi
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)];return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)
def link(o):bpy.context.scene.collection.objects.link(o);return o
def mat(n,col,rough=.6,coat=0,sheen=0,bump=0,bs=60,sss=0,emit=0,metal=0,var=0):
    m=D.materials.new(n);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];I=b.inputs
    I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=rough;I['Coat Weight'].default_value=coat;I['Sheen Weight'].default_value=sheen;I['Metallic'].default_value=metal
    if sheen:I['Sheen Tint'].default_value=(*[min(1,c*1.3+.25) for c in col],1)
    if sss:I['Subsurface Weight'].default_value=sss;I['Subsurface Radius'].default_value=(.1,.04,.02);I['Subsurface Scale'].default_value=.6
    if emit:I['Emission Color'].default_value=(*col,1);I['Emission Strength'].default_value=emit
    if bump or var:
        t=nt.nodes.new('ShaderNodeTexCoord');n1=nt.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=bs;n1.inputs['Detail'].default_value=3;nt.links.new(t.outputs['Object'],n1.inputs['Vector'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.02;nt.links.new(n1.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],I['Normal'])
        if var:
            r=nt.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.65;r.color_ramp.elements[0].color=(*[c*(1-var) for c in col],1);r.color_ramp.elements[1].color=(*[min(1,c*(1+var)) for c in col],1);nt.links.new(n1.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],I['Base Color'])
    return m
def ell(c,r,m=None,R=None,seg=32,cut=None):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2,radius=1)
    if cut:bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=V(cut[0])*cut[1],plane_no=V(cut[0]),clear_inner=True)
    if not hasattr(r,'__len__'):r=(r,r,r)
    bm.transform(Matrix.Translation(V(c))@(R.to_4x4() if R else Matrix())@Matrix.Diagonal((*r,1)));me=D.meshes.new('e');bm.to_mesh(me);bm.free()
    for p in me.polygons:p.use_smooth=True
    if m:me.materials.append(m)
    return link(D.objects.new('e',me))
def tube(pts,rs,m,res=6):
    cu=D.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.bevel_resolution=res;cu.use_fill_caps=True;s=cu.splines.new('POLY');s.points.add(len(pts)-1)
    if not hasattr(rs,'__len__'):rs=[rs]*len(pts)
    for p,q,r in zip(s.points,pts,rs):p.co=(*q,1);p.radius=r
    s.use_smooth=True;cu.materials.append(m);return link(D.objects.new('t',cu))
def bez(a,b,c,n=12):
    a,b,c=V(a),V(b),V(c);return [a*(1-t)**2+b*2*t*(1-t)+c*t*t for t in np.linspace(0,1,n)]
def limb(a,k,b,r0,r1,n=14):
    P=bez(a,V(k)*2-(V(a)+V(b))/2,b,n);return [(p,r0+(r1-r0)*i/(n-1)) for i,p in enumerate(P)]
def blob(parts,m,vox=.02,sm=8):
    obs=[ell(*p[:2],R=p[2] if len(p)>2 else None,seg=24) for p in parts];bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1:bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active;q=o.modifiers.new('r','REMESH');q.mode='VOXEL';q.voxel_size=vox;q=o.modifiers.new('s','SMOOTH');q.factor=.5;q.iterations=sm
    me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o)
    for p in me.polygons:p.use_smooth=True
    me.materials.clear();me.materials.append(m);return link(D.objects.new('b',me))
def strands(pts,rad,col,rough=.4,tip=(.75,1.25)):
    n,k,_=pts.shape;hc=D.hair_curves.new('h');hc.add_curves([k]*n);hc.attributes['position'].data.foreach_set('vector',pts.astype('f4').ravel())
    ra=hc.attributes.get('radius') or hc.attributes.new('radius','FLOAT','POINT');ra.data.foreach_set('value',np.broadcast_to(rad,(n,k)).astype('f4').ravel())
    ca=hc.attributes.new('col','FLOAT_COLOR','CURVE');ca.data.foreach_set('color',np.c_[col,np.ones(n)].astype('f4').ravel())
    m=D.materials.new('h');m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name='col';ci=nt.nodes.new('ShaderNodeHairInfo')
    mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[3].default_value,mr.inputs[4].default_value=tip;nt.links.new(ci.outputs['Intercept'],mr.inputs[0]);vm=nt.nodes.new('ShaderNodeVectorMath');vm.operation='SCALE'
    nt.links.new(a.outputs['Color'],vm.inputs[0]);nt.links.new(mr.outputs[0],vm.inputs['Scale']);nt.links.new(vm.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.4
    hc.materials.append(m);return link(D.objects.new('h',hc))
def surfpts(ob,n,rng):
    me=ob.data;me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);N=np.empty(len(me.vertices)*3);me.vertices.foreach_get('normal',N);N=N.reshape(-1,3)
    T=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('vertices',T);T=T.reshape(-1,3);A=np.linalg.norm(np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]),axis=1)
    t=rng.choice(len(T),n,p=A/A.sum());u=rng.random((n,2));f=u.sum(1)>1;u[f]=1-u[f];w=np.c_[1-u.sum(1),u];return (v[T[t]]*w[:,:,None]).sum(1),(N[T[t]]*w[:,:,None]).sum(1)
unit=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-9)
def flashlight(c,d,s,on=True):
    d=V(d).normalized();c=V(c);y=mat('fl',lin('f6b81e'),.3,.6);dk=mat('fd',lin('8a5a08'),.5);gl=mat('fg',(1,.95,.75),.2,0,emit=2.5 if on else 0)
    tube([c-d*.22*s,c+d*.2*s],.055*s,y);tube([c+d*.2*s,c+d*.26*s,c+d*.32*s],[.055*s,.085*s,.09*s],y);tube([c+d*.315*s,c+d*.33*s],.075*s,gl)
    for k in(-.14,-.1,.14):tube([c+d*k*s,c+d*(k+.015)*s],.06*s,dk)
def deniz(pose):
    kind=pose.rstrip('0123456789');f=int(pose[len(kind):] or 0);rng=np.random.default_rng(5)
    skin=mat('skin',lin('f4c6a2'),.5,sss=.12);pink=mat('pink',lin('ff69ab'),.85,sheen=.5,bump=.35,bs=45);pd=mat('pd',lin('e04a90'),.85,sheen=.4,bump=.5,bs=70);jean=mat('jean',lin('3f66b4'),.85,bump=.4,bs=90,var=.18);jc=mat('jc',lin('7fa0dc'),.85,bump=.3,bs=90)
    wh=mat('wh',lin('f7f4f0'),.45,.2);sole=mat('sole',lin('ff8fc4'),.5);bowm=mat('bow',lin('ffd21f'),.5,.2,sheen=.3)
    crouch=kind in('crouch','hurt');run=kind=='run';walk=kind=='side' and f<8;ph=f/8*2*pi if(run or walk) else 0;s=math.sin(ph)
    bob=abs(math.cos(ph))*.07 if run else abs(math.cos(ph))*.035 if walk else 0;dz=(-.62 if crouch else 0)+bob;lean=.10 if run else .03 if walk else 0
    J=[]
    for sd in(1,-1):
        a=ph+(0 if sd>0 else pi)
        hip=V((0,sd*.17,.98+dz))
        if crouch:ft=V((.12,sd*.34,.1));kn=V((.34,sd*.44,.50))
        elif run or walk:
            A=.42 if run else .33;c=math.cos(a);sw=math.sin(a);ft=V((A*sw-.03,sd*.17,.10+(max(0,-c)*(.34 if run else .13))));kn=(hip+ft)/2+V((.10+max(0,-c)*.16,0,.03))
        else:ft=V((0,sd*.18,.10));kn=(hip+ft)/2+V((.02,0,0))
        L=limb(hip,kn,ft+V((-.02,0,.1)),.165,.115);blob([(p,r) for p,r in L]+[((0,sd*.1,1.0+dz),(.2,.2,.17))],jean,.018,5)
        e,e2=L[-1][0],L[-3][0];tube([e+(e2-e)*.0,e+(e2-e)*.55],.13,jc)
        pit=0
        if run or walk:pit=max(0,-math.cos(a))*(.9 if run else .5)*(1 if math.sin(a)<.2 else .1)-max(0,math.sin(a))*.25
        R=Matrix.Rotation(pit,3,'Y');blob([(ft+R@V((.07,0,0)),(.19,.115,.09),R),(ft+R@V((-.04,0,.05)),(.11,.105,.10),R)],wh,.014,4);ell(ft+R@V((.06,0,-.055)),(.2,.125,.045),sole,R)
        tube([ft+R@V((.13,-.07,.065)),ft+R@V((.14,0,.095)),ft+R@V((.13,.07,.065))],.012,sole)
    up=lambda x,y,z:V((x+lean*(z-1.0),y,z+dz))
    blob([(up(0,0,1.45),(.27,.36,.36)),(up(0,0,1.18),(.29,.40,.24)),(up(0,0,1.66),(.21,.33,.16))],pink,.02,10)
    ell(up(0,0,1.03),(.275,.385,.075),pd)
    blob([(up(-.17,0,1.70),(.17,.30,.12)),(up(-.20,.13,1.62),(.12,.16,.14)),(up(-.20,-.13,1.62),(.12,.16,.14)),(up(-.22,0,1.55),(.10,.15,.13)),(up(.04,.22,1.74),(.13,.09,.07)),(up(.04,-.22,1.74),(.13,.09,.07))],pd,.018,8)
    for q in(1,-1):tube(bez(up(.215,q*.07,1.66),up(.275,q*.09,1.5),up(.265,q*.08,1.36)),.012,wh)
    # kollar: el hedefi
    H={1:up(.03,.58,1.02),-1:up(.03,-.58,1.02)};E={1:up(-.08,.52,1.33),-1:up(-.08,-.52,1.33)};lamp=None
    if run or walk:
        k=.34 if run else .27
        for q in(1,-1):w=-q*s;H[q]=up(.06+k*w+(.08 if run else 0),q*.50,1.15 if run else 1.06)+V((0,0,.12*max(0,w)));E[q]=up(-.14+k*.5*w,q*.52,1.34)
    if kind=='raise':H[-1]=up(-.02,-.66,2.18);E[-1]=up(-.02,-.62,1.82)
    if kind=='chop':H[-1]=up(.38,-.56,1.56);E[-1]=up(.1,-.6,1.45)
    if kind=='beam':H[-1]=up(.25,-.66,1.93);E[-1]=up(.05,-.62,1.68)
    if kind=='shield':
        for q in(1,-1):H[q]=up(.03,q*.50,2.36);E[q]=up(.0,q*.60,1.96)
    if kind=='shrug':
        for q in(1,-1):H[q]=up(.12,q*.76,1.60);E[q]=up(-.02,q*.60,1.36)
    if crouch:H[1]=up(.02,.66,1.98);E[1]=up(0,.60,1.66);H[-1]=up(.15,-.72,1.62);E[-1]=up(0,-.60,1.50)
    hand={}
    for q in(1,-1):
        L=limb(up(0,q*.31,1.63),E[q],H[q],.125,.10);blob([(p,r) for p,r in L[:-1]],pink,.016,5);d=(L[-1][0]-L[-2][0]).normalized();tube([L[-2][0]-d*.02,L[-2][0]+d*.05],.108,pd)
        h=H[q]+d*.06;blob([(h,(.085,.075,.085)),(h+d*.05,(.075,.065,.07)),(h+V((.05,-q*.05,.02)),(.04,.035,.05))],skin,.012,4);hand['l' if q>0 else 'r']=h
    if kind in('stand','crouch') or kind=='side':flashlight(hand['r']+V((.05,0,.0)),(1,-.1 if kind!='side' else 0,-.25 if kind!='crouch' else .1),1.25)
    # baş
    hc=up(.02,0,2.03);r=np.array([.335,.345,.345]);tube([up(0,0,1.7),up(.01,0,1.85)],.11,skin)
    blob([(hc,tuple(r)),(hc+V((.09,.14,-.13)),(.2,.17,.17)),(hc+V((.09,-.14,-.13)),(.2,.17,.17)),(hc+V((.14,0,-.2)),(.17,.16,.12))],skin,.02,8)
    for q in(1,-1):ell(hc+V((-.01,q*.345,-.05)),(.055,.035,.075),skin)
    ew=mat('ew',(.93,.92,.9),.2,1);br=mat('br',lin('5a3216'),.3,1);bk=mat('bk',(.01,.007,.005),.2,1);gl=mat('gl',(1,1,1),.5,emit=3);ln=mat('ln',lin('3a1e10'),.7);bl=mat('bl',lin('f79a92'),.8);lip=mat('lip',lin('b8443f'),.6)
    for q in(1,-1):
        c=hc+V((.275,q*.135,-.015));R=Matrix.Rotation(q*.42,3,'Z');ell(c,(.045,.062,.078),ew,R);ell(c+R@V((.02,-.0,-.004)),(.034,.046,.058),br,R);ell(c+R@V((.031,0,-.004)),(.028,.030,.038),bk,R);ell(c+R@V((.058,.014,.022)),(.006,.014,.016),gl,R)
        tube([c+R@V((.022,-.060,.062)),c+R@V((.045,-.02,.084)),c+R@V((.040,.03,.082)),c+R@V((.018,.066,.05))],.0095,ln);tube([c+R@V((.03,-.05,.155)),c+R@V((.043,0,.163)),c+R@V((.02,.055,.135))],.011,ln)
        ell(hc+V((.265,q*.205,-.135)),(.012,.05,.032),bl,Matrix.Rotation(q*.75,3,'Z'))
    ell(hc+V((.345,0,-.075)),(.035,.036,.032),skin)
    tube([hc+V((.292,.078,-.148)),hc+V((.309,.04,-.172)),hc+V((.314,0,-.18)),hc+V((.309,-.04,-.172)),hc+V((.292,-.078,-.148))],.0095,lip)
    # saç
    C0=np.array(lin('5b3219'));Cl=np.array(lin('96582c'));hcn=np.array(hc);n=60000;d=unit(rng.normal(0,1,(n,3)))
    line=.60-.75*np.abs(d[:,1])**1.5;hairy=(d[:,0]<np.where(d[:,2]>.25,.80-.2*np.abs(d[:,1]),.12-.0*d[:,2]))&(d[:,2]>-.62-.2*d[:,0]);d=d[hairy];n=len(d);sg=np.where(d[:,1]>=0,1.,-1.)
    tie=unit(np.stack([np.full(n,-.12),sg*.97,np.full(n,.06)],1));k=9;t=np.linspace(0,1,k)[None,:,None];fr=(d[:,0]>.30)&(d[:,2]>.30)&(np.abs(d[:,1])<.55)&(rng.random(n)<.85)
    tgt=np.where(fr[:,None],unit(np.stack([np.full(n,.90),d[:,1]*1.25+sg*.05,np.full(n,.33)+rng.normal(0,.03,n)],1)),tie)
    p=unit(d[:,None]*(1-t)+tgt[:,None]*t);lift=(1.035+.055*np.sin(pi*np.clip(t,0,1))+rng.uniform(0,.03,n)[:,None,None]);P=hcn+p*(r*1.0)*lift
    part=np.abs(d[:,1])<.02;keep=~(part&(d[:,0]<.3)&(d[:,2]>-.3));P=P[keep];m=len(P);w=rng.random(m)[:,None];cl=.5+.5*np.sin(d[keep]@np.array([13,21,9.]))[:,None]
    strands(P,np.array([1,1,1,1,1,1,1,.9,.5])*.0048,(C0*(.75+.45*w)+(Cl-C0)*.55*cl*w))
    ell(hc,tuple(r*1.012),mat('cap',lin('4e2b16'),.7),cut=((-.88,0,.47),-.42))
    sway=(s*.14 if(run or walk) else 0);back=-.16 if(run or walk) else -.02
    for q in(1,-1):
        B=hcn+np.array([-.05,q*.36,.02]);m=9000;an=rng.random(m)*2*pi;rr=np.sqrt(rng.random(m));k=12;t=np.linspace(0,1,k);L=.56
        cen=np.stack([-.03*t+back*t*t+0*t,q*(.13*np.sin(pi*t*.75))+sway*t*t,.06*np.sin(pi*t)-L*t**1.25],1);prof=.035+.105*np.sin(pi*np.clip(t*.92+.02,0,1))**.8;prof[-1]=.012
        ln_=rng.uniform(.86,1.04,m)[:,None];ca,sa=np.cos(an)*rr,np.sin(an)*rr;tw=.5*t
        P=B+cen[None]*np.stack([np.ones_like(ln_*t),np.ones_like(ln_*t),ln_*np.ones_like(t)],2)+np.stack([prof*(ca[:,None]*np.cos(tw)-sa[:,None]*np.sin(tw)),prof*(sa[:,None]*np.cos(tw)+ca[:,None]*np.sin(tw)),0*ln_*t],2)
        w=rng.random(m)[:,None];cl=.5+.5*np.sin(an*4)[:,None];strands(P,np.array([1]*9+[.9,.7,.35])*.0052,C0*(.75+.45*w)+(Cl-C0)*.6*cl*w)
        b=V(B)+V((-.03,q*.085,.04))
        for e in(1,-1):R=Matrix.Rotation(e*.35,3,'X');blob([(b+V((-.06,e*.06,.02)),(.045,.06,.045),R),(b+V((-.075,e*.12,.045)),(.055,.075,.085),R),(b+V((-.075,e*.165,.06)),(.05,.05,.105),R)],bowm,.011,3)
        ell(b+V((-.095,0,.015)),(.05,.045,.052),bowm)
    return hand
def feather(a,d,nrm,L,W,m):
    d=V(d).normalized();y=V(nrm).normalized();x=y.cross(d);R=Matrix((d,x,y)).transposed();return ell(V(a)+d*L/2,(L/2,W/2,W*.13),m,R,seg=20)
def limon(pose):
    back=pose.startswith('lback');w=int(pose[-1]);rng=np.random.default_rng(3);ye=mat('y',lin('ffd61c'),.6);wg=mat('wg',lin('f4bd10'),.55,sheen=.2);we=mat('we',lin('d79200'),.55);wl=mat('wl',lin('ffe05a'),.55)
    hd=V((.80,0,.655)) if not back else V((.75,0,.73));bc=V((.58,0,.43)) if not back else V((.55,0,.47));tilt=-.5 if not back else -.75
    R=Matrix.Rotation(tilt,3,'Y');body=blob([(bc,(.27,.19,.195),R),(bc+V((.08,0,.07)),(.18,.17,.17)),((bc+hd)/2,(.17,.165,.17)),(hd,(.185,.185,.18)),(bc+R@V((-.2,0,-.01)),(.14,.11,.10),R)],mat('skin',lin('c99a10'),.8),.012,8)
    beak=mat('beak',lin('f5953a'),.35,.4);blob([(hd+V((.185,0,-.02)),(.05,.045,.05)),(hd+V((.205,0,-.06)),(.035,.036,.05)),(hd+V((.195,0,-.10)),(.018,.02,.03))],beak,.007,3);ell(hd+V((.175,0,.03)),(.03,.05,.025),mat('cere',lin('d99ab0'),.5))
    bk=mat('bk',(.008,.006,.006),.12,1);gl=mat('gl',(1,1,1),.5,emit=3);wt=mat('wt',(.95,.93,.88),.4);vi=mat('vi',lin('8d78f2'),.6);dot=mat('dot',lin('2a2420'),.6);ft=mat('ft',lin('ee94a4'),.5)
    eyes=[]
    for q in(1,-1):
        c=hd+V((.105,q*.128,.025));eyes.append(c);R2=Matrix.Rotation(q*.95,3,'Z');ell(c,(.045,.052,.055),wt,R2);ell(c+R2@V((.018,0,0)),(.036,.043,.046),bk,R2);ell(c+R2@V((.05,q*-.008,.017)),(.006,.013,.014),gl,R2);ell(c+R2@V((.049,.012,-.016)),(.004,.006,.006),gl,R2)
        ell(hd+V((.10,q*.125,-.095)),(.04,.025,.032),vi,Matrix.Rotation(q*.8,3,'Z'))
        for a in(.35,.75):ell(hd+V((.135*math.cos(a),q*.14*math.sin(a),-.128)),(.013,.013,.015),dot)
    tl=bc+Matrix.Rotation(tilt,3,'Y')@V((-.24,0,0));td=V((-.82,0,-.52)) if not back else V((-.55,0,-.85))
    for j,(o,L,m) in enumerate([(0,.42,we),(.03,.36,wg),(-.03,.36,wg),(.055,.28,wl),(-.055,.28,wl)]):feather(tl+V((0,o*.6,.012*(2-j/2))),td+V((0,o*2.2,0)),(-.45,0,.9),L,.085,m)
    # kanatlar
    for q in(1,-1):
        sh=bc+V((.10,q*.15,.10))
        if not back and w==0: # kapalı kanat
            for row,(nf,L,W,m) in enumerate([(5,.36,.085,we),(5,.26,.085,wg),(5,.17,.08,wl)]):
                for i in range(nf):
                    u=i/(nf-1);a=sh+V((-.02-.05*u*(1-row*.2),q*(.025+.012*row),.045-.15*u));feather(a,V((-.86,q*.05,-.42-.12*u)),(.0,q,.12),L*(1-.25*u),W,m)
        else:
            lift={0:-.45,1:.35,2:1.0}[w] if back else .8
            for row,(nf,L,W,m) in enumerate([(9,.36,.105,we),(8,.25,.10,wg),(6,.15,.09,wl)]):
                for i in range(nf):
                    u=i/(nf-1);sp=V((0,q*math.cos(lift),math.sin(lift)));a=sh+sp*(.02+.30*u)+V((0,0,.012*row));dr=(V((-1,0,-.1))*(1-u*.85)+sp*(.12+1.0*u));nn=dr.cross(V((0,q,0))+sp*.2) if False else V((0,-q*math.sin(lift),math.cos(lift)));feather(a+nn*.012*row,dr,nn,L*(.62+.3*u)*(.93 if back else .86),W*.95,m)
    if not back:
        for q in(1,-1):
            b=bc+V((.02,q*.07,-.17));tube([b,b+V((.0,0,-.10))],.016,ft)
            for o in(-.03,0,.03):tube([b+V((0,0,-.10)),b+V((.055,o,-.115))],.012,ft)
    # yumuşak tüyler
    n=75000;P,N=surfpts(body,n,rng);N=unit(N);E=np.min([np.linalg.norm(P-np.array(e),axis=1) for e in eyes],0);bp=np.linalg.norm((P-np.array(hd+V((.2,0,-.03))))/[.06,.06,.075],axis=1);k_=(E>.052)&(bp>1);P,N=P[k_],N[k_];n=len(P)
    ck=np.min([np.linalg.norm((P-np.array(hd+V((.10,q*.125,-.095))))/[.05,.04,.04],axis=1) for q in(1,-1)],0);P,N=P[ck>.8],N[ck>.8];n=len(P)
    dh=np.linalg.norm(P-np.array(hd),axis=1);oh=np.clip((.24-dh)/.05,0,1)[:,None];fl=np.array([-.85,0,-.5])*(1-oh)+unit(P-np.array(hd+V((.2,0,-.02))))*oh+rng.normal(0,.16,(n,3))+.25*np.sin(P@np.array([[40,25,10],[22,-35,28],[12,30,-40.]]).T)
    tg=unit(fl-(fl*N).sum(1)[:,None]*N);L=(.055*(1-oh[:,0])+.036*oh[:,0])*rng.uniform(.7,1.2,n);s=np.linspace(0,1,4)
    pts=(P-N*.004)[:,None]+L[:,None,None]*(N[:,None]*(.5*s-.25*s*s)[None,:,None]+tg[:,None]*(.4*s+.55*s*s)[None,:,None]);r=rng.random(n)[:,None];z=np.clip((P[:,2]-.3)/.5,0,1)[:,None]
    col=np.array(lin('f7c411'))*(1-z)+np.array(lin('ffe740'))*z;col=col*(1-oh)+np.array(lin('fff05e'))*oh;strands(pts,np.array([1,1,.8,.3])*.0034,col*(.82+.28*r),.6,(.8,1.15))
    return {}
def el():
    pink=mat('pink',lin('ff69ab'),.85,sheen=.5,bump=.6,bs=14);pd=mat('pd',lin('e04a90'),.85,sheen=.4,bump=.7,bs=22);skin=mat('skin',lin('f4c6a2'),.5,sss=.12);y=mat('y',lin('f8bb1c'),.25,.8);dk=mat('dk',lin('8a5a08'),.45);nl=mat('nl',lin('ffd9cc'),.3,.6)
    tube([V((0,0,z)) for z in(-.6,1.0,2.3,3.55)],.235,y);tube([V((0,0,z)) for z in(3.5,3.72,4.0,4.24)],[.235,.27,.385,.40],y);tube([V((0,0,4.2)),V((0,0,4.29))],.42,dk);tube([V((0,0,4.27)),V((0,0,4.30))],.35,mat('cam',lin('fff6dc'),.15,1))
    for k in range(5):tube([V((0,0,2.72+k*.13)),V((0,0,2.77+k*.13))],.25,dk)
    ell((0,-.235,2.52),(.08,.05,.11),mat('sw',lin('d8433a'),.35,.6))
    blob([((.12,.18,1.62),(.36,.32,.52)),((.05,.12,1.15),(.30,.28,.4)),((.02,.05,.75),(.27,.25,.4))],skin,.035,8)
    for i in range(4):
        z=1.98-i*.235;R=.36;P=[V((math.cos(a)*R,-math.sin(a)*R*.98,z+.05*math.sin((a-pi)*1.2))) for a in np.linspace(.75*pi-pi*0+pi*.55,pi*.68,12)];blob([(p,.135-.022*j/11) for j,p in enumerate(P)],skin,.03,4)
    T=bez((.36,-.02,1.35),(.44,-.36,1.72),(.14,-.37,2.08));blob([(p,.15-.03*j/11) for j,p in enumerate(T)],skin,.03,5);ell(T[-1]+V((-.02,-.09,.02)),(.075,.05,.10),nl,Matrix.Rotation(.45,3,'Y'))
    tube([V((0,.05,z)) for z in np.linspace(-1.9,1.0,16)],[.62-.012*i+.02*math.sin(i*1.9) for i in range(16)],pink,10)
    for k in range(26):
        a=k/26*2*pi;tube([V((math.cos(a)*.44,.05+math.sin(a)*.40,.78)),V((math.cos(a)*.44,.05+math.sin(a)*.40,1.25))],.058,pd,3)
    tube([V((0,.05,.76)),V((0,.05,1.24))],.43,pd,10)
    return {}
def rbox(c,sz,bev,m,R=None):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.transform(Matrix.Diagonal((*sz,1)));bmesh.ops.bevel(bm,geom=bm.edges[:]+bm.verts[:],offset=bev,segments=5,profile=.5,affect='EDGES')
    bm.transform(Matrix.Translation(V(c))@(R.to_4x4() if R else Matrix()));me=D.meshes.new('k');bm.to_mesh(me);bm.free()
    for p in me.polygons:p.use_smooth=True
    me.materials.append(m);return link(D.objects.new('k',me))
def mantar(col,nota):
    H=.62 if nota else .42;rz=.62 if nota else .46;cz=H-.02;cap=mat('cap',lin(col),.32,.5,sss=.1,var=.10,bs=3);cr=mat('cr',lin('fff3dc'),.6,sss=.15);gi=mat('gi',lin('f3d9b0'),.7);wt=mat('wt',(.95,.94,.9),.45,.2)
    blob([((0,0,.10),(.42,.42,.16)),((0,0,.3),(.30,.30,.3)),((0,0,H),(.36,.36,.2))],cr,.025,8)
    ell((0,0,cz),(1,1,rz),cap,cut=((0,0,1),-.10),seg=64);ell((0,0,cz-.03),(.97,.97,.13),gi,seg=48)
    def q(a,e,k=1.0):return V((math.cos(a)*math.cos(e)*k,math.sin(a)*math.cos(e)*k,cz+math.sin(e)*rz*k))
    def spot(a,e,w):
        p=q(a,e);n=V((p.x,p.y,(p.z-cz)/rz**2)).normalized();ell(p,(w,w,.03),wt,n.to_track_quat('Z','Y').to_matrix())
    f=-pi/2
    if nota:
        for a,e,w in[(f-1.02,.32,.13),(f+1.02,.32,.13),(f-.75,.95,.10),(f+.8,.98,.11),(f-1.5,.5,.12),(f+1.5,.5,.12)]:spot(a,e,w)
        S=lambda x,z:q(f+x,z,1.012) # yüzeyde nota işareti
        p=S(-.17,.16);n=V((p.x,p.y,(p.z-cz)/rz**2)).normalized();ell(p,(.17,.125,.045),wt,n.to_track_quat('Z','Y').to_matrix())
        tube([S(-.02,t) for t in np.linspace(.20,.80,9)],.055,wt);tube([S(-.02+.40*t,.80-.30*t*t-.04*t) for t in np.linspace(0,1,9)],[.075-.035*t for t in np.linspace(0,1,9)],wt)
    else:
        for a,e,w in[(f-.05,.42,.17),(f-.75,.30,.13),(f+.72,.26,.14),(f-.5,.95,.13),(f+.55,.92,.14),(f-1.35,.42,.12),(f+1.35,.45,.12),(f+.33,.04,.09),(f-.38,.03,.09)]:spot(a,e,w)
    return {}
def kayit(f,el_):
    bd=mat('bd',lin('22b8b0'),.3,.6);bd2=mat('bd2',lin('fff1d6'),.4,.3);dk=mat('dk',lin('24303a'),.25,.8);wt=mat('wt',(.95,.94,.9),.35,.3);rd=mat('rd',lin('f0372f'),.25,.7,emit=.6);ye=mat('ye',lin('ffc928'),.35,.4);pk=mat('pk',lin('ff69ab'),.4,.3);gr=mat('gr',lin('9fb0b8'),.35,.2,metal=.6)
    rbox((0,0,0),(1.9,.5,1.25),.16,bd);rbox((0,-.225,.13),(1.56,.1,.72),.05,bd2);rbox((0,-.27,.13),(1.36,.06,.52),.028,dk)
    for sx in(-1,1):
        c=V((sx*.34,-.31,.13));tube([c+V((0,.03,0)),c+V((0,-.03,0))],.19,wt,8);tube([c+V((0,-.02,0)),c+V((0,-.045,0))],.075,dk,8)
        for k in range(3):
            a=k/3*2*pi+f*2*pi/9;d=V((math.cos(a),0,math.sin(a)));tube([c+d*.06+V((0,-.045,0)),c+d*.165+V((0,-.045,0))],.028,dk)
    tube([V((-.34,-.30,-.085)),V((0,-.305,-.10)),V((.34,-.30,-.085))],.018,ye)
    ell((-.62,-.25,-.44),(.115,.07,.115),rd)
    for k in range(3):rbox((-.28+k*.26,-.25,-.44),(.2,.09,.13),.035,[ye,wt,pk][k])
    for i in range(3):
        for j in range(2):ell((.52+i*.11,-.25,-.39-j*.11),(.034,.02,.034),dk)
    tube([V((-.55,.05,.58)),V((-.52,.05,.86)),V((-.36,.05,.93)),V((.36,.05,.93)),V((.52,.05,.86)),V((.55,.05,.58))],.055,ye)
    tube([V((-.78,-.02,.55)),V((-.80,-.04,.85))],.065,dk);ell((-.81,-.05,1.0),(.17,.17,.19),gr,seg=16);tube([V((-.955,-.05,.96)),V((-.81,-.21,.96)),V((-.665,-.05,.96)),V((-.81,.11,.96)),V((-.955,-.05,.96))],.022,ye)
    if el_:
        skin=mat('skin',lin('f4c6a2'),.5,sss=.12);pink=mat('pink',lin('ff69ab'),.85,sheen=.5,bump=.6,bs=14);pd=mat('pd',lin('e04a90'),.85,sheen=.4,bump=.7,bs=22)
        for i in range(4):
            z=.36-i*.21;P=bez((1.0,.25,z-.05),(1.13,-.36,z),(.70,-.33,z+.03));blob([(p,.115-.02*j/11) for j,p in enumerate(P)],skin,.025,4)
        blob([((1.0,.28,.0),(.22,.24,.44)),((1.0,.3,-.45),(.22,.24,.35))],skin,.03,8)
        P=[V((1.0+.14*t,.3,-.78-1.1*t)) for t in np.linspace(0,1,10)];blob([(p,.36+.012*i) for i,p in enumerate(P)],pink,.035,8);tube([V((.99,.3,-.66)),V((1.02,.3,-.92))],.345,pd,8)
    return {}
def render(pose):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    kind=pose.rstrip('0123456789')
    if kind=='el':h=el();fw,fh,pw,ph,mid,v=2.2,5.9,220,590,V((0,0,1.55)),V((0,-1,.0));k=2.2
    elif kind in('mantar','zip'):
        i=int(pose[-1]);h=mantar((['ff5660','ffb52e','4fdc74','4aaeff','c268ff'] if kind=='mantar' else ['ee3c58','9258ee'])[i],kind=='mantar')
        fw,fh,pw,ph=(2.12,1.36,200,128) if kind=='mantar' else (2.12,.98,260,120);mid,v=V((0,0,.60 if kind=='mantar' else .42)),V((0,-1,.16));k=1.0
    elif kind in('kayit','tel'):h=kayit(int(pose[-1]),kind=='tel');fw,fh,pw,ph=(2.2,2.0,220,200) if kind=='kayit' else (2.6,2.8,260,280);mid,v=(V((0,0,.27)),V((.12,-1,.22))) if kind=='kayit' else (V((.18,0,-.18)),V((0,-1,.18)));k=1.1
    elif kind in('limon','lback'):
        h=limon(pose);fw,fh,pw,ph=(1.2,1.0,120,100) if kind=='limon' else (1.3,1.3/1.2,120,100);k=.62
        mid,v=(V((.56,0,.49)),V((.42,-1,.12))) if kind=='limon' else (V((.5,0,.46)),V((-1,-.12,.18)))
    else:
        h=deniz(pose);k=1.35;v=V((-1,0,.10));fw,fh,pw,ph=1.8,2.8,180,280
        if kind=='stand':fw,pw=1.6,160
        if kind in('crouch','hurt'):fh,ph=2.2,220
        if kind=='side':fw,pw=2.0,200;v=V((.30,-1,.06))
        mid=V((0,0,fh/2-.04))
        if kind=='swim':fw,fh,pw,ph=1.9,1.14,160,96;mid=V((0,0,1.36+.57))
    v.normalize();cam=D.cameras.new('c');cam.type='ORTHO';co=link(D.objects.new('c',cam));sc.camera=co;cam.ortho_scale=max(fw,fh);co.location=mid+v*12;co.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.clip_end=60
    side=(-v).cross(V((0,0,1))).normalized()
    def area(d,e,size,col):
        l=D.lights.new('l','AREA');l.energy=e*k*k;l.size=size*k;l.color=col;o=link(D.objects.new('l',l));d=d*k;o.location=mid+d;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    Z=V((0,0,1));area(v*4-side*2.6+Z*3.2,300,2.2,(1,.95,.88));area(v*4+side*3.5+Z*.4,95,4,(.85,.92,1));area(-v*3.2+side*2.6+Z*3,330,1.6,(1,.9,.75));area(-v*3.2-side*2.8+Z*2.2,200,1.6,(.8,.9,1))
    w=D.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.85,.88,1,1);bg.inputs[1].default_value=.45
    sc.render.engine='CYCLES';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.render.film_transparent=True;sc.cycles.max_bounces=4;sc.render.resolution_x=round(pw*SC);sc.render.resolution_y=round(ph*SC);sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard';sc.render.filepath=os.path.abspath(f'{out}/{pose}.png');bpy.ops.render.render(write_still=True)
    from bpy_extras.object_utils import world_to_camera_view as w2c
    bpy.context.view_layer.update();print('HAND',json.dumps([pose,{a:[round(q.x*pw),round((1-q.y)*ph)] for a,q in((a,w2c(sc,co,b)) for a,b in h.items())}]),flush=True)
for p in sys.argv[4:]:render(p)
