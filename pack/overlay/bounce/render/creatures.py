"""Bug creatures for the cooties story (2026-11-19): chunky Roblox-style bugs built from bevelled parts.

Styles (all face +y at yaw 0, base at z = 0, kid-sized so `scale` sets the size the same way turkeys do):
  beetle      a kid turned into a beetle: green shell, big cartoon eyes      ("beetle:#ef4444" adds a cap in that colour)
  ladybug     red shell with black dots                                       ("ladybug:sash" adds the mayor's sash)
  firefly     dark body, glowing yellow tail, flapping wings (fly it with "z")
  cootie      the small cootie bug that spreads it (green, big eyes); scale 0.3-0.5 for swarms
  queen       the Cootie Queen: crowned, angry face, purple-spotted, big wings; use scale 3.5-4.5
  dog         a friendly brown dog with floppy ears and a red collar (scale 0.8)
  cat seagull chicken rooster duck sheep goat cow donkey horse rabbit turtle   everyday animals (2026-12-02), "cat:#hex" sets the colour
  gatekeeper  the maze's stone giant ("gatekeeper[:reach|:wide][:red]"); use scale 3.5-4.5

Wing pivots are empties named "bugwing_L/R"; sets.prop() keyframes their flap along the prop's path.
Used through the turkey/creature system: plan beat "turkeys": [{"id": "q", "style": "queen", "scale": 4, ...}].
"""
import math

import proplib

STYLES = ("beetle", "ladybug", "firefly", "cootie", "queen", "dog", "gatekeeper",
          "cat", "seagull", "chicken", "rooster", "duck", "sheep", "goat", "cow", "donkey", "horse", "rabbit", "turtle")


def _eyes(k, x0, y, z, r=0.32, angry=False):
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y, z), "#ffffff", scale=(1, 0.55, 1.15), rough=0.3)
        k.sphere(r * 0.48, (sx * x0 * 0.92, y + r * 0.42, z - r * 0.15), "#111111", scale=(1, 0.5, 1), rough=0.2)
        k.sphere(r * 0.14, (sx * x0 * 0.86, y + r * 0.62, z), "#ffffff", rough=0.2)           # catch-light
        if angry:
            k.box((r * 2.2, 0.18, 0.2), (sx * x0, y + 0.05, z + r * 1.25), "#111111", rot=(0, sx * 22, 0), bevel=0.05)


def _legs(k, color, n=3, half_w=1.1, ys=(0.9, 0.0, -0.9), z=0.75, thick=0.22, reach=0.9):
    for sx in (-1, 1):
        for y in ys[:n]:
            k.box((reach, thick, thick), (sx * (half_w + reach / 2 - 0.1), y, z), color, rot=(0, sx * -20, 0), bevel=0.06)
            k.box((thick, thick, z + 0.1), (sx * (half_w + reach - 0.15), y, (z + 0.1) / 2), color, bevel=0.06)


def _antennae(k, x0, y, z, color, tip, length=1.1):
    for sx in (-1, 1):
        k.box((0.1, 0.1, length), (sx * x0, y + 0.25, z + length / 2), color, rot=(-25, sx * 20, 0), bevel=0.03)
        k.sphere(0.16, (sx * (x0 + 0.2), y + 0.55, z + length * 0.95), tip)


def _wings(k, x0, y, z, L, W, color="#dff6ff", emit=0.35, tilt=20):
    """Two wing pivots (bugwing_L / bugwing_R) at the back; each holds a translucent-looking pane + a vein."""
    import bpy
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * x0, y, z)
        piv["side"] = sx
        w = k.sphere(1.0, (0, 0, 0), color, scale=(L / 2, W / 2, 0.05), emit=emit, rough=0.2)   # oval wing
        v = k.box((L * 0.85, 0.08, 0.07), (0, 0, 0), "#7dd3fc", bevel=0.02)                     # vein
        for o in (w, v):
            o.parent = piv
            o.location = (sx * L / 2, -W * 0.3, 0.0 if o is w else 0.05)
            o.rotation_euler = (0, 0, math.radians(sx * -tilt))


def beetle(k, cap=None, shell="#2fa84f", dots=None):
    dark = "#14532d" if not dots else "#111111"
    k.box((2.3, 3.0, 0.6), (0, -0.1, 0.75), "#1f2937", bevel=0.2)                          # belly
    k.sphere(1.45, (0, -0.25, 1.35), shell, scale=(0.95, 1.2, 0.62), rough=0.25)           # shell
    k.box((0.09, 3.2, 0.12), (0, -0.25, 2.25), dark, rot=(0, 0, 0), bevel=0.02)             # wing-case split
    if dots:
        for (x, y) in ((-0.7, 0.4), (0.7, 0.4), (-0.85, -0.7), (0.85, -0.7), (-0.4, -1.5), (0.4, -1.5), (0, 0.9)):
            k.sphere(0.28, (x, y - 0.25, 2.0 - 0.15 * abs(x)), "#111111", scale=(1, 1, 0.45), rough=0.3)
    k.box((1.5, 1.2, 1.15), (0, 1.7, 1.3), "#1f2937", bevel=0.3)                            # head
    _eyes(k, 0.42, 2.25, 1.55, r=0.3)
    k.box((0.5, 0.1, 0.12), (0, 2.32, 0.95), "#111111", bevel=0.03)                         # mouth
    _antennae(k, 0.35, 1.9, 1.85, "#111111", "#111111")
    _legs(k, "#111111", half_w=1.0, ys=(0.8, -0.1, -1.0), z=0.7)
    if cap:                                                                                 # the kid's cap
        k.box((1.3, 1.2, 0.45), (0, 1.65, 2.05), cap, bevel=0.15)
        k.box((1.2, 0.8, 0.12), (0, 2.4, 1.86), cap, bevel=0.04)


def ladybug(k, sash=False):
    beetle(k, shell="#e11d2e", dots=True)
    if sash:
        k.box((0.35, 0.12, 2.6), (0, 0.5, 1.75), "#facc15", rot=(55, 0, 90), bevel=0.04)


def firefly(k):
    k.box((1.3, 1.4, 1.1), (0, 0.4, 1.5), "#3f2a1d", bevel=0.3)                             # thorax
    k.box((1.15, 1.8, 1.0), (0, -1.1, 1.35), "#fde047", emit=3.0, bevel=0.35)               # glowing tail
    k.box((1.1, 1.0, 1.0), (0, 1.5, 1.6), "#1f2937", bevel=0.3)                             # head
    k.box((1.25, 0.5, 0.25), (0, 1.3, 2.15), "#ef4444", bevel=0.08)                         # red head shield
    _eyes(k, 0.32, 2.0, 1.65, r=0.26)
    _antennae(k, 0.25, 1.6, 2.0, "#111111", "#111111", length=1.0)
    _legs(k, "#111111", half_w=0.6, ys=(0.7, 0.2, -0.3), z=0.85, thick=0.16, reach=0.6)
    _wings(k, 0.35, 0.2, 2.1, 2.3, 1.3)


def cootie(k):
    k.sphere(1.0, (0, -0.1, 1.15), "#5fd13f", scale=(1.0, 1.2, 0.85), rough=0.4)            # round body
    for (x, y, z) in ((-0.55, -0.6, 1.7), (0.6, -0.2, 1.8), (0.0, -1.1, 1.3), (0.7, -0.9, 1.1)):
        k.sphere(0.22, (x, y, z), "#3c9a2a", scale=(1, 1, 0.5), rough=0.4)
    k.sphere(0.75, (0, 1.05, 1.4), "#7ee05a", rough=0.4)                                     # head
    _eyes(k, 0.3, 1.62, 1.55, r=0.3)
    k.box((0.45, 0.1, 0.1), (0, 1.78, 1.05), "#14532d", bevel=0.03)
    _antennae(k, 0.3, 1.05, 2.0, "#14532d", "#a3e635", length=0.9)
    _legs(k, "#14532d", half_w=0.85, ys=(0.6, -0.1, -0.8), z=0.6, thick=0.17, reach=0.7)


def queen(k):
    body, spot, dark = "#4fbf35", "#7c3aed", "#14532d"
    k.sphere(1.3, (0, -1.4, 1.5), body, scale=(1.0, 1.35, 0.8), rough=0.35)                 # abdomen
    k.box((2.1, 1.6, 1.6), (0, 0.4, 1.7), body, bevel=0.4)                                   # thorax
    for (x, y, z) in ((-0.7, -1.2, 2.3), (0.75, -1.8, 2.1), (0.1, -2.5, 1.8), (-0.9, -2.2, 1.3), (0.9, -0.7, 2.2)):
        k.sphere(0.3, (x, y, z), spot, scale=(1, 1, 0.5), rough=0.3)
    k.box((2.0, 1.7, 1.7), (0, 1.75, 2.35), "#5fd13f", bevel=0.45)                           # big head
    _eyes(k, 0.48, 2.6, 2.55, r=0.38, angry=True)
    k.box((1.0, 0.12, 0.2), (0, 2.66, 1.85), "#111111", bevel=0.04)                          # frown
    for sx in (-1, 1):                                                                       # mandibles
        k.box((0.25, 0.8, 0.25), (sx * 0.45, 2.75, 1.55), dark, rot=(0, 0, sx * 25), bevel=0.08)
    gold = "#facc15"
    k.box((1.5, 1.2, 0.3), (0, 1.75, 3.35), gold, bevel=0.08)                                # crown band
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        k.cyl(0.22, 0.6, (x, 1.75 + (0.35 if i == 1 else 0.0), 3.75), gold, r2=0.02, sides=4, bevel=0.0)
        k.sphere(0.1, (x, 2.3, 3.4), ("#ef4444", "#3b82f6", "#ef4444")[i])
    _antennae(k, 0.55, 1.75, 3.3, dark, "#a3e635", length=1.3)
    _legs(k, dark, half_w=1.0, ys=(0.9, 0.0, -0.9), z=1.0, thick=0.3, reach=1.2)
    _wings(k, 0.6, -0.2, 2.6, 3.2, 1.8, color="#e9d5ff", emit=0.4, tilt=25)


def dog(k, coat="#c58a50"):
    k.box((1.3, 2.6, 1.2), (0, 0, 1.55), coat, bevel=0.3)                                  # body
    k.box((1.15, 1.1, 1.05), (0, 1.55, 2.35), coat, bevel=0.3)                             # head
    k.box((0.7, 0.7, 0.5), (0, 2.25, 2.15), "#e8c79c", bevel=0.18)                         # snout
    k.sphere(0.16, (0, 2.62, 2.3), "#111111", rough=0.3)                                   # nose
    k.box((0.4, 0.04, 0.12), (0, 2.6, 1.98), "#7f1d1d", bevel=0.03)                        # mouth
    k.box((0.3, 0.15, 0.32), (0, 2.5, 1.8), "#f472b6", bevel=0.08)                         # tongue
    for sx in (-1, 1):
        k.sphere(0.13, (sx * 0.3, 2.1, 2.6), "#111111", rough=0.2)                         # eyes
        k.sphere(0.04, (sx * 0.27, 2.21, 2.65), "#ffffff", rough=0.2)
        k.box((0.3, 0.45, 0.7), (sx * 0.62, 1.4, 2.5), "#7c4a24", rot=(0, sx * -15, 0), bevel=0.1)   # floppy ears
        for y in (0.9, -0.9):
            k.box((0.38, 0.38, 1.0), (sx * 0.4, y, 0.5), coat, bevel=0.1)                  # legs
            k.box((0.42, 0.5, 0.18), (sx * 0.4, y + 0.08, 0.09), "#e8c79c", bevel=0.06)    # paws
    k.box((0.22, 0.9, 0.22), (0, -1.6, 2.2), coat, rot=(-40, 0, 0), bevel=0.08)            # tail
    k.box((1.2, 0.2, 0.25), (0, 1.0, 2.0), "#ef4444", bevel=0.06)                          # collar


def gatekeeper(k, pose="down", red=False):
    """The maze's Gatekeeper (2026-11-20): a hunched stone giant, mossy, heavy brow, glowing eyes (cyan, or red when
    it hunts), a big nose (it sniffs) and arms so long the fists hang by its ankles. Kid-sized like the other
    creatures: about 7.3 tall at scale 1, so scale 3.5-4.5 makes it 26-33 studs (the maze walls are 36).
    pose: "down" (arms hanging), "reach" (both arms straight forward, hands open), "wide" (arms out to the sides,
    wall to wall). Build variants and swap them with show/hide to change pose or eye colour."""
    import bpy
    st, st2, moss = "#a2a6aa", "#b3b6b8", "#4f9a3f"
    eye = "#ff2a2a" if red else "#5ef2ff"
    dark = eye                                                         # cracks glow with the eyes (reads at night)
    for sx in (-1, 1):                                                                    # legs + feet
        k.box((1.2, 1.3, 2.4), (sx * 0.8, -0.1, 1.3), st, rough=0.9, bevel=0.12)
        k.box((1.5, 1.9, 0.6), (sx * 0.8, 0.15, 0.3), st2, rough=0.9, bevel=0.12)
        k.box((0.7, 0.12, 0.07), (sx * 0.8, 0.56, 1.6), dark, emit=2.5, rough=0.9, bevel=0.0)       # knee crack
    k.box((2.9, 1.5, 0.9), (0, -0.1, 2.9), st2, rough=0.9, bevel=0.15)                   # hips
    k.box((3.8, 2.1, 2.9), (0, 0.1, 4.7), st, rot=(10, 0, 0), rough=0.9, bevel=0.2)       # hunched torso
    k.box((1.6, 0.12, 0.08), (0.6, 1.2, 4.2), dark, rot=(10, 0, 20), emit=2.5, rough=0.9, bevel=0.0)    # cracks
    k.box((0.08, 0.12, 1.0), (-0.9, 1.2, 5.2), dark, rot=(10, 12, 0), emit=2.5, rough=0.9, bevel=0.0)
    for sx in (-1, 1):                                                                    # mossy shoulders
        k.box((1.5, 1.9, 0.5), (sx * 1.6, 0.0, 6.25), moss, rough=0.95, bevel=0.15)
    k.box((2.2, 2.0, 1.8), (0, 0.75, 6.8), st2, rough=0.9, bevel=0.2)                     # head
    k.box((2.4, 0.7, 0.55), (0, 1.75, 7.35), st, rough=0.9, bevel=0.12)                   # heavy brow
    for sx in (-1, 1):
        k.box((0.6, 0.12, 0.3), (sx * 0.5, 1.78, 6.95), eye, emit=9.0, rough=0.4, bevel=0.03)   # glowing eyes
    k.box((0.55, 0.7, 0.75), (0, 1.95, 6.55), st, rough=0.9, bevel=0.12)                  # big nose
    k.box((1.3, 0.12, 0.14), (0, 1.77, 6.0), "#2b2f36", rough=0.9, bevel=0.0)                  # stone mouth slit
    k.box((1.2, 1.4, 0.4), (0.2, 0.6, 7.85), moss, rough=0.95, bevel=0.12)                # moss on its head
    for sx, nm in ((-1, "L"), (1, "R")):                                                  # long arms on pivots
        piv = bpy.data.objects.new("gk_arm_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 2.35, 0.2, 6.0)
        parts = [k.box((1.1, 1.1, 2.8), (0, 0, -1.4), st, rough=0.9, bevel=0.12),        # upper arm
                 k.box((1.2, 1.2, 2.6), (0, 0.05, -4.0), st2, rough=0.9, bevel=0.12),     # forearm
                 k.box((1.6, 1.4, 1.3), (0, 0.1, -5.9), st, rough=0.9, bevel=0.15),       # big hand
                 k.box((0.35, 0.4, 0.8), (-0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),  # fingers
                 k.box((0.35, 0.4, 0.8), (0.0, 0.6, -6.75), st2, rough=0.9, bevel=0.06),
                 k.box((0.35, 0.4, 0.8), (0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),
                 k.box((0.6, 0.12, 0.07), (0.1, 0.6, -2.6), dark, emit=2.5, rough=0.9, bevel=0.0)]    # elbow crack
        for o in parts:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc
        if pose == "reach":
            piv.rotation_euler = (math.radians(95), 0, math.radians(sx * 6))
        elif pose == "wide":
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 95), 0)
        else:
            piv.rotation_euler = (math.radians(6), math.radians(sx * 6), 0)


# ======================================================================================================================
# Everyday animals (2026-12-02, Turkish town stories). Same chunky Roblox look as the dog above: bevelled boxes and a
# few spheres, base at z = 0, front = +y, about the size of the dog at scale 1 (small animals are smaller, the cow and
# the horse are bigger). Style strings: "cat", "cat:#d98c3f", "seagull", "chicken", "rooster", "duck", "sheep", "goat",
# "cow", "donkey", "horse", "rabbit", "turtle" and "dog:#b08050" (any coat colour). Use them like the other
# creatures: plan beat "turkeys": [{"id": "k1", "style": "cat", "at": [x, y, yaw], "scale": 1.0}].
# ======================================================================================================================

def _eye_pair(k, x0, y, z, r=0.13, color="#111111"):
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y, z), color, rough=0.25)
        k.sphere(r * 0.3, (sx * (x0 - r * 0.15), y + r * 0.75, z + r * 0.3), "#ffffff", rough=0.2)


def _leg4(k, coat, hoof, x, ys, h, thick=0.4, hoof_h=0.2):
    for sx in (-1, 1):
        for y in ys:
            k.box((thick, thick, h), (sx * x, y, h / 2 + hoof_h / 2), coat, bevel=0.1)
            k.box((thick + 0.04, thick + 0.1, hoof_h), (sx * x, y + 0.04, hoof_h / 2), hoof, bevel=0.05)


def cat(k, coat="#d98c3f"):
    dark = "#3a2a1c"
    k.box((0.95, 2.0, 0.95), (0, -0.1, 1.15), coat, bevel=0.3)                                # body
    for z in (0.95, 1.2, 1.45):                                                               # tabby stripes
        k.box((1.0, 0.12, 0.12), (0, -0.1 + (z - 1.2) * 1.2, z), dark, bevel=0.02)
    k.box((1.0, 0.95, 0.9), (0, 1.15, 1.7), coat, bevel=0.3)                                  # head
    for sx in (-1, 1):
        k.box((0.3, 0.12, 0.38), (sx * 0.34, 1.05, 2.35), coat, rot=(0, sx * -12, 0), bevel=0.03)   # ears
        k.box((0.16, 0.08, 0.22), (sx * 0.34, 1.1, 2.33), "#f4a6b8", bevel=0.02)
    _eye_pair(k, 0.26, 1.63, 1.82, r=0.14, color="#7bd34a")
    k.box((0.22, 0.12, 0.14), (0, 1.65, 1.55), "#f4a6b8", bevel=0.04)                         # nose
    for sx in (-1, 1):
        for dz in (-0.05, 0.08):
            k.box((0.55, 0.03, 0.03), (sx * 0.5, 1.6, 1.5 + dz), "#f5f5f5", rot=(0, 0, sx * (8 - dz * 60)), bevel=0.0)   # whiskers
        for y in (0.65, -0.8):
            k.box((0.3, 0.3, 0.75), (sx * 0.28, y, 0.38), coat, bevel=0.08)                   # legs
            k.box((0.34, 0.42, 0.14), (sx * 0.28, y + 0.06, 0.07), "#f2e6d4", bevel=0.05)     # paws
    k.box((0.2, 0.2, 1.1), (0, -1.15, 1.6), coat, rot=(-25, 0, 0), bevel=0.08)                # tail (raised)
    k.box((0.2, 0.2, 0.7), (0, -1.45, 2.25), dark, rot=(-5, 0, 0), bevel=0.08)


def seagull(k):
    k.box((1.0, 2.1, 0.95), (0, 0, 1.55), "#f7f7f5", bevel=0.3)                               # body
    k.box((0.8, 0.8, 0.8), (0, 1.25, 2.2), "#f7f7f5", bevel=0.25)                             # head
    k.box((0.3, 0.9, 0.22), (0, 1.9, 2.1), "#f2b33a", bevel=0.05)                             # beak
    k.box((0.18, 0.18, 0.1), (0, 2.25, 2.0), "#e0342b", bevel=0.02)                           # red spot
    _eye_pair(k, 0.28, 1.6, 2.3, r=0.1)
    for sx in (-1, 1):
        k.box((0.18, 0.18, 1.0), (sx * 0.25, 0.1, 0.5), "#f2a33a", bevel=0.04)               # legs
        k.box((0.4, 0.55, 0.08), (sx * 0.25, 0.28, 0.04), "#f2a33a", bevel=0.02)             # feet
    k.box((0.7, 0.9, 0.2), (0, -1.35, 1.6), "#9aa3ad", rot=(15, 0, 0), bevel=0.05)             # tail
    _wings(k, 0.5, 0.2, 1.95, 2.4, 1.1, color="#b8c2cc", emit=0.0, tilt=10)                   # wings (flap when it flies)


def _hen(k, body, comb, tall):
    k.sphere(1.0, (0, -0.1, 1.45 if not tall else 1.7), body, scale=(0.85, 1.05, 0.85), rough=0.8)   # body
    k.sphere(0.5, (0, 0.85, 2.3 if not tall else 2.75), body, rough=0.8)                      # head
    k.box((0.14, 0.5, 0.14), (0, 1.3, 2.25 if not tall else 2.7), "#f2b33a", bevel=0.04)       # beak
    k.box((0.2, 0.6, 0.55 if not tall else 0.8), (0, 0.85, 2.7 if not tall else 3.2), comb, bevel=0.06)   # comb
    k.box((0.18, 0.18, 0.3), (0, 1.15, 2.0 if not tall else 2.45), comb, bevel=0.05)          # wattle
    _eye_pair(k, 0.28, 1.15, 2.4 if not tall else 2.85, r=0.07)
    for sx in (-1, 1):
        k.box((0.18, 0.18, 0.9), (sx * 0.28, 0.0, 0.45), "#f2b33a", bevel=0.04)
        k.box((0.4, 0.6, 0.08), (sx * 0.28, 0.2, 0.04), "#f2b33a", bevel=0.02)
        k.sphere(0.7, (sx * 0.72, -0.1, 1.5 if not tall else 1.75), body, scale=(0.3, 1.0, 0.7), rough=0.8)   # wings
    n = 3 if not tall else 5
    for i in range(n):
        a = (i - (n - 1) / 2) * 12
        k.box((0.14, 0.2, 1.1 if not tall else 1.9), (math.sin(math.radians(a)) * 0.5, -1.15, 2.0 if not tall else 2.6),
              "#7c3a1a" if tall else body, rot=(-25 if not tall else -15, 0, -a), bevel=0.03)   # tail feathers


def chicken(k, coat="#f1e2c4"):
    _hen(k, coat, "#e0342b", tall=False)


def rooster(k):
    _hen(k, "#b5541f", "#e0342b", tall=True)


def duck(k, coat="#f6e04a"):
    k.sphere(1.0, (0, -0.1, 1.15), coat, scale=(0.85, 1.15, 0.8), rough=0.8)                  # body
    k.sphere(0.5, (0, 0.95, 2.05), coat, rough=0.8)                                           # head
    k.box((0.5, 0.7, 0.14), (0, 1.5, 1.95), "#f08a24", bevel=0.05)                            # flat bill
    _eye_pair(k, 0.28, 1.28, 2.15, r=0.08)
    k.box((0.3, 0.4, 0.3), (0, -1.1, 1.45), coat, rot=(25, 0, 0), bevel=0.08)                 # tail
    for sx in (-1, 1):
        k.box((0.14, 0.14, 0.45), (sx * 0.3, 0.0, 0.22), "#f08a24", bevel=0.03)
        k.box((0.5, 0.7, 0.07), (sx * 0.3, 0.22, 0.04), "#f08a24", bevel=0.02)            # webbed feet
        k.sphere(0.6, (sx * 0.72, -0.1, 1.2), "#e8c92f", scale=(0.25, 1.0, 0.6), rough=0.8)


def sheep(k, wool="#f4f1ea"):
    for x, y, z, r in ((0, 0, 2.0, 1.25), (0.7, 0.9, 2.15, 0.85), (-0.7, 0.9, 2.15, 0.85), (0.7, -0.9, 2.1, 0.85),
                       (-0.7, -0.9, 2.1, 0.85), (0, 0, 2.55, 0.9)):
        k.sphere(r, (x, y, z), wool, rough=1.0)                                               # fluffy wool
    k.box((0.8, 0.9, 0.9), (0, 1.75, 2.15), "#2b2420", bevel=0.2)                             # dark face
    for sx in (-1, 1):
        k.box((0.5, 0.25, 0.2), (sx * 0.6, 1.65, 2.3), "#2b2420", rot=(0, 0, sx * -15), bevel=0.05)   # ears
        k.sphere(0.09, (sx * 0.25, 2.18, 2.3), "#ffffff")
        k.box((0.3, 0.3, 1.0), (sx * 0.5, 0.9, 0.55), "#2b2420", bevel=0.08)
        k.box((0.3, 0.3, 1.0), (sx * 0.5, -0.9, 0.55), "#2b2420", bevel=0.08)


def goat(k, coat="#e8dcc8"):
    k.box((1.1, 2.4, 1.2), (0, 0, 1.95), coat, bevel=0.3)                                     # body
    k.box((0.85, 1.0, 0.95), (0, 1.5, 2.85), coat, bevel=0.25)                                # head
    k.box((0.5, 0.45, 0.5), (0, 2.1, 2.6), "#cdbfa8", bevel=0.12)                             # muzzle
    k.box((0.2, 0.3, 0.5), (0, 2.05, 2.1), "#f5efe2", bevel=0.05)                             # beard
    for sx in (-1, 1):
        k.box((0.14, 0.14, 0.9), (sx * 0.28, 1.35, 3.5), "#6b5a45", rot=(-25, sx * 12, 0), bevel=0.04)   # horns
        k.box((0.5, 0.2, 0.2), (sx * 0.62, 1.5, 2.9), coat, rot=(0, 0, sx * -20), bevel=0.05)        # ears
        _eye_pair(k, 0.28, 1.97, 2.98, r=0.08, color="#f0c23a")
    _leg4(k, coat, "#3a3128", 0.4, (0.95, -0.95), 1.3, thick=0.34)
    k.box((0.2, 0.5, 0.4), (0, -1.4, 2.7), coat, rot=(30, 0, 0), bevel=0.05)                  # tail


def cow(k, hide="#f5f2ec"):
    k.box((2.0, 4.0, 2.0), (0, 0, 3.3), hide, bevel=0.5)                                      # body
    for x, y, z, w, d in ((0.62, 0.6, 4.3, 0.9, 0.9), (-0.7, -0.8, 4.2, 1.0, 1.1), (0.5, -1.2, 3.1, 0.7, 0.8),
                          (-0.55, 1.2, 3.4, 0.8, 0.8)):
        k.box((0.12 + w * 0.4, d, 0.5 + w * 0.2), (x * 1.5, y, z), "#2b2420", bevel=0.05)    # black patches
    k.box((1.5, 1.4, 1.4), (0, 2.5, 3.9), hide, bevel=0.35)                                   # head
    k.box((1.1, 0.7, 0.7), (0, 3.25, 3.45), "#f2a9b4", bevel=0.2)                             # pink snout
    for sx in (-1, 1):
        k.box((0.16, 0.16, 0.55), (sx * 0.5, 2.35, 4.85), "#e8dcc0", rot=(0, sx * 25, 0), bevel=0.04)   # horns
        k.box((0.7, 0.3, 0.3), (sx * 1.0, 2.4, 4.3), "#2b2420", rot=(0, 0, sx * -15), bevel=0.06)      # ears
        _eye_pair(k, 0.5, 3.17, 4.1, r=0.12)
        k.box((0.1, 0.12, 0.12), (sx * 0.22, 3.62, 3.5), "#7a3a45", bevel=0.02)               # nostrils
    _leg4(k, hide, "#2b2420", 0.62, (1.35, -1.35), 2.2, thick=0.6, hoof_h=0.3)
    k.box((0.7, 0.8, 0.45), (0, -1.0, 2.1), "#f2a9b4", bevel=0.15)                            # udder
    k.box((0.16, 0.16, 2.4), (0, -2.15, 3.2), hide, rot=(-8, 0, 0), bevel=0.05)               # tail
    k.box((0.3, 0.3, 0.55), (0, -2.3, 1.9), "#2b2420", bevel=0.08)


def donkey(k, coat="#8f8a86"):
    k.box((1.5, 3.2, 1.6), (0, 0, 3.0), coat, bevel=0.4)                                      # body
    k.box((1.0, 1.0, 1.4), (0, 1.8, 3.9), coat, rot=(-25, 0, 0), bevel=0.3)                   # neck
    k.box((1.0, 1.5, 1.0), (0, 2.5, 4.2), coat, bevel=0.3)                                    # head
    k.box((0.9, 0.7, 0.8), (0, 3.2, 3.95), "#d9d3cc", bevel=0.2)                              # light muzzle
    for sx in (-1, 1):
        k.box((0.3, 0.25, 1.3), (sx * 0.3, 2.2, 5.1), coat, rot=(-8, sx * 8, 0), bevel=0.06)   # long ears
        k.box((0.16, 0.1, 0.9), (sx * 0.3, 2.3, 5.1), "#e9c6c6", rot=(-8, sx * 8, 0), bevel=0.02)
        _eye_pair(k, 0.5, 3.0, 4.4, r=0.11)
    _leg4(k, coat, "#2f2a26", 0.5, (1.1, -1.1), 1.9, thick=0.42)
    k.box((0.18, 0.18, 1.7), (0, -1.75, 2.9), coat, rot=(-10, 0, 0), bevel=0.05)              # tail
    k.box((0.3, 0.3, 0.5), (0, -1.85, 1.9), "#3a342f", bevel=0.08)


def horse(k, coat="#8a5a35"):
    mane = "#2b1d12"
    k.box((1.6, 3.6, 1.8), (0, 0, 3.6), coat, bevel=0.45)                                     # body
    k.box((1.0, 1.0, 2.0), (0, 1.9, 4.9), coat, rot=(-30, 0, 0), bevel=0.3)                   # neck
    k.box((1.0, 1.9, 1.0), (0, 2.8, 5.55), coat, rot=(-15, 0, 0), bevel=0.3)                  # head
    k.box((0.3, 1.5, 0.3), (0, 2.85, 5.62), "#f4f1ea", rot=(-15, 0, 0), bevel=0.05)           # white blaze
    k.box((0.8, 0.6, 0.8), (0, 3.65, 5.25), "#4a3220", bevel=0.2)                             # muzzle
    k.box((0.3, 0.5, 1.9), (0, 1.5, 5.55), mane, rot=(-30, 0, 0), bevel=0.08)                 # mane
    for sx in (-1, 1):
        k.box((0.22, 0.2, 0.55), (sx * 0.3, 2.2, 6.2), coat, bevel=0.05)                      # ears
        _eye_pair(k, 0.5, 3.28, 5.75, r=0.11)
    _leg4(k, coat, "#2b1d12", 0.6, (1.3, -1.3), 2.5, thick=0.45, hoof_h=0.25)
    k.box((0.3, 0.4, 2.4), (0, -2.0, 3.4), mane, rot=(-12, 0, 0), bevel=0.08)                 # tail


def rabbit(k, fur="#f1ebe2"):
    k.sphere(0.9, (0, -0.1, 1.0), fur, scale=(0.85, 1.2, 0.95), rough=0.9)                    # body
    k.sphere(0.6, (0, 1.0, 1.55), fur, rough=0.9)                                             # head
    k.sphere(0.3, (0, -1.25, 1.0), "#ffffff", rough=1.0)                                      # cotton tail
    for sx in (-1, 1):
        k.box((0.28, 0.2, 1.6), (sx * 0.26, 0.85, 2.7), fur, rot=(-10, sx * 8, 0), bevel=0.07)   # long ears
        k.box((0.14, 0.1, 1.2), (sx * 0.26, 0.93, 2.7), "#f2b8c6", rot=(-10, sx * 8, 0), bevel=0.02)
        _eye_pair(k, 0.28, 1.5, 1.7, r=0.1)
        k.box((0.3, 0.6, 0.3), (sx * 0.45, -0.5, 0.18), fur, bevel=0.08)                      # hind feet
        k.box((0.22, 0.22, 0.5), (sx * 0.25, 0.6, 0.35), fur, bevel=0.06)                     # front legs
    k.sphere(0.1, (0, 1.58, 1.45), "#f2829a")                                                 # nose


def turtle(k, shell="#4f8a3a"):
    k.sphere(1.3, (0, 0, 0.9), shell, scale=(1.0, 1.15, 0.6), rough=0.6)                      # shell dome
    for x, y in ((0, 0), (0.6, 0.55), (-0.6, 0.55), (0.6, -0.55), (-0.6, -0.55)):
        k.box((0.5, 0.5, 0.12), (x, y, 1.45 - 0.2 * (abs(x) + abs(y))), "#6aa84a", bevel=0.05)   # shell plates
    k.box((1.9, 2.1, 0.35), (0, 0, 0.45), "#c9b27a", bevel=0.12)                              # belly
    k.box((0.7, 0.9, 0.6), (0, 1.55, 0.7), "#9bb36a", bevel=0.2)                              # head
    _eye_pair(k, 0.22, 1.98, 0.85, r=0.07)
    for sx in (-1, 1):
        for y in (0.85, -0.85):
            k.box((0.5, 0.6, 0.4), (sx * 1.05, y, 0.25), "#9bb36a", bevel=0.1)               # flippers
    k.box((0.2, 0.5, 0.2), (0, -1.55, 0.45), "#9bb36a", bevel=0.05)


# ----------------------------------------------------------------------------------------------------------------------
# Monsters and dinosaurs (2026-12-05): for "a dinosaur appeared in our town" stories. Same rules as the animals above:
# face +y, base at z = 0, about 4 studs tall at scale 1 (use scale 1.5-4 for big ones), "style:#rrggbb" sets the main colour.
# ----------------------------------------------------------------------------------------------------------------------
def _teeth(k, x0, y, z, n=4, w=0.9, c="#ffffff", size=0.16):
    for i in range(n):
        k.box((size, size, size * 1.3), (-w / 2 + w * i / max(1, n - 1), y, z), c, rot=(0, 0, 0), bevel=0.02)


def _theropod(k, skin, belly, stripe, head_len, lean):
    """T-rex / raptor body: big legs, small arms, long tail, big head."""
    h = 1.0 + 0.0 * lean
    k.box((1.5 * lean, 2.8, 1.7 * lean), (0, -0.1, 2.3), skin, bevel=0.5)                       # body
    k.box((1.2 * lean, 2.3, 0.35), (0, 0.0, 1.6), belly, bevel=0.12)                              # belly
    k.box((0.9 * lean, 1.4, 1.1 * lean), (0, 1.5, 3.0), skin, rot=(-25, 0, 0), bevel=0.3)         # neck
    k.box((1.25 * lean, head_len, 1.1 * lean), (0, 2.1 + (head_len - 1.7) * 0.4, 3.55), skin, bevel=0.32)   # head
    k.box((1.0 * lean, head_len * 0.8, 0.32), (0, 2.1 + (head_len - 1.7) * 0.4, 2.95), belly, bevel=0.1)    # lower jaw
    _teeth(k, 0.0, 2.1 + head_len * 0.55, 3.0, n=5, w=0.85)
    for sx in (-1, 1):
        k.sphere(0.2, (sx * 0.52 * lean, 2.0 + (head_len - 1.7) * 0.3, 3.95), "#ffe14a", scale=(1, 0.6, 1.1), rough=0.3)
        k.sphere(0.09, (sx * 0.55 * lean, 2.18 + (head_len - 1.7) * 0.3, 3.95), "#111111", rough=0.2)
        k.box((0.35, 0.55, 0.3), (sx * 0.95 * lean, 0.3, 1.1), skin, bevel=0.12)                  # thigh
        k.box((0.45, 0.5, 1.2), (sx * 0.95 * lean, 0.15, 0.7), skin, bevel=0.12)                  # shin
        k.box((0.55, 0.95, 0.25), (sx * 0.95 * lean, 0.45, 0.12), belly, bevel=0.08)              # foot
        k.box((0.16, 0.45, 0.16), (sx * 0.62 * lean, 1.55, 2.5), skin, rot=(-30, 0, 0), bevel=0.04)   # tiny arms
    for i, (y, z, w) in enumerate(((-1.9, 2.15, 0.95), (-2.9, 1.95, 0.7), (-3.8, 1.8, 0.5), (-4.6, 1.7, 0.3))):
        k.box((w * lean, 1.2, w * lean), (0, y, z), skin, bevel=0.15)                              # tail segments
    for y in (-0.8, 0.1, 0.9, -1.7):
        k.box((0.18, 0.5, 0.22), (0, y, 3.2 - 0.1 * abs(y)), stripe, bevel=0.03)                  # back spikes


def trex(k, skin="#4f9a3a"):
    _theropod(k, skin, "#d8e3a2", "#2f6a2a", head_len=1.9, lean=1.0)


def raptor(k, skin="#d9822b"):
    _theropod(k, skin, "#f3d9a4", "#4a2a10", head_len=1.6, lean=0.72)
    for y in (-0.5, 0.4, 1.3):
        for sx in (-1, 1):
            k.box((0.08, 0.5, 0.45), (sx * 0.37, y, 2.7), "#4a2a10", bevel=0.01)                   # stripes


def triceratops(k, skin="#8c7a5b"):
    k.box((2.2, 3.4, 2.0), (0, -0.2, 2.1), skin, bevel=0.5)                                       # body
    k.box((1.5, 1.4, 1.3), (0, 2.1, 2.1), skin, bevel=0.35)                                       # head
    k.box((2.5, 0.35, 2.1), (0, 1.5, 3.1), "#c4553a", rot=(-20, 0, 0), bevel=0.1)                  # frill
    for sx in (-1, 1):
        k.cyl(0.14, 1.1, (sx * 0.5, 2.75, 2.8), "#f2ead2", rot=(-55, 0, 0), r2=0.03)               # brow horns
        k.sphere(0.16, (sx * 0.45, 2.75, 2.35), "#111111", rough=0.2)
        for y in (1.1, -1.4):
            k.box((0.65, 0.65, 1.2), (sx * 0.75, y, 0.6), skin, bevel=0.15)                       # legs
    k.cyl(0.12, 0.8, (0, 2.95, 2.0), "#f2ead2", rot=(-60, 0, 0), r2=0.03)                          # nose horn
    k.box((0.4, 1.5, 0.4), (0, -2.4, 1.7), skin, rot=(10, 0, 0), bevel=0.1)


def brontosaurus(k, skin="#6aa0c8"):
    k.box((2.2, 4.0, 2.0), (0, 0, 3.0), skin, bevel=0.55)                                         # body
    for i, (y, z) in enumerate(((1.8, 4.0), (2.2, 5.0), (2.4, 6.0), (2.5, 7.0))):
        k.box((0.8 - 0.1 * i, 0.9, 1.2), (0, y, z), skin, bevel=0.25)                              # long neck
    k.box((0.9, 1.3, 0.8), (0, 2.8, 7.8), skin, bevel=0.25)                                       # head
    for sx in (-1, 1):
        k.sphere(0.12, (sx * 0.4, 3.25, 8.0), "#111111", rough=0.2)
        for y in (1.4, -1.4):
            k.box((0.75, 0.75, 2.0), (sx * 0.85, y, 1.0), skin, bevel=0.18)                       # legs
    for i, (y, z, w) in enumerate(((-2.6, 2.9, 1.2), (-3.8, 2.6, 0.9), (-5.0, 2.3, 0.6), (-6.0, 2.0, 0.4))):
        k.box((w, 1.4, w), (0, y, z), skin, bevel=0.18)                                            # tail


def dragon(k, skin="#c0392b"):
    k.box((1.6, 3.0, 1.5), (0, 0, 2.3), skin, bevel=0.45)                                         # body
    k.box((1.2, 2.3, 0.3), (0, 0.1, 1.7), "#f0c75e", bevel=0.1)                                   # belly
    k.box((0.8, 1.4, 0.9), (0, 1.7, 3.1), skin, rot=(-30, 0, 0), bevel=0.25)                       # neck
    k.box((1.1, 1.6, 0.95), (0, 2.5, 3.7), skin, bevel=0.3)                                        # head
    for sx in (-1, 1):
        k.cyl(0.14, 1.0, (sx * 0.35, 2.2, 4.5), "#f0e6c8", rot=(-25, sx * 12, 0), r2=0.03)         # horns
        k.sphere(0.16, (sx * 0.4, 2.9, 3.95), "#ffe14a", scale=(1, 0.6, 1.1), rough=0.3)
        k.box((1.3, 1.9, 0.12), (sx * 1.35, -0.3, 3.35), "#8e2a20", rot=(0, sx * 10, sx * -12), bevel=0.04)   # wings
        k.box((1.3, 1.5, 0.1), (sx * 2.5, -0.5, 3.6), "#a8352a", rot=(0, sx * 14, sx * -16), bevel=0.04)
        for y in (0.8, -0.8):
            k.box((0.5, 0.6, 1.0), (sx * 0.8, y, 0.55), skin, bevel=0.12)                         # legs
    for i, (y, z, w) in enumerate(((-1.8, 2.2, 0.9), (-2.8, 2.0, 0.65), (-3.7, 1.9, 0.45))):
        k.box((w, 1.1, w), (0, y, z), skin, bevel=0.14)
    _teeth(k, 0.0, 3.3, 3.45, n=4, w=0.7)
    for y in (-0.6, 0.3, 1.2):
        k.box((0.14, 0.4, 0.3), (0, y, 3.15 - 0.1 * y), "#f0c75e", bevel=0.03)


def monster(k, fur="#8e5bd1"):
    k.box((2.6, 2.2, 2.8), (0, 0, 2.5), fur, bevel=0.8)                                           # big furry body
    k.box((1.8, 0.3, 1.6), (0, 1.12, 2.2), "#d9c2f5", bevel=0.2)                                   # belly patch
    k.sphere(0.7, (0, 1.05, 3.4), "#ffffff", scale=(1, 0.55, 1), rough=0.3)                       # one huge eye
    k.sphere(0.33, (0, 1.35, 3.4), "#2a9d4a", scale=(1, 0.5, 1), rough=0.2)
    k.sphere(0.16, (0, 1.55, 3.45), "#111111", rough=0.2)
    k.box((1.5, 0.3, 0.5), (0, 1.15, 2.7), "#2b0f3a", bevel=0.1)                                   # mouth
    _teeth(k, 0.0, 1.35, 2.82, n=5, w=1.3)
    for sx in (-1, 1):
        k.cyl(0.25, 1.2, (sx * 0.9, 0.3, 4.3), "#f2ead2", rot=(0, sx * 15, 0), r2=0.06)           # horns
        k.box((0.7, 0.7, 1.9), (sx * 1.6, 0.2, 2.2), fur, rot=(0, sx * -12, 0), bevel=0.25)         # arms
        k.box((0.8, 0.9, 0.4), (sx * 1.75, 0.3, 1.2), "#d9c2f5", bevel=0.15)                      # hands
        k.box((0.9, 1.0, 1.0), (sx * 0.8, 0.2, 0.5), fur, bevel=0.25)                              # feet


def gorilla(k, fur="#3a3a40"):
    k.box((2.2, 1.5, 2.2), (0, 0, 2.6), fur, bevel=0.6)                                           # torso
    k.box((1.5, 0.3, 1.5), (0, 0.72, 2.5), "#55555e", bevel=0.15)                                  # chest
    k.box((1.1, 1.0, 1.0), (0, 0.35, 4.0), fur, bevel=0.3)                                         # head
    k.box((0.8, 0.3, 0.7), (0, 0.85, 3.9), "#7a6a60", bevel=0.12)                                  # face
    for sx in (-1, 1):
        k.sphere(0.11, (sx * 0.28, 0.9, 4.15), "#111111", rough=0.2)
        k.box((0.8, 0.8, 2.2), (sx * 1.5, 0.1, 2.3), fur, rot=(-8, 0, sx * -6), bevel=0.25)          # long arms
        k.box((0.85, 0.9, 0.5), (sx * 1.55, 0.3, 0.9), "#55555e", bevel=0.15)                      # fists
        k.box((0.8, 0.9, 1.3), (sx * 0.65, 0.0, 0.7), fur, bevel=0.2)                              # legs
    _teeth(k, 0.0, 1.0, 3.62, n=2, w=0.3)


def bear(k, fur="#7a4a28"):
    k.box((2.0, 3.0, 1.9), (0, 0, 2.2), fur, bevel=0.6)
    k.box((1.5, 1.3, 1.3), (0, 2.0, 2.7), fur, bevel=0.4)
    k.box((0.8, 0.6, 0.6), (0, 2.7, 2.45), "#c9a27a", bevel=0.2)
    k.box((0.3, 0.2, 0.2), (0, 3.0, 2.6), "#111111", bevel=0.06)
    for sx in (-1, 1):
        k.sphere(0.32, (sx * 0.55, 1.8, 3.45), fur, rough=0.8)
        _eye_pair(k, 0.38, 2.65, 2.95, r=0.1)
        for y in (1.0, -1.0):
            k.box((0.8, 0.9, 1.4), (sx * 0.7, y, 0.7), fur, bevel=0.2)


def wolf(k, coat="#8c8f96"):
    k.box((1.0, 2.5, 1.1), (0, -0.1, 1.9), coat, bevel=0.3)
    k.box((1.0, 1.0, 0.9), (0, 1.5, 2.3), coat, bevel=0.28)
    k.box((0.55, 0.9, 0.45), (0, 2.25, 2.1), "#d8d8dc", bevel=0.15)
    k.box((0.2, 0.14, 0.18), (0, 2.75, 2.2), "#111111", bevel=0.05)
    for sx in (-1, 1):
        k.cyl(0.2, 0.6, (sx * 0.3, 1.35, 2.95), coat, r2=0.04)                                    # pointy ears
        _eye_pair(k, 0.28, 2.0, 2.45, r=0.09, color="#e6b422")
        for y in (0.7, -0.9):
            k.box((0.3, 0.35, 1.3), (sx * 0.32, y, 0.65), coat, bevel=0.08)
    k.box((0.3, 1.5, 0.3), (0, -1.6, 1.8), coat, rot=(25, 0, 0), bevel=0.1)


def shark(k, skin="#6f8798"):
    k.box((1.5, 4.2, 1.5), (0, 0, 1.6), skin, bevel=0.6)
    k.box((1.2, 3.2, 0.5), (0, 0.2, 1.0), "#e8eef2", bevel=0.2)
    k.box((0.14, 1.2, 1.3), (0, -0.1, 2.9), skin, rot=(-20, 0, 0), bevel=0.04)                     # dorsal fin
    k.box((0.2, 1.1, 1.8), (0, -2.5, 2.0), skin, rot=(25, 0, 0), bevel=0.05)                       # tail
    for sx in (-1, 1):
        k.box((1.2, 0.8, 0.14), (sx * 1.2, 0.5, 1.2), skin, rot=(0, 0, sx * -20), bevel=0.03)      # side fins
        _eye_pair(k, 0.62, 1.8, 1.9, r=0.1)
    k.box((1.0, 0.1, 0.15), (0, 2.1, 1.45), "#2a2a2e", bevel=0.02)                                 # mouth line
    _teeth(k, 0.0, 2.12, 1.4, n=5, w=0.8, size=0.12)


def spider(k, body="#2a2a33"):
    k.sphere(1.1, (0, -0.8, 1.6), body, scale=(1, 1.2, 0.9), rough=0.5)
    k.sphere(0.7, (0, 0.8, 1.7), body, rough=0.5)
    for sx in (-1, 1):
        for i, y in enumerate((1.2, 0.6, 0.0, -0.6)):
            k.box((1.8, 0.14, 0.14), (sx * 1.4, y, 1.7 + 0.1 * i), body, rot=(0, 0, sx * (28 - 12 * i)), bevel=0.03)
            k.box((0.14, 0.14, 1.6), (sx * 2.3, y, 0.9), body, rot=(0, sx * 10, 0), bevel=0.03)
        for dz in (0.0, 0.22):
            k.sphere(0.12, (sx * 0.22, 1.42, 1.95 + dz), "#e53935", rough=0.2)


def crocodile(k, skin="#4f8a3a"):
    k.box((1.5, 3.6, 0.95), (0, -0.3, 0.9), skin, bevel=0.3)
    k.box((1.0, 2.0, 0.6), (0, 2.1, 0.95), skin, bevel=0.2)
    k.box((0.9, 1.6, 0.18), (0, 2.1, 0.55), "#d8e3a2", bevel=0.05)
    k.box((1.2, 3.2, 0.2), (0, -0.3, 0.45), "#d8e3a2", bevel=0.08)
    for i, (y, w) in enumerate(((-2.6, 0.9), (-3.6, 0.65), (-4.6, 0.45))):
        k.box((w, 1.2, 0.5), (0, y, 0.7 - 0.1 * i), skin, bevel=0.12)
    for sx in (-1, 1):
        _eye_pair(k, 0.38, 1.4, 1.5, r=0.1, color="#e6b422")
        for y in (0.9, -1.4):
            k.box((0.5, 0.8, 0.45), (sx * 0.95, y, 0.28), skin, bevel=0.1)
    _teeth(k, 0.0, 3.0, 0.7, n=6, w=0.8, size=0.1)


def elephant(k, skin="#9a9aa6"):
    k.box((2.2, 3.6, 2.4), (0, 0, 3.0), skin, bevel=0.7)
    k.box((1.6, 1.5, 1.6), (0, 2.2, 3.5), skin, bevel=0.45)
    for i, (y, z) in enumerate(((3.1, 3.0), (3.4, 2.3), (3.5, 1.6))):
        k.box((0.5 - 0.07 * i, 0.5, 0.8), (0, y, z), skin, bevel=0.15)                             # trunk
    for sx in (-1, 1):
        k.box((0.2, 1.6, 1.8), (sx * 1.0, 1.8, 3.6), "#b8b8c4", rot=(0, 0, sx * -10), bevel=0.05)  # ears
        k.cyl(0.12, 1.1, (sx * 0.5, 3.0, 2.7), "#f6f0dc", rot=(-50, 0, 0), r2=0.04)              # tusks
        _eye_pair(k, 0.5, 2.95, 3.9, r=0.1)
        for y in (1.2, -1.2):
            k.box((0.9, 0.9, 1.8), (sx * 0.8, y, 0.9), skin, bevel=0.2)
    k.box((0.15, 0.15, 1.4), (0, -2.0, 2.6), skin, bevel=0.05)


_ANIMALS = dict(cat=cat, seagull=seagull, chicken=chicken, rooster=rooster, duck=duck, sheep=sheep, goat=goat, cow=cow,
                donkey=donkey, horse=horse, rabbit=rabbit, turtle=turtle, trex=trex, raptor=raptor, triceratops=triceratops,
                brontosaurus=brontosaurus, dragon=dragon, monster=monster, gorilla=gorilla, bear=bear, wolf=wolf, shark=shark,
                spider=spider, crocodile=crocodile, elephant=elephant)
_COLOURED = ("cat", "chicken", "duck", "sheep", "goat", "cow", "donkey", "horse", "rabbit", "turtle", "trex", "raptor", "triceratops",
             "brontosaurus", "dragon", "monster", "gorilla", "bear", "wolf", "shark", "spider", "crocodile", "elephant")   # "style:#rrggbb"


def build(style_spec, loc=(0, 0, 0), yaw=0.0, scale=1.0):
    style, _, arg = str(style_spec).partition(":")
    k = proplib.Kit("bug_" + style)
    if style == "beetle":
        beetle(k, cap=arg or None)
    elif style == "ladybug":
        ladybug(k, sash=(arg == "sash"))
    elif style == "firefly":
        firefly(k)
    elif style == "cootie":
        cootie(k)
    elif style == "queen":
        queen(k)
    elif style == "dog":                             # "dog" or "dog:#b08050" (coat colour)
        dog(k, coat=arg or "#c58a50")
    elif style == "gatekeeper":                      # "gatekeeper", "gatekeeper:reach", "gatekeeper:wide:red"
        opts = arg.split(":") if arg else []
        gatekeeper(k, pose=next((o for o in opts if o in ("down", "reach", "wide")), "down"), red="red" in opts)
    elif style in _ANIMALS:                          # everyday animals (see the block above build)
        fn = _ANIMALS[style]
        try:
            fn(k, arg) if arg and style in _COLOURED else fn(k)
        except Exception as e:                       # never let one animal stop a whole video
            print("animal %s failed (%r): plain stand-in used" % (style, e))
            k.box((1.2, 2.0, 1.2), (0, 0, 1.0), "#9a8f80", bevel=0.2)
    else:
        raise ValueError("unknown creature style %r" % style_spec)
    k.root.location = loc
    k.root.rotation_euler = (0, 0, math.radians(yaw))
    k.root.scale = (scale, scale, scale)
    return k.root


def is_bug(style_spec):
    return str(style_spec).partition(":")[0] in STYLES
