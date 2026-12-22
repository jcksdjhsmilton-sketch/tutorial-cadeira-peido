import bpy, bmesh, math, json, sys, random
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def arg(n, d): return argv[argv.index(n)+1] if n in argv else d
PREVIEW = '--preview' in argv
SHARD, TOTAL = int(arg('--shard',0)), int(arg('--total',1))
TL = json.load(open('build/timeline.json'))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 8 if PREVIEW else 24
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
sc.cycles.max_bounces = 4
sc.cycles.transparent_max_bounces = 12
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = 33 if PREVIEW else 100
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 95
sc.view_settings.view_transform = 'Standard'
WORLD = bpy.data.worlds.new('w'); sc.world = WORLD; WORLD.use_nodes = True

rad = math.radians
def T(p): return Matrix.Translation(Vector(p))
def S(x,y,z): return Matrix.Diagonal((x,y,z,1.0))
def Rx(a): return Matrix.Rotation(a,4,'X')
def Ry(a): return Matrix.Rotation(a,4,'Y')
def Rz(a): return Matrix.Rotation(a,4,'Z')
def I(): return Matrix.Identity(4)
def rgb(h): return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
def clamp(x): return max(0.0, min(1.0, x))
def ease(x): x = clamp(x); return x*x*(3-2*x)

MATS, MESH = {}, {}
def mat(c, emit=0.0, alpha=1.0, rough=0.75):
    k = (c,emit,alpha,rough)
    if k not in MATS:
        m = bpy.data.materials.new('m'); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        col = (*rgb(c),1.0)
        b.inputs['Base Color'].default_value = col
        b.inputs['Roughness'].default_value = rough
        if emit:
            b.inputs['Emission Color'].default_value = col
            b.inputs['Emission Strength'].default_value = emit
        if alpha < 1: b.inputs['Alpha'].default_value = alpha
        MATS[k] = m
    return MATS[k]

def malha(kind, m):
    k = (kind, m.name)
    if k not in MESH:
        bm = bmesh.new()
        if kind[0]=='sph': bmesh.ops.create_uvsphere(bm, u_segments=kind[1], v_segments=max(6,kind[1]*2//3), radius=1)
        elif kind[0]=='cone': bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=1, radius2=kind[1], depth=1)
        else: bmesh.ops.create_cube(bm, size=1)
        me = bpy.data.meshes.new('g'); bm.to_mesh(me); bm.free()
        if kind[0]=='sph':
            for p in me.polygons: p.use_smooth = True
        me.materials.append(m); MESH[k] = me
    return MESH[k]

def obj(data, M):
    o = bpy.data.objects.new('o', data); sc.collection.objects.link(o); o.matrix_world = M; return o
def box(M, p, s, c, rz=0, ry=0, emit=0.0): obj(malha(('cube',), mat(c,emit)), M @ T(p) @ Rz(rz) @ Ry(ry) @ S(*s))
def ball(M, p, r, c, seg=14, emit=0.0, alpha=1.0):
    if not isinstance(r,(tuple,list)): r = (r,r,r)
    obj(malha(('sph',seg), mat(c,emit,alpha)), M @ T(p) @ S(*r))
def cyl(M, p, r, h, c, top=1.0, emit=0.0): obj(malha(('cone',round(top,2)), mat(c,emit)), M @ T(p) @ S(r,r,h))
def seg(M, a, b, r1, r2, c, flat=1.0):
    a, b = Vector(a), Vector(b); v = b-a
    if v.length < 1e-4: return
    q = v.to_track_quat('Z','Y').to_matrix().to_4x4()
    obj(malha(('cone',round(r2/r1,2)), mat(c)), M @ T((a+b)/2) @ q @ S(r1, r1*flat, v.length))

P = {'voce':dict(skin='d99b73',shirt='7b46c4',hair='1a1210',style='curto'),
     'vo':dict(skin='e6b491',shirt='c23b55',hair='d6d6de',style='coque'),
     'tio':dict(skin='b97a55',shirt='2f7d4f',hair='2a1a12',style='careca'),
     'tia':dict(skin='8a5a3c',shirt='e8a41e',hair='241209',style='cacho')}

def pessoa(who, pos, yaw, look=(0,0), hy=0, hp=0, hr=0, brow=0.0, bh=0.0, wide=1.0, pup=1.0, hands=None, stand=False, lift=0.0, lean=0.0, tears=None, juiz=False):
    c = P[who]; skin, shirt, hair = c['skin'], c['shirt'], c['hair']
    if juiz: shirt = '15131c'
    B = T(pos) @ Rz(yaw)
    hz = (0.86 if stand else 0.52) + lift
    for s in (-1,1):
        hip = (s*.11,0,hz)
        if stand: knee, foot = (s*.12,0,hz*.52), (s*.12,-.02,.08)
        else: knee, foot = (s*.13,-.36,hz), (s*.13,-.40,.08+lift*.5)
        seg(B,hip,knee,.085,.07,'2b3350'); seg(B,knee,foot,.07,.055,'2b3350'); ball(B,knee,.072,'2b3350')
        ball(B,(foot[0],foot[1]-.05,foot[2]-.02),(.07,.12,.055),'22202a')
    U = B @ T((0,0,hz)) @ Rx(lean)
    seg(U,(0,0,0),(0,0,.6),.19,.235,shirt,.72)
    ball(U,(0,0,.59),(.265,.17,.1),shirt)
    seg(U,(0,0,.6),(0,0,.76),.07,.065,skin)
    for i,s in enumerate((-1,1)):
        sh = Vector((0,0,hz)) + Rx(lean) @ Vector((s*.25,0,.55))
        if hands: h = Vector(hands[i])
        elif stand: h = Vector((s*.34,-.02,hz+.02))
        else: h = Vector((s*.17,-.37,.82))
        el = (sh+h)/2 + Vector((s*.11,.05,-.07))
        seg(B,sh,el,.068,.056,shirt); ball(B,el,.056,shirt); seg(B,el,h,.052,.04,skin); ball(B,h,(.062,.062,.052),skin)
        for k in (-1,0,1): ball(B,h+Vector((k*.033,-.06,0)),(.018,.035,.018),skin,8)
    H = U @ T((0,0,.9)) @ Rz(hy) @ Rx(hp) @ Ry(hr)
    ball(H,(0,0,0),(.24,.23,.265),skin,24)
    for s in (-1,1):
        ball(H,(s*.25,.01,0),(.048,.078,.11),skin)
        ball(H,(s*.272,-.03,0),(.026,.046,.068),'b5705a')
        e = Vector((s*.095,-.19,.035)); r = .084*wide
        ball(H,e,r,'f6f6ff',20,emit=.08)
        d = Vector((look[0]*.7,-1,look[1]*.7)).normalized()
        ball(H,e+d*(r*.93),.032*pup,'120e16',12)
        box(H,(s*.098,-.19,.035+r+.035+bh),(.11,.03,.022),'2a1a12',ry=s*brow)
        if tears is not None:
            for k in range(3):
                f = (tears*1.6 + k/3) % 1
                ball(H,(s*(.11+f*.08),-.25-f*.05,-.04-f*.3),(.022,.022,.038),'55b8ff',10,emit=.5)
    st = c['style']
    if juiz:
        for k in range(9):
            a = -.3 + k*(math.pi+.6)/8
            for z,rr in ((.2,.19),(.06,.25),(-.09,.27)):
                if z < .1 and (k<1 or k>7): continue
                ball(H,(math.cos(a)*rr,abs(math.sin(a))*.17,z),.085,'eeeae0',10)
    elif st=='careca':
        for s in (-1,1): ball(H,(s*.19,.09,.03),(.08,.11,.09),hair)
        ball(H,(0,.17,.0),(.17,.09,.1),hair)
    else:
        ball(H,(0,.047,.072),(.255,.235,.225),hair,24)
        if st=='coque':
            ball(H,(0,.19,.25),.11,hair)
            for s in (-1,1):
                pts = [(s*.095+math.cos(j*math.pi/5)*.1,-.29,.035+math.sin(j*math.pi/5)*.1) for j in range(11)]
                for j in range(10): seg(H,pts[j],pts[j+1],.008,.008,'3a2a50')
            seg(H,(-.005,-.29,.05),(.005,-.29,.05),.008,.008,'3a2a50')
        if st=='cacho':
            rnd = random.Random(3)
            for k in range(34):
                a, z = rnd.uniform(-.5,math.pi+.5), rnd.uniform(-.05,.27)
                rr = .25*math.sqrt(max(.2,1-(z/.3)**2))
                ball(H,(math.cos(a)*rr,.04+max(-.1,math.sin(a))*rr,z),.075,hair,10)

def cadeira(pos, yaw, c='9a5b2c'):
    B = T(pos) @ Rz(yaw)
    box(B,(0,0,.42),(.46,.46,.07),c)
    for x in (-.19,.19):
        for y in (-.19,.19): cyl(B,(x,y,.2),.028,.4,c)
        cyl(B,(x,.21,.72),.028,.62,c)
    for z in (.74,.88,1.01): box(B,(0,.21,z),(.42,.035,.08),c)

def cachorro(pos, yaw, t=0.0, look=(0,0), hr=0.0):
    B = T(pos) @ Rz(yaw); c, e = 'c98a45', '7a4a22'
    ball(B,(0,.05,.3),(.17,.28,.18),c)
    for x in (-.1,.1):
        for y in (-.13,.22): seg(B,(x,y,.28),(x,y,.03),.05,.045,c); ball(B,(x,y-.02,.035),(.055,.07,.035),'f0d8b0')
    seg(B,(0,.3,.36),(math.sin(t*14)*.12,.45,.55),.04,.015,c)
    H = B @ T((0,-.22,.58)) @ Ry(hr)
    ball(H,(0,0,0),(.17,.16,.155),c,18)
    ball(H,(0,-.15,-.05),(.085,.085,.062),'f0d8b0'); ball(H,(0,-.235,-.03),.03,'1a1210')
    for s in (-1,1):
        ball(H,(s*.18,0,-.02),(.05,.075,.14),e)
        p = Vector((s*.066,-.135,.045)); ball(H,p,.056,'ffffff',emit=.08)
        ball(H,p+Vector((look[0]*.5,-1,look[1]*.5)).normalized()*.052,.022,'120e16')

def comida():
    M = I()
    for x,y in ((0,.33),(-.55,.3),(-.55,-.05),(.55,-.05)):
        cyl(M,(x,y,.772),.15,.018,'f4f4f8'); ball(M,(x-.02,y,.79),(.07,.06,.025),'f5efd8'); ball(M,(x+.05,y-.02,.79),(.045,.045,.022),'6b3018')
    cyl(M,(-.05,-.1,.775),.24,.025,'d8d8e0'); ball(M,(-.05,-.1,.86),(.17,.12,.095),'c8761f')
    for s in (-1,1): seg(M,(-.05+s*.09,-.17,.86),(-.05+s*.2,-.27,.92),.045,.022,'b8621a'); ball(M,(-.05+s*.21,-.28,.93),.025,'f4ecd8')
    cyl(M,(.4,-.25,.81),.11,.09,'3a7bd5',1.35); ball(M,(.4,-.25,.855),(.14,.14,.055),'e9b949')
    cyl(M,(-.45,-.33,.84),.045,.16,'e03a2f'); cyl(M,(-.45,-.33,.94),.02,.05,'f4f4f8')
    for x,y in ((.25,.3),(-.3,.15),(.55,.25)): cyl(M,(x,y,.83),.04,.13,'f0a030',1.2)

def mesa():
    M = I()
    box(M,(0,0,.72),(1.5,1.1,.06),'7a4320'); box(M,(0,0,.755),(1.38,.98,.01),'e8dcc8')
    for x in (-.65,.65):
        for y in (-.45,.45): cyl(M,(x,y,.35),.05,.7,'5c3016')
    comida()

def sala(parede='c8875a', chao='6e4a36', deco=True):
    M = I()
    box(M,(0,0,-.06),(12,12,.1),chao)
    box(M,(0,2.35,2),(10,.1,4.4),parede)
    if deco:
        box(M,(-.95,2.27,1.95),(.8,.05,.95),'f4ead8'); box(M,(-.95,2.24,1.95),(.68,.04,.83),'27406e',emit=.3)
        box(M,(-.95,2.21,1.95),(.04,.03,.83),'f4ead8'); ball(M,(-.78,2.22,2.18),(.09,.02,.09),'fff2c0',emit=1.5)
        for x,z,c in ((.6,2.0,'3a7bd5'),(1.15,1.75,'3aa655')):
            box(M,(x,2.27,z),(.42,.05,.5),'5c3016'); box(M,(x,2.24,z),(.33,.04,.41),c); ball(M,(x,2.21,z+.04),(.08,.02,.09),'d99b73')
        cyl(M,(0,.35,2.9),.012,.7,'222222'); cyl(M,(0,.35,2.48),.26,.2,'e04b3a',.35); ball(M,(0,.35,2.4),.08,'fff0c0',emit=6)

def mundo(c, f):
    bg = WORLD.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*rgb(c),1); bg.inputs[1].default_value = f
def luz(tipo, pos, alvo, e, c='ffffff', size=1.0, ang=60):
    l = bpy.data.lights.new('l', tipo); l.energy = e; l.color = rgb(c)
    if tipo=='AREA': l.size = size
    if tipo=='SPOT': l.spot_size = rad(ang); l.spot_blend = .35; l.shadow_soft_size = .08
    d = Vector(alvo)-Vector(pos)
    obj(l, T(pos) @ d.to_track_quat('-Z','Y').to_matrix().to_4x4())
def quente():
    mundo('9a7a66',.55)
    luz('SUN',(-2,-3,4),(0,0,0),1.5,'fff0dd')
    luz('AREA',(.8,-1.2,2.7),(0,.4,1),45,'ffd9a8',1.4)
def camera(pos, alvo, lens, shake=0.0, t=0.0):
    cd = bpy.data.cameras.new('c'); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    p, a = Vector(pos), Vector(alvo)
    if shake > 0:
        o = Vector((math.sin(t*97),0,math.cos(t*83)))*shake; p += o; a -= o*.5
    sc.camera = obj(cd, T(p) @ (a-p).to_track_quat('-Z','Y').to_matrix().to_4x4())
def texto(body, pos, size, c):
    cu = bpy.data.curves.new('t','FONT'); cu.body = body; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = size; cu.extrude = .008; cu.offset = size*.015
    cu.materials.append(mat(c,.7))
    obj(cu, T(pos) @ Rx(rad(90)))
def nuvem(c, k):
    if k <= 0: return
    rnd = random.Random(7)
    for i in range(16):
        d = Vector((rnd.uniform(-1,1),rnd.uniform(-.15,.7),rnd.uniform(-.3,1))).normalized()
        p = Vector(c) + d*(.08+.45*ease(k*1.4))*rnd.uniform(.5,1) + Vector((0,0,k*.15))
        r = (.05+.11*ease(k*2.5))*rnd.uniform(.6,1.2)*(1-.3*clamp(k-1))
        ball(I(),p,r,'8fe04a',10,emit=.7,alpha=.33)

SEAT = {'voce':((0,.85,0),0), 'tia':((-.64,.85,0),rad(8)), 'vo':((-1.05,.02,0),rad(62)), 'tio':((1.05,.02,0),rad(-62))}
def frente(who):
    y = SEAT[who][1]; return Vector((math.sin(y),-math.cos(y),0))
def cabeca(who): return Vector(SEAT[who][0]) + Vector((0,0,1.42))
def olhar(de, para, hp=0.0):
    a = frente(de); b = cabeca(para)-cabeca(de)
    ang = math.atan2(a.x*b.y-a.y*b.x, a.x*b.x+a.y*b.y)
    return dict(hy=max(-1.0,min(1.0,ang*.8)), look=(max(-.6,min(.6,ang*.4)),0), hp=hp)

def jantar(t, ov={}, sem=(), cad_sem=(), dog=True):
    sala(); mesa()
    for i,(who,(pos,yaw)) in enumerate(SEAT.items()):
        if who not in cad_sem: cadeira((pos[0],pos[1],0),yaw)
        if who in sem: continue
        kw = dict(hp=.04*math.sin(t*2.3+i*2), look=(.25*math.sin(t*1.3+i),0))
        kw.update(ov.get(who,{}))
        pessoa(who,pos,yaw,**kw)
    if dog: cachorro((.9,-.75,0), rad(-25), t, (-.4,.5))

def close(who, dist, lens=55, dz=0.0, lado=0.0):
    h = cabeca(who); f = Matrix.Rotation(lado,4,'Z') @ frente(who)
    camera(h + f*dist + Vector((0,0,.1+dz)), h + Vector((0,0,-.02+dz*.3)), lens)

def larga(u, z=0.0):
    camera((0,-4.7+.35*u,2.85-z), (0,.25,.98), 36)

def cena(sid, t, dur):
    u = t/dur
    if sid=='s01':
        ev = dur*.80; k = (t-ev)/.8
        lift = .3*(1-ease((t-.1)/.8))
        ov = {'voce':dict(lift=lift, brow=.3 if k>0 else 0, wide=1.18 if k>0 else 1, pup=.7 if k>0 else 1, look=(math.sin(t*9)*.5,0) if k>0 else (0,0))}
        if k > 0:
            for w in ('vo','tio','tia'): ov[w] = dict(olhar(w,'voce'), wide=1.2, pup=.75, bh=.04)
        quente(); jantar(t, ov); nuvem((0,1.15,.7), k)
        larga(u)
        if 0 < k < .7: camera((0,-4.65,2.82),(0,.25,.98),36,.035*(1-k),t)
    elif sid=='s02':
        quente(); jantar(t, {'voce':dict(look=(.7*math.sin(t*3.2),.6), hp=-.18, hr=.08*math.sin(t*4), brow=.15, bh=.04, hands=[(-.12,-.36,.82+.03*abs(math.sin(t*11))),(.12,-.36,.82+.03*abs(math.cos(t*11)))]), 'vo':olhar('vo','voce'), 'tio':olhar('tio','voce')})
        nuvem((0,1.3,.8), 1+u*.5)
        camera((0,-1.55+.2*u,1.62),(0,.85,1.3),55)
    elif sid=='s03':
        mundo('b79adf',.9); luz('SUN',(2,-4,3),(0,0,0),1.8)
        pessoa('voce',(0,0,0),0, wide=1.12+.1*ease(u*3), pup=.85, brow=.28)
        camera((0,-1.6+.45*ease(u),1.43),(0,0,1.4),60)
    elif sid=='s04':
        mundo('05040c',1.0)
        box(I(),(0,0,.72),(2.6,2.2,.06),'4a3a50')
        luz('SPOT',(.3,-.5,2.6),(0,0,.75),90,'e8e4ff',ang=42)
        cyl(I(),(0,0,.772),.3,.03,'f4f4f8'); ball(I(),(-.06,.02,.82),(.13,.11,.05),'f5efd8'); ball(I(),(.1,-.05,.82),(.09,.09,.045),'6b3018')
        seg(I(),(.38,-.3,.775),(.4,.12,.775),.016,.016,'c0c4d0')
        for i in (-1,0,1): seg(I(),(.4+i*.026,.12,.775),(.4+i*.028,.22,.775),.007,.005,'c0c4d0')
        camera((0,-1.6+.4*u,2.5-.3*u),(0,0,.76),60)
    elif sid=='s05':
        mundo('5a7ad8',.75); luz('AREA',(1,-1,2),(-1,0,1.4),40,'b8d0ff',1.0)
        sala('24306a',deco=False); cadeira(SEAT['vo'][0],SEAT['vo'][1])
        h = Vector((.1,-.42,1.2+.01*math.sin(t*25)))
        pessoa('vo', *SEAT['vo'], wide=1.1+.25*ease(u), pup=1-.35*ease(u), brow=.22, bh=.035, hands=[(-.17,-.37,.82),tuple(h)])
        B = T(SEAT['vo'][0]) @ Rz(SEAT['vo'][1])
        seg(B,h,h+Vector((0,-.02,.26)),.014,.014,'d8dce8')
        for i in (-1,0,1): seg(B,h+Vector((i*.026,-.02,.26)),h+Vector((i*.03,-.02,.35)),.008,.005,'d8dce8')
        ball(B,h+Vector((0,-.02,.33)),.045,'8a4020')
        close('vo', 1.85-.6*ease(u), 55)
    elif sid=='s06':
        quente()
        ov = {w:dict(hp=-.65, look=(0,.45), wide=1.15) for w in SEAT}
        jantar(t, ov)
        camera((0,-3.7+.3*u,4.5-.2*u),(0,.3,1.05),37)
    elif sid=='s07':
        quente(); b = math.sin(t*9)*.05 if u>.45 else 0
        jantar(t, {'voce':dict(hp=.45, look=(0,-.6), brow=-.15, lift=abs(b), hands=[(-.3,-.1,.55),(.3,-.1,.55)])})
        camera((.75,-1.45,1.85),(0,.85,1.1),52)
    elif sid=='s08':
        passo = min(3,int(u*4)); w = math.sin(t*16)
        quente(); sala()
        pos = (w*.09 if passo!=1 else 0, .85+(w*.07 if passo==1 else 0), 0)
        cadeira(pos, w*.06)
        pessoa('voce', pos, w*(.45 if passo==2 else .08), hr=w*.22 if passo>=2 else 0, brow=-.28, look=(0,-.5), hp=.2, lift=abs(w)*(.07 if passo==3 else .02), hands=[(-.3,-.05,.5),(.3,-.05,.5)] if passo<3 else [(-.45,-.1,1.35+w*.2),(.45,-.1,1.35-w*.2)])
        x = (0,1.4,-1.4,.5)[passo]
        camera((x,-2.0,1.45+.2*(passo==1)),(0,.85,.95),50)
    elif sid=='s09':
        quente(); sala(); cadeira((0,.85,0),0)
        pessoa('voce',(0,.85,0),0, hp=.4 if u<.55 else 0, look=(0,-.6) if u<.55 else (0,0), wide=1.0 if u<.55 else 1.15, brow=.3, pup=.75)
        if u<.55: camera((.3,-1.3+.1*u,.95),(0,.85,.65),55)
        else: camera((0,-.9,1.5),(0,.85,1.38),60)
    elif sid in ('s10','s11'):
        mundo('1a0205',1.0)
        luz('AREA',(0,-1.6,2.2),(0,.4,1.1),38,'ff9a70',1.2); luz('POINT',(0,-.2,1.0),(0,0,1),22,'ffb040')
        sala('4a070c','2a0606',deco=False); box(I(),(0,0,.72),(1.9,1.0,.08),'8a4a18')
        box(I(),(0,0,.35),(1.7,.9,.68),'7a0c14')
        C = (-.12 if sid=='s11' else 0, -.05, .76)
        cadeira(C, 0, 'c98a3c')
        for x,y,h in ((-.62,-.3,.22),(-.48,-.1,.34),(.5,-.1,.3),(.66,-.3,.2)):
            cyl(I(),(x,y,.76+h/2),.035,h,'f0e0b0'); ball(I(),(x,y,.8+h+.008*math.sin(t*20+x*9)),(.024,.024,.055),'ffb020',10,emit=7)
        if sid=='s10':
            box(I(),(0,1.55,2.6),(1.6,.06,.52),'f0c040'); box(I(),(0,1.51,2.6),(1.5,.05,.42),'b00f22')
            texto('JULGAMENTO\nDA CADEIRA',(0,1.47,2.6),.155,'ffffff')
            up = ease(t/.7)
            pessoa('voce',(0,.8,0),0, stand=True, lift=.32, brow=-.3, hands=[(-.55,-.1,1.45+.7*up),(.55,-.1,1.45+.7*up)])
            camera((0,-4.3+.6*u,1.8),(0,.3,1.6),45)
        else:
            cyl(I(),(.4,-.2,.84),.14,.12,'3a7bd5',1.35); ball(I(),(.4,-.2,.9),(.18,.18,.075),'e9b949')
            box(I(),(.4,-.41,.8),(.34,.02,.11),'f4ecd8'); texto('FAROFA',(.4,-.43,.8),.072,'3a1a08')
            camera((.55*(1-ease(u)),-2.35,1.75),(.08+.12*ease(u),-.05,1.02),55)
    elif sid=='s12':
        if u < .56:
            mundo('2a1408',1.0); luz('AREA',(1,-1.5,2.6),(0,.5,1.2),55,'ffe0b0',1.2)
            sala('5a3018',deco=False)
            bat = abs(math.sin(min(1,max(0,(u-.2)/.2))*math.pi*2))
            h = (.22,-.42,1.02+.3*bat)
            pessoa('tio',(0,.55,0),0, juiz=True, brow=-.3, lift=.18, look=(0,-.2), hands=[(-.25,-.4,1.02),h])
            box(I(),(0,0,.5),(1.3,.4,1.0),'6b3a1a'); box(I(),(0,0,1.02),(1.45,.52,.07),'8a5226')
            texto('JUIZ',(0,-.215,.72),.17,'ffd860')
            seg(I(),(h[0],h[1]+.55,h[2]),(h[0]+.04,h[1]+.45,h[2]+.2),.02,.02,'c98a3c')
            seg(I(),(h[0]-.07,h[1]+.45,h[2]+.21),(h[0]+.15,h[1]+.45,h[2]+.21),.065,.065,'a86a2c')
            camera((0,-2.7+.3*u,1.85),(0,.4,1.35),52)
        else:
            mundo('12040a',1.0); luz('SPOT',(.2,-1,2.6),(0,0,.5),110,'fff0d0',ang=38)
            sala('3a0a14',deco=False); box(I(),(0,0,.15),(.7,.7,.3),'6b3a1a')
            cachorro((0,0,.3),0,t,(0,.1),.25*ease((u-.7)/.2))
            camera((0,-2.0+.3*u,1.15),(0,-.1,.75),62)
    elif sid=='s13':
        quente(); sala(); mesa(); cadeira((0,.85,0),0)
        cadeira((-.62,-.05,.76), rad(-20), 'c98a3c')
        pessoa('voce',(.15,.85,0),0, stand=True, brow=.42, tears=t, hy=-.25*(1-ease(u*2)), hr=.06*math.sin(t*12), hands=[(-.62,-.5,1.35+.03*math.sin(t*18)),(.3,-.2,1.05)])
        camera((.15,-2.2+.5*ease(u),1.95),(-.05,.7,1.45),48)
    elif sid=='s14':
        mundo('030306',1.0); box(I(),(0,0,-.06),(10,10,.1),'15121a')
        def lamp(x,y,z):
            luz('SPOT',(x+.25,y-.9,z+1.1),(x,y,z),70,'fff2c8',ang=42)
            seg(I(),(x+.42,y-.5,z-.55),(x+.34,y-.55,z-.1),.025,.02,'909098'); cyl(I(),(x+.33,y-.56,z-.07),.1,.11,'d8b030',.45)
        if u < .58:
            pessoa('voce',(0,0,0),0, stand=True, brow=-.35, wide=1.1, hands=[(-.3,-.2,.9),(.28,-.45,1.45+.04*math.sin(t*10))])
            lamp(0,0,1.75); camera((0,-2.1+.4*u,1.8),(0,0,1.6),55)
        elif u < .86:
            who = 'tio' if u < .72 else 'tia'
            pessoa(who,(0,0,0),0, wide=1.3, pup=.6, brow=.35, look=(.5*math.sin(t*14),0))
            lamp(0,0,1.42); camera((0,-1.55,1.5),(0,0,1.38),58)
        else:
            cachorro((0,0,0),0,t,(.5*math.sin(t*14),0),.2)
            lamp(0,-.2,.58); camera((0,-1.55,.8),(0,-.15,.55),58)
    elif sid=='s15':
        mundo('1a2450',.8); luz('SUN',(-2,-3,4),(0,0,0),.9,'8aa0ff'); luz('AREA',(-1.5,0,2),(0,.5,1),30,'ffd080',.6)
        sala('1c2860','1a1830'); mesa()
        x = 1.35 - 2.3*ease(u); hop = abs(math.sin(t*7))*.09
        pessoa('voce',(x,-.9,0), rad(-40), stand=True, lift=hop, lean=rad(12), look=(.7*math.sin(t*5),0), brow=-.2, hands=[(-.3,-.45,1.0+hop),(.3,-.45,1.0+hop)])
        cadeira((x-.3,-1.28,.55+hop), rad(-40))
        camera((0,-5.0,2.1),(0,-.5,1.1),48)
    elif sid=='s16':
        mundo('101830',.9); luz('AREA',(.6,-1.4,1.6),(0,.5,1),18,'90b0ff',.7)
        sala('141c48','141226',deco=False)
        pessoa('voce',(0,.3,0),0, lift=-.12, wide=1.2+.08*ease(u), pup=.8, brow=.1, look=(.6*(1 if math.sin(t*4)>0 else -1),0))
        box(I(),(0,-.3,.7),(1.7,.5,1.1),'3a2418')
        camera((0,-1.7+.5*u,1.35),(0,.2,1.25),65)
    elif sid=='s17':
        ev = dur*.68; k = (t-ev)/.8
        lift = .38*(1-ease(t/ev))
        ov = {'vo':dict(lift=lift, look=(0,0), wide=1.4 if k>0 else 1, pup=.45 if k>0 else 1, bh=.06 if k>0 else 0, brow=.35 if k>0 else 0)}
        if k > 0:
            for w in ('voce','tio','tia'): ov[w] = dict(olhar(w,'vo'), wide=1.3, pup=.6, bh=.05)
        quente(); jantar(t, ov)
        v = Vector(SEAT['vo'][0]); nuvem(v - frente('vo')*.32 + Vector((0,0,.6)), k)
        h = cabeca('vo'); f = Matrix.Rotation(rad(-12),4,'Z') @ frente('vo')
        sh = .045*(1-clamp(k)) if k>0 else 0
        camera(h+f*3.0+Vector((0,0,.45)), h+Vector((0,0,-.28)), 52 if k<0 else 60, sh, t)
    elif sid=='s18':
        quente(); sala(); mesa()
        v = SEAT['vo'][0]; cadeira(v, SEAT['vo'][1]); pessoa('vo', v, rad(20), hy=rad(35), look=(.5,.45), hp=-.3, wide=1.2, pup=.6, brow=.4)
        ap = .03+.14*abs(math.sin(t*5)) if u>.7 else .16
        pessoa('voce',(-.35,.35,0), rad(-68), stand=True, lift=-.04, lean=rad(14*ease(u*2)), hp=.3, brow=-.3, wide=.95, hands=[(-ap,-.45,1.25),(ap,-.45,1.25)])
        nuvem((v[0]-.32,v[1]+.18,.6), 1.3+u*.3)
        camera((-.55,-3.4+.7*ease(u),1.8),(-.68,.15,1.32),55)
    elif sid=='s19':
        mundo('6a4a90',.8); luz('SUN',(2,-4,3),(0,0,0),1.6)
        ap = .065 + .17*abs(math.cos(math.pi*(u*1.8+.32)))
        pessoa('voce',(0,0,0),0, stand=True, brow=-.18, wide=.9, hp=.08, hands=[(-ap,-.55,1.55),(ap,-.55,1.55)])
        camera((0,-2.3+.25*u,1.82),(0,-.2,1.68),50)
    elif sid=='s20':
        quente(); ov = {}
        for i,w in enumerate(SEAT):
            f = max(0.0, math.sin(t*4.2+i*1.7))
            h = (.17-.14*f,-.37+.07*f,.82+.45*f)
            ov[w] = dict(hands=[(-.17,-.37,.82),h], look=(0,-.3), hp=.12)
        ov['vo']['look'] = (.6,0); ov['vo']['wide'] = 1.25
        jantar(t, ov); larga(u,.15)
    else:
        quente()
        f = ease(u*2.2)
        jantar(t, {'voce':dict(look=(0,0), hp=0, wide=1.05+.15*ease((u-.55)*5), hands=[(-.17,-.37,.82),(.19-.12*f,-.33,.82+.4*f)]), 'vo':dict(olhar('vo','voce'), wide=1.2, brow=-.2)})
        h = Vector((.07,.52,1.22*f+.82*(1-f)))
        seg(I(),h,h+Vector((0,.02,.17)),.012,.012,'d8dce8'); ball(I(),h+Vector((0,.02,.18)),.042,'8a4020')
        nuvem((-1.35,.18,.65), 1.4+u*.3)
        camera((0,-1.85+.45*u,1.68),(0,.85,1.33),55)

def limpar():
    for o in list(sc.collection.objects): bpy.data.objects.remove(o)
    for col in (bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for d in list(col):
            if d.users == 0: col.remove(d)

def render(c, t, path):
    limpar(); cena(c['id'], t, c['dur']); sc.render.filepath = path; bpy.ops.render.render(write_still=True)

import os
if PREVIEW:
    for i,c in enumerate(TL['cenas']):
        render(c, c['dur']*(.9 if c['id'] in ('s01','s17') else .5), os.path.abspath('build/preview/%02d.jpg'%i))
else:
    for n in range(SHARD, TL['quadros'], TOTAL):
        c = next(c for c in TL['cenas'] if c['q0'] <= n < c['q1'])
        render(c, (n-c['q0'])/TL['fps'], os.path.abspath('build/frames/f%05d.jpg'%n))
