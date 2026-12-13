import math
import random
from array import array
import pygame

pygame.init()

class Cfg:
    FPS = 60
    W, H = 960, 540
    ZOOM = 1.48
    CHUNK_W = int(460 * ZOOM)
    TOTAL_CHUNKS = 140000
    MAX_SPD = 2950.0

    @staticmethod
    def init_screen():
        flags = pygame.FULLSCREEN | pygame.SCALED | pygame.DOUBLEBUF
        try:
            s = pygame.display.set_mode((Cfg.W, Cfg.H), flags)
        except Exception:
            s = pygame.display.set_mode((Cfg.W, Cfg.H))
        pygame.display.set_caption("Sapsan Pug: SPb - Krasnodar")
        return s, Cfg.W, Cfg.H

screen, W, H = Cfg.init_screen()
clock = pygame.time.Clock()
GROUND_Y = int(H * 0.81)
RAIL_Y = int(H * 0.785)

F_XS = pygame.font.SysFont("sans", 12, bold=True)
F_SM = pygame.font.SysFont("sans", 15, bold=True)
F_MD = pygame.font.SysFont("sans", 21, bold=True)
F_LG = pygame.font.SysFont("sans", 42, bold=True)

def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def mix_col(c1, c2, t):
    t = clamp(t, 0.0, 1.0)
    return (int(c1[0] + (c2[0] - c1[0]) * t), int(c1[1] + (c2[1] - c1[1]) * t), int(c1[2] + (c2[2] - c1[2]) * t))

class Audio:
    def __init__(self):
        self.ok, self.muted, self.snd, self.tmr, self.step = False, False, {}, 0.0, 0
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.ok, sr = True, 22050
            mk = lambda arr: pygame.mixer.Sound(buffer=array("h", arr))
            self.snd["click"] = mk([int(clamp((math.sin(2 * math.pi * 880 * (i / sr)) * 0.5 + math.sin(2 * math.pi * 1320 * (i / sr)) * 0.25) * math.exp(-(i / sr) * 185.0) * 6800, -32767, 32767)) for i in range(int(sr * 0.03))])
            self.snd["clack"] = mk([int(clamp((math.sin(2 * math.pi * 68 * (i / sr)) * 0.75 + math.sin(2 * math.pi * 112 * (i / sr)) * 0.3) * math.exp(-(i / sr) * 26.0) * min(1.0, (i / sr) * 180.0) * 9200, -32767, 32767)) for i in range(int(sr * 0.18))])
            self.snd["horn"] = mk([int(clamp((math.sin(2 * math.pi * 277 * (i / sr)) * 0.5 + math.sin(2 * math.pi * 349 * (i / sr)) * 0.4 + math.sin(2 * math.pi * 554 * (i / sr)) * 0.12) * min(1.0, (i / sr) / 0.15) * min(1.0, (0.85 - i / sr) / 0.22) * 7400, -32767, 32767)) for i in range(int(sr * 0.85))])
            self.snd["whoosh"] = mk([int(clamp(math.sin(2 * math.pi * (170 + 320 * (i / (sr * 0.3))) * (i / sr)) * math.sin(math.pi * (i / (sr * 0.3))) * 5800, -32767, 32767)) for i in range(int(sr * 0.30))])
        except Exception:
            self.ok = False

    def play(self, k):
        if self.ok and not self.muted and k in self.snd:
            try: self.snd[k].play()
            except Exception: pass

    def update(self, dt, spd):
        if not self.ok or self.muted or spd < 45.0:
            return
        self.tmr += dt
        if self.tmr >= clamp(960.0 / (spd + 120.0), 0.14, 1.4):
            self.tmr, self.step = 0.0, (self.step + 1) % 4
            if self.step in (0, 1):
                self.play("clack")
BIOMES = [
    {"name": "Тайга", "sd": (102, 170, 238), "sn": (10, 18, 38), "hl": (34, 74, 52), "gd": (42, 88, 54), "tr": (22, 62, 36)},
    {"name": "Лесостепь", "sd": (124, 188, 246), "sn": (14, 22, 46), "hl": (54, 108, 60), "gd": (68, 130, 64), "tr": (38, 96, 44)},
    {"name": "Черноземье", "sd": (142, 198, 248), "sn": (16, 24, 48), "hl": (146, 130, 54), "gd": (184, 158, 62), "tr": (64, 110, 46)},
    {"name": "Донские степи", "sd": (154, 206, 250), "sn": (18, 26, 50), "hl": (130, 118, 70), "gd": (160, 144, 82), "tr": (82, 104, 52)},
    {"name": "Кубань", "sd": (118, 192, 252), "sn": (12, 22, 48), "hl": (62, 124, 60), "gd": (82, 146, 70), "tr": (42, 112, 48)},
]
CITIES = [
    {"ch": 120, "r": 58, "name": "Санкт-Петербург", "lm": "spb_pack", "bm": 0, "st_style": "spb", "pool": ["spb", "spb", "modern_jk", "mall", "church", "tower"]},
    {"ch": 2400, "r": 32, "name": "Чудово", "lm": "izba_pack", "bm": 0, "st_style": "old", "pool": ["izba", "brick", "panel", "shop", "church"]},
    {"ch": 4400, "r": 48, "name": "Великий Новгород", "lm": "kremlin_vn", "bm": 0, "st_style": "old", "pool": ["church", "stalin", "panel", "shop", "izba", "brick"]},
    {"ch": 6600, "r": 34, "name": "Бологое", "lm": "depot_blg", "bm": 1, "st_style": "old", "pool": ["brick", "panel", "izba", "shop", "stalin"]},
    {"ch": 8800, "r": 50, "name": "Тверь", "lm": "bridge_tv", "bm": 1, "st_style": "old", "pool": ["stalin", "brick", "panel", "modern_jk", "shop", "church"]},
    {"ch": 11400, "r": 36, "name": "Клин", "lm": "church_kl", "bm": 1, "st_style": "old", "pool": ["brick", "church", "panel", "modern_jk", "shop"]},
    {"ch": 14400, "r": 68, "name": "Москва", "lm": "msk_pack", "bm": 1, "st_style": "metro", "pool": ["sky", "tower", "modern_jk", "stalin", "mall", "church", "glass"]},
    {"ch": 17200, "r": 36, "name": "Серпухов", "lm": "kremlin_vn", "bm": 1, "st_style": "old", "pool": ["church", "brick", "panel", "shop", "stalin"]},
    {"ch": 20000, "r": 50, "name": "Тула", "lm": "tula_pack", "bm": 1, "st_style": "brick", "pool": ["brick", "stalin", "factory", "panel", "modern_jk", "shop"]},
    {"ch": 25200, "r": 48, "name": "Орёл", "lm": "orel_pack", "bm": 2, "st_style": "old", "pool": ["stalin", "brick", "panel", "church", "shop", "mall"]},
    {"ch": 30500, "r": 50, "name": "Курск", "lm": "kursk_pack", "bm": 2, "st_style": "ave", "pool": ["panel", "modern_jk", "stalin", "church", "shop", "brick"]},
    {"ch": 36000, "r": 50, "name": "Липецк", "lm": "factory_lp", "bm": 2, "st_style": "ind", "pool": ["factory", "modern_jk", "panel", "mall", "shop", "glass"]},
    {"ch": 41800, "r": 54, "name": "Воронеж", "lm": "ship_vrn", "bm": 2, "st_style": "ave", "pool": ["modern_jk", "sky", "stalin", "mall", "church", "glass"]},
    {"ch": 45200, "r": 36, "name": "Лиски", "lm": "depot_blg", "bm": 3, "st_style": "old", "pool": ["brick", "panel", "izba", "shop", "modern_jk"]},
    {"ch": 49000, "r": 56, "name": "Ростов-на-Дону", "lm": "rostov_pack", "bm": 3, "st_style": "south", "pool": ["modern_jk", "tower", "mall", "stalin", "shop", "brick"]},
    {"ch": 56000, "r": 58, "name": "Краснодар", "lm": "krd_pack", "bm": 4, "st_style": "south", "pool": ["modern_jk", "modern_jk", "mall", "tower", "shop", "glass"]},
]
EXTRA_STOPS = {1200: "Тосно", 3400: "Малая Вишера", 5500: "Окуловка", 7700: "Вышний Волочёк", 10100: "Завидово", 12900: "Химки", 15800: "Подольск", 18600: "Ясногорск", 22600: "Мценск", 27800: "Поныри", 33200: "Елец", 38900: "Усмань", 43500: "Бобров", 47100: "Миллерово", 52500: "Тихорецкая"}

class World:
    def __init__(self):
        self.cmap = {c["ch"]: c for c in CITIES}
        self.stations = set(self.cmap.keys()) | set(EXTRA_STOPS.keys())
        self.cache = {}
        self.tod, self.tgt_tod, self.auto_tod = 0.25, None, True
        self.w_mode, self.rain_a, self.snow_a, self.cloud_a = "clear", 0.0, 0.0, 0.0
        self.parts = [[random.uniform(0, W), random.uniform(0, H), random.uniform(0.7, 1.4)] for _ in range(60)]
        self.wind = [[random.uniform(0, W), random.uniform(40, RAIL_Y - 10), random.randint(55, 145), random.uniform(0.8, 1.5)] for _ in range(28)]

    def update_env(self, dt, spd):
        if self.tgt_tod is not None:
            diff = (self.tgt_tod - self.tod + 0.5) % 1.0 - 0.5
            if abs(diff) < 0.002:
                self.tod, self.tgt_tod = self.tgt_tod, None
            else:
                self.tod = (self.tod + diff * min(1.0, dt * 1.6)) % 1.0
        elif self.auto_tod:
            self.tod = (self.tod + dt * 0.007) % 1.0
        self.rain_a += ((1.0 if self.w_mode == "rain" else 0.0) - self.rain_a) * min(1.0, dt * 0.9)
        self.snow_a += ((1.0 if self.w_mode == "snow" else 0.0) - self.snow_a) * min(1.0, dt * 0.9)
        self.cloud_a += ((1.0 if self.w_mode != "clear" else 0.0) - self.cloud_a) * min(1.0, dt * 0.7)
        if spd > 1350.0:
            for w in self.wind:
                w[0] -= (spd * 1.35 + 420.0) * w[3] * dt
                if w[0] + w[2] < 0:
                    w[0], w[1] = W + random.uniform(10, 160), random.uniform(45, RAIL_Y - 12)
    def sun_state(self):
        ang = (self.tod - 0.25) * 2.0 * math.pi
        sun_y = math.cos(ang)
        night = clamp((-sun_y + 0.22) / 0.55, 0.0, 1.0)
        sunset = clamp(1.0 - abs(sun_y + 0.05) * 3.4, 0.0, 1.0)
        return ang, sun_y, night, sunset

    def biome_at(self, ch):
        c1, c2 = CITIES[0], CITIES[-1]
        for i in range(len(CITIES) - 1):
            if CITIES[i]["ch"] <= ch <= CITIES[i + 1]["ch"]:
                c1, c2 = CITIES[i], CITIES[i + 1]
                break
        if ch > CITIES[-1]["ch"]:
            bi = (ch // 3800) % len(BIOMES)
            return BIOMES[bi], BIOMES[(bi + 1) % len(BIOMES)], 0.0, "Южный берег"
        t = clamp((ch - c1["ch"]) / max(1, c2["ch"] - c1["ch"]), 0.0, 1.0)
        return BIOMES[c1["bm"]], BIOMES[c2["bm"]], t, (c1["name"] if t < 0.5 else c2["name"])

    def near_city(self, idx):
        for c in CITIES:
            if abs(idx - c["ch"]) <= c["r"]:
                return c
        return None

    def chunk(self, idx):
        idx = idx % Cfg.TOTAL_CHUNKS
        if idx in self.cache:
            return self.cache[idx]
        if len(self.cache) > 52:
            self.cache.pop(next(iter(self.cache)))
        rng = random.Random(idx * 8923 + 37)
        d = {"idx": idx, "kind": "nature", "objs": [], "st": None, "lm": None, "pool": None, "street": None}
        nc = self.near_city(idx)
        if idx in self.cmap:
            c = self.cmap[idx]
            d.update({"kind": "city", "st": f"Вокзал: {c['name']}", "lm": c["lm"], "pool": c["pool"], "street": c["st_style"]})
        elif idx in EXTRA_STOPS:
            d["kind"], d["st"] = "station", f"Ст. {EXTRA_STOPS[idx]}"
        elif nc:
            d["kind"], d["pool"], d["street"] = "city", nc["pool"], nc["st_style"]
            if abs(idx - nc["ch"]) == 18:
                d["lm"] = nc["lm"]
        elif any(abs(idx - sc) <= 8 for sc in self.stations):
            d["kind"] = "village"
        elif idx % 55 == 0:
            d["kind"] = "bridge"
        self._fill(d, rng)
        self.cache[idx] = d
        return d

    def _fill(self, d, rng):
        k, z = d["kind"], Cfg.ZOOM
        if k == "city":
            pool = d["pool"] or ["sky", "stalin", "panel", "mall", "shop", "modern_jk", "tower", "brick", "glass"]
            for i in range(4):
                w = int(rng.randint(72, 128) * z)
                h = int(rng.randint(100, 245) * z)
                d["objs"].append((rng.choice(pool), int((i * 112 + rng.randint(0, 14)) * z), h, w, rng.randint(0, 9999999)))
        elif k == "station":
            d["objs"].append(("depot", int(35 * z), int(118 * z), int(250 * z), rng.randint(0, 9999999)))
        elif k == "village":
            for i in range(2):
                d["objs"].append(("izba", int((i * 205 + rng.randint(15, 45)) * z), int(rng.randint(54, 74) * z), int(rng.randint(86, 112) * z), rng.randint(0, 9999999)))
        elif k == "nature":
            for _ in range(rng.randint(4, 7)):
                d["objs"].append(("tree", int(rng.randint(10, 420) * z), int(rng.randint(56, 112) * z), int(rng.randint(34, 56) * z), rng.randint(0, 9999999)))
            for _ in range(rng.randint(2, 4)):
                d["objs"].append(("bush", int(rng.randint(12, 425) * z), int(rng.randint(18, 30) * z), int(rng.randint(26, 44) * z), rng.randint(0, 9999999)))
class SkyAndLandmarks:
    def __init__(self):
        self.key, self.surf, self.lm_cache = None, pygame.Surface((W, GROUND_Y)).convert(), {}
        self.stars = [(random.randint(0, W), random.randint(8, int(GROUND_Y * 0.65)), random.choice((1, 1, 2))) for _ in range(70)]
        self.clouds = [(random.randint(0, W), random.randint(18, int(GROUND_Y * 0.36)), random.randint(68, 138)) for _ in range(13)]

    def draw(self, dst, cam_x, b1, b2, bl, sun_st, cloud_a):
        ang, sun_y, night, sunset = sun_st
        top = mix_col(mix_col(mix_col(b1["sd"], b2["sd"], bl), mix_col(b1["sn"], b2["sn"], bl), night), (58, 66, 82), cloud_a * 0.65)
        bot = mix_col(mix_col(top, (255, 196, 138), 0.35 * (1.0 - night)), (255, 118, 68), sunset * 0.62 * (1.0 - cloud_a * 0.6))
        bot = mix_col(mix_col(bot, (22, 32, 60), night), (74, 82, 98), cloud_a * 0.55)
        qkey = (top[0] // 2, top[1] // 2, top[2] // 2, bot[0] // 2, bot[1] // 2, bot[2] // 2)
        if qkey != self.key:
            self.key = qkey
            for y in range(0, GROUND_Y, 4):
                pygame.draw.rect(self.surf, mix_col(top, bot, y / max(1, GROUND_Y)), (0, y, W, 4))
        dst.blit(self.surf, (0, 0))
        if night > 0.2 and cloud_a < 0.7:
            a = int(clamp((night - 0.2) / 0.8, 0.0, 1.0) * (1.0 - cloud_a) * 240)
            for sx, sy, sr in self.stars:
                pygame.draw.circle(dst, (a, a, min(255, a + 25)), (sx, sy), sr)
        sx, sy = int(W * (0.5 + 0.42 * math.sin(ang))), int(GROUND_Y * (0.94 - 0.78 * sun_y))
        if sy < GROUND_Y + 32:
            pygame.draw.circle(dst, mix_col((255, 244, 185), (255, 125, 65), sunset), (sx, sy), 26)
        mx, my = int(W * (0.5 - 0.42 * math.sin(ang))), int(GROUND_Y * (0.94 + 0.78 * sun_y))
        if my < GROUND_Y + 28:
            pygame.draw.circle(dst, (242, 246, 255), (mx, my), 21)
            pygame.draw.circle(dst, top, (mx - 7, my - 4), 18)
        ccol = mix_col(mix_col((246, 250, 255), (36, 46, 72), night), (92, 100, 114), cloud_a * 0.85)
        for i in range(7 + int(6 * cloud_a)):
            clx, cly, clw = self.clouds[i]
            w_sc = int(clw * (1.0 + cloud_a * 0.55))
            rx = int((clx - cam_x * (0.025 + (i % 3) * 0.008)) % (W + 220)) - 110
            pygame.draw.ellipse(dst, ccol, (rx, cly, w_sc, w_sc // 3))
            pygame.draw.ellipse(dst, ccol, (rx + w_sc // 4, cly - w_sc // 9, w_sc // 2, w_sc // 3))
        hb = mix_col(b1["hl"], b2["hl"], bl)
        for lr, sm, amp, yo in ((0, 0.07, 48, -56), (1, 0.16, 28, -24)):
            col = mix_col(hb, (12, 18, 34), night * 0.76 + (0.14 if lr == 0 else 0.0))
            pts, step, sh = [(0, GROUND_Y)], 64, int(cam_x * sm) % 64
            for x in range(-step, W + step * 2, step):
                wx = (x + int(cam_x * sm)) // step
                pts.append((x - sh, int(GROUND_Y + yo - abs(math.sin(wx * 0.7 + lr) * amp + math.cos(wx * 0.31) * amp * 0.5))))
            pts.append((W, GROUND_Y))
            pygame.draw.polygon(dst, col, pts)

    def landmark(self, dst, lm, x, y, night):
        ngt = night > 0.45
        if (lm, ngt) not in self.lm_cache:
            ck = (255, 0, 255)
            s = pygame.Surface((480, 355)).convert()
            s.fill(ck)
            s.set_colorkey(ck)
            b = 352
            if lm == "spb_pack":
                pygame.draw.rect(s, (74, 152, 126) if not ngt else (30, 66, 56), (8, b - 96, 188, 96))
                for cx in range(18, 190, 16): pygame.draw.line(s, (242, 244, 248), (cx, b - 94), (cx, b - 4), 3)
                pygame.draw.polygon(s, (126, 182, 228) if not ngt else (42, 72, 114), [(216, b), (254, b - 318), (292, b)])
                pygame.draw.line(s, (225, 242, 255), (254, b - 318), (254, b - 348), 2)
                if ngt: pygame.draw.circle(s, (255, 65, 65), (254, b - 349), 3)
                pygame.draw.ellipse(s, (238, 190, 52), (322, b - 126, 84, 70))
                pygame.draw.rect(s, (222, 210, 186), (312, b - 78, 104, 78))
            elif lm == "msk_pack":
                for dx, h, w in ((8, 265, 44), (58, 315, 48), (112, 238, 42)):
                    pygame.draw.rect(s, (80, 134, 186) if not ngt else (28, 48, 78), (dx, b - h, w, h))
                    if ngt:
                        for wy in range(b - h + 12, b - 10, 12): pygame.draw.line(s, (255, 226, 130), (dx + 6, wy), (dx + w - 6, wy), 2)
                pygame.draw.rect(s, (190, 52, 46), (174, b - 76, 98, 76))
                for ox, oy, r, col in ((194, b - 86, 15, (46, 146, 76)), (223, b - 102, 20, (228, 60, 52)), (252, b - 86, 15, (62, 114, 202))): pygame.draw.circle(s, col, (ox, oy), r)
                pygame.draw.polygon(s, (212, 218, 228), [(302, b), (314, b - 328), (326, b)])
                pygame.draw.circle(s, (255, 224, 125) if ngt else (182, 192, 208), (314, b - 216), 13)
                pygame.draw.rect(s, (186, 56, 50), (356, b - 98, 30, 98))
                pygame.draw.polygon(s, (42, 120, 68), [(354, b - 98), (371, b - 140), (388, b - 98)])
                pygame.draw.circle(s, (240, 46, 46), (371, b - 144), 4)
            else:
                self._extra_lm(s, lm, b, ngt)
            self.lm_cache[(lm, ngt)] = s
        dst.blit(self.lm_cache[(lm, ngt)], (x, y - 352))

    def _extra_lm(self, s, lm, b, ngt):
        if lm == "kremlin_vn":
            pygame.draw.rect(s, (180, 54, 48), (16, b - 80, 175, 80))
            pygame.draw.polygon(s, (48, 96, 60), [(70, b - 80), (104, b - 142), (138, b - 80)])
            pygame.draw.ellipse(s, (238, 192, 56), (205, b - 125, 44, 44))
            pygame.draw.rect(s, (242, 240, 234), (196, b - 92, 62, 92))
        elif lm == "bridge_tv":
            pygame.draw.arc(s, (88, 140, 178), (10, b - 96, 205, 128), 0, math.pi, 8)
            pygame.draw.rect(s, (224, 194, 146), (235, b - 84, 110, 84))
        elif lm == "depot_blg":
            pygame.draw.rect(s, (194, 86, 72), (16, b - 96, 190, 96))
            pygame.draw.polygon(s, (46, 62, 82), [(8, b - 96), (111, b - 136), (214, b - 96)])
            pygame.draw.circle(s, (246, 246, 250), (111, b - 72), 14)
        elif lm == "church_kl":
            pygame.draw.rect(s, (238, 236, 228), (24, b - 105, 96, 105))
            pygame.draw.ellipse(s, (236, 188, 52), (52, b - 142, 40, 42))
        elif lm == "izba_pack":
            pygame.draw.rect(s, (152, 102, 60), (20, b - 76, 130, 76))
            pygame.draw.polygon(s, (118, 54, 40), [(10, b - 76), (85, b - 118), (160, b - 76)])
        elif lm == "tula_pack":
            pygame.draw.rect(s, (176, 52, 46), (14, b - 80, 150, 80))
            pygame.draw.ellipse(s, (232, 186, 68), (188, b - 102, 62, 80))
        elif lm == "orel_pack":
            pygame.draw.rect(s, (222, 202, 160), (14, b - 90, 160, 90))
            pygame.draw.polygon(s, (70, 130, 86), [(8, b - 90), (94, b - 132), (180, b - 90)])
        elif lm == "kursk_pack":
            for dx in (20, 118): pygame.draw.rect(s, (228, 224, 214), (dx, b - 124, 30, 124))
            pygame.draw.rect(s, (216, 210, 200), (20, b - 146, 128, 28))
            pygame.draw.ellipse(s, (236, 186, 52), (66, b - 178, 38, 32))
        elif lm == "factory_lp":
            pygame.draw.rect(s, (92, 98, 108), (14, b - 118, 180, 118))
            pygame.draw.rect(s, (170, 68, 58), (44, b - 200, 22, 82))
        elif lm == "ship_vrn":
            pygame.draw.polygon(s, (118, 72, 40), [(14, b - 44), (160, b - 44), (136, b), (38, b)])
            pygame.draw.line(s, (228, 218, 198), (87, b - 44), (87, b - 146), 4)
            pygame.draw.polygon(s, (244, 240, 230), [(89, b - 138), (144, b - 90), (89, b - 54)])
        elif lm == "rostov_pack":
            pygame.draw.arc(s, (220, 82, 72), (14, b - 118, 190, 170), 0, math.pi, 8)
            pygame.draw.ellipse(s, (222, 230, 240), (224, b - 80, 175, 80))
        elif lm == "krd_pack":
            pygame.draw.ellipse(s, (228, 236, 244), (14, b - 80, 195, 80))
            pygame.draw.ellipse(s, (118, 242, 198) if ngt else (70, 170, 136), (24, b - 70, 175, 60), 3)
class Scenery:
    def __init__(self):
        self.chunk_cache, self.ck = {}, (255, 0, 255)

    def _draw_bldg(self, s, bt, bx, by, h, w, seed, ngt):
        rng = random.Random(seed)
        pal = {
            "sky": ((82, 136, 188), (30, 48, 74)), "stalin": ((222, 194, 148), (74, 64, 52)),
            "panel": ((168, 174, 182), (56, 60, 68)), "mall": ((130, 166, 202), (44, 58, 82)),
            "shop": ((230, 220, 202), (78, 72, 66)), "spb": ((234, 210, 152), (82, 72, 54)),
            "church": ((242, 240, 234), (92, 92, 98)), "factory": ((124, 112, 108), (46, 42, 44)),
            "depot": ((202, 182, 158), (72, 66, 62)), "izba": ((152, 102, 60), (56, 40, 26)),
            "modern_jk": ((216, 222, 230), (64, 70, 82)), "tower": ((110, 148, 186), (36, 50, 72)),
            "brick": ((176, 86, 66), (66, 34, 28)), "glass": ((116, 176, 214), (38, 62, 84)),
        }
        cd, cn = pal.get(bt, ((150, 150, 160), (50, 50, 60)))
        col = tuple(clamp(c + rng.randint(-26, 26), 10, 245) for c in (cn if ngt else cd))
        shd, out = tuple(max(0, c - 34) for c in col), (22, 26, 34)
        var = seed % 12
        if var in (1, 2) and h > 140:
            sw = int(w * 0.72)
            pygame.draw.rect(s, col, (bx + (w - sw) // 2, by - 26, sw, 28))
            pygame.draw.rect(s, out, (bx + (w - sw) // 2, by - 26, sw, 28), 2)
        pygame.draw.rect(s, col, (bx, by, w, h))
        pygame.draw.rect(s, shd, (bx + int(w * 0.74), by, int(w * 0.26), h))
        if var % 3 == 0 and bt in ("modern_jk", "panel", "brick"):
            for sy in range(by + 24, by + h - 24, 32):
                pygame.draw.line(s, shd, (bx + 2, sy), (bx + w - 2, sy), 2)
        pygame.draw.rect(s, out, (bx, by, w, h), 2)
        pygame.draw.rect(s, (34, 38, 46), (bx + w // 2 - 9, by + h - 20, 18, 20))
        pygame.draw.rect(s, shd, (bx + w // 2 - 13, by + h - 23, 26, 4))
        if bt in ("sky", "tower", "glass"):
            pygame.draw.line(s, (205, 224, 245), (bx + w // 2, by - (26 if var in (1, 2) else 0)), (bx + w // 2, by - 48), 2)
            if ngt: pygame.draw.circle(s, (255, 60, 60), (bx + w // 2, by - 49), 3)
        elif bt == "church":
            pygame.draw.ellipse(s, (236, 188, 52), (bx + w // 2 - 16, by - 28, 32, 32))
            pygame.draw.line(s, (250, 220, 98), (bx + w // 2, by - 40), (bx + w // 2, by - 25), 2)
        elif bt == "izba":
            pygame.draw.polygon(s, (122, 56, 42) if not ngt else (50, 26, 22), [(bx - 6, by), (bx + w // 2, by - 25), (bx + w + 6, by)])
        elif bt == "factory":
            pygame.draw.rect(s, (158, 72, 60), (bx + 12, by - 42, 14, 42))
        elif bt in ("mall", "shop"):
            scol = ((226, 52, 64), (38, 168, 86), (42, 96, 176), (232, 142, 36), (168, 56, 192))[seed % 5]
            pygame.draw.rect(s, scol, (bx + 6, by + h - 44, w - 12, 13), border_radius=3)
            pygame.draw.rect(s, (255, 232, 152) if ngt else (175, 222, 248), (bx + 6, by + h - 28, w - 12, 24))
        elif bt == "modern_jk":
            acc = ((222, 86, 54), (54, 136, 202), (72, 182, 128), (232, 174, 52), (180, 90, 210))[seed % 5]
            pygame.draw.rect(s, acc, (bx + (5 if var % 2 == 0 else w - 17), by + 2, 12, h - 4))
        elif bt in ("stalin", "spb", "depot", "brick"):
            pygame.draw.rect(s, shd, (bx - 4, by - 7, w + 8, 8))
            if var % 2 == 0:
                pygame.draw.polygon(s, col, [(bx + 10, by - 7), (bx + w // 2, by - 24), (bx + w - 10, by - 7)])
        won, woff = ((255, 226, 128) if ngt else (170, 214, 242)), ((32, 42, 60) if ngt else (112, 146, 178))
        lim = by + h - (48 if bt in ("mall", "shop") else 26)
        w_step = 14 if var % 4 == 0 else 16
        for wy in range(by + 16, lim, 15):
            for wx in range(bx + 8, bx + w - 12, w_step):
                pygame.draw.rect(s, won if (not ngt or rng.random() > 0.34) else woff, (wx, wy, 8, 10))
                if bt in ("panel", "modern_jk", "brick") and (wx + wy + seed) % 3 == 0:
                    pygame.draw.rect(s, shd, (wx - 2, wy + 7, 12, 3))
                elif (wx + seed) % 7 == 0 and bt in ("panel", "brick"):
                    pygame.draw.rect(s, (220, 225, 232), (wx + 8, wy + 5, 4, 4))

    def _draw_bridge(self, dst, sx, ngt):
        cw = Cfg.CHUNK_W
        pygame.draw.rect(dst, (44, 112, 184) if not ngt else (14, 38, 72), (sx, GROUND_Y + 2, cw, H - GROUND_Y))
        for wx in range(int(sx) + 18, int(sx + cw - 20), 54):
            pygame.draw.line(dst, (120, 185, 240) if not ngt else (35, 70, 115), (wx, GROUND_Y + 18), (wx + 26, GROUND_Y + 18), 2)
        for px in (sx + 20, sx + cw // 2 - 12, sx + cw - 44):
            pygame.draw.rect(dst, (92, 100, 114), (px, RAIL_Y + 4, 24, H - RAIL_Y))
            pygame.draw.rect(dst, (66, 74, 86), (px - 4, RAIL_Y + 4, 32, 8))
        bcol = (142, 152, 168) if not ngt else (68, 76, 92)
        pygame.draw.rect(dst, (78, 86, 98), (sx, RAIL_Y - 2, cw, 12))
        pygame.draw.arc(dst, bcol, (sx + 14, RAIL_Y - 78, cw - 28, 156), 0, math.pi, 8)
        for tx in range(int(sx) + 48, int(sx + cw - 36), 44):
            rel = (tx - sx - cw / 2) / (cw / 2)
            top_y = int(RAIL_Y - 76 * math.sqrt(max(0.0, 1.0 - rel * rel)))
            pygame.draw.line(dst, bcol, (tx, RAIL_Y), (tx, top_y), 3)
            if tx + 44 < sx + cw - 36:
                pygame.draw.line(dst, (108, 118, 134), (tx, RAIL_Y), (tx + 44, top_y), 1)

    def _draw_station(self, s, title, gy, ngt):
        px, pw = 24, Cfg.CHUNK_W - 8
        pygame.draw.rect(s, (138, 144, 152) if not ngt else (58, 64, 74), (px, gy - 26, pw, 26))
        pygame.draw.line(s, (240, 200, 42), (px, gy - 25), (px + pw, gy - 25), 3)
        pygame.draw.rect(s, (46, 56, 72), (px + 10, gy - 98, pw - 20, 8))
        for cx in range(px + 28, px + pw - 20, 96):
            pygame.draw.rect(s, (74, 84, 100), (cx, gy - 90, 6, 64))
            pygame.draw.rect(s, (142, 86, 46), (cx + 18, gy - 36, 32, 4))
            if ngt: pygame.draw.circle(s, (255, 238, 168), (cx + 3, gy - 88), 5)
        pygame.draw.rect(s, (20, 48, 96), (px + 48, gy - 84, 260, 26), border_radius=6)
        pygame.draw.rect(s, (110, 155, 220), (px + 48, gy - 84, 260, 26), 1, border_radius=6)
        s.blit(F_SM.render(title, True, (245, 248, 255)), (px + 58, gy - 80))

    def draw_chunk(self, dst, ch, sx, night, tcol):
        ngt = night > 0.45
        if ch["kind"] == "bridge":
            self._draw_bridge(dst, sx, ngt)
        key = (ch["idx"], ngt, tcol if ch["kind"] == "nature" else None)
        if key not in self.chunk_cache:
            if len(self.chunk_cache) > 58:
                self.chunk_cache.pop(next(iter(self.chunk_cache)))
            surf = pygame.Surface((Cfg.CHUNK_W + 40, 355)).convert()
            surf.fill(self.ck)
            surf.set_colorkey(self.ck)
            gy = 350
            if ch["street"]:
                pygame.draw.rect(surf, (72, 76, 84) if not ngt else (34, 38, 46), (20, gy - 7, Cfg.CHUNK_W, 7))
                for lx in range(60, Cfg.CHUNK_W, 140):
                    pygame.draw.rect(surf, (46, 52, 62), (lx, gy - 54, 4, 47))
                    pygame.draw.circle(surf, (242, 198, 92) if ch["street"] == "spb" else (210, 224, 242), (lx + 2, gy - 56), 5)
            for bt, dx, h, w, seed in ch["objs"]:
                bx = int(dx + 20)
                if bt == "tree":
                    tc = mix_col(tcol, (14, 26, 22), 0.75 if ngt else 0.0)
                    pygame.draw.rect(surf, (78, 54, 34), (bx + w // 2 - 4, gy - 26, 8, 26))
                    pygame.draw.circle(surf, tc, (bx + w // 2, gy - 24 - h // 3), w // 2)
                elif bt == "bush":
                    pygame.draw.ellipse(surf, mix_col(tcol, (18, 32, 24), 0.75 if ngt else 0.0), (bx, gy - h, w, h))
                else:
                    self._draw_bldg(surf, bt, bx, gy - h, h, w, seed, ngt)
            if ch["st"]: self._draw_station(surf, ch["st"], gy, ngt)
            self.chunk_cache[key] = surf
        dst.blit(self.chunk_cache[key], (int(sx - 20), GROUND_Y - 350))
class TrainPug:
    def __init__(self):
        self.tx, self.tw, self.th = int(W * 0.02), 830, 68
        self.state, self.hold, self.grip = "cling", False, 1.0
        self.pdx, self.pdy, self.pvy, self.tmr, self.anim = int(self.tw * 0.65), 0.0, 0.0, 0.0, 0.0
        self.prev_spd, self.pitch, self.outfit = 1150.0, 0.0, 0
        self.sprites = {False: self._bake(False), True: self._bake(True)}

    def _bake(self, ngt):
        ck = (255, 0, 255)
        s = pygame.Surface((self.tw + 88, self.th + 48)).convert()
        s.fill(ck)
        s.set_colorkey(ck)
        ty, cars, gap = 38, 5, 5
        cw = (self.tw - gap * (cars - 1)) // cars
        bc = (138, 148, 168) if ngt else (246, 248, 253)
        roof_c = (176, 184, 198) if not ngt else (92, 102, 120)
        wc = (255, 230, 148) if ngt else (36, 62, 92)
        for i in range(cars):
            cx = i * (cw + gap)
            for bx in (cx + 24, cx + cw - 24):
                pygame.draw.rect(s, (34, 38, 44), (bx - 17, ty + self.th - 5, 34, 7), border_radius=2)
                pygame.draw.circle(s, (78, 84, 94), (bx - 10, ty + self.th + 2), 5)
                pygame.draw.circle(s, (78, 84, 94), (bx + 10, ty + self.th + 2), 5)
            if i < cars - 1:
                pygame.draw.rect(s, (42, 46, 54), (cx + cw - 1, ty + 3, gap + 2, self.th - 5))
                for gy in range(ty + 6, ty + self.th - 4, 6):
                    pygame.draw.line(s, (68, 74, 84), (cx + cw, gy), (cx + cw + gap, gy), 1)
            if i == cars - 1:
                nose = [(cx, ty), (cx + cw - 48, ty), (cx + cw + 48, ty + 47), (cx + cw + 54, ty + self.th - 3), (cx, ty + self.th)]
                pygame.draw.polygon(s, bc, nose)
                pygame.draw.polygon(s, (16, 26, 40), [(cx + cw - 42, ty + 7), (cx + cw + 4, ty + 28), (cx + cw - 42, ty + 28)])
                pygame.draw.line(s, (115, 150, 195), (cx + cw - 37, ty + 11), (cx + cw - 5, ty + 26), 2)
                pygame.draw.rect(s, (216, 32, 42), (cx + 3, ty + self.th - 18, cw + 46, 7))
                pygame.draw.rect(s, (58, 66, 78), (cx + 3, ty + self.th - 11, cw + 48, 5))
                pygame.draw.circle(s, (255, 252, 215), (cx + cw + 42, ty + self.th - 14), 4)
                pygame.draw.circle(s, (255, 240, 180), (cx + cw - 18, ty + 4), 3)
            else:
                pygame.draw.rect(s, bc, (cx, ty, cw, self.th), border_radius=5)
                pygame.draw.rect(s, roof_c, (cx + 10, ty - 4, cw - 20, 4), border_radius=2)
                pygame.draw.rect(s, (130, 138, 152), (cx + cw // 2 - 14, ty - 6, 28, 3))
                pygame.draw.rect(s, (216, 32, 42), (cx + 3, ty + self.th - 18, cw - 6, 7))
                pygame.draw.rect(s, (58, 66, 78), (cx + 3, ty + self.th - 11, cw - 6, 5))
                if i in (0, 2, 3):
                    pygame.draw.lines(s, (88, 96, 108), False, [(cx + cw - 18, ty), (cx + cw - 8, ty - 16), (cx + cw - 22, ty - 25)], 2)
                    pygame.draw.line(s, (210, 50, 50), (cx + cw - 27, ty - 25), (cx + cw - 15, ty - 25), 2)
            pygame.draw.rect(s, (175, 184, 198), (cx + 7, ty + 11, 13, self.th - 31), border_radius=2)
            pygame.draw.rect(s, (42, 68, 102), (cx + 9, ty + 14, 9, 11), border_radius=1)
            pygame.draw.line(s, (216, 32, 42), (cx + 21, ty + 16), (cx + 21, ty + 32), 2)
            for wx in range(cx + 26, cx + cw - (54 if i == cars - 1 else 14), 22):
                pygame.draw.rect(s, wc, (wx, ty + 11, 16, 14), border_radius=3)
        return s

    def jump(self, aud):
        if self.state == "cling":
            self.state, self.pvy = "jump", -455.0
            aud.play("whoosh")

    def update(self, dt, spd, aud):
        accel = (spd - self.prev_spd) / max(0.001, dt)
        self.prev_spd = spd
        self.pitch += (clamp(-accel * 0.0022, -2.5, 2.5) - self.pitch) * min(1.0, dt * 8.0)
        self.anim += dt * (4.2 + spd * 0.013)
        tgt = int(self.tw * 0.65)
        if self.state == "cling":
            self.pdx -= accel * dt * 0.045
            if self.hold and spd > 90.0:
                self.grip = clamp(self.grip + dt * 0.65, 0.0, 1.0)
                self.pdx += (tgt - self.pdx) * min(1.0, dt * 6.0)
            elif spd > 750.0:
                self.grip = clamp(self.grip - ((spd - 650.0) / 2150.0) * dt * 0.34, 0.0, 1.0)
                self.pdx += ((tgt - (1.0 - self.grip) * 165.0) - self.pdx) * min(1.0, dt * 7.0)
                if self.grip <= 0.0:
                    self.state, self.pvy, self.tmr = "blown", -265.0, 0.0
                    aud.play("whoosh")
            else:
                self.grip = clamp(self.grip + dt * 0.35, 0.0, 1.0)
                self.pdx += (tgt - self.pdx) * min(1.0, dt * 4.0)
            self.pdx = clamp(self.pdx, 40.0, self.tw - 45.0)
        elif self.state == "jump":
            self.pdx -= (45.0 + spd * 0.03) * dt
            self.pdy += self.pvy * dt
            self.pvy += 1220.0 * dt
            if self.pdy >= 0.0:
                self.pdy, self.pvy, self.state = 0.0, 0.0, "cling"
        elif self.state == "blown":
            self.tmr += dt
            self.pdx -= (290.0 + spd * 0.18) * dt
            self.pdy = min(32.0, self.pdy + self.pvy * dt)
            self.pvy += 660.0 * dt
            if self.tmr > 1.35:
                self.state, self.grip = "rescue", 1.0
                aud.play("whoosh")
        elif self.state == "rescue":
            self.pdx += (tgt - self.pdx) * min(1.0, dt * 5.8)
            self.pdy += (0.0 - self.pdy) * min(1.0, dt * 5.8)
            if abs(tgt - self.pdx) < 6 and abs(self.pdy) < 4:
                self.pdx, self.pdy, self.state = tgt, 0.0, "cling"
    def draw(self, dst, night, spd):
        vib = math.sin(self.anim * 2.2) * (1.2 if spd > 120 else 0.0)
        tx, ty = self.tx, int(RAIL_Y - self.th - 7 + vib + self.pitch)
        if night > 0.25:
            hx, hy = tx + self.tw + 42, ty + self.th - 14
            pygame.draw.polygon(dst, (95, 92, 68), [(hx, hy), (hx + 340, hy - 58), (hx + 340, RAIL_Y + 24)])
            pygame.draw.polygon(dst, (195, 190, 138), [(hx, hy), (hx + 185, hy - 26), (hx + 185, RAIL_Y + 12)])
        dst.blit(self.sprites[night > 0.45], (tx, ty - 38))
        px = int(tx + self.pdx)
        py = int(ty - 20 + self.pdy + math.sin(self.anim) * (2.5 if spd > 50 else 0.5))
        if self.state == "rescue":
            pygame.draw.ellipse(dst, (255, 110, 130), (px - 22, py - 32, 44, 24))
            pygame.draw.line(dst, (235, 235, 240), (px - 13, py - 12), (px, py + 4), 1)
            pygame.draw.line(dst, (235, 235, 240), (px + 13, py - 12), (px, py + 4), 1)
        fur = (224, 186, 132) if night < 0.6 else (162, 132, 94)
        shd, out = tuple(max(0, c - 44) for c in fur), (28, 22, 18)
        pygame.draw.circle(dst, shd, (px - 20, py + 5), 6)
        pygame.draw.ellipse(dst, fur, (px - 20, py, 40, 22))
        if self.outfit == 3:
            pygame.draw.ellipse(dst, (46, 118, 204), (px - 18, py + 1, 32, 19))
        pygame.draw.ellipse(dst, out, (px - 20, py, 40, 22), 2)
        pygame.draw.ellipse(dst, shd, (px - 11, py + 17, 12, 6))
        pygame.draw.ellipse(dst, shd, (px + 9, py + 17, 12, 6))
        pygame.draw.circle(dst, fur, (px + 16, py + 3), 15)
        pygame.draw.circle(dst, out, (px + 16, py + 3), 15, 2)
        pygame.draw.ellipse(dst, (38, 30, 26), (px + 17, py - 1, 13, 12))
        pygame.draw.polygon(dst, (38, 30, 26), [(px + 5, py - 6), (px + 14, py - 16), (px + 19, py - 2)])
        pygame.draw.circle(dst, (255, 255, 255), (px + 19, py + 1), 4)
        pygame.draw.circle(dst, (15, 15, 20), (px + 20, py + 1), 2)
        wv = math.sin(self.anim * 1.6) * (6 if spd > 80 else 1)
        if self.outfit == 0:
            pygame.draw.line(dst, (206, 174, 126), (px + 4, py + 2), (px + 6, py + 16), 4)
            pygame.draw.line(dst, (206, 174, 126), (px + 3, py + 7), (px - 26 - int(spd * 0.008), py + 4 + int(wv)), 5)
            pygame.draw.line(dst, (186, 36, 44), (px - 6, py + 6), (px - 18, py + 5 + int(wv * 0.6)), 2)
        elif self.outfit == 1:
            pygame.draw.rect(dst, (118, 76, 44), (px + 4, py - 14, 22, 9), border_radius=4)
            pygame.draw.rect(dst, (164, 124, 88), (px + 2, py - 7, 10, 13), border_radius=3)
        elif self.outfit == 2:
            pygame.draw.ellipse(dst, (108, 66, 38), (px + 5, py - 13, 21, 9))
            pygame.draw.rect(dst, (36, 186, 232), (px + 14, py - 3, 11, 6), border_radius=2)

def draw_poles_and_wind(dst, cam, ngt, spd, wind):
    pcol = (64, 72, 84) if not ngt else (30, 36, 46)
    arm_c = (96, 106, 122) if not ngt else (46, 54, 68)
    for px in range(-(int(cam * 1.28) % 420), W + 420, 420):
        pygame.draw.rect(dst, pcol, (px, RAIL_Y - 142, 7, 152))
        pygame.draw.rect(dst, (44, 50, 60), (px - 3, RAIL_Y - 4, 13, 14))
        for fy in range(RAIL_Y - 136, RAIL_Y - 12, 22):
            pygame.draw.line(dst, arm_c, (px + 1, fy), (px + 5, fy + 11), 1)
        pygame.draw.line(dst, arm_c, (px + 6, RAIL_Y - 128), (px + 56, RAIL_Y - 128), 3)
        pygame.draw.line(dst, arm_c, (px + 6, RAIL_Y - 108), (px + 46, RAIL_Y - 128), 2)
        pygame.draw.rect(dst, (130, 175, 215), (px + 50, RAIL_Y - 131, 6, 6))
        if ngt:
            pygame.draw.circle(dst, (255, 220, 135), (px + 3, RAIL_Y - 138), 3)
    pygame.draw.line(dst, pcol, (0, RAIL_Y - 125), (W, RAIL_Y - 125), 2)
    pygame.draw.line(dst, arm_c, (0, RAIL_Y - 135), (W, RAIL_Y - 135), 1)
    if spd > 1350.0:
        w_ratio = clamp((spd - 1350.0) / (Cfg.MAX_SPD - 1350.0), 0.0, 1.0)
        wcol = mix_col((190, 220, 245), (255, 255, 255), w_ratio)
        for wx, wy, wl, _ in wind[:int(8 + 20 * w_ratio)]:
            pygame.draw.line(dst, wcol, (int(wx), int(wy)), (int(wx + wl * (0.6 + w_ratio * 0.7)), int(wy)), 1)
class Game:
    def __init__(self):
        self.aud, self.wld = Audio(), World()
        self.sky, self.scn, self.act = SkyAndLandmarks(), Scenery(), TrainPug()
        self.cam, self.spd, self.cruise, self.cidx = 0.0, 1150.0, 1150.0, 0
        self.stop_tmr, self.last_st, self.wlist = 0.0, -9999, ["clear", "rain", "snow"]
        self.state, self.outfits = "menu", ["Шарф Burberry", "Ушанка", "Авиатор", "Жилет"]
        self.btns, self.m_btns = self._ui(), self._menu_ui()
        self.hud_key, self.hud_surf = None, None

    def _mk_btn(self, w, h, txt, bg, brd, alpha=195, font=F_SM):
        ck = (255, 0, 255)
        s = pygame.Surface((w, h)).convert()
        s.fill(ck)
        s.set_colorkey(ck)
        pygame.draw.rect(s, bg, (0, 0, w, h), border_radius=h // 2)
        pygame.draw.rect(s, brd, (0, 0, w, h), 2, border_radius=h // 2)
        t = font.render(txt, True, (245, 248, 255))
        s.blit(t, t.get_rect(center=(w // 2, h // 2)))
        s.set_alpha(alpha)
        return s

    def _ui(self):
        bh, bw, y = 42, 86, H - 52
        items = [("slow", "Медл.", 10), ("fast", "Быстр.", 15 + bw), ("jump", "Прыжок", 20 + bw * 2), ("hold", "Держать", 25 + bw * 3),
                 ("look", "Наряд", W - bw * 4 - 25), ("time", "Сутки", W - bw * 3 - 20), ("weather", "Погода", W - bw * 2 - 15), ("city", "Город »", W - bw - 10)]
        return [(k, pygame.Rect(x, y, bw, bh), self._mk_btn(bw, bh, t, (20, 28, 44), (110, 150, 210), 185)) for k, t, x in items]

    def _menu_ui(self):
        cx = W // 2
        return [("play", pygame.Rect(cx - 125, 245, 250, 56), self._mk_btn(250, 56, "ИГРАТЬ", (216, 36, 48), (255, 195, 195), 240, F_MD)),
                ("m_look", pygame.Rect(cx - 195, 318, 185, 42), self._mk_btn(185, 42, "Сменить наряд", (24, 36, 58), (120, 165, 225), 215)),
                ("m_snd", pygame.Rect(cx + 10, 318, 185, 42), self._mk_btn(185, 42, "Звук: ВКЛ/ВЫКЛ", (24, 36, 58), (120, 165, 225), 215))]

    def down(self, pos):
        if self.state == "menu":
            for k, r, _ in self.m_btns:
                if r.collidepoint(pos):
                    self.aud.play("click")
                    if k == "play":
                        self.state = "play"
                        self.aud.play("horn")
                    elif k == "m_look":
                        self.act.outfit = (self.act.outfit + 1) % 4
                    elif k == "m_snd":
                        self.aud.muted = not self.aud.muted
            return
        for k, r, _ in self.btns:
            if r.collidepoint(pos):
                self.aud.play("click")
                if k == "slow": self.cruise = clamp(self.cruise - 380.0, 0.0, Cfg.MAX_SPD)
                elif k == "fast": self.cruise = clamp(self.cruise + 380.0, 0.0, Cfg.MAX_SPD)
                elif k == "jump": self.act.jump(self.aud)
                elif k == "hold": self.act.hold = True
                elif k == "look": self.act.outfit = (self.act.outfit + 1) % 4
                elif k == "time":
                    self.wld.auto_tod = False
                    self.wld.tgt_tod = 0.75 if self.wld.sun_state()[2] < 0.5 else 0.25
                elif k == "weather": self.wld.w_mode = self.wlist[(self.wlist.index(self.wld.w_mode) + 1) % 3]
                elif k == "city":
                    self.cidx = (self.cidx + 1) % len(CITIES)
                    self.cam = max(0.0, (CITIES[self.cidx]["ch"] - 4) * Cfg.CHUNK_W)
                    self.stop_tmr, self.last_st = 0.0, -9999
                    self.aud.play("horn")
                return
        self.act.hold = True

    def _draw_menu(self):
        ov = pygame.Surface((W, H)).convert()
        ov.fill((10, 16, 28))
        ov.set_alpha(135)
        screen.blit(ov, (0, 0))
        card = pygame.Rect(W // 2 - 260, 74, 520, 315)
        pygame.draw.rect(screen, (18, 26, 42), card, border_radius=24)
        pygame.draw.rect(screen, (216, 36, 48), (card.x + 24, card.y + 86, card.w - 48, 4), border_radius=2)
        pygame.draw.rect(screen, (115, 160, 225), card, 2, border_radius=24)
        t1 = F_LG.render("САПСАН И МОПС", True, (248, 250, 255))
        t2 = F_SM.render("Скоростной экспресс: Санкт-Петербург — Краснодар", True, (185, 208, 238))
        t3 = F_SM.render(f"Наряд: {self.outfits[self.act.outfit]}  •  Звук: {'ВЫКЛ' if self.aud.muted else 'ВКЛ'}", True, (245, 215, 130))
        screen.blit(t1, t1.get_rect(center=(W // 2, 122)))
        screen.blit(t2, t2.get_rect(center=(W // 2, 168)))
        screen.blit(t3, t3.get_rect(center=(W // 2, 208)))
        for _, r, s in self.m_btns: screen.blit(s, r.topleft)

    def run(self):
        ok = True
        while ok:
            dt = min(0.05, clock.tick(Cfg.FPS) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE): ok = False
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1: self.down(ev.pos)
                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1: self.act.hold = False
            ci = int(self.cam // Cfg.CHUNK_W)
            if self.state == "menu":
                self.spd = 950.0
            elif self.stop_tmr > 0.0:
                self.stop_tmr, self.spd = self.stop_tmr - dt, 0.0
                if self.stop_tmr <= 0.0: self.aud.play("horn")
            else:
                tgt = self.cruise
                for st in self.wld.stations:
                    if st != self.last_st and 0 <= st - ci <= 3 and self.cruise > 120.0:
                        dist = (st * Cfg.CHUNK_W) - self.cam
                        if 0 < dist < Cfg.CHUNK_W * 2.4:
                            tgt = max(75.0, self.cruise * ((dist / (Cfg.CHUNK_W * 2.4)) ** 0.75))
                            if dist < 48: self.spd, self.stop_tmr, self.last_st = 0.0, 2.8, st
                            break
                self.spd += (tgt - self.spd) * min(1.0, dt * (2.6 if tgt < self.spd else 1.4))
            self.cam += self.spd * dt
            self.wld.update_env(dt, self.spd)
            for p in self.wld.parts:
                p[0] = (p[0] - (220 + self.spd * 0.25) * p[2] * dt) % W
                p[1] = (p[1] + (360 if self.wld.rain_a > self.wld.snow_a else 85) * p[2] * dt) % H
            if self.state == "play": self.aud.update(dt, self.spd)
            self.act.update(dt, self.spd, self.aud)
            b1, b2, bl, city = self.wld.biome_at(ci)
            sun_st = self.wld.sun_state()
            ngt = sun_st[2]
            self.sky.draw(screen, self.cam, b1, b2, bl, sun_st, self.wld.cloud_a)
            pygame.draw.rect(screen, mix_col(mix_col(b1["gd"], b2["gd"], bl), (16, 24, 36), ngt * 0.78), (0, GROUND_Y, W, H - GROUND_Y))
            for idx in range(ci - 1, ci + (W // Cfg.CHUNK_W) + 2):
                ch, sx = self.wld.chunk(idx), idx * Cfg.CHUNK_W - self.cam
                if ch["lm"]: self.sky.landmark(screen, ch["lm"], int(sx + 80), GROUND_Y, ngt)
                self.scn.draw_chunk(screen, ch, sx, ngt, mix_col(b1["tr"], b2["tr"], bl))
            pygame.draw.rect(screen, (66, 70, 76), (0, RAIL_Y, W, 6))
            self.act.draw(screen, ngt, self.spd)
            draw_poles_and_wind(screen, self.cam, ngt > 0.45, self.spd, self.wld.wind)
            rc, sc = int(len(self.wld.parts) * self.wld.rain_a), int(len(self.wld.parts) * self.wld.snow_a)
            for i, p in enumerate(self.wld.parts):
                if i < rc: pygame.draw.line(screen, (175, 205, 235), (int(p[0]), int(p[1])), (int(p[0] - 6), int(p[1] + 12)), 1)
                elif i < rc + sc: pygame.draw.circle(screen, (238, 244, 255), (int(p[0]), int(p[1])), 2)
            if self.state == "menu":
                self._draw_menu()
            else:
                hk = (city, b1["name"], int(self.spd * 0.135), int(clock.get_fps()), " • Остановка" if self.stop_tmr > 0 else "")
                if hk != self.hud_key:
                    self.hud_key, self.hud_surf = hk, F_MD.render(f"{hk[0]} • {hk[1]} • {hk[2]} км/ч{hk[4]} • {hk[3]} FPS", True, (245, 248, 255))
                screen.blit(self.hud_surf, (14, 10))
                pygame.draw.rect(screen, (30, 38, 52), (14, 38, 150, 10), border_radius=5)
                pygame.draw.rect(screen, (75, 220, 120) if self.act.grip > 0.35 else (240, 75, 75), (14, 38, int(150 * self.act.grip), 10), border_radius=5)
                for _, r, s in self.btns: screen.blit(s, r.topleft)
            pygame.display.flip()
        pygame.quit()

if __name__ == "__main__":
    Game().run()
