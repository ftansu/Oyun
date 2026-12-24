# usage: python bear.py out_dir scale samples pose [pose...]
import bpy,sys,math,json,os
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
out,SC,SPP=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]);POSES=sys.argv[4:]
os.makedirs(out,exist_ok=True)
D=bpy.data
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)];return np.array([x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c])
C=dict(base=lin('80502e'),dark=lin('4b2c18'),light=lin('b07a4a'),muz=lin('dcab74'),belly=lin('a8703c'),paw=lin('55301a'),brow=lin('2e180b'),earin=lin('d79a78'))
def wipe():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,col,rough=.5,coat=0,emit=0,sss=0):
    m=D.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF') or m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough
    b.inputs['Coat Weight'].default_value=coat
    if emit:b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emit
    return m
def ellipsoid(name,c,r,m=None,rot=None,seg=40,cut=None):
    import bmesh
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2,radius=1)
    if cut is not None: # keep verts with dot(v,cut_n)>cut_d
        n,d=cut;bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=Vector(n)*d,plane_no=Vector(n),clear_inner=True)
    me=D.meshes.new(name);M=Matrix.Translation(Vector(c))@((rot or Matrix()).to_4x4())@Matrix.Diagonal((*r,1))
    bm.transform(M);bm.to_mesh(me);bm.free()
    for p in me.polygons:p.use_smooth=True
    o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if m:me.materials.append(m)
    return o
def capsule(parts,a,b,ra,rb,n=9):
    a,b=Vector(a),Vector(b)
    for i in range(n):
        t=i/(n-1);r=ra+(rb-ra)*t;parts.append((a.lerp(b,t),(r,r,r),None))
def tube(name,pts,r,m):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3;cu.use_fill_caps=True
    s=cu.splines.new('NURBS');s.points.add(len(pts)-1);s.use_endpoint_u=True;s.order_u=3
    for p,q in zip(s.points,pts):p.co=(*q,1)
    o=D.objects.new(name,cu);bpy.context.scene.collection.objects.link(o);cu.materials.append(m);return o
def build(pose):
    kind=pose.rstrip('0123456789');f=int(pose[len(kind):] or 0)
    sleep=kind=='sleep';face={'front':'grump','side':'grump','back':'grump','curious':'curious','open':'open','yawn':'yawn','sleep':'closed'}[kind]
    walk=kind in('front','side','back');nf=8 if kind=='side' else 4;ph=f/nf*2*math.pi
    parts=[];bob=abs(math.cos(ph))*.03 if walk else 0
    B=Vector((0,0,-bob));H=Vector((0,0,-bob+(math.sin(2*ph)*.02 if walk else 0)))
    roll=math.sin(ph)*.05 if walk and kind!='side' else 0
    if sleep:
        parts+=[((-.35,0,.5),(.95,.72,.52),None),((-.95,0,.46),(.55,.66,.47),None),((.35,0,.52),(.6,.66,.5),None),((.8,-.05,.42),(.4,.45,.36),None)]
        H=Vector((.05,-.12,-.86))
        parts+=[((-.7,-.6,.2),(.42,.24,.2),None),((-.3,-.74,.11),(.26,.16,.12),None)]
        capsule(parts,(.55,-.5,.22),(1.35,-.62,.12),.2,.14);parts.append(((1.42,-.63,.12),(.22,.17,.12),None))
        capsule(parts,(.6,.4,.22),(1.4,.35,.12),.2,.14)
    else:
        parts+=[(Vector((-.15,0,1.0))+B,(.95,.8,.6),None),(Vector((-.75,0,1.0))+B,(.6,.78,.62),None),(Vector((.42,0,1.08))+B,(.58,.74,.64),None),(Vector((.3,0,1.45))+B,(.42,.42,.3),None),(Vector((.82,0,1.18))+B,(.42,.5,.45),None),(Vector((-1.33,0,1.12))+B,(.13,.13,.12),None),(Vector((.1,0,1.12))+B,(.8,.76,.62),None),(Vector((-.45,0,1.05))+B,(.8,.79,.63),None)]
    legs=[]
    if not sleep:
        for hx,hy,off,back in((.55,.43,0,0),(.55,-.43,math.pi,0),(-.78,.45,math.pi,1),(-.78,-.45,0,1)):
            a=ph+off;fx=hx+(.33*math.cos(a)+.02 if walk else .03);lift=max(0,math.sin(a))*.17 if walk else 0
            hip=Vector((hx,hy*.92,.95-bob));foot=Vector((fx,hy,.17+lift));knee=hip.lerp(foot,.55)+Vector((.06 if not back else -.07,0,0))+Vector(((.12 if not back else .1)*lift/.17,0,0))
            capsule(parts,hip,knee,.33 if back else .29,.235);capsule(parts,knee,foot,.235,.2)
            pit=-lift*1.8;R=Matrix.Rotation(-pit,3,'Y')
            parts.append((foot+Vector((.09,0,-.045)),(.28,.23,.135),R));legs.append((foot,R,hy))
    hd=Vector((1.14,0,1.34))+H
    parts+=[(hd,(.47,.55,.48),None),(hd+Vector((.02,.33,-.15)),(.32,.25,.28),None),(hd+Vector((.02,-.33,-.15)),(.32,.25,.28),None),(hd+Vector((.2,0,.12)),(.3,.4,.26),None)]
    op=face in('open','yawn');mz=hd+Vector((.4,0,-.13+(.05 if op else 0)))
    parts+=[(mz,(.29,.27,.185 if not op else .16),None)]
    if op:parts+=[(hd+Vector((.27,0,-.44 if face=='open' else -.40)),(.25,.23,.1),None)]
    up={'grump':0,'curious':.075,'open':.07,'yawn':.02,'closed':0}[face]
    brows=[]
    for s in(1,-1):
        inn=hd+Vector((.44,s*.12,.27+up-(.03 if face=='grump' else -.015)));outr=hd+Vector((.37,s*.30,.285+up-(.0 if face=='grump' else .035)))
        brows.append((inn,outr));capsule(parts,inn,outr,.035,.025,7)
    ears=[]
    for s in(1,-1):ears.append(hd+Vector((-.12,s*.43,.41)))
    for e in ears:parts.append((e,(.1,.19,.19),None))
    obs=[ellipsoid('p',c,r,rot=R,seg=28) for c,r,R in parts]
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();body=bpy.context.object
    m=body.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=.022
    m=body.modifiers.new('s','SMOOTH');m.factor=.5;m.iterations=20
    dg=bpy.context.evaluated_depsgraph_get();me=D.meshes.new_from_object(body.evaluated_get(dg));D.objects.remove(body)
    body=D.objects.new('body',me);bpy.context.scene.collection.objects.link(body)
    for p in me.polygons:p.use_smooth=True
    skin=mat('skin',C['dark']*.8,.9);me.materials.clear();me.materials.append(skin)
    bvh=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
    def surf(y,z,off=0,x0=3):
        h=bvh.ray_cast(Vector((x0,y,z)),Vector((-1,0,0)));return (h[0]+Vector((off,0,0))) if h[0] else None
    # --- eyes, nose, mouth
    black=mat('blk',(.012,.009,.008),.18,1);white=mat('wht',(.9,.88,.84),.25,1);iris=mat('iris',lin('6b3410'),.3,1);glint=mat('gl',(1,1,1),.5,0,3);lid=mat('lid',C['base']*.8,.8)
    line=mat('line',(.02,.008,.004),.7);red=mat('mouth',lin('6b1d25'),.6);tong=mat('tongue',lin('f0798c'),.4,.4);nail=mat('nail',lin('3a2a22'),.35,.3)
    ER=.098 if face=='grump' else .112;eyes=[]
    for s in(1,-1):
        p=surf(s*.205,hd.z+.12)
        c=p+Vector((-ER*.42,0,0));eyes.append(c);yaw=Matrix.Rotation(s*.2,3,'Z');fw=yaw@Vector((1,0,0))
        if face in('yawn','closed'):
            ellipsoid('lid',c,(ER,ER,ER),lid)
            tube('lash',[c+yaw@Vector((math.sqrt(max(0,1-(u*.95)**2-(.3-.35*u*u+.0)**2*1))*ER*1.03,u*ER*.95,-ER*(.42-.42*u*u))) for u in np.linspace(-1,1,9)],.013,line);continue
        look=Vector((0,-s*.012,-.004))
        ellipsoid('eye',c,(ER,ER,ER),white)
        ir,pu=(.66,.42) if face!='grump' else (.70,.40)
        ellipsoid('ir',c+fw*ER*.58+look,(ER*.5,ER*ir,ER*ir),iris);ellipsoid('pu',c+fw*ER*.72+look,(ER*.43,ER*pu,ER*pu),black)
        ellipsoid('gl',c+fw*ER*1.1+Vector((0,.03,.036)),(.013,.024,.024),glint);ellipsoid('gl2',c+fw*ER*1.1+Vector((0,-.025,-.03)),(.008,.011,.011),glint)
        if face=='grump': # kısık, uykulu göz kapağı
            n=Vector((.12,s*-.14,1)).normalized();ellipsoid('lidu',c,(ER*1.12,)*3,lid,cut=(n,.38))
            ellipsoid('lidd',c,(ER*1.1,)*3,lid,cut=(Vector((.1,0,-1)).normalized(),.72))
    nz=surf(0,mz.z+.1);nose=nz+Vector((.0,0,.015));ellipsoid('nose',nose,(.075,.115,.078),black)
    mouthpts=[]
    if op:
        o=face=='open';mc=Vector((surf(0,mz.z-.13).x-.12,0,mz.z-.2));ellipsoid('cav',mc,(.17,.185 if o else .15,.155 if o else .13),red)
        ellipsoid('ton',mc+Vector((.085,0,-.075)),(.12,.11,.06),tong);mouthpts=[mc]
    else:
        zs=mz.z-.035;L=[]
        def sm(y,z):
            p=surf(y,z,.028 if kind in('side','sleep') else .05);return p
        wide=.17 if face=='curious' else .145
        for s in(1,-1):
            pts=[sm(s*wide*t,zs-.045+(-.045*math.sin(math.pi*min(1,t*1.05))+(.045*t**3 if face!='grump' else -.018*t**3))) for t in np.linspace(0,1,8)]
            tube('mth',[p for p in pts if p],.011,line);mouthpts+=[p for p in pts if p]
        tube('phil',[p for p in[sm(0,zs+.05),sm(0,zs),sm(0,zs-.045)] if p],.0085,line)
    for foot,R,hy in legs:
        for k in(-1.5,-.5,.5,1.5):ellipsoid('nl',foot+R@Vector((.345-abs(k)*.02,k*.085,-.1)),(.05,.022,.025),nail,seg=16)
    # --- fur
    me.calc_loop_triangles();V=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)
    N=np.empty(len(me.vertices)*3);me.vertices.foreach_get('normal',N);N=N.reshape(-1,3)
    T=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('vertices',T);T=T.reshape(-1,3)
    A=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)/2
    rng=np.random.default_rng(7);hdn=np.array(hd);cen=V[T].mean(1);dh=np.linalg.norm((cen-hdn)/[.62,.72,.66],axis=1)
    W=A*np.where(dh<1,3.2,1);n=260000;t=rng.choice(len(T),n,p=W/W.sum());u=rng.random((n,2));fl=u.sum(1)>1;u[fl]=1-u[fl];w=np.c_[1-u.sum(1),u]
    P=(V[T[t]]*w[:,:,None]).sum(1);Nn=(N[T[t]]*w[:,:,None]).sum(1);Nn/=np.linalg.norm(Nn,axis=1)[:,None]+1e-9
    keep=np.ones(n,bool)
    for c in eyes:keep&=np.linalg.norm(P-np.array(c),axis=1)>ER*1.12
    keep&=np.linalg.norm((P-np.array(nose))/[.12,.115,.08],axis=1)>1
    if op:keep&=~((np.linalg.norm((P-np.array(mouthpts[0]))/[.22,.19,.16],axis=1)<1))
    P,Nn=P[keep],Nn[keep];n=len(P)
    dn=np.linalg.norm((P-hdn)/[.62,.70,.62],axis=1);onhead=np.clip((1.12-dn)/.2,0,1)
    dm=np.linalg.norm((P-np.array(mz))/[.33,.30,.23],axis=1);muzz=np.clip((1.18-dm)/.22,0,1)
    if op:muzz=np.maximum(muzz,np.clip((1.25-np.linalg.norm((P-(hdn+[.27,0,-.42]))/[.3,.26,.15],axis=1))/.2,0,1))
    flow=np.tile([-1.,0,-.55],(n,1));leg=np.clip((.62-P[:,2])/.2,0,1) if not sleep else np.zeros(n);flow=flow*(1-leg[:,None])+np.array([-.15,0,-1.])*leg[:,None]
    hf=P-np.array(nose);hf/=np.linalg.norm(hf,axis=1)[:,None]+1e-9;flow=flow*(1-onhead[:,None])+hf*onhead[:,None]
    cl=np.stack([np.sin(P@k*1.0+q) for k,q in((np.array([23,31,17]),0),(np.array([-19,27,29]),2),(np.array([31,-13,21]),4))],1) # tutamlar
    flow=flow+cl*.28+rng.normal(0,.13,(n,3));tg=flow-(flow*Nn).sum(1)[:,None]*Nn;tg/=np.linalg.norm(tg,axis=1)[:,None]+1e-9
    ln=.135*(1-leg*.45);ln=ln*(1-onhead)+.085*onhead;ln=ln*(1-muzz)+.045*muzz
    de=np.min([np.linalg.norm(P-np.array(c),axis=1) for c in eyes],axis=0);ln*=np.clip((de-ER*.95)/.13,.4,1)
    ed=np.min([np.linalg.norm((P-np.array(e))/[.16,.24,.24],axis=1) for e in ears],axis=0);earm=ed<1;ln=np.where(earm,.06,ln)
    ln*=rng.uniform(.65,1.2,n)
    k=5;s=np.linspace(0,1,k);root=P-Nn*.008
    pts=root[:,None]+ln[:,None,None]*(Nn[:,None]*(.5*s-.28*s*s)[None,:,None]+tg[:,None]*(.35*s+.62*s*s)[None,:,None])
    pts[:,:,2]=np.maximum(pts[:,:,2],.004)
    # renk
    r=rng.random(n)[:,None];v=.5+.5*np.sin(P@np.array([9,7,11.])+1.3*np.sin(P@np.array([5,-8,4.])))[:,None]
    col=C['base']*(.72+.5*r)+(C['light']-C['base'])*.35*v
    top=np.clip((P[:,2]-.9)/.7,0,1)[:,None] if not sleep else np.clip((P[:,2]-.4)/.5,0,1)[:,None];col=col*(.78+.34*top)
    bel=np.clip((.55-np.linalg.norm((P-np.array([1.0,0,.85]))/[.5,.75,.8],axis=1))/.3,0,1)[:,None]*(0 if sleep else 1);col=col*(1-bel)+C['belly']*(.8+.5*r)*bel
    pw=np.clip((.34-P[:,2])/.2,0,1)[:,None]*(0 if sleep else 1);col=col*(1-pw)+C['paw']*(.7+.6*r)*pw
    col=col*(1-muzz[:,None])+C['muz']*(.82+.3*r)*muzz[:,None]
    ein=(earm&(Nn[:,0]>.45)&(np.min([np.linalg.norm((P-np.array(e))[:,1:],axis=1) for e in ears],axis=0)<.13))[:,None];col=np.where(ein,C['earin']*(.75+.3*r),np.where(earm[:,None]&~ein,col*.72,col))
    db=np.full(n,9.)
    for a,b in brows:
        a,b=np.array(a),np.array(b);tt=np.clip(((P-a)@(b-a))/((b-a)@(b-a)),0,1);db=np.minimum(db,np.linalg.norm(P-(a+tt[:,None]*(b-a)),axis=1))
    bm=np.clip((.05-db)/.015,0,1)[:,None]*(P[:,0]>hdn[0]+.1)[:,None];col=col*(1-bm)+C['brow']*(.7+.6*r)*bm
    eb=np.clip((ER*1.75-de)/(ER*.5),0,1)[:,None]*(1-bm)*(.3 if face=='grump' else .12);col=col*(1-eb)+C['dark']*eb
    from scipy.spatial import cKDTree
    d,i=cKDTree(P).query(V,k=8);vc=col[i].mean(1)*.62
    at=me.color_attributes.new('col','FLOAT_COLOR','POINT');at.data.foreach_set('color',np.c_[vc,np.ones(len(V))].astype('f4').ravel())
    sn=skin.node_tree;an=sn.nodes.new('ShaderNodeAttribute');an.attribute_name='col';sn.links.new(an.outputs['Color'],sn.nodes.get('Principled BSDF').inputs['Base Color'])
    hc=D.hair_curves.new('fur');hc.add_curves([k]*n);hc.attributes['position'].data.foreach_set('vector',pts.astype('f4').ravel())
    ra=hc.attributes.get('radius') or hc.attributes.new('radius','FLOAT','POINT');rad=np.where(onhead>.5,.004,.0048)[:,None]*np.array([1,1,.85,.6,.15]);ra.data.foreach_set('value',rad.astype('f4').ravel())
    ca=hc.attributes.new('col','FLOAT_COLOR','CURVE');ca.data.foreach_set('color',np.c_[col,np.ones(n)].astype('f4').ravel())
    ho=D.objects.new('fur',hc);bpy.context.scene.collection.objects.link(ho)
    fm=D.materials.new('fur');fm.use_nodes=True;nt=fm.node_tree;b=nt.nodes.get('Principled BSDF');at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='col'
    ci=nt.nodes.new('ShaderNodeHairInfo');mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1
    rp=nt.nodes.new('ShaderNodeMapRange');rp.inputs[3].default_value=.55;rp.inputs[4].default_value=1.45;nt.links.new(ci.outputs['Intercept'],rp.inputs[0])
    cb=nt.nodes.new('ShaderNodeCombineColor');[nt.links.new(rp.outputs[0],cb.inputs[i]) for i in range(3)]
    ci2=[i for i in mx.inputs if i.type=='RGBA'];nt.links.new(at.outputs['Color'],ci2[0]);nt.links.new(cb.outputs[0],ci2[1]);nt.links.new([o for o in mx.outputs if o.type=='RGBA'][0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.55;b.inputs['Specular IOR Level'].default_value=.35;hc.materials.append(fm)
    return kind,eyes
def render(pose):
    wipe();kind,eyes=build(pose);sc=bpy.context.scene;S=.93
    fw,fh,pw,ph=(1.92,1.85,260,250) if kind in('front','open','curious','yawn','back') else (3.10,2.0,360,232) if kind=='side' else (3.5,3.5*170/380,380,170)
    S=.9 if kind=='side' else S
    if kind!='sleep':fw/=S;fh/=S
    ang={'side':0,'back':1,'sleep':0}.get(kind,2);cam=D.cameras.new('c');cam.type='ORTHO';co=D.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
    tilt=.07 if kind!='back' else .0;mid=Vector((.2 if kind=='side' else .17 if kind=='sleep' else 0,0,fh/2-(.05 if kind!='sleep' else .02)+(.03 if kind=='back' else 0)))
    dirv={0:Vector((0,-1,0)),1:Vector((-1,0,0)),2:Vector((1,0,0))}[ang];pos=dirv*8*math.cos(tilt)+Vector((0,0,8*math.sin(tilt)))
    if kind=='side':pos=(Matrix.Rotation(.2,3,'Z')@dirv)*8+Vector((0,0,.5))
    if kind=='sleep':pos=(Matrix.Rotation(.25,3,'Z')@dirv)*8+Vector((0,0,1.2))
    co.location=mid+pos;co.rotation_euler=(-pos).to_track_quat('-Z','Y').to_euler();cam.ortho_scale=max(fw,fh)
    side=(-pos.normalized()).cross(Vector((0,0,1)))
    def area(d,e,size,col):
        l=D.lights.new('l','AREA');l.energy=e;l.size=size;l.color=col;o=D.objects.new('l',l);sc.collection.objects.link(o);o.location=mid+d;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    v=pos.normalized();area(v*4-side*2.6+Vector((0,0,3.2)),330,2.2,(1,.95,.88));area(v*4+side*3.5+Vector((0,0,.4)),90,4,(.85,.92,1));area(-v*3.2+side*2.6+Vector((0,0,3)),420,1.6,(1,.9,.75));area(-v*3.2-side*2.8+Vector((0,0,2.2)),240,1.6,(.8,.9,1))
    w=D.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.8,.85,1,1);bg.inputs[1].default_value=.42
    sc.render.engine='CYCLES';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.render.film_transparent=True;sc.cycles.max_bounces=4
    sc.render.resolution_x=round(pw*SC);sc.render.resolution_y=round(ph*SC);sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard';sc.view_settings.exposure=.15
    sc.render.filepath=os.path.abspath(f'{out}/{pose}.png');bpy.ops.render.render(write_still=True)
    from bpy_extras.object_utils import world_to_camera_view as w2c
    print('EYES',pose,[[round(q.x*pw),round((1-q.y)*ph)] for q in(w2c(sc,co,e) for e in eyes)],flush=True)
for p in POSES:render(p)
