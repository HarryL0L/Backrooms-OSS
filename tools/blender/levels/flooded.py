"""The Flooded Basement (side level "flooded"): a building's basement service
level flooded to the waist, built at the sizes in assets/levels/flooded/SPEC.md
from the plan in tools/blender/levels/flooded_layout.py: 72 in block service
corridors 2.70 m to the slab, four plant rooms (boiler, electrical, storage,
pump room), 3070 doors, and at the north end the foot of STAIR 2 (the Endless
Stairwell's bottom, "B58", built with the stairwell's own geometry code so the
arrival is the same place).

Kits (one lightmap each), every one baked with all the others in the scene so
light and shadow cross the seams:
  fl_stair   B58's landing, its last two flights and the storey over it (the
             stairwell's textures: assets/levels/stairwell/textures)
  fl_north   corridor row A, the upper runs W1, M1, E1, the storage room
  fl_mid     corridor row B, the boiler room
  fl_south   M2, E2, row C, the electrical room, the pump room (the ladder,
             the hatch: the way out)
Light (L.U.C.I.D. engine units, cd/m2 / 153.6; a Cycles point light of P W
bakes I = P / 4 pi engine units of intensity, so P = 4 pi I[cd] / 153.6):
  group 0..2  the three energisable circuits' jelly jars (100 W A19, 1600 lm,
              x 0.75 through the globe and guard: 95 cd each)
  group 3     everything on battery: the emergency units (twin 110 lm LED
              heads, at what's left of their charge) and B58's two stair
              fixtures at the stairwell's 22 %
  colour      always on: the Backrooms' light coming down through the hatch
The untextured materials are merged into one vertex-coloured "paint" surface
after the bake (alpha codes a lamp: 0.1-0.4 group 0-3, 0.5 always on).

Run:
  python3 tools/blender/levels/flooded_layout.py [--map out.png]
  /tmp/claude-0/bpyenv/bin/python tools/blender/levels/flooded.py [out] [--fast] [--samples N] [--kits fl_north,...]
  /tmp/claude-0/bpyenv/bin/python tools/blender/levels/flooded.py --props <download dir>   (floating debris, the shape)
  python3 tools/blender/levels/flooded.py --textures <download dir>   (textures, signs)
  python3 tools/blender/levels/flooded.py --sounds                    (audio)
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import flooded_layout as FL  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "assets/levels/flooded"
IN = FL.IN
WT, CW, FLOOR, WATER = FL.WT, FL.CW, FL.FLOOR, FL.WATER
Z0 = FL.VIS_Z0
DOOR_W, DOOR_H = FL.DOOR_W, FL.DOOR_H
UNIT = 153.6
# Jelly jar: 100 W A19 incandescent, 1600 lm (energy.gov), through a clear
# glass globe and a cast guard (x 0.75): 1200 lm, ~95 cd all round.
JAR_CD = 1600.0 * 0.75 / (4 * math.pi)
JAR_W = 4 * math.pi * JAR_CD / UNIT
JAR_GLOBE_R = 0.055
JAR_EMIT = 1600.0 * 0.75 / (math.pi * 4 * math.pi * JAR_GLOBE_R ** 2) / UNIT     # globe luminance / 153.6
# Emergency unit: two 110 lm LED heads (220 lm unit), beam ~ cos^4: I0 = 110 x 5 / 2 pi cd.
EM_CD = 110.0 * 5.0 / (2 * math.pi)
EM_W = 4 * math.pi * EM_CD / UNIT
EM_LENS_R = 0.028
EM_EMIT = 110.0 / (math.pi * math.pi * EM_LENS_R ** 2) / UNIT
# The hatch: the room above lit (~300 lux on walls of albedo 0.5: 48 cd/m2)
# seen through a 0.76 m square opening, Lambertian.
HATCH_NITS = 48.0
TEXTURED = ("cmu", "slab", "metal", "panel", "signs", "concrete", "cmu_paint", "door_paint", "sign_plate")
# Lamp codes in the vertex colour's alpha (code / 20; anything else 1.0):
# 2, 4, 6 a jelly jar on circuit 0, 1, 2; 8 an emergency head (group 3, RGB
# its charge); 10 a stair fixture's lens (group 3, RGB its 22 %); 12 the
# hatch (always on). The shader multiplies RGB by the lamp type's emission.
def lamp_code(name):
    if name.startswith("jar_g"):
        return 2 * (int(name[5]) + 1)
    if name.startswith("em_lens"):
        return 8
    if name in ("lamp_main", "lamp_half"):
        return 10
    if name == "hatch_glow":
        return 12
    return 0


# ============================================================ textures ===

def write_import(path, normal=False, mip=True, mode=2):
    params = {"compress/mode": mode, "compress/normal_map": 1 if normal else 0,
              "mipmaps/generate": "true" if mip else "false", "process/fix_alpha_border": "true",
              "detect_3d/compress_to": 0}
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n')
        for k, v in params.items():
            f.write(f"{k}={v}\n")


def glyphs():
    """The Stacks' stroke lettering (tools/blender/levels/filing.py GLYPHS):
    no fonts anywhere."""
    src = open(os.path.join(HERE, "filing.py")).read()
    i = src.index("\n_O = [") + 1
    j = src.index("\n}\n", i) + 3
    ns = {}
    exec(src[i:j], ns)
    return ns["GLYPHS"]


SIGNS = [   # (text lines, background, ink) in a 4 x 2 atlas of 256 x 128 plates
    (["BOILER", "ROOM"], (24, 50, 110), (235, 235, 235)),
    (["ELECTRICAL", "ROOM"], (24, 50, 110), (235, 235, 235)),
    (["STORAGE"], (24, 50, 110), (235, 235, 235)),
    (["PUMP", "ROOM"], (24, 50, 110), (235, 235, 235)),
    (["DANGER", "HIGH VOLTAGE"], (200, 30, 25), (245, 245, 240)),
    (["STAIR 2"], (24, 50, 110), (235, 235, 235)),
    (["KEEP", "CLEAR"], (225, 190, 20), (20, 20, 20)),
    (["LP-3"], (150, 150, 145), (20, 20, 20)),
]


def make_textures(src):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    dst = os.path.join(OUT, "textures")
    os.makedirs(dst, exist_ok=True)

    def lin(a):
        return np.power(np.clip(a, 0, 255) / 255.0, 2.2)

    def srgb(a):
        return np.clip(np.power(np.clip(a, 0, 1), 1 / 2.2) * 255.0 + 0.5, 0, 255).astype(np.uint8)

    def albedo(img, target, sat=0.0):
        la = lin(np.asarray(img.convert("RGB"), np.float64))
        grey = la.mean(axis=2, keepdims=True)
        la = grey + (la - grey) * sat
        return la / la.reshape(-1, 3).mean(axis=0) * np.array(target)

    def pnoise(rng, gw, gh, w, h, blur=0.0):
        """Smooth noise that tiles (a 3 x 3 tiling resized, the middle kept)."""
        g = rng.random((gh, gw))
        t = np.tile(g, (3, 3))
        im = Image.fromarray((t * 255).astype(np.uint8)).resize((3 * w, 3 * h), Image.BICUBIC)
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur))
        return np.asarray(im, np.float64)[h:2 * h, w:2 * w] / 255.0

    def acg(asset, kind):
        return Image.open(os.path.join(src, asset, f"{asset}_1K-JPG_{kind}.jpg"))

    def save(arr_or_img, name, size, q=86, normal=False):
        im = arr_or_img if isinstance(arr_or_img, Image.Image) else Image.fromarray(srgb(arr_or_img))
        if isinstance(size, int):
            size = (size, size)
        im.convert("RGB" if not name.endswith(".png") else im.mode).resize(size, Image.LANCZOS).save(
            os.path.join(dst, name), quality=q)
        write_import(os.path.join(dst, name), normal=normal)

    # Painted concrete block, the basement's: 8 x 16 in units, 3/8 in
    # joints, running bond, an old grey-beige paint gone patchy, over
    # ambientCG PaintedPlaster017's grain. One repeat = 3 blocks x 6 courses
    # (48 x 48 in, 1.2192 m).
    N = 1024
    rep = 48 * IN
    px = N / rep
    base = albedo(acg("PaintedPlaster017", "Color").resize((N, N)), (0.40, 0.385, 0.35), 0.25)
    nrm = np.asarray(acg("PaintedPlaster017", "NormalGL").convert("RGB").resize((N, N)), np.float64) / 255.0 * 2 - 1
    rough = np.asarray(acg("PaintedPlaster017", "Roughness").convert("L").resize((N, N)), np.float64) / 255.0
    y, x = np.mgrid[0:N, 0:N] + 0.5
    cpx = 8 * IN * px
    course = np.floor(y / cpx).astype(int)
    xs = x + (course % 2) * (8 * IN * px)
    bw = 16 * IN * px
    jx = np.mod(xs, bw)
    jy = np.mod(y, cpx)
    jw = 0.375 * IN * px
    dx = np.minimum(jx, bw - jx)
    dy = np.minimum(jy, cpx - jy)
    joint = np.clip(1.0 - np.minimum(dx, dy) / (jw * 0.5 + 1.0), 0, 1)
    rng = np.random.default_rng(4201)
    blk = (np.floor(xs / bw).astype(int) * 7 + course * 13) % 97
    tone = 1.0 + 0.05 * (rng.random(97)[blk] - 0.5)
    # grime: low-frequency blotches and streaks running down
    g = pnoise(rng, N // 64, N // 64, N, N, 24)
    g = (g - g.mean()) / (g.std() + 1e-6) * 0.18 + 0.5
    streak = pnoise(rng, N // 8, 4, N, N)
    dirt = 1.0 - 0.18 * np.clip(g - 0.45, 0, 1) * 2 - 0.10 * np.clip(streak - 0.55, 0, 1) * 2
    col = base * tone[:, :, None] * (1.0 - 0.30 * joint[:, :, None]) * dirt[:, :, None]
    gx = np.where(dx < dy, np.sign(np.mod(xs, bw) - bw / 2), 0.0)
    gy = np.where(dy <= dx, np.sign(np.mod(y, cpx) - cpx / 2), 0.0)
    n2 = nrm * 0.6
    n2[:, :, 0] += -gx * joint * 0.6
    n2[:, :, 1] += gy * joint * 0.6
    n2[:, :, 2] = np.abs(n2[:, :, 2]) + 1.0
    n2 /= np.linalg.norm(n2, axis=2, keepdims=True)
    save(col, "cmu_diff.jpg", 1024)
    save(Image.fromarray(((n2 * 0.5 + 0.5) * 255).astype(np.uint8)), "cmu_nor.jpg", 512, normal=True)
    save(Image.fromarray((np.clip(0.6 + 0.3 * rough + 0.15 * joint, 0, 1) * 255).astype(np.uint8)), "cmu_rough.jpg", 256)
    # The slab soffit: board-formed concrete gone grey-brown (Concrete034).
    save(albedo(acg("Concrete034", "Color"), (0.29, 0.28, 0.26), 0.3), "slab_diff.jpg", 1024)
    save(acg("Concrete034", "NormalGL"), "slab_nor.jpg", 512, normal=True)
    save(acg("Concrete034", "Roughness").convert("L"), "slab_rough.jpg", 256)
    # Hollow-metal doors and frames: a grey-green enamel, scratched
    # (PaintedMetal004's scratches, greyed and tinted), rust bleeding up
    # from the bottom (Rust009 masked by a low-frequency noise, more of it
    # lower down: the texture's v runs up the door at 1 m a repeat).
    m = albedo(acg("PaintedMetal004", "Color").resize((512, 512)), (0.15, 0.17, 0.16), 0.0)
    rust = albedo(acg("Rust009", "Color").resize((512, 512)), (0.10, 0.05, 0.025), 0.9)
    rn = pnoise(rng, 12, 12, 512, 512)
    mask = np.clip((rn - 0.62) * 5, 0, 1)[:, :, None]
    save(m * (1 - mask) + rust * mask, "metal_diff.jpg", 512)
    save(acg("PaintedMetal004", "NormalGL"), "metal_nor.jpg", 512, normal=True)
    save(acg("PaintedMetal004", "Roughness").convert("L"), "metal_rough.jpg", 256)
    # Electrical enclosures: ANSI 61 grey, scratched (PaintedMetal004 greyed).
    save(albedo(acg("PaintedMetal004", "Color"), (0.36, 0.37, 0.36), 0.0), "panel_diff.jpg", 512)
    save(acg("PaintedMetal004", "NormalGL"), "panel_nor.jpg", 512, normal=True)
    save(acg("PaintedMetal004", "Roughness").convert("L"), "panel_rough.jpg", 256)
    # Sodden cardboard (floating flattened boxes): Cardboard001, darkened by water.
    save(albedo(acg("Cardboard001", "Color"), (0.20, 0.15, 0.09), 0.8), "cardboard_diff.jpg", 512)
    # Coveralls (the floating shape): Fabric030 as a faded orange-brown canvas.
    save(albedo(acg("Fabric030", "Color"), (0.30, 0.12, 0.04), 0.0), "coverall_diff.jpg", 256)
    # Signs: an atlas of door plates, stroke lettering.
    G = glyphs()
    W, Hh = 1024, 256
    im = Image.new("RGB", (W, Hh), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    for k, (lines, bg, ink) in enumerate(SIGNS):
        cx, cy = (k % 4) * 256, (k // 4) * 128
        dr.rectangle([cx + 2, cy + 2, cx + 253, cy + 125], fill=bg)
        dr.rectangle([cx + 8, cy + 8, cx + 247, cy + 119], outline=ink, width=2)
        h = 30 if len(lines) == 1 else 24
        for li, line in enumerate(lines):
            w = sum((0.55 * h if ch == " " else 0.82 * h) for ch in line) - 0.2 * h
            while w > 220:
                h -= 1
                w = sum((0.55 * h if ch == " " else 0.82 * h) for ch in line) - 0.2 * h
            yy = cy + 64 - (len(lines) * h + (len(lines) - 1) * 12) / 2 + li * (h + 12)
            xx = cx + 128 - w / 2
            gw = 0.62 * h
            for ch in line:
                if ch == " ":
                    xx += 0.55 * h
                    continue
                for seg in G.get(ch, []):
                    dr.line([(xx + p0 * gw, yy + p1 * h) for p0, p1 in seg], fill=ink, width=4, joint="curve")
                xx += 0.82 * h
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    a = lin(np.asarray(im, np.float64)) * 0.85
    save(a, "signs_diff.jpg", (1024, 256))
    print("textures done")


# =============================================================== sounds ===
# Real recordings were not available (Freesound blocks automated access), so
# every sound is synthesised here as a documented placeholder, as the other
# levels do: noise shaped in the frequency domain with smooth log-frequency
# bands (nothing resonant, no sine blips), loops periodic by construction,
# and the basement's echo (concrete, water: T60 about 1.6 s) convolved in.

SR = 44100


def make_sounds(dst):
    import subprocess
    import wave
    import numpy as np
    os.makedirs(dst, exist_ok=True)
    rs = np.random.default_rng(4202)

    def band(f, lo, hi):
        f = np.maximum(f, 1.0)
        c = math.sqrt(lo * hi)
        w = max(math.log(hi / lo) / 2.0, 0.05)
        return np.exp(-0.5 * (np.log(f / c) / w) ** 2)

    def loop_noise(n, shape):
        f = np.fft.rfftfreq(n, 1.0 / SR)
        spec = shape(f) * np.exp(2j * math.pi * rs.random(f.size))
        spec[0] = 0
        return np.fft.irfft(spec, n)

    def filt(x, shape):
        n = 1 << int(math.ceil(math.log2(len(x) + 4096)))
        f = np.fft.rfftfreq(n, 1.0 / SR)
        return np.fft.irfft(np.fft.rfft(x, n) * shape(f), n)[:len(x)]

    def noise(sec):
        return rs.standard_normal(int(sec * SR))

    def env(n, a, d, sustain=0.0):
        t = np.arange(n) / SR
        return np.minimum(t / max(a, 1e-4), 1.0) * (sustain + (1 - sustain) * np.exp(-np.maximum(t - a, 0) / max(d, 1e-4)))

    def burst(sec, lo, hi, a, d, gain=1.0):
        x = filt(noise(sec), lambda f: band(f, lo, hi))
        return x / (np.abs(x).max() + 1e-9) * env(len(x), a, d) * gain

    def room(x, t60=1.6, wet=0.35, lp=2200.0):
        """The flooded basement's echo: block walls and a water floor (hard,
        a little damped in the highs)."""
        n = int(t60 * SR)
        t = np.arange(n) / SR
        ir = rs.standard_normal(n) * np.exp(-6.9 * t / t60)
        ir = filt(ir, lambda f: 1.0 / (1.0 + (f / lp) ** 2))
        ir[:int(0.008 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum())
        y = np.convolve(x, ir)[:len(x) + n]
        out = np.zeros(len(y))
        out[:len(x)] = x * (1 - wet)
        return out + y * wet * 2.5

    def place(d, x, at):
        i = int(at * SR)
        j = min(len(d), i + len(x))
        if j > i:
            d[i:j] += x[:j - i]

    def save(name, x, loop=False):
        x = np.asarray(x, np.float64)
        if loop:
            x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * 10 ** (-20 / 20)
        else:
            x = x / (np.abs(x).max() + 1e-9) * 10 ** (-3 / 20)
            fade = min(len(x), int(0.02 * SR))
            x[-fade:] *= np.linspace(1, 0, fade)
        x = np.clip(x, -1, 1)
        wav = os.path.join(dst, name + ".wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-c:a", "libvorbis", "-q:a", "3", "-ac", "1",
                        os.path.join(dst, name + ".ogg")], check=True)
        os.remove(wav)
        with open(os.path.join(dst, name + ".ogg.import"), "w") as f:
            f.write('[remap]\n\nimporter="oggvorbisstr"\ntype="AudioStreamOggVorbis"\n\n[params]\n\n'
                    f'loop={"true" if loop else "false"}\nloop_offset=0\nbpm=0\nbeat_count=0\nbar_beats=4\n')

    def periodic(x, n):
        """Wraps a longer render into exactly n samples (crossfaded tail)."""
        out = x[:n].copy()
        tail = x[n:n + int(0.5 * SR)]
        k = len(tail)
        out[:k] = out[:k] * np.linspace(0, 1, k) + tail * np.linspace(1, 0, k)
        return out

    # The basement's room tone: the flooded rooms' slow wash against the
    # walls (low, lapping), the building's far rumble through the slab.
    n = 20 * SR
    t = np.arange(n) / SR
    rumble = loop_noise(n, lambda f: 1.0 / np.maximum(f, 18.0) ** 1.1 / (1.0 + (f / 160.0) ** 2))
    lap = loop_noise(n, lambda f: band(f, 90, 600) + 0.25 * band(f, 600, 2500))
    lap *= 0.55 + 0.45 * np.sin(2 * math.pi * t / 5.0) ** 2 * (0.7 + 0.3 * np.sin(2 * math.pi * t / 20.0))
    save("room_loop", rumble / np.abs(rumble).max() * 0.7 + lap / np.abs(lap).max() * 0.45, loop=True)
    # Wading (your own): the water parting round your legs, a swish per
    # stride, gurgling back behind; looped at a stride period of 1.25 s
    # (the level plays it louder the faster you wade).
    n = 10 * SR
    t = np.arange(n) / SR
    sw = loop_noise(n, lambda f: band(f, 150, 1400) + 0.5 * band(f, 1400, 5000))
    gait = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * math.pi * t / 1.25)) ** 2
    trail = loop_noise(n, lambda f: band(f, 60, 400))
    trail *= 0.5 + 0.5 * np.sin(2 * math.pi * t / 1.25 + 2.0) ** 2
    save("wade_loop", sw / np.abs(sw).max() * gait + trail / np.abs(trail).max() * 0.4, loop=True)
    # Drips off the pipes into the water: a short wet tick and the splash's
    # low "plip" as broadband bursts (no tone), each a little different.
    for k in range(4):
        d = np.zeros(int(1.2 * SR))
        place(d, burst(0.012, 2500, 9000, 0.0003, 0.003, 0.8), 0.0)
        place(d, burst(0.09, 500 + 150 * k, 2600, 0.001, 0.025, 0.6), 0.004)
        save(f"drip_{k + 1}", room(d, 1.4, 0.4))
    # Gurgle: water draining in a pipe somewhere, slow irregular glugs of
    # low noise.
    for k in range(2):
        d = np.zeros(int(3.0 * SR))
        at = 0.1
        while at < 2.4:
            place(d, burst(0.18 + 0.15 * rs.random(), 70, 500, 0.02, 0.06, 0.5 + 0.5 * rs.random()), at)
            at += 0.12 + 0.3 * rs.random()
        d = filt(d, lambda f: 1.0 / (1.0 + (f / 900.0) ** 2))
        save(f"gurgle_{k + 1}", room(d, 1.8, 0.45))
    # Something heavy going into the water far off: a deep slap, the wash,
    # the room ringing; low-passed by distance.
    for k in range(2):
        d = np.zeros(int(2.5 * SR))
        place(d, burst(0.25, 60, 900, 0.002, 0.08, 1.0), 0.0)
        place(d, burst(1.4, 200, 2400, 0.05, 0.45, 0.35), 0.03)
        d = filt(d, lambda f: 1.0 / (1.0 + (f / (900.0 + 400 * k)) ** 2))
        save(f"splash_far_{k + 1}", room(d, 2.2, 0.6))
    # An energised run's buzz: mains-locked 120 Hz magnetostriction (noise
    # gated at 120 Hz, so it buzzes rather than whistles) and the corona's
    # hiss over it. Periodic (4 s).
    n = 4 * SR
    t = np.arange(n) / SR
    nz = loop_noise(n, lambda f: band(f, 120, 2500) + 0.4 * band(f, 2500, 8000))
    gate = np.abs(np.sin(2 * math.pi * 60.0 * t)) ** 6
    hiss = loop_noise(n, lambda f: band(f, 3000, 10000))
    body = loop_noise(n, lambda f: band(f, 90, 400))
    save("buzz_loop", nz / np.abs(nz).max() * (0.25 + gate) + hiss / np.abs(hiss).max() * 0.15
         + body / np.abs(body).max() * gate * 0.5, loop=True)
    # Arcing at the junction box: cracks (sharp broadband snaps) in uneven
    # bursts, sizzle between them.
    for k in range(4):
        d = np.zeros(int(1.0 * SR))
        at = 0.0
        for j in range(4 + 2 * k):
            place(d, burst(0.006 + 0.01 * rs.random(), 600, 12000, 0.0002, 0.002 + 0.004 * rs.random(),
                           0.5 + 0.5 * rs.random()), at)
            place(d, burst(0.08, 1500, 9000, 0.002, 0.03, 0.18), at + 0.002)
            at += 0.015 + 0.09 * rs.random() ** 2
        save(f"arc_{k + 1}", room(d, 1.2, 0.25))
    # The breaker resetting (the recloser closing in): the mechanism's
    # clunk, heavy and metallic, through the wall; and tripping: a sharper
    # bang and the arc chute's crack.
    d = np.zeros(int(1.6 * SR))
    place(d, burst(0.03, 1500, 7000, 0.0005, 0.006, 0.5), 0.0)
    place(d, burst(0.22, 50, 450, 0.001, 0.06, 1.0), 0.004)
    place(d, burst(0.12, 400, 2600, 0.001, 0.035, 0.45), 0.008)
    save("relay_close", room(d, 1.6, 0.4))
    d = np.zeros(int(1.6 * SR))
    place(d, burst(0.012, 800, 12000, 0.0002, 0.003, 1.0), 0.0)
    place(d, burst(0.18, 60, 600, 0.0008, 0.05, 0.9), 0.002)
    place(d, burst(0.25, 2000, 9000, 0.002, 0.08, 0.25), 0.004)
    save("relay_trip", room(d, 1.6, 0.4))
    # Caught: the arc through you (a big snap, a roaring buzz cut short).
    d = np.zeros(int(1.4 * SR))
    place(d, burst(0.02, 400, 14000, 0.0002, 0.006, 1.0), 0.0)
    bz = loop_noise(int(0.9 * SR), lambda f: band(f, 100, 4000))
    bz *= np.abs(np.sin(2 * math.pi * 60 * np.arange(len(bz)) / SR)) ** 4 + 0.3
    place(d, bz / np.abs(bz).max() * env(len(bz), 0.005, 0.5) * 0.8, 0.01)
    save("shock", room(d, 1.2, 0.3))
    # The water closing over where something stood (the figure gone): a
    # soft heavy wash.
    d = np.zeros(int(2.0 * SR))
    place(d, burst(1.2, 120, 1600, 0.15, 0.4, 0.8), 0.0)
    save("wash", room(d, 1.8, 0.5))
    # The hatch: the Backrooms' fluorescent hum leaking down (the way out),
    # a ballast's 120 Hz buzz behind a slab.
    n = 6 * SR
    t = np.arange(n) / SR
    hb = loop_noise(n, lambda f: band(f, 100, 1600))
    hb *= 0.3 + np.abs(np.sin(2 * math.pi * 60 * t)) ** 4
    save("hatch_hum", filt(hb, lambda f: 1.0 / (1.0 + (f / 1200.0) ** 2)), loop=True)
    # Climbing the ladder out: wet hands and boots on steel rungs, water
    # streaming off you.
    d = np.zeros(int(3.0 * SR))
    for j in range(6):
        place(d, burst(0.06, 300, 3500, 0.001, 0.02, 0.8), 0.1 + j * 0.45)
        place(d, burst(0.05, 1500, 6000, 0.001, 0.012, 0.4), 0.12 + j * 0.45)
    place(d, burst(2.4, 400, 4000, 0.3, 0.9, 0.25), 0.0)
    save("climb", room(d, 1.4, 0.35))
    print("sounds done")


if "--textures" in sys.argv:
    make_textures(sys.argv[sys.argv.index("--textures") + 1])
    sys.exit(0)
if "--sounds" in sys.argv:
    make_sounds(os.path.join(OUT, "audio"))
    sys.exit(0)


# ================================================================= kits ===

import bpy  # noqa: E402
import numpy as np  # noqa: E402
sys.path.insert(0, os.path.join(HERE, ".."))
import level_kit as K  # noqa: E402

# The stairwell's own geometry (stairwell.py, up to its run lines): flights,
# landings, guards, rails, walls, the door frame, its wall fixture.
_SW_PATH = os.path.join(HERE, "stairwell.py")
SWN = {"__file__": _SW_PATH, "__name__": "stairwell_geometry"}
_src = open(_SW_PATH).read()
exec(compile(_src[:_src.index("\nsamples = int(")], _SW_PATH, "exec"), SWN)


def declare_materials():
    K.material("cmu", (0.40, 0.385, 0.35), rough=0.85)
    K.material("slab", (0.29, 0.28, 0.26), rough=0.9)
    K.material("metal", (0.15, 0.17, 0.16), rough=0.5)
    K.material("panel", (0.36, 0.37, 0.36), rough=0.45)
    K.material("signs", (0.10, 0.14, 0.25), rough=0.5)
    # (the stairwell's textured surfaces, for the stair kit)
    K.material("concrete", (0.27, 0.265, 0.25), rough=0.8)
    K.material("cmu_paint", (0.47, 0.465, 0.43), rough=0.85)
    K.material("door_paint", (0.16, 0.19, 0.21), rough=0.5)
    K.material("sign_plate", (0.05, 0.07, 0.14), rough=0.4)
    # untextured (merged into "paint")
    K.material("frame", (0.10, 0.11, 0.12), rough=0.5)
    K.material("rail", (0.035, 0.035, 0.035), rough=0.45)
    K.material("guard", (0.13, 0.145, 0.135), rough=0.5)
    K.material("nosing", (0.82, 0.55, 0.02), rough=0.6)
    K.material("hardware", (0.55, 0.55, 0.52), rough=0.3, metal=0.9)
    K.material("vision", (0.004, 0.004, 0.005), rough=0.05)
    K.material("lamp_body", (0.72, 0.72, 0.70), rough=0.5)
    K.material("conduit", (0.45, 0.46, 0.47), rough=0.5, metal=0.6)
    K.material("black", (0.02, 0.02, 0.02), rough=0.7)
    K.material("galv", (0.42, 0.43, 0.42), rough=0.45, metal=0.7)        # galvanised tray, hangers, strut
    K.material("pipe_water", (0.07, 0.22, 0.09), rough=0.5)              # ANSI A13.1: water, green
    K.material("pipe_fire", (0.40, 0.03, 0.02), rough=0.5)               # fire sprinkler, red
    K.material("pipe_steam", (0.55, 0.50, 0.40), rough=0.8)              # lagged (insulation jacket)
    K.material("cable", (0.02, 0.02, 0.02), rough=0.6)
    K.material("boiler", (0.20, 0.24, 0.22), rough=0.6)
    K.material("pump_blue", (0.05, 0.12, 0.30), rough=0.5)
    K.material("ladder", (0.55, 0.42, 0.04), rough=0.6)                  # safety yellow, worn
    K.material("shelf", (0.30, 0.31, 0.30), rough=0.5, metal=0.5)
    K.material("box_dark", (0.12, 0.09, 0.06), rough=0.9)                # wet cartons on the shelves
    K.material("guard_cast", (0.07, 0.07, 0.07), rough=0.5)              # the jars' cast guards
    K.material("glass_dead", (0.06, 0.06, 0.055), rough=0.1)
    K.material("em_body", (0.70, 0.70, 0.68), rough=0.5)
    K.material("void", (0.0, 0.0, 0.0), rough=1.0)
    K.material("debris", (0.18, 0.16, 0.13), rough=0.9)
    # lamps (emission is a token: the bake's light comes from the lights)
    K.material("jar_g0", (1.0, 0.9, 0.75), emit=0.001, group=0)
    K.material("jar_g1", (1.0, 0.9, 0.75), emit=0.001, group=1)
    K.material("jar_g2", (1.0, 0.9, 0.75), emit=0.001, group=2)
    for i, e in enumerate(FL.EMERGENCY):
        K.material("em_lens%d" % i, (e["level"],) * 3, emit=0.001, group=3)
    K.material("hatch_glow", (1.0, 0.86, 0.55), emit=0.001)
    # (the stairwell's fixture names, so its code can be called as is)
    K.material("lamp_main", (1.0, 1.0, 1.0), emit=0.001, group=3)
    K.material("lamp_half", (1.0, 1.0, 1.0), emit=0.001, group=3)
    K.material("lamp_dead", (0.10, 0.10, 0.10), rough=0.2)
    # the lamps' own surfaces let their light through in the bake (the
    # lights sit inside them)
    for n, d in K.MATS.items():
        if d["emit"] and n != "hatch_glow":
            bpy.data.materials[n].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.0


# --------------------------------------------------------------- helpers ---

class KitB:
    """A kit's geometry, collision and lights (built before any bake, so
    every kit can be baked with all the others in the scene)."""

    def __init__(self, name, lm):
        self.name = name
        self.lm = lm
        self.b = K.Builder()
        self.cols = []
        self.lights = []        # (kind, loc, watts, color, group, extra)


KITS = {}
LIGHTS = []


def kit(name):
    return KITS[name]


def col(k, size, loc, rz=0.0):
    k.cols.append((size, loc, rz))


def oq(b, pts, m, toward):
    b.oquad(pts, m, toward)


def space_kit(sid):
    return KITS[FL.SPACES[sid]["kit"]]


def wall_face(b, sid, side, at, lo, hi, z0, z1, m):
    x0, y0, x1, y1 = FL.SPACES[sid]["rect"]
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    if side in ("N", "S"):
        oq(b, [(lo, at, z0), (hi, at, z0), (hi, at, z1), (lo, at, z1)], m, c)
    else:
        oq(b, [(at, lo, z0), (at, hi, z0), (at, hi, z1), (at, lo, z1)], m, c)


def wall_col(k, side, at, lo, hi, z0, z1):
    out = {"N": 1, "S": -1, "E": 1, "W": -1}[side]
    if side in ("N", "S"):
        col(k, (hi - lo + 0.02, WT, z1 - z0), ((lo + hi) / 2, at + out * WT / 2, (z0 + z1) / 2))
    else:
        col(k, (WT, hi - lo + 0.02, z1 - z0), (at + out * WT / 2, (lo + hi) / 2, (z0 + z1) / 2))


def light(kind, loc, watts, color=(1.0, 1.0, 1.0), group=-1, **kw):
    LIGHTS.append((kind, loc, watts, color, group, kw))


# ------------------------------------------------------------ the spaces ---

def build_space(sid):
    s = FL.SPACES[sid]
    k = space_kit(sid)
    b = k.b
    x0, y0, x1, y1 = s["rect"]
    ceil = s["ceil"]
    if s["kind"] == "stair":
        return
    # walls (CMU), from just under the water to the slab
    for side, at, lo, hi in FL.walls(sid):
        wall_face(b, sid, side, at, lo, hi, Z0, ceil, "cmu")
        wall_col(k, side, at, lo, hi, -0.3, ceil + 0.2)
    # slab soffit
    oq(b, [(x0, y0, ceil), (x1, y0, ceil), (x1, y1, ceil), (x0, y1, ceil)], "slab", ((x0 + x1) / 2, (y0 + y1) / 2, 0))
    # floor (collision only: the water hides it)
    col(k, (x1 - x0 + 0.4, y1 - y0 + 0.4, 0.4), ((x0 + x1) / 2, (y0 + y1) / 2, FLOOR - 0.2))


def build_doors():
    for d in FL.DOORS:
        (ax, ay), (bx, by) = FL.door_span(d)
        cx, cy = d["c"]
        sa, sb = FL.SPACES[d["a"]], FL.SPACES[d["b"]]
        k = space_kit(d["b"] if d["a"] == "S" else d["a"])
        b = k.b
        # (doors here all sit in walls running along x)
        ya, yb = cy + WT / 2, cy - WT / 2            # the north face, the south face
        north, south = (sa, sb) if sa["rect"][1] > sb["rect"][1] else (sb, sa)
        zf = min(north["floor"], south["floor"]) if d["id"] != "stair" else 0.0
        zt = FLOOR + DOOR_H if d["id"] != "stair" else DOOR_H
        d0, d1 = ax, bx
        zlo = Z0 if d["id"] != "stair" else Z0 - 0.15
        # reveal: the jambs and head through the wall
        oq(b, [(d0, yb, zlo), (d0, ya, zlo), (d0, ya, zt), (d0, yb, zt)], "frame", (cx, cy, 1.0))
        oq(b, [(d1, yb, zlo), (d1, ya, zlo), (d1, ya, zt), (d1, yb, zt)], "frame", (cx, cy, 1.0))
        oq(b, [(d0, yb, zt), (d1, yb, zt), (d1, ya, zt), (d0, ya, zt)], "frame", (cx, cy, 0.0))
        # header walls over the opening, each side up to its own slab (the
        # stair's side is the stairwell kit's wall)
        for face, sp, sgn in ((ya, north, 1), (yb, south, -1)):
            if sp["kind"] == "stair":
                continue
            kk = KITS[sp["kit"]]
            oq(kk.b, [(d0, face, zt), (d1, face, zt), (d1, face, sp["ceil"]), (d0, face, sp["ceil"])], "cmu",
               (cx, face + sgn, zt + 0.3))
            # the frame's face trim
            f = 2 * IN
            kk.b.box((f, 0.02, zt - zlo + f), (d0 - f / 2, face + sgn * 0.01, (zlo + zt + f) / 2), "frame")
            kk.b.box((f, 0.02, zt - zlo + f), (d1 + f / 2, face + sgn * 0.01, (zlo + zt + f) / 2), "frame")
            kk.b.box((DOOR_W + 2 * f, 0.02, f), (cx, face + sgn * 0.01, zt + f / 2), "frame")
        # the sign over it, on the corridor side
        if d.get("sign"):
            corr, face, sgn = (south, yb, -1) if north["kind"] in ("room", "stair") else (north, ya, 1)
            idx = [i for i, sgn_ in enumerate(SIGNS) if " ".join(sgn_[0]).startswith(d["sign"].split()[0])]
            if idx:
                kk = KITS[corr["kit"]] if corr["kind"] != "stair" else k
                sign_plate(kk.b, idx[0], (cx, face + sgn * 0.012, zt + 0.22), 0.36, 0.18, sgn)
        # the leaf: open into the room (into the stair for the stair door),
        # hinged on the west jamb
        into = 1 if d["id"] == "stair" else (1 if north["kind"] == "room" else -1)
        ang = math.radians(98 if d["id"] != "pump" else 84)
        hx, hy = d0, cy + into * WT / 2
        lb = K.Builder()
        lb.box((DOOR_W - 0.006, 0.045, DOOR_H - 0.006), (DOOR_W / 2, 0.0, DOOR_H / 2), "metal")
        lb.box((0.13, 0.04, 0.02), (DOOR_W - 0.13, -into * 0.04, 1.0), "hardware")
        lb.box((0.28, 0.06, 0.06), (0.22, into * 0.05, DOOR_H - 0.08), "hardware")       # closer
        rz = into * ang
        from mathutils import Matrix
        m = Matrix.Translation((hx, hy, zf)) @ Matrix.Rotation(rz, 4, "Z")
        b.place(lb, m)
        lc = (hx + math.cos(rz) * DOOR_W / 2, hy + math.sin(rz) * DOOR_W / 2, zf + DOOR_H / 2)
        col(k, (DOOR_W, 0.05, DOOR_H), lc, rz)


def sign_plate(b, idx, c, w, h, face):
    """A sign from the atlas (plate idx) centred at c on a wall facing
    `face` (+1 north, -1 south, or a normal (nx, ny))."""
    nx, ny = (0, face) if not isinstance(face, tuple) else face
    tx, ty = ny, -nx                    # the reader's left to right... from their left: see below
    x, y, z = c
    b.box((w + 0.012 if ny else 0.006, 0.006 if ny else w + 0.012, h + 0.012), (x - nx * 0.004, y - ny * 0.004, z), "frame")
    # corners from the reader's left (facing the sign, looking along -n, the
    # reader's right is (-ny, nx)... so their left is (ny, -nx))
    pts = [(x + tx * w / 2, y + ty * w / 2, z - h / 2), (x - tx * w / 2, y - ty * w / 2, z - h / 2),
           (x - tx * w / 2, y - ty * w / 2, z + h / 2), (x + tx * w / 2, y + ty * w / 2, z + h / 2)]
    oq(b, pts, "signs", (x + nx, y + ny, z))
    SIGN_QUADS.append((pts, idx))


SIGN_QUADS = []


def sign_uvs(vis):
    """Each sign quad's corners onto its plate in the atlas."""
    me = vis.data
    if "signs" not in [m.name for m in me.materials]:
        return
    mi = [m.name for m in me.materials].index("signs")
    uv = me.uv_layers["uv"]
    for p in me.polygons:
        if p.material_index != mi:
            continue
        cen = sum((me.vertices[v].co for v in p.vertices), start=type(me.vertices[0].co)((0, 0, 0))) / len(p.vertices)
        best = None
        for pts, idx in SIGN_QUADS:
            cx = sum(q[0] for q in pts) / 4
            cy = sum(q[1] for q in pts) / 4
            cz = sum(q[2] for q in pts) / 4
            dd = (cen.x - cx) ** 2 + (cen.y - cy) ** 2 + (cen.z - cz) ** 2
            if best is None or dd < best[0]:
                best = (dd, pts, idx)
        _, pts, idx = best
        u0, v1 = (idx % 4) / 4.0, 1.0 - (idx // 4) / 2.0
        a, b_, c = (np.array(q) for q in pts[:3])
        ex, ez = b_ - a, c - b_
        for li in p.loop_indices:
            v = np.array(me.vertices[me.loops[li].vertex_index].co)
            s = np.dot(v - a, ex) / np.dot(ex, ex)
            t = np.dot(v - b_, ez) / np.dot(ez, ez)
            uv.data[li].uv = (u0 + (0.01 + 0.98 * s) * 0.25, v1 - 0.5 + (0.02 + 0.96 * t) * 0.5)


# -------------------------------------------------------------- services ---

def jar(b, x, y, zc, m, broken=False):
    """A jelly jar on the slab: cast box, glass globe, guard (bars)."""
    b.cyl(0.07, 0.07, 0.06, (x, y, zc - 0.03), "guard_cast", segs=10)
    if not broken:
        b.cyl(JAR_GLOBE_R, JAR_GLOBE_R * 0.9, 0.15, (x, y, zc - 0.135), m, segs=10)
    for a in range(4):
        th = a * math.pi / 2 + 0.4
        b.box((0.008, 0.008, 0.17), (x + math.cos(th) * 0.068, y + math.sin(th) * 0.068, zc - 0.14), "guard_cast")
    b.cyl(0.07, 0.07, 0.01, (x, y, zc - 0.22), "guard_cast", segs=10, caps=True)


def run_lines():
    """The service lines (tray side, pipe side) along each corridor line:
    (axis, at, lo, hi): rows A, B, C along x; columns W, M, E along y."""
    a, b_, c = FL.YA, FL.YB, FL.YC
    h = CW / 2
    return [("x", a, FL.XW - h, FL.XE + h), ("x", b_, FL.XW - h, FL.XE + h), ("x", c, FL.XW - h, FL.XE + h),
            ("y", FL.XW, b_ - h, a + h), ("y", FL.XM, c - h, a + h), ("y", FL.XE, c - h, a + h)]


def in_space(x, y):
    for sid, s in FL.SPACES.items():
        x0, y0, x1, y1 = s["rect"]
        if x0 - 1e-3 <= x <= x1 + 1e-3 and y0 - 1e-3 <= y <= y1 + 1e-3:
            return sid
    return None


def tray_and_pipes():
    """Galvanised ladder tray on one side, two or three pipes on the other,
    hung from the slab on threaded rod; the energisable runs' tray down in
    the water (the circuit's cables in it)."""
    h = CW / 2
    for axis, at, lo, hi in run_lines():
        # split along the line by space (each piece into its space's kit)
        stops = sorted({lo, hi} | {v for sid, s in FL.SPACES.items() if s["kind"] in ("corridor", "junction")
                                   for v in ((s["rect"][0], s["rect"][2]) if axis == "x" else (s["rect"][1], s["rect"][3]))
                                   if lo < v < hi})
        for u0, u1 in zip(stops, stops[1:]):
            um = (u0 + u1) / 2
            p = (um, at) if axis == "x" else (at, um)
            sid = in_space(*p)
            if sid is None or FL.SPACES[sid]["kind"] not in ("corridor", "junction"):
                continue
            k = space_kit(sid)
            b = k.b
            vertical = axis == "y"
            zt = FL.TRAY_Z - (0.16 if vertical else 0.0)      # (crossing lines at two heights)
            zp = FL.PIPE_Z - (0.18 if vertical else 0.0)
            tray_off = h - 0.32
            pipe_off = -(h - 0.22)

            def P(u, off, z):
                return (u, at + off, z) if not vertical else (at + off, u, z)
            zone = FL.ZONE_OF.get(sid, -1)
            ceil = FL.SPACES[sid]["ceil"]
            if zone >= 0 and FL.SPACES[sid]["kind"] == "corridor":
                # the tray's hangers gave way: it hangs from the first one
                # down into the water, its cables trailing out along the run
                ua, ub = u0 + 0.3, u1 - 0.3
                z_top = zt
                for i in range(10):
                    t0, t1 = i / 10, (i + 1) / 10
                    za = z_top + (WATER - 0.25 - z_top) * min(1.0, t0 * 2.2)
                    zb = z_top + (WATER - 0.25 - z_top) * min(1.0, t1 * 2.2)
                    ua_ = ua + (ub - ua) * t0
                    ub_ = ua + (ub - ua) * t1
                    for side in (-0.15, 0.15):
                        b.tube([P(ua_, tray_off + side, za), P(ub_, tray_off + side, zb)], 0.012, "galv", segs=4)
                    b.tube([P(ua_, tray_off, za - 0.02), P(ub_, tray_off, zb - 0.02)], 0.035, "cable", segs=6)
                # rungs
                n = int((ub - ua) / 0.3)
                for i in range(n):
                    t = (i + 0.5) / n
                    z = z_top + (WATER - 0.25 - z_top) * min(1.0, t * 2.2)
                    u = ua + (ub - ua) * t
                    b.tube([P(u, tray_off - 0.15, z), P(u, tray_off + 0.15, z)], 0.008, "galv", segs=4)
                # broken rods hanging from the slab
                for t in (0.45, 0.8):
                    u = ua + (ub - ua) * t
                    b.tube([P(u, tray_off - 0.17, ceil), P(u, tray_off - 0.17, ceil - 0.5)], 0.006, "galv", segs=4)
                # the run's cables still on hangers back to the junction
                b.tube([P(u0, tray_off, zt + 0.02), P(ua, tray_off, zt + 0.02)], 0.035, "cable", segs=6)
            else:
                for side in (-0.15, 0.15):
                    b.box((u1 - u0, 0.025, 0.08) if not vertical else (0.025, u1 - u0, 0.08), P(um, tray_off + side, zt),
                          "galv")
                n = max(1, int((u1 - u0) / 0.3))
                for i in range(n):
                    u = u0 + (u1 - u0) * (i + 0.5) / n
                    b.box((0.02, 0.3, 0.015) if not vertical else (0.3, 0.02, 0.015), P(u, tray_off, zt - 0.03), "galv")
                b.box((u1 - u0, 0.24, 0.05) if not vertical else (0.24, u1 - u0, 0.05), P(um, tray_off, zt + 0.01),
                      "cable")
                for i in range(max(1, int((u1 - u0) / 1.5))):
                    u = u0 + (u1 - u0) * (i + 0.5) / max(1, int((u1 - u0) / 1.5))
                    for side in (-0.17, 0.17):
                        b.tube([P(u, tray_off + side, zt - 0.05), P(u, tray_off + side, ceil)], 0.006, "galv", segs=4)
            # pipes: domestic water (green), fire main (red), a lagged
            # heating line; strut hangers
            for off, r, m, dz in ((pipe_off, 0.057, "pipe_fire", 0.0), (pipe_off + 0.2, 0.045, "pipe_water", 0.03),
                                  (pipe_off + 0.42, 0.075, "pipe_steam", 0.08)):
                b.tube([P(u0, off, zp + dz), P(u1, off, zp + dz)], r, m, segs=10)
            for i in range(max(1, int((u1 - u0) / 2.0))):
                u = u0 + (u1 - u0) * (i + 0.5) / max(1, int((u1 - u0) / 2.0))
                b.box((0.04, 0.6, 0.04) if not vertical else (0.6, 0.04, 0.04), P(u, pipe_off + 0.22, zp - 0.09), "galv")
                for off in (pipe_off - 0.06, pipe_off + 0.5):
                    b.tube([P(u, off, zp - 0.09), P(u, off, ceil)], 0.006, "galv", segs=4)


def lamps():
    for l in FL.LAMPS:
        x, y = l["p"]
        k = space_kit(l["space"])
        g = l["g"]
        m = f"jar_g{g}" if g >= 0 else "glass_dead"
        zc = FL.SPACES[l["space"]]["ceil"]
        jar(k.b, x, y, zc, m, l["broken"])
        k.b.tube([(x, y, zc - 0.01), (x + 0.4, y, zc - 0.01)], 0.01, "conduit", segs=5)
        if g >= 0:
            light("POINT", (x, y, zc - 0.14), JAR_W, (1.0, 0.82, 0.62), g, radius=0.05)
    for e in FL.EMERGENCY:
        x, y = e["p"]
        nx, ny = e["n"]
        z = e["z"]
        sid = in_space(x + nx * 0.05, y + ny * 0.05)
        k = space_kit(sid)
        b = k.b
        # the battery box on the wall, two round heads aimed down the space
        lens = "em_lens%d" % FL.EMERGENCY.index(e)
        b.box((0.30 if ny else 0.10, 0.10 if ny else 0.30, 0.12), (x + nx * 0.05, y + ny * 0.05, z), "em_body")
        for s in (-1, 1):
            hx = x + nx * 0.10 + (s * 0.09 if ny else 0)
            hy = y + ny * 0.10 + (0 if ny else s * 0.09)
            # each head aimed out and 30 degrees down the space, a little apart
            aim = math.atan2(ny, nx) + s * 0.45
            dx, dy = math.cos(aim), math.sin(aim)
            rot = (math.radians(60), 0, aim - math.pi / 2)       # (-Z turned to (dx, dy) and down 30 degrees)
            b.cyl(0.04, 0.035, 0.05, (hx, hy, z + 0.10), "em_body", segs=10, rot=rot)
            b.cyl(EM_LENS_R, EM_LENS_R, 0.008, (hx + dx * 0.022, hy + dy * 0.022, z + 0.10 - 0.013), lens, segs=10,
                  rot=rot)
            light("SPOT", (hx + dx * 0.035, hy + dy * 0.035, z + 0.08), EM_W * e["level"], (1.0, 1.0, 1.0), 3,
                  angle=110.0, rot=rot)
    # the hatch: the Backrooms' light coming down (always on)
    hx, hy = FL.HATCH["c"]
    ceil = FL.SPACES["PUMP"]["ceil"]
    light("AREA", (hx, hy, ceil + FL.HATCH["slab"] + 0.02), math.pi * HATCH_NITS * 0.76 * 0.76 / UNIT,
          (1.0, 0.86, 0.55), -1, size=(0.76, 0.76))


def junction_boxes():
    """Where each circuit goes into the water: a pull box on the wall at the
    waterline, its cover hanging open, cables out of it into the water."""
    for c in FL.CIRCUITS:
        for bx, by, nx, ny in c["boxes"]:
            sid = in_space(bx + nx * 0.3, by + ny * 0.3)
            b = space_kit(sid).b
            z = WATER + 0.18
            w, d, hgt = 0.45, 0.2, 0.55
            tx, ty = -ny, nx                       # along the wall
            cx, cy = bx + nx * d / 2, by + ny * d / 2
            b.box((d if nx else w, w if nx else d, hgt), (cx, cy, z), "panel")
            # the cover, hanging open on its hinge side, swung back 110 degrees
            hx, hy = bx + nx * d + tx * w / 2, by + ny * d + ty * w / 2
            ang = math.atan2(ty, tx) + math.radians(70)
            b.box((w, 0.015, hgt * 0.96), (hx + math.cos(ang) * w / 2, hy + math.sin(ang) * w / 2, z - 0.03), "panel",
                  rot=(0, 0, ang))
            b.box((d * 0.9 if nx else w * 0.9, w * 0.9 if nx else d * 0.9, 0.01), (cx + nx * 0.005, cy + ny * 0.005, z),
                  "black")
            # conduit up to the tray, cables out of the bottom into the water
            b.tube([(cx, cy, z + hgt / 2), (cx, cy, FL.TRAY_Z)], 0.02, "conduit", segs=6)
            for i in range(3):
                o = (i - 1) * 0.08
                b.tube([(cx + tx * o, cy + ty * o, z - hgt / 2), (cx + tx * o * 1.5 + nx * 0.2, cy + ty * o * 1.5 + ny * 0.2,
                                                                 WATER - 0.02),
                        (cx + tx * o * 2 + nx * 0.4, cy + ty * o * 2 + ny * 0.4, WATER - 0.4)], 0.014, "cable", segs=5)
            sign_plate(b, 4, (bx + nx * 0.004, by + ny * 0.004, z + hgt / 2 + 0.14), 0.3, 0.15, (nx, ny))


# ------------------------------------------------------------- the rooms ---

def boiler_room():
    s = FL.SPACES["BOILER"]
    k = KITS[s["kit"]]
    b = k.b
    ceil = s["ceil"]
    for bx, y0, y1 in ((-3.6, -7.6, -4.4), (0.2, -7.4, -4.2)):
        r = 0.65
        zc = FLOOR + 0.95
        b.cyl(r, r, y1 - y0, (bx, (y0 + y1) / 2, zc), "boiler", segs=24, rot=(math.pi / 2, 0, 0))
        b.cyl(r + 0.02, r + 0.02, 0.06, (bx, y1, zc), "frame", segs=24, rot=(math.pi / 2, 0, 0))
        b.cyl(r + 0.02, r + 0.02, 0.06, (bx, y0, zc), "frame", segs=24, rot=(math.pi / 2, 0, 0))
        # burner on the front, flue up from the back into the breeching
        b.box((0.5, 0.5, 0.55), (bx, y1 + 0.3, zc), "pump_blue")
        b.cyl(0.18, 0.18, ceil - 0.35 - (zc + r), (bx, y0 + 0.4, (ceil - 0.35 + zc + r) / 2), "pipe_steam", segs=14)
        b.box((0.45, 0.45, 0.3), (bx, y0 + 0.4, ceil - 0.25), "frame")
        # pipes off the top
        b.tube([(bx + 0.2, (y0 + y1) / 2, zc + r), (bx + 0.2, (y0 + y1) / 2, FL.PIPE_Z + 0.4)], 0.06, "pipe_steam", segs=10)
        col(k, (2 * r + 0.1, y1 - y0 + 0.6, 2.2), (bx, (y0 + y1) / 2 + 0.15, FLOOR + 1.1))
    # the breeching along the room to the north wall
    b.box((4.4, 0.5, 0.5), (-1.7, -8.0 + 0.4 + 0.0, ceil - 0.25), "frame")
    # headers and an expansion tank on the east side
    b.tube([(2.4, -8.6, FL.PIPE_Z + 0.3), (2.4, -2.6, FL.PIPE_Z + 0.3)], 0.08, "pipe_steam", segs=10)
    b.tube([(2.8, -8.6, FL.PIPE_Z + 0.1), (2.8, -2.6, FL.PIPE_Z + 0.1)], 0.06, "pipe_water", segs=10)
    b.cyl(0.35, 0.35, 1.2, (4.2, -3.2, ceil - 0.55), "boiler", segs=16, rot=(math.pi / 2, 0, 0))
    # two circulating pumps on a pad (their tops out of the water)
    for py in (-5.2, -6.4):
        b.box((0.5, 0.5, 1.15), (4.2, py, FLOOR + 0.58), "pump_blue")
        b.cyl(0.13, 0.13, 0.45, (4.2, py, FLOOR + 1.35), "pump_blue", segs=12)
        b.tube([(4.2, py, FLOOR + 1.0), (2.8, py, FL.PIPE_Z + 0.1)], 0.05, "pipe_water", segs=8)
        col(k, (0.6, 0.6, 1.6), (4.2, py, FLOOR + 0.8))


def storage_room():
    s = FL.SPACES["STORE"]
    k = KITS[s["kit"]]
    b = k.b
    x0, y0, x1, y1 = s["rect"]
    rng = random.Random(4203)
    # steel shelving down both long walls (36 x 18 in units, 84 in high)
    for xs in (x0 + 0.25, x1 - 0.25):
        y = y0 + 0.3
        while y + 0.92 < y1 - 1.6:
            for px in (-0.22, 0.22):
                for py in (0.0, 0.91):
                    b.box((0.03, 0.03, 2.13), (xs + px, y + py, FLOOR + 1.065), "shelf")
            for lv in (0.15, 0.6, 1.05, 1.5, 1.95):
                z = FLOOR + lv
                b.box((0.46, 0.92, 0.02), (xs, y + 0.455, z), "shelf")
                if z > WATER - 0.1 and rng.random() < 0.75:
                    for j in range(rng.randint(1, 3)):
                        bw = rng.uniform(0.25, 0.4)
                        b.box((0.38, bw, rng.uniform(0.2, 0.3)), (xs, y + 0.1 + j * 0.3 + bw / 2, z + 0.14), "box_dark",
                              rot=(0, 0, rng.uniform(-0.1, 0.1)))
            col(k, (0.5, 0.95, 2.2), (xs, y + 0.455, FLOOR + 1.1))
            y += 1.0
    # one unit toppled across the back of the room, half under water
    b.box((0.46, 0.92, 0.02), (x0 + 4.0, y0 + 0.9, WATER + 0.18), "shelf", rot=(0.0, 1.2, 0.3))
    for px in (-0.22, 0.22):
        b.box((2.13, 0.03, 0.03), (x0 + 4.0 + px * 0.3, y0 + 0.6 + px, WATER + 0.05), "shelf", rot=(0, -0.1, 0.3))


def elec_room():
    s = FL.SPACES["ELEC"]
    k = KITS[s["kit"]]
    b = k.b
    x0, y0, x1, y1 = s["rect"]
    # the switchboard: five 36 in sections, 90 in high, along the east wall
    for i in range(5):
        y = y0 + 0.9 + i * 0.92
        b.box((0.6, 0.9, 2.29), (x1 - 0.32, y, FLOOR + 1.145), "panel")
        for j in range(4):
            b.box((0.012, 0.6, 0.03), (x1 - 0.63, y, FLOOR + 1.5 + j * 0.13), "frame")
        b.box((0.012, 0.12, 0.2), (x1 - 0.63, y + 0.3, FLOOR + 1.3), "black")
    col(k, (0.65, 4.7, 2.4), (x1 - 0.32, y0 + 0.9 + 1.84, FLOOR + 1.2))
    sign_plate(b, 4, (x1 - 0.627, y0 + 2.75, FLOOR + 2.0), 0.36, 0.18, (-1, 0))
    # a dry-type transformer in its ventilated enclosure
    b.box((1.4, 1.0, 1.7), (x0 + 1.2, y0 + 1.6, FLOOR + 0.85), "panel")
    for j in range(6):
        b.box((1.2, 0.012, 0.03), (x0 + 1.2, y0 + 2.105, FLOOR + 1.05 + j * 0.1), "frame")
    col(k, (1.5, 1.1, 1.9), (x0 + 1.2, y0 + 1.6, FLOOR + 0.95))
    # panelboards on the north wall
    for px in (-1.0, 0.0, 1.6):
        b.box((0.51, 0.15, 1.2), (px, y1 - 0.08, FLOOR + 1.65), "panel")
    # bus duct up out of the switchboard
    b.box((0.3, 0.3, s["ceil"] - FLOOR - 2.29), (x1 - 0.32, y0 + 2.75, (s["ceil"] + FLOOR + 2.29) / 2), "panel")


def pump_room():
    s = FL.SPACES["PUMP"]
    k = KITS[s["kit"]]
    b = k.b
    x0, y0, x1, y1 = s["rect"]
    ceil = s["ceil"]
    # duplex sump pumps: motors on a pit cover, discharge pipes up and out
    for px in (16.3, 17.6):
        b.cyl(0.18, 0.18, 0.55, (px, -24.4, WATER + 0.25), "pump_blue", segs=14)
        b.cyl(0.05, 0.05, ceil - WATER - 0.4, (px, -24.4, (ceil + WATER + 0.4) / 2 - 0.1), "pipe_water", segs=8)
        col(k, (0.45, 0.45, 2.0), (px, -24.4, FLOOR + 1.0))
    b.box((2.2, 1.2, 0.08), (16.95, -24.4, WATER - 0.05), "galv")
    b.tube([(16.3, -24.4, ceil - 0.3), (19.0, -24.4, ceil - 0.3)], 0.05, "pipe_water", segs=8)
    b.tube([(17.6, -24.4, ceil - 0.3), (17.6, -20.2, ceil - 0.3)], 0.05, "pipe_water", segs=8)
    # the control panel and a float switch cable
    b.box((0.5, 0.2, 0.7), (18.85, -22.4, FLOOR + 1.85), "panel")
    # the fixed ladder (OSHA 1910.23: rungs 12 in apart, 16 in clear between
    # rails, 7 in from the wall) up through the hatch
    lx, ly = FL.LADDER["x"], FL.LADDER["y"]
    top = ceil + FL.HATCH["slab"] + 1.07
    for sx in (-0.23, 0.23):
        b.box((0.06, 0.012, top - FLOOR), (lx + sx, ly + 0.19, (top + FLOOR) / 2), "ladder")
        for zz in (0.6, 1.6, 2.6):
            b.box((0.05, 0.19, 0.04), (lx + sx, ly + 0.095, FLOOR + zz + 0.3), "ladder")
    z = FLOOR + 0.3
    while z < top - 0.1:
        b.cyl(0.0125, 0.0125, 0.46, (lx, ly + 0.18, z), "ladder", segs=6, rot=(0, math.pi / 2, 0))
        z += 0.3048
    col(k, (0.6, 0.12, 2.6), (lx, ly + 0.2, FLOOR + 1.3))
    # the hatch: a hole through the slab, its lid standing open, the room
    # above (a glowing box: the Backrooms' light)
    hx, hy = FL.HATCH["c"]
    hs = FL.HATCH["size"][0]
    sl = FL.HATCH["slab"]
    for (ax, ay, bx2, by2, toward) in (((hx - hs / 2, hy - hs / 2, hx + hs / 2, hy - hs / 2, (hx, hy + 1))),
                                       ((hx - hs / 2, hy + hs / 2, hx + hs / 2, hy + hs / 2, (hx, hy - 1))),
                                       ((hx - hs / 2, hy - hs / 2, hx - hs / 2, hy + hs / 2, (hx + 1, hy))),
                                       ((hx + hs / 2, hy - hs / 2, hx + hs / 2, hy + hs / 2, (hx - 1, hy)))):
        oq(b, [(ax, ay, ceil), (bx2, by2, ceil), (bx2, by2, ceil + sl), (ax, ay, ceil + sl)], "slab",
           (toward[0], toward[1], ceil + sl / 2))
    # the room above, seen through the hole: its ceiling and walls lit
    oq(b, [(hx - 1.2, hy - 1.2, ceil + sl + 2.6), (hx + 1.2, hy - 1.2, ceil + sl + 2.6), (hx + 1.2, hy + 1.2, ceil + sl + 2.6),
           (hx - 1.2, hy + 1.2, ceil + sl + 2.6)], "hatch_glow", (hx, hy, ceil))
    for (ax, ay, bx2, by2) in ((hx - 1.2, hy - 1.2, hx + 1.2, hy - 1.2), (hx - 1.2, hy + 1.2, hx + 1.2, hy + 1.2),
                               (hx - 1.2, hy - 1.2, hx - 1.2, hy + 1.2), (hx + 1.2, hy - 1.2, hx + 1.2, hy + 1.2)):
        oq(b, [(ax, ay, ceil + sl), (bx2, by2, ceil + sl), (bx2, by2, ceil + sl + 2.6), (ax, ay, ceil + sl + 2.6)],
           "hatch_glow", (hx, hy, ceil + sl + 1.0))
    # the lid, standing open on its hinge (north edge)
    b.box((hs + 0.06, 0.03, hs + 0.06), (hx, hy + hs / 2 + 0.03, ceil + sl + (hs + 0.06) / 2), "galv")
    # the slab's hole cut: the ceiling quad of the room has a hole there
    # (the room's soffit is made in build_space; cover it back with four
    # strips instead: see slab_with_hole)


def slab_with_hole():
    """The pump room's soffit with the hatch opening left out."""
    s = FL.SPACES["PUMP"]
    b = KITS[s["kit"]].b
    x0, y0, x1, y1 = s["rect"]
    ceil = s["ceil"]
    hx, hy = FL.HATCH["c"]
    hs = FL.HATCH["size"][0] / 2
    c = ((x0 + x1) / 2, (y0 + y1) / 2, 0)
    for (ax, ay, bx2, by2) in ((x0, y0, x1, hy - hs), (x0, hy + hs, x1, y1), (x0, hy - hs, hx - hs, hy + hs),
                               (hx + hs, hy - hs, x1, hy + hs)):
        oq(b, [(ax, ay, ceil), (bx2, ay, ceil), (bx2, by2, ceil), (ax, by2, ceil)], "slab", c)


# ------------------------------------------------------------- the stair ---

def stair_foot():
    """B58: the stairwell's storey (its own code) with the door standing
    open into the stair, the half-landing and landing fixtures on battery;
    the storey over it (B57) dark; the flight on up from B57 choked with
    what the water brought down... (it isn't: the stack goes on up into
    the dark, as in the stairwell; a jam of debris stops you climbing it)."""
    k = KITS["fl_stair"]
    b = k.b
    door0 = SWN["door"]

    def open_door(bb, leaf=True):
        # the frame and reveal as the stairwell draws them, no leaf, no void
        d0, d1 = SWN["DOOR_X"] - DOOR_W / 2, SWN["DOOR_X"] + DOOR_W / 2
        f = 2 * IN
        bb.box((f, 0.02, DOOR_H + f), (d0 - f / 2, 0.01, (DOOR_H + f) / 2), "frame")
        bb.box((f, 0.02, DOOR_H + f), (d1 + f / 2, 0.01, (DOOR_H + f) / 2), "frame")
        bb.box((DOOR_W + 2 * f, 0.02, f), (SWN["DOOR_X"], 0.01, DOOR_H + f / 2), "frame")
    SWN["door"] = open_door
    SWN["storey"](b, ("lamp_main", "lamp_half"), False)
    SWN["door"] = door0
    from mathutils import Matrix
    for k_ in (1, 2):           # B57, B56: dark (their fixtures dead, as in the stairwell)
        up = K.Builder()
        SWN["storey"](up, ("lamp_dead", "lamp_dead"), False)
        b.place(up, Matrix.Translation((0, 0, k_ * SWN["H"])))
    # the storey under the landing: just its walls' tops going down into the
    # water (nothing to see under it)
    # the jam on the flight up from B57: a steel shelving unit wedged across
    # the flight, cartons, a chair, a length of tray
    H_ = SWN["H"]
    LM_, RUN_, FW_, SW_ = SWN["LM"], SWN["RUN"], SWN["FW"], SWN["SW"]
    zb = H_ + 0.5
    b.box((FW_ - 0.1, 0.05, 1.9), (SW_ - FW_ / 2, LM_ + 0.9, zb + 0.6), "shelf", rot=(0.55, 0.0, 0.08))
    b.box((FW_ - 0.15, 0.45, 0.04), (SW_ - FW_ / 2, LM_ + 1.0, zb + 0.95), "shelf", rot=(0.5, 0.0, 0.1))
    rng = random.Random(4204)
    for i in range(7):
        b.box((rng.uniform(0.3, 0.45), rng.uniform(0.3, 0.4), rng.uniform(0.25, 0.32)),
              (SW_ - FW_ + 0.2 + rng.random() * (FW_ - 0.4), LM_ + 0.6 + rng.random() * 1.0, zb + 0.1 + rng.random() * 0.9),
              "box_dark", rot=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(-0.6, 0.6)))
    b.tube([(SW_ - FW_ + 0.1, LM_ + 0.4, zb + 0.4), (SW_ - 0.1, LM_ + 1.6, zb + 1.3)], 0.03, "galv", segs=6)
    # the B58 fixtures' light, on battery (the stairwell's own lens, 22 %):
    # each wraparound lens ~ LENS_NITS over its 0.19 m2, Lambertian
    lens_i = SWN["LENS_NITS"] * SWN["LAMP_W"] * (0.09 + 0.10 + 0.10) * 0.22
    for (x, y, z, face) in ((SWN["DOOR_X"], 0.12, SWN["LAMP_Z"], 1), (SWN["DOOR_X"], SWN["SL"] - 0.12, SWN["LAMP_HZ"], -1)):
        light("AREA", (x, y + face * 0.115, z), math.pi * lens_i / UNIT, (1.0, 1.0, 1.0), 3, size=(0.66, 0.15),
              rot=(face * math.pi / 2, 0, 0))


# ------------------------------------------------------------- the props ---

def fittings_misc():
    """Bits along the corridors: a fire extinguisher cabinet, valves, a
    mop sink's riser, stencilled corridor names, debris caught at the
    corners."""
    rng = random.Random(4205)
    for sid, s in FL.SPACES.items():
        if s["kind"] != "corridor":
            continue
        k = space_kit(sid)
        b = k.b
        x0, y0, x1, y1 = s["rect"]
        horiz = (x1 - x0) > (y1 - y0)
        # a strip of flotsam caught along one wall at the waterline
        for i in range(int(max(x1 - x0, y1 - y0) / 1.3)):
            if rng.random() < 0.55:
                continue
            t = rng.random()
            if horiz:
                p = (x0 + (x1 - x0) * t, (y0 + 0.08) if rng.random() < 0.5 else (y1 - 0.08))
            else:
                p = ((x0 + 0.08) if rng.random() < 0.5 else (x1 - 0.08), y0 + (y1 - y0) * t)
            b.box((rng.uniform(0.1, 0.35), rng.uniform(0.05, 0.2), 0.03), (p[0], p[1], WATER + 0.005), "debris",
                  rot=(0, 0, rng.uniform(0, 3.1)))


# ================================================================ export ===

def merge_paint(vis):
    """Every untextured material into one vertex-coloured "paint" (linear
    albedo in RGB; alpha codes a lamp: see LAMP_ALPHA)."""
    me = vis.data
    names = [m.name for m in me.materials]
    keep = [n for n in names if n in TEXTURED]
    K.material("paint", (1.0, 1.0, 1.0))
    table_c = np.zeros((len(names), 4))
    remap = np.zeros(len(names), int)
    for i, n in enumerate(names):
        d = K.MATS[n]
        code = lamp_code(n)
        a = code / 20.0 if code else 1.0
        c = d["color"]
        if n in ("lamp_main", "lamp_half"):
            c = (0.22, 0.22, 0.22)          # (the stairwell's lens on battery: its emit x 0.22)
        table_c[i] = (*c, a) if n not in keep else (1, 1, 1, 1)
        remap[i] = keep.index(n) if n in keep else len(keep)
    npoly = len(me.polygons)
    mi = np.zeros(npoly, int)
    me.polygons.foreach_get("material_index", mi)
    ls = np.zeros(npoly, int)
    lt = np.zeros(npoly, int)
    me.polygons.foreach_get("loop_start", ls)
    me.polygons.foreach_get("loop_total", lt)
    cols = np.zeros((len(me.loops), 4), np.float32)
    for p in range(npoly):
        cols[ls[p]:ls[p] + lt[p]] = table_c[mi[p]]
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    ca.data.foreach_set("color", cols.ravel())
    me.color_attributes.active_color = ca
    me.materials.clear()
    for n in keep + ["paint"]:
        me.materials.append(bpy.data.materials[n])
    me.polygons.foreach_set("material_index", remap[mi])
    me.update()


def export_glb(k, vis, out):
    scene = bpy.context.scene
    objs = [vis]
    for i, (size, loc, rz) in enumerate(k.cols):
        cb = K.Builder()
        cb.box(size, (0, 0, 0), "cmu")
        co = bpy.data.objects.new(f"col{i}-colonly", cb.to_mesh(f"col{i}"))
        scene.collection.objects.link(co)
        co.location = loc
        co.rotation_euler = (0, 0, rz)
        objs.append(co)
    for o in bpy.data.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, k.name + ".glb"), export_format="GLB", use_selection=True,
                              export_apply=True, export_materials="EXPORT", export_image_format="NONE",
                              export_texcoords=True, export_normals=True, export_vertex_color="ACTIVE")
    for o in objs[1:]:
        bpy.data.objects.remove(o)
    print("exported", k.name, "cols", len(k.cols))


def make_lights():
    for kind, loc, watts, color, group, kw in LIGHTS:
        if kind == "POINT":
            K.point_light(None, loc, watts, color, kw.get("radius", 0.05), group)
        elif kind == "SPOT":
            ob = K.spot_light(None, loc, watts, kw.get("angle", 90.0), color, group, kw.get("rot", (0, 0, 0)))
            ob.data.spot_blend = 1.0
        else:
            K.area_light(None, loc, kw.get("size", (1, 1)), watts, color, group, kw.get("rot", (0, 0, 0)))


def build_all():
    KITS.clear()
    LIGHTS.clear()
    SIGN_QUADS.clear()
    for name, lm in (("fl_stair", 1024), ("fl_north", 1024), ("fl_mid", 1024), ("fl_south", 1024)):
        KITS[name] = KitB(name, lm)
    for sid in FL.SPACES:
        if sid == "PUMP":
            s = FL.SPACES[sid]
            k = space_kit(sid)
            for side, at, lo, hi in FL.walls(sid):
                wall_face(k.b, sid, side, at, lo, hi, Z0, s["ceil"], "cmu")
                wall_col(k, side, at, lo, hi, -0.3, s["ceil"] + 0.2)
            x0, y0, x1, y1 = s["rect"]
            col(k, (x1 - x0 + 0.4, y1 - y0 + 0.4, 0.4), ((x0 + x1) / 2, (y0 + y1) / 2, FLOOR - 0.2))
            slab_with_hole()
        else:
            build_space(sid)
    build_doors()
    tray_and_pipes()
    lamps()
    junction_boxes()
    boiler_room()
    storage_room()
    elec_room()
    pump_room()
    stair_foot()
    fittings_misc()


def run(samples, only):
    K.reset()
    declare_materials()
    build_all()
    scene = bpy.context.scene
    objs = {}
    for name, k in KITS.items():
        vis = bpy.data.objects.new(name, k.b.to_mesh(name))
        scene.collection.objects.link(vis)
        for p in vis.data.polygons:
            p.use_smooth = False
        objs[name] = vis
    make_lights()
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    scene.world = w
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 1
    scene.cycles.sample_clamp_indirect = 2.0
    scene.render.bake.margin = 4
    scene.render.bake.use_selected_to_active = False
    os.makedirs(os.path.join(OUT, "lightmaps"), exist_ok=True)
    for name, k in KITS.items():
        if only and name not in only:
            continue
        vis = objs[name]
        for o in bpy.data.objects:
            o.select_set(False)
        K.box_uvs(vis, 1.0)
        sign_uvs(vis)
        if name == "fl_stair":
            SWN["sign_uvs"](vis)
        K.lightmap_uvs(vis, 0.003)
        print(name, "tris", sum(len(p.vertices) - 2 for p in vis.data.polygons))
        lm = k.lm
        sm = samples
        if K.FAST:
            lm = min(lm, 256)
            sm = min(sm, 16)
        scene.cycles.samples = sm
        bpy.context.view_layer.objects.active = vis
        for o in bpy.data.objects:
            o.select_set(o == vis)
        present = {m.name for m in vis.data.materials}
        if name == "fl_south":
            rgb = K.bake(vis, lm, lambda g: g < 0)
            K._save_png(np.sqrt(np.clip(rgb / K.LM_SCALE, 0, 1)), os.path.join(OUT, "lightmaps", name + ".png"), alpha=False)
            print(name, "colour baked, max %.3f" % rgb.max())
        gm = np.zeros((lm, lm, 4))
        for g in (0, 1, 2, 3):
            px = K._denoise(K.bake(vis, lm, lambda kk, g=g: kk == g))
            lum = px[:, :, 0] * 0.3 + px[:, :, 1] * 0.59 + px[:, :, 2] * 0.11
            gm[:, :, g] = np.sqrt(np.clip(lum / K.GROUP_SCALE, 0, 1))
            print(name, "group", g, "max %.3f mean %.4f" % (lum.max(), lum[lum > 0].mean() if (lum > 0).any() else 0))
        K._save_png(gm, os.path.join(OUT, "lightmaps", name + "_groups.png"), alpha=True)
        K._restore_emission()
    for name, k in KITS.items():
        if only and name not in only:
            continue
        merge_paint(objs[name])
        export_glb(k, objs[name], OUT)


# ================================================================ props ===
# Floating things (instanced by the level, bobbing as it moves them): a
# monobloc chair and a gallon jug (Poly Haven, CC0, decimated), a
# length of 2 x 4 and a flattened carton (made here), and the shape in
# coveralls floating face down (made here: the back of a hood, the
# shoulders, the legs; no face, nothing graphic).

def make_props(src):
    from mathutils import Vector
    import bmesh
    K.reset()
    out = os.path.join(OUT, "models")
    os.makedirs(out, exist_ok=True)
    made = []

    def finish(ob, name, ratio, mat):
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if ratio < 1.0:
            m = ob.modifiers.new("d", "DECIMATE")
            m.ratio = ratio
            bpy.ops.object.modifier_apply(modifier="d")
        # origin: centred in x/y, z = 0 at the waterline the level floats it at
        me = ob.data
        vs = np.zeros(len(me.vertices) * 3)
        me.vertices.foreach_get("co", vs)
        vs = vs.reshape(-1, 3)
        c = (vs.min(0) + vs.max(0)) / 2
        vs[:, 0] -= c[0]
        vs[:, 1] -= c[1]
        vs[:, 2] -= vs[:, 2].min()
        me.vertices.foreach_set("co", vs.ravel())
        me.update()
        me.materials.clear()
        me.materials.append(K.material(mat, (0.5, 0.5, 0.5)))
        ob.name = name
        made.append(ob)
        print(name, "tris", sum(len(p.vertices) - 2 for p in me.polygons), "size", np.round(vs.max(0) - vs.min(0), 3))

    def gltf(asset, ratio, mat, rot=(0, 0, 0)):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(src, asset, asset + "_1k.gltf"))
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        for o in bpy.data.objects:
            o.select_set(o in new)
        bpy.context.view_layer.objects.active = new[0]
        if len(new) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.parent = None
        ob.rotation_mode = "XYZ"
        ob.rotation_euler = rot
        for o in [o for o in bpy.data.objects if o not in before and o != ob]:
            bpy.data.objects.remove(o)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0005)
        bpy.ops.object.mode_set(mode="OBJECT")
        finish(ob, mat, ratio, mat)

    gltf("plastic_monobloc_chair_01", 0.12, "prop_chair", rot=(math.radians(180), 0, 0.3))   # floating upside down
    gltf("plastic_bottle_gallon", 0.1, "prop_bottle", rot=(0, math.radians(90), 0))          # on its side
    # a 2 x 4 (38 x 89 mm), 1.8 m
    b = K.Builder()
    b.box((1.8, 0.089, 0.038), (0, 0, 0), "prop_wood")
    ob = bpy.data.objects.new("w", b.to_mesh("w"))
    bpy.context.scene.collection.objects.link(ob)
    K.box_uvs(ob, 1.0)
    finish(ob, "prop_wood", 1.0, "prop_wood")
    # a flattened carton, sodden, curling
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=6, y_segments=4, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.32
        v.co.y *= 0.22
        v.co.z = 0.02 * (v.co.x / 0.32) ** 2 + 0.012 * (v.co.y / 0.22) ** 2
    me = bpy.data.meshes.new("c")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("c", me)
    bpy.context.scene.collection.objects.link(ob)
    K.box_uvs(ob, 0.7)
    finish(ob, "prop_carton", 1.0, "prop_carton")
    # the shape in coveralls, face down: lengthwise along +x (the head at
    # +x), its back just out of the water (z = 0 is the waterline, the level
    # floats it there), arms and legs hanging down into the dark
    b = K.Builder()
    m = "prop_coverall"
    b.box((0.56, 0.40, 0.24), (0.32, 0, -0.06), m, bevel=0.08)          # chest and shoulders
    b.box((0.30, 0.34, 0.20), (-0.06, 0, -0.07), m, bevel=0.07)         # waist
    b.box((0.26, 0.37, 0.22), (-0.30, 0, -0.08), m, bevel=0.08)         # hips
    for sy in (-1, 1):
        b.cyl(0.085, 0.065, 0.78, (-0.78, sy * 0.11, -0.19), m, segs=8, rot=(0, math.radians(80), sy * 0.08))
        b.box((0.11, 0.10, 0.24), (-1.16, sy * 0.13, -0.30), "prop_boot", bevel=0.03)
        b.cyl(0.06, 0.05, 0.56, (0.42, sy * 0.25, -0.30), m, segs=8, rot=(math.radians(-sy * 12), math.radians(-30), 0))
    # the hood: the back of it, dark and wet, nothing under it seen
    b.cyl(0.11, 0.12, 0.20, (0.70, 0, -0.06), "prop_hood", segs=10, rot=(0, math.radians(90), 0))
    b.cyl(0.115, 0.06, 0.08, (0.84, 0, -0.06), "prop_hood", segs=10, rot=(0, math.radians(90), 0))
    ob = bpy.data.objects.new("b", b.to_mesh("b"))
    bpy.context.scene.collection.objects.link(ob)
    K.box_uvs(ob, 0.5)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    # (one material, the hood and boots in vertex colour)
    me = ob.data
    names = [mm.name for mm in me.materials]
    tint = {"prop_coverall": (1.0, 1.0, 1.0, 1.0), "prop_hood": (0.35, 0.33, 0.30, 1.0), "prop_boot": (0.12, 0.11, 0.10, 1.0)}
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        for li in p.loop_indices:
            ca.data[li].color = tint[names[p.material_index]]
    me.color_attributes.active_color = ca
    finish(ob, "prop_body", 1.0, "prop_coverall")
    for o in bpy.data.objects:
        o.select_set(o in made)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "props.glb"), export_format="GLB", use_selection=True,
                              export_apply=True, export_materials="EXPORT", export_image_format="NONE",
                              export_texcoords=True, export_normals=True, export_vertex_color="ACTIVE")
    # their textures (the Poly Haven diffuse maps, sodden: darker, a little
    # less saturated), 256-512 px
    from PIL import Image
    for asset, name, size, dark in (("plastic_monobloc_chair_01", "prop_chair", 256, 0.8),
                                    ("plastic_bottle_gallon", "prop_bottle", 256, 0.85)):
        im = Image.open(os.path.join(src, asset, "textures", asset + "_diff_1k.jpg")).convert("RGB")
        a = np.asarray(im.resize((size, size), Image.LANCZOS), np.float64) / 255.0
        a = np.power(a, 2.2) * dark
        g = a.mean(axis=2, keepdims=True)
        a = g + (a - g) * 0.8
        Image.fromarray((np.power(np.clip(a, 0, 1), 1 / 2.2) * 255 + 0.5).astype(np.uint8)).save(
            os.path.join(out, name + "_diff.jpg"), quality=88)
        write_import(os.path.join(out, name + "_diff.jpg"))
    print("props exported")


if "--props" in sys.argv:
    make_props(sys.argv[sys.argv.index("--props") + 1])
    sys.exit(0)


if __name__ == "__main__" and "--props" not in sys.argv:
    samples = int(sys.argv[sys.argv.index("--samples") + 1]) if "--samples" in sys.argv else 64
    only = sys.argv[sys.argv.index("--kits") + 1].split(",") if "--kits" in sys.argv else []
    print("jar %.1f cd (%.2f W, globe emit %.1f), emergency head %.1f cd (%.2f W, lens emit %.1f)" % (
        JAR_CD, JAR_W, JAR_EMIT, EM_CD, EM_W, EM_EMIT))
    run(samples, only)
