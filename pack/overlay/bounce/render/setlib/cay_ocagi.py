"""cay_ocagi: a Turkish tea house (çay ocağı) - warm wood and tile, a samovar counter, tea-glass shelves, tulip glasses on
checker-cloth tables, backgammon boards, hanging lamps. Indoor: every wall and the ceiling are cutaways.
Actors stand around the origin; the camera comes from +y; the counter and tables sit behind the actors."""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway


def build(rng, lk):
    X0, X1, Y0, Y1, H = -18.0, 18.0, -13.0, 11.0, 11.0
    planks = _noise_mat("co_floor", "#9a6a43", "#865a37", scale=7.0, rough=0.5, bump=0.1, detail=2)
    plane("co_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    wall, tile = mat("co_wall", "#f2e3c6", 0.8), mat("co_tile", "#1f6f78", 0.35)
    trim, glow = mat("co_trim", "#fff6e6", 0.5), emit_mat("co_window", "#ffe2a8", 1.7)
    red, brass = mat("co_red", "#b3202b", 0.55), mat("co_brass", "#c8932f", 0.3)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 2.2), (size[0], size[1], 4.4), tile)                      # tiled lower wall
        B.box((cx, cy, 4.4 + (H - 4.4) / 2), (size[0], size[1], H - 4.4), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        for x in (-5.0, 7.0, 15.0):                                               # windows
            B.box((x, Y0 + 0.3, 7.0), (4.4, 0.2, 3.8), trim)
            B.box((x, Y0 + 0.42, 7.0), (3.9, 0.1, 3.3), glow)
            B.box((x, Y0 + 0.5, 7.0), (0.18, 0.1, 3.3), trim)
        for k in range(10):                                                       # shelf of tulip tea glasses
            B.box((-16.0 + k * 0.7, Y0 + 0.9, 7.6), (0.35, 0.3, 0.5), mat("glass%d" % (k % 2), "#c0392b" if k % 2 else "#e8b060", 0.2))
        B.box((-13.0, Y0 + 0.8, 7.3), (7.6, 0.8, 0.15), mat("co_shelf", "#5a3a22", 0.5))
        B.box((-13.0, Y0 + 0.5, 9.2), (3.0, 0.1, 2.0), red)                       # a red banner with a white crescent block
        B.box((-13.0, Y0 + 0.58, 9.2), (1.2, 0.08, 1.2), mat("co_white", "#ffffff", 0.5))

    wall_group("co_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("co_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("co_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("co_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0))

    # counter with a samovar and two kettles (behind-left)
    C = Batch("co_counter")
    wood = mat("co_wood", "#5a3a22", 0.5)
    C.box((-12.0, -10.0, 1.8), (10.0, 2.4, 3.6), wood)
    C.box((-12.0, -10.0, 3.7), (10.4, 2.8, 0.2), mat("co_top", "#d8cdb8", 0.3))
    C.cone((-9.5, -10.0, 3.8), 1.0, 1.0, 1.9, brass, sides=16)                    # samovar
    C.cone((-9.5, -10.0, 5.7), 1.0, 0.35, 0.5, brass, sides=16)
    C.cone((-9.5, -10.0, 6.2), 0.25, 0.25, 0.3, brass, sides=8)
    for x in (-13.0, -11.4):                                                      # tea kettles
        C.cone((x, -10.0, 3.8), 0.7, 0.5, 0.9, mat("kettle", "#2a2a2e", 0.35), sides=14)
        C.cone((x, -10.0, 4.7), 0.45, 0.45, 0.45, mat("kettle2", "#2a2a2e", 0.35), sides=14)
    for k in range(5):                                                            # saucers with glasses
        C.cone((-15.5 + k * 0.7, -9.6, 3.8), 0.3, 0.3, 0.04, mat("saucer", "#ffffff", 0.3), sides=10)
        C.cone((-15.5 + k * 0.7, -9.6, 3.84), 0.2, 0.28, 0.5, mat("tea", "#b5481c", 0.15), sides=10)
    C.build()

    # tables and stools
    T = Batch("co_tables")
    cloth = (mat("co_cloth_a", "#d9422f", 0.8), mat("co_cloth_b", "#f1ece0", 0.8))
    board_d, board_l = mat("tavla_d", "#3a2414", 0.5), mat("tavla_l", "#d6b98a", 0.5)
    for i, (x, y) in enumerate(((3.0, -8.0), (11.0, -6.5), (-2.0, -5.5))):
        T.box((x, y, 2.5), (4.4, 4.4, 0.25), wood)
        T.box((x, y, 1.2), (0.6, 0.6, 2.5), wood)
        T.box((x, y, 2.66), (4.6, 4.6, 0.08), cloth[i % 2])
        T.box((x + 0.6, y, 2.74), (2.2, 1.6, 0.1), board_d)                      # backgammon board
        for k in range(6):
            T.box((x - 0.1 + k * 0.38, y, 2.8), (0.2, 1.4, 0.05), board_l if k % 2 else board_d)
        T.cone((x - 1.3, y + 1.0, 2.74), 0.25, 0.25, 0.4, mat("tea2", "#b5481c", 0.15), sides=10)
        for dx, dy in ((-3.0, 0.0), (3.2, 0.2)):                                  # stools
            T.cone((x + dx, y + dy, 0.0), 0.8, 0.7, 1.5, wood, sides=8)
            T.box((x + dx, y + dy, 1.55), (1.8, 1.8, 0.2), mat("co_seat", "#8a2a1d", 0.7))
    T.build()

    L = Batch("co_lamps")                                                          # hanging glass lamps
    for x in (-8.0, 0.0, 8.0, 14.0):
        L.box((x, -6.0, H - 1.2), (0.06, 0.06, 2.4), brass)
        L.cone((x, -6.0, H - 3.0), 0.5, 0.9, 0.8, emit_mat("co_lamp", "#ffcf7a", 5.0), sides=10)
    L.build(shadows=False)

    S.point((0, -4.0, 7.0), "#ffd08a", 500.0, 1.0)
    C2 = Batch("co_ceiling")
    C2.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("co_ceil", "#f5ead2", 0.8))
    cutaway(C2.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -2.0, H - 0.4), (8.0, 8.0), 1100.0, "#ffe6c2", shadow=True, square=True)
    K.area_light((0, Y0 + 1.0, 6.0), (30.0, 5.0), 420.0, "#ffd9a0", shadow=False, rot=(math.radians(90), 0, 0))
