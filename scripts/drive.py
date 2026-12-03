import bpy, math, os, json
import numpy as np

N    = 624
HERE = os.path.dirname(os.path.abspath(__file__))
CH   = np.load(os.path.join(HERE, "channels.npz"))
J    = json.load(open(os.path.join(HERE, "channels.json")))

CLK, SUB, KICK = CH["clock"], CH["sub"], CH["kick"]
ROLL, CENT     = CH["roll"],  CH["centroid"]
MID, HI        = CH["mids"],  CH["highs"]
SPD, SIL       = CH["speed"], CH["silent"]

DIVES   = J["dives"]
SPINUPS = J["spinups"]

sc    = bpy.context.scene
CTRL  = bpy.data.objects["MAGNETIC_CTRL"]
GEO   = bpy.data.objects["CANYON"]
FERRO = bpy.data.objects["FERRO"]
EYE   = bpy.data.objects["EYE"]
HALO  = bpy.data.objects["HALO"]
MAND  = bpy.data.objects["MANDALA"]
DUST  = bpy.data.objects["DUST"]
SEQ   = bpy.data.objects["SEQ"]

CANYON_W = 30.0                      # half the tiled X span, from build.py
IRIS     = EYE.data.materials[0].node_tree.nodes

def ramp(i, a, b):
    """0 before a, 1 after b, smoothstep between."""
    if i <= a: return 0.0
    if i >= b: return 1.0
    u = (i - a) / (b - a)
    return u * u * (3 - 2 * u)

def upd(scene, dg=None):
    i  = scene.frame_current % N
    t  = float(CLK[i])               # tape clock — exactly periodic
    th = 2.0 * math.pi * t

    # -- controller ----------------------------------------------------
    for k, v in (("clock", t), ("theta", th), ("sub", float(SUB[i])),
                 ("kick", float(KICK[i])), ("roll", float(ROLL[i])),
                 ("centroid", float(CENT[i])), ("speed", float(SPD[i])),
                 ("silent", float(SIL[i]))):
        CTRL[k] = v

    # -- canyon: scrolls with tape time, freezes when the tape stops ----
    GEO.location.x = t * CANYON_W

    # -- ferrofluid ----------------------------------------------------
    tremor = 0.015 * math.sin(th * 8.0)          # loops exactly at t=1
    FERRO.modifiers["Spikes"]["Height"] = 0.02 + 0.38 * SUB[i] + tremor
    FERRO.modifiers["Spikes"]["Punch"]  = KICK[i] ** 3

    # -- eye -----------------------------------------------------------
    IRIS["PUPIL"].outputs[0].default_value = 0.30 - 0.10 * KICK[i]
    IRIS["RIM"].outputs[0].default_value   = 1.0 + 6.0 * KICK[i]
    IRIS["STROMA"].outputs[0].default_value = 1.0 + 2.0 * CENT[i]
    EYE.rotation_euler.z += 0.0035 * math.sin(th * 17.0)   # micro-saccade

    # -- halo / mandala / dust / sequencer ------------------------------
    HALO.rotation_euler.y = th
    HALO.scale = (1.0 + 0.08 * SUB[i],) * 3
    MAND.scale = (ramp(i, 330, 370),) * 3        # draws itself on the drop
    MAND.rotation_euler.z = th * 0.5
    DUST.rotation_euler.z = th
    SEQ.location.z = 0.02 * math.sin(th * 4.0)

    # -- bullet time on the dive ---------------------------------------
    for a, b in DIVES:
        w = ramp(i, a, b) * (1.0 - ramp(i, b, b + 6))
        CTRL["bullettime"] = w

    for a, b in SPINUPS:
        CTRL["kaleido"] = ramp(i, a, b) * (1.0 - ramp(i, b, b + 8))

bpy.app.handlers.frame_change_pre.append(upd)
