import bpy, math, sys, os
import numpy as np

N, FPS = 624, 30
HERE   = os.path.dirname(os.path.abspath(__file__))
argv   = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in argv

SPECT = np.load(os.path.join(HERE, "spectrogram.npy"))     # (128, 624) dB

# ================================================================ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, N - 1
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 32 if PREVIEW else 256
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
sc.render.image_settings.file_format = "PNG"

# ================================================================ palette
PALETTE = [
    (0.00, (0.02, 0.01, 0.04)),   # black
    (0.20, (0.18, 0.05, 0.34)),   # violet
    (0.40, (0.55, 0.10, 0.48)),   # magenta
    (0.60, (0.95, 0.24, 0.32)),   # coral
    (0.78, (1.00, 0.55, 0.12)),   # orange
    (1.00, (1.00, 0.85, 0.55)),   # pale gold
]

def magma_ramp(nt, x, y):
    n = nt.nodes.new("ShaderNodeValToRGB")
    n.location = (x, y)
    cr = n.color_ramp
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = PALETTE[0][0]
    cr.elements[0].color = (*PALETTE[0][1], 1)
    for p, c in PALETTE[1:]:
        e = cr.elements.new(p)
        e.color = (*c, 1)
    return n

def mat(name, base=(0, 0, 0), metal=0.0, rough=0.5, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    return m

# ================================================================ canyon
# Spectrogram tiled twice along X so a rigid scroll wraps perfectly:
# offset = tape_clock * CANYON_W, and clock=1 looks identical to clock=0.
W_ROWS, W_COLS = 128, N * 2
CANYON_W = 30.0
Y_SPAN   = 24.0

S = SPECT.astype(np.float32)
S = (S - S.min()) / max(float(np.ptp(S)), 1e-6)

verts, faces = [], []
for j in range(W_ROWS):
    for i in range(W_COLS):
        u = i / (W_COLS - 1)
        v = j / (W_ROWS - 1)
        col = int(round((u * 2.0 % 1.0) * (N - 1)))       # tile 2x
        row = int(round((1.0 - v) * 127))
        z   = float(S[row, col]) * 6.0
        verts.append(((u - 0.5) * (CANYON_W * 2), (v - 0.5) * Y_SPAN, z))

for j in range(W_ROWS - 1):
    for i in range(W_COLS - 1):
        a = j * W_COLS + i
        faces.append((a, a + 1, a + W_COLS + 1, a + W_COLS))

cme = bpy.data.meshes.new("CANYON")
cme.from_pydata(verts, [], faces)
cme.update()
GEO = bpy.data.objects.new("CANYON", cme)
sc.collection.objects.link(GEO)

# --- canyon shader: obsidian crust, lava cracks, glowing river --------
cm = bpy.data.materials.new("M_CANYON")
cm.use_nodes = True
nt = cm.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL":
        nt.nodes.remove(n)
out = nt.nodes["Material Output"]
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (400, 0)
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

geo = nt.nodes.new("ShaderNodeNewGeometry");     geo.location = (-1000, 0)
sep = nt.nodes.new("ShaderNodeSeparateXYZ");     sep.location = (-820, 0)
nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])

# z → 0..1
zmap = nt.nodes.new("ShaderNodeMapRange");       zmap.location = (-640, 120)
zmap.inputs["From Min"].default_value = 0.0
zmap.inputs["From Max"].default_value = 6.0
nt.links.new(sep.outputs["Z"], zmap.inputs["Value"])

base_ramp = magma_ramp(nt, -440, 240)
nt.links.new(zmap.outputs["Result"], base_ramp.inputs["Fac"])
nt.links.new(base_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# voronoi cracks
vor = nt.nodes.new("ShaderNodeTexVoronoi");      vor.location = (-640, -260)
vor.feature = "DISTANCE_TO_EDGE"
vor.inputs["Scale"].default_value = 22.0
nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])

crack = nt.nodes.new("ShaderNodeMapRange");      crack.location = (-440, -260)
crack.inputs["From Min"].default_value = 0.0
crack.inputs["From Max"].default_value = 0.10
crack.clamp = True
nt.links.new(vor.outputs["Distance"], crack.inputs["Value"])
# invert: 1 at crack centre
inv = nt.nodes.new("ShaderNodeMath");            inv.location = (-250, -260)
inv.operation = "SUBTRACT"
inv.inputs[0].default_value = 1.0
nt.links.new(crack.outputs["Result"], inv.inputs[1])

# cracks only glow low down
low = nt.nodes.new("ShaderNodeMath");            low.location = (-250, -60)
low.operation = "SUBTRACT"
low.inputs[0].default_value = 0.55
nt.links.new(zmap.outputs["Result"], low.inputs[1])
lowc = nt.nodes.new("ShaderNodeMath");           lowc.location = (-80, -60)
lowc.operation = "MULTIPLY"
lowc.use_clamp = True
nt.links.new(low.outputs["Value"], lowc.inputs[0])
nt.links.new(inv.outputs["Value"], lowc.inputs[1])

emit_ramp = magma_ramp(nt, -80, -300)
nt.links.new(zmap.outputs["Result"], emit_ramp.inputs["Fac"])
nt.links.new(emit_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
estr = nt.nodes.new("ShaderNodeMath");           estr.location = (150, -300)
estr.operation = "MULTIPLY"
estr.inputs[1].default_value = 9.0
nt.links.new(lowc.outputs["Value"], estr.inputs[0])
nt.links.new(estr.outputs["Value"], bsdf.inputs["Emission Strength"])

bsdf.inputs["Roughness"].default_value = 0.42
GEO.data.materials.append(cm)

# ================================================================ ferrofluid
def poisson_sphere(n_target, r_ang, seed=7):
    """Dart-throwing Poisson disk on the unit sphere, angular radius r_ang."""
    rng = np.random.default_rng(seed)
    grid, out = {}, []
    cosr = math.cos(r_ang)
    tries = 0
    while len(out) < n_target and tries < n_target * 80:
        tries += 1
        v = rng.normal(size=3)
        v /= np.linalg.norm(v)
        k = tuple(np.floor(v / r_ang).astype(int))
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in grid.get((k[0]+dx, k[1]+dy, k[2]+dz), ()):
                        if float(np.dot(v, q)) > cosr:
                            ok = False; break
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok:
            grid.setdefault(k, []).append(v)
            out.append(v)
    return np.array(out)

SITES = poisson_sphere(4000, 0.055)
print("poisson sites:", len(SITES))

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1.0)
FERRO = bpy.context.object
FERRO.name = "FERRO"

# --- spike emitter points --------------------------------------------
pme = bpy.data.meshes.new("SPIKES")
pme.from_pydata([tuple(p) for p in SITES], [], [])
pme.update()
PSET = bpy.data.objects.new("SPIKES", pme)
sc.collection.objects.link(PSET)

rng = np.random.default_rng(11)
attr = pme.attributes.new("seed", "FLOAT", "POINT")
attr.data.foreach_set("value", rng.random(len(SITES)).astype(np.float32))
pme.update()

# --- geometry nodes: instance cones along the normal ------------------
g = bpy.data.node_groups.new("Spikes", "GeometryNodeTree")
g.interface.new_socket("Geometry", in_out="INPUT",  socket_type="NodeSocketGeometry").identifier = "Geometry"
h = g.interface.new_socket("Height",   in_out="INPUT",  socket_type="NodeSocketFloat");   h.identifier = "Height"
p = g.interface.new_socket("Punch",    in_out="INPUT",  socket_type="NodeSocketFloat");   p.identifier = "Punch"
g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry").identifier = "Geometry"
h.default_value, p.default_value = 0.02, 0.0

n = g.nodes
gin  = n.new("NodeGroupInput");  gin.location  = (-900, 0)
gout = n.new("NodeGroupOutput"); gout.location = (700, 0)

nrm  = n.new("GeometryNodeInputNormal");          nrm.location  = (-700, -180)
cone = n.new("GeometryNodeMeshCone");             cone.location = (-700, 120)
cone.inputs["Radius 1"].default_value = 0.016
cone.inputs["Radius 2"].default_value = 0.0
cone.inputs["Depth"].default_value    = 1.0

align = n.new("ShaderNodeVectorMath");            align.location = (-500, -180)
align.operation = "NORMALIZE"
nt2 = g
nt2.links.new(nrm.outputs["Normal"], align.inputs[0])

eul = n.new("FunctionNodeAlignEulerToVector");    eul.location = (-320, -180)
eul.axis = "Z"
nt2.links.new(align.outputs["Vector"], eul.inputs["Vector"])

seed = n.new("GeometryNodeInputNamedAttribute");  seed.location = (-700, -360)
seed.data_type = "FLOAT"
seed.inputs["Name"].default_value = "seed"

m1 = n.new("ShaderNodeMath"); m1.location = (-500, -360); m1.operation = "MULTIPLY"
m1.inputs[1].default_value = 0.6
nt2.links.new(seed.outputs["Attribute"], m1.inputs[0])

m2 = n.new("ShaderNodeMath"); m2.location = (-340, -360); m2.operation = "ADD"
m2.inputs[1].default_value = 0.4
nt2.links.new(m1.outputs["Value"], m2.inputs[0])

m3 = n.new("ShaderNodeMath"); m3.location = (-180, -300); m3.operation = "MULTIPLY"
nt2.links.new(m2.outputs["Value"], m3.inputs[0])
nt2.links.new(gin.outputs["Height"], m3.inputs[1])

pp = n.new("ShaderNodeMath"); pp.location = (-180, -460); pp.operation = "ADD"
pp.inputs[1].default_value = 1.0
nt2.links.new(gin.outputs["Punch"], pp.inputs[0])

m4 = n.new("ShaderNodeMath"); m4.location = (0, -360); m4.operation = "MULTIPLY"
nt2.links.new(m3.outputs["Value"], m4.inputs[0])
nt2.links.new(pp.outputs["Value"], m4.inputs[1])

inst = n.new("GeometryNodeInstanceOnPoints"); inst.location = (200, 0)
nt2.links.new(gin.outputs["Geometry"], inst.inputs["Points"])
nt2.links.new(cone.outputs["Mesh"],    inst.inputs["Instance"])
nt2.links.new(eul.outputs["Rotation"], inst.inputs["Rotation"])
nt2.links.new(m4.outputs["Value"],     inst.inputs["Scale"])

real = n.new("GeometryNodeRealizeInstances"); real.location = (420, 0)
nt2.links.new(inst.outputs["Instances"], real.inputs["Geometry"])
nt2.links.new(real.outputs["Geometry"], gout.inputs["Geometry"])

mod = FERRO.modifiers.new("Spikes", "NODES")
mod.node_group = g
FERRO.modifiers.new("Subsurf", "SUBSURF").levels = 1

# --- ferrofluid material: iridescent black ----------------------------
fm = bpy.data.materials.new("M_FERRO")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.012, 0.008, 0.020, 1)
fb.inputs["Metallic"].default_value = 1.0
fb.inputs["Roughness"].default_value = 0.18
fb.inputs["Coat Weight"].default_value = 0.6
fb.inputs["Coat Roughness"].default_value = 0.05
FERRO.data.materials.append(fm)

# ================================================================ third eye
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.34)
EYE = bpy.context.object
EYE.name = "EYE"
EYE.parent = FERRO
EYE.location = (0.0, -0.66, 0.44)

con = EYE.constraints.new("TRACK_TO")
con.target = sc.camera if sc.camera else FERRO
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"

em = bpy.data.materials.new("M_IRIS")
em.use_nodes = True
ent = em.node_tree
for nd in list(ent.nodes):
    if nd.type != "OUTPUT_MATERIAL":
        ent.nodes.remove(nd)
eout = ent.nodes["Material Output"]

iris_b = ent.nodes.new("ShaderNodeBsdfPrincipled"); iris_b.location = (300, 160)
mirr_b = ent.nodes.new("ShaderNodeBsdfPrincipled"); mirr_b.location = (300, -160)
mirr_b.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1)
mirr_b.inputs["Metallic"].default_value = 1.0
mirr_b.inputs["Roughness"].default_value = 0.02

mix = ent.nodes.new("ShaderNodeMixShader");         mix.location = (560, 0)
ent.links.new(mix.outputs["Shader"], eout.inputs["Surface"])
ent.links.new(iris_b.outputs["BSDF"], mix.inputs[1])
ent.links.new(mirr_b.outputs["BSDF"], mix.inputs[2])

tc = ent.nodes.new("ShaderNodeTexCoord");           tc.location = (-1100, 0)
sep = ent.nodes.new("ShaderNodeSeparateXYZ");       sep.location = (-900, 0)
ent.links.new(tc.outputs["Object"], sep.inputs["Vector"])

# r = length(xy)
comb = ent.nodes.new("ShaderNodeCombineXYZ");       comb.location = (-720, -60)
ent.links.new(sep.outputs["X"], comb.inputs["X"])
ent.links.new(sep.outputs["Y"], comb.inputs["Y"])
rlen = ent.nodes.new("ShaderNodeVectorMath");       rlen.location = (-560, -60)
rlen.operation = "LENGTH"
ent.links.new(comb.outputs["Vector"], rlen.inputs[0])

# angle = atan2(y, x)
atan = ent.nodes.new("ShaderNodeMath");             atan.location = (-720, 120)
atan.operation = "ARCTAN2"
ent.links.new(sep.outputs["Y"], atan.inputs[0])
ent.links.new(sep.outputs["X"], atan.inputs[1])

# radial fibre coordinates: (angle * k, r * m)
amul = ent.nodes.new("ShaderNodeMath");             amul.location = (-560, 120)
amul.operation = "MULTIPLY"
amul.inputs[1].default_value = 6.0
ent.links.new(atan.outputs["Value"], amul.inputs[0])

rmul = ent.nodes.new("ShaderNodeMath");             rmul.location = (-560, -200)
rmul.operation = "MULTIPLY"
rmul.inputs[1].default_value = 14.0
ent.links.new(rlen.outputs["Value"], rmul.inputs[0])

polar = ent.nodes.new("ShaderNodeCombineXYZ");      polar.location = (-380, 0)
ent.links.new(amul.outputs["Value"], polar.inputs["X"])
ent.links.new(rmul.outputs["Value"], polar.inputs["Y"])

# stroma fibres
noise = ent.nodes.new("ShaderNodeTexNoise");        noise.location = (-200, 120)
noise.inputs["Scale"].default_value = 1.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.65
ent.links.new(polar.outputs["Vector"], noise.inputs["Vector"])

stroma = ent.nodes.new("ShaderNodeMapRange");       stroma.location = (0, 120)
stroma.inputs["From Min"].default_value = 0.25
stroma.inputs["From Max"].default_value = 0.75
stroma.clamp = True
ent.links.new(noise.outputs["Fac"], stroma.inputs["Value"])

iris_ramp = magma_ramp(ent, 180, 320)
ent.links.new(stroma.outputs["Result"], iris_ramp.inputs["Fac"])
ent.links.new(iris_ramp.outputs["Color"], iris_b.inputs["Base Color"])
iris_b.inputs["Roughness"].default_value = 0.28

# limbal ring — darken above r ~ 0.86
limb = ent.nodes.new("ShaderNodeMapRange");         limb.location = (-380, -340)
limb.inputs["From Min"].default_value = 0.80
limb.inputs["From Max"].default_value = 0.95
limb.clamp = True
ent.links.new(rlen.outputs["Value"], limb.inputs["Value"])

# pupillary rim — coral emission just outside the pupil
rim_lo = ent.nodes.new("ShaderNodeMapRange");       rim_lo.location = (-380, -500)
rim_lo.inputs["From Min"].default_value = 0.24
rim_lo.inputs["From Max"].default_value = 0.30
rim_lo.clamp = True
ent.links.new(rlen.outputs["Value"], rim_lo.inputs["Value"])
rim_hi = ent.nodes.new("ShaderNodeMath");           rim_hi.location = (-200, -500)
rim_hi.operation = "SUBTRACT"
rim_hi.inputs[0].default_value = 1.0
ent.links.new(rim_lo.outputs["Result"], rim_hi.inputs[1])

RIMN = ent.nodes.new("ShaderNodeValue");            RIMN.location = (-380, -660)
RIMN.name = "RIM"; RIMN.label = "RIM"
RIMN.outputs[0].default_value = 1.0
rim_amt = ent.nodes.new("ShaderNodeMath");          rim_amt.location = (0, -560)
rim_amt.operation = "MULTIPLY"
ent.links.new(rim_hi.outputs["Value"], rim_amt.inputs[0])
ent.links.new(RIMN.outputs[0], rim_amt.inputs[1])

emcol = magma_ramp(ent, 0, -760)
ent.links.new(rlen.outputs["Value"], emcol.inputs["Fac"])
ent.links.new(emcol.outputs["Color"], iris_b.inputs["Emission Color"])
ent.links.new(rim_amt.outputs["Value"], iris_b.inputs["Emission Strength"])

# pupil mask — drives the mix
PUP = ent.nodes.new("ShaderNodeValue");             PUP.location = (-380, -860)
PUP.name = "PUPIL"; PUP.label = "PUPIL"
PUP.outputs[0].default_value = 0.30
pupil = ent.nodes.new("ShaderNodeMath");            pupil.location = (-180, -860)
pupil.operation = "LESS_THAN"
ent.links.new(rlen.outputs["Value"], pupil.inputs[0])
ent.links.new(PUP.outputs[0], pupil.inputs[1])

mask = ent.nodes.new("ShaderNodeMath");             mask.location = (60, -860)
mask.operation = "MAXIMUM"
ent.links.new(pupil.outputs["Value"], mask.inputs[0])
ent.links.new(limb.outputs["Result"], mask.inputs[1])
ent.links.new(mask.outputs["Value"], mix.inputs[0])

STRO = ent.nodes.new("ShaderNodeValue");            STRO.location = (-380, -980)
STRO.name = "STROMA"; STRO.label = "STROMA"
STRO.outputs[0].default_value = 1.0

EYE.data.materials.append(em)

# ================================================================ halo
bpy.ops.mesh.primitive_torus_add(major_radius=2.4, minor_radius=0.012,
                                 major_segments=256, minor_segments=8)
HALO = bpy.context.object
HALO.name = "HALO"
HALO.rotation_euler.x = math.radians(72)
hm = mat("M_HALO", emit=(1.0, 0.55, 0.12), emit_str=14.0)
HALO.data.materials.append(hm)

# ================================================================ mandala
verts2, faces2 = [], []
RINGS, SPOKES = 6, 12
for k in range(1, RINGS + 1):
    rr = k / RINGS * 1.6
    for s in range(SPOKES):
        a = 2 * math.pi * s / SPOKES
        verts2.append((rr * math.cos(a), rr * math.sin(a), 0))
for k in range(RINGS - 1):
    for s in range(SPOKES):
        a = k * SPOKES + s
        b = k * SPOKES + (s + 1) % SPOKES
        faces2.append((a, b, b + SPOKES, a + SPOKES))
mme = bpy.data.meshes.new("MANDALA")
mme.from_pydata(verts2, [], faces2)
mme.update()
MAND = bpy.data.objects.new("MANDALA", mme)
sc.collection.objects.link(MAND)
MAND.location = (0, 0, 1.35)
mm = mat("M_MANDALA", emit=(0.95, 0.24, 0.32), emit_str=8.0)
MAND.data.materials.append(mm)
MAND.scale = (0, 0, 0)

# ================================================================ dust
rng = np.random.default_rng(3)
N_DUST = 2000
dverts = rng.normal(size=(N_DUST, 3))
dverts /= np.linalg.norm(dverts, axis=1)[:, None]
dverts *= rng.uniform(1.5, 9.0, size=(N_DUST, 1))
dme = bpy.data.meshes.new("DUST")
dme.from_pydata([tuple(v) for v in dverts], [], [])
dme.update()
DUST = bpy.data.objects.new("DUST", dme)
sc.collection.objects.link(DUST)
dm = mat("M_DUST", emit=(1.0, 0.85, 0.55), emit_str=3.0)
DUST.data.materials.append(dm)

# ================================================================ sequencer
# 16 strips, visible only in reflections.
SEQ = bpy.data.objects.new("SEQ", None)
sc.collection.objects.link(SEQ)
for i in range(16):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    s = bpy.context.object
    s.name = f"SEQ_{i:02d}"
    s.scale = (0.05, 0.05, 0.4)
    s.location = (3.2 * math.cos(2 * math.pi * i / 16),
                  3.2 * math.sin(2 * math.pi * i / 16), 0)
    s.parent = SEQ
    s.data.materials.append(mat(f"M_SEQ_{i}", emit=(1.0, 0.35, 0.12), emit_str=6.0))
    s.visible_camera = False          # exists only in reflections
    s.visible_glossy = True

# ================================================================ tape rings
for k, rr in enumerate((2.9, 3.4, 3.9)):
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.006,
                                     major_segments=512, minor_segments=6)
    t = bpy.context.object
    t.name = f"TAPE_{k}"
    t.rotation_euler.x = math.radians(90)
    tm = bpy.data.materials.new(f"M_TAPE_{k}")
    tm.use_nodes = True
    tb = tm.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value = (0.02, 0.01, 0.03, 1)
    tb.inputs["Roughness"].default_value = 0.35
    t.data.materials.append(tm)

# ================================================================ haze
bpy.ops.mesh.primitive_cube_add(size=40)
HAZE = bpy.context.object
HAZE.name = "HAZE"
hzm = bpy.data.materials.new("M_HAZE")
hzm.use_nodes = True
hnt = hzm.node_tree
for nd in list(hnt.nodes):
    if nd.type != "OUTPUT_MATERIAL":
        hnt.nodes.remove(nd)
hout = hnt.nodes["Material Output"]
vol = hnt.nodes.new("ShaderNodeVolumePrincipled"); vol.location = (0, 0)
vol.inputs["Density"].default_value = 0.02
vol.inputs["Color"].default_value = (0.35, 0.10, 0.30, 1)
hnt.links.new(vol.outputs["Volume"], hout.inputs["Volume"])
HAZE.data.materials.append(hzm)

# ================================================================ camera + lights
cam_data = bpy.data.cameras.new("CAM")
cam_data.lens = 42.0
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 2.0
CAM = bpy.data.objects.new("CAM", cam_data)
sc.collection.objects.link(CAM)
CAM.location = (0.0, -3.4, 0.65)
CAM.rotation_euler = (math.radians(84), 0, 0)
sc.camera = CAM

key = bpy.data.lights.new("KEY", "AREA"); key.energy = 600; key.size = 3
KO = bpy.data.objects.new("KEY", key); sc.collection.objects.link(KO)
KO.location = (3, -4, 4)

rim = bpy.data.lights.new("RIM", "AREA"); rim.energy = 400
rim.color = (1.0, 0.35, 0.12); rim.size = 2
RO = bpy.data.objects.new("RIM", rim); sc.collection.objects.link(RO)
RO.location = (-3, 2, 2)

world = bpy.data.worlds.new("W"); sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.002, 0.010, 1)

# ================================================================ controller
CTRL = bpy.data.objects.new("MAGNETIC_CTRL", None)
sc.collection.objects.link(CTRL)
for k in ("clock", "theta", "sub", "kick", "roll", "centroid",
          "speed", "silent", "bullettime", "kaleido"):
    CTRL[k] = 0.0

# ================================================================ compositor
sc.use_nodes = True
cnt = sc.node_tree
cnt.nodes.clear()
rl = cnt.nodes.new("CompositorNodeRLayers")
gl = cnt.nodes.new("CompositorNodeGlare"); gl.glare_type = "FOG_GLOW"
gl.threshold = 0.9; gl.size = 7
cmp = cnt.nodes.new("CompositorNodeComposite")
cnt.links.new(rl.outputs["Image"], gl.inputs["Image"])
cnt.links.new(gl.outputs["Image"], cmp.inputs["Image"])

# ================================================================ save
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "scene.blend"))
print("built. sites:", len(SITES), "| canyon verts:", len(verts))
