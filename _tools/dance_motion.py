"""마티스 《춤》(원작 img/138.jpg) — 강강술래처럼 고리가 도는 모션.
원작 그림·색·구도 그대로. 인물 고리를 '손 잡은 지점'을 축으로 하여 인물들이 차례로
밀리고 당겨지며(고리가 도는 파동) 팔다리가 율동하고, 고리 전체가 숨쉬듯 커졌다 작아진다.
"""
import cv2, numpy as np, math, os

SRC = 'img/138.jpg'
OUT = '_audio/dance_frames'
T = 8.0
FPS = 30
img = cv2.imread(SRC)
H, W = img.shape[:2]
b, g, r = img[:, :, 0].astype(int), img[:, :, 1].astype(int), img[:, :, 2].astype(int)
mask = ((r > 140) & (r > g * 1.5) & (g > b * 1.1)).astype(np.uint8)
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), 1)
ys, xs = np.nonzero(mask)
cx, cy = xs.mean(), ys.mean()

# 각도별 실루엣 두께 → 손 잡은 지점(얇은 곳) 5개를 72° 간격으로 고른다
nb = 720
thick = np.zeros(nb)
for i in range(nb):
    a = i / nb * 2 * math.pi
    cnt = 0
    for rr in np.arange(15, 470, 3.0):
        x = int(cx + math.cos(a) * rr); y = int(cy + math.sin(a) * rr)
        if 0 <= x < W and 0 <= y < H and mask[y, x]:
            cnt += 1
    thick[i] = cnt
sm = np.convolve(np.r_[thick[-12:], thick, thick[:12]], np.ones(25) / 25, 'same')[12:-12]
start = int(np.argmin(sm))
piv = []
for k in range(5):
    target = (start + k * nb / 5) % nb
    win = [(int(target + d)) % nb for d in range(-int(nb / 14), int(nb / 14) + 1)]
    piv.append(min(win, key=lambda i: sm[i]))
piv = sorted(set(piv))
while len(piv) < 5:
    piv.append(int((piv[-1] + nb / 5) % nb))
    piv = sorted(set(piv))
pivA = np.array([p / nb * 2 * math.pi for p in piv])
print('center', round(cx, 1), round(cy, 1), 'hand pivots deg', [round(p * 360 / nb) for p in piv])

xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
dx, dy = xx - cx, yy - cy
rr = np.sqrt(dx * dx + dy * dy)
ph = np.arctan2(dy, dx)

# 각 픽셀의 소속 인물 구간 k 와, 축에서 0 / 가운데서 1 인 가중치
wgt = np.zeros_like(ph)
widx = np.zeros(ph.shape, dtype=np.int32)
for k in range(5):
    a0 = pivA[k]
    a1 = pivA[(k + 1) % 5] + (2 * math.pi if k == 4 else 0)
    p = ph.copy()
    p = np.where(p < a0, p + 2 * math.pi, p)
    s = (p - a0) / max(1e-6, (a1 - a0))
    inside = (s >= 0) & (s <= 1)
    ww = np.sin(np.pi * np.clip(s, 0, 1)) ** 0.7
    wgt = np.where(inside & (rr > 6), ww, wgt)
    widx = np.where(inside & (rr > 6), k, widx)

soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 7)
soft = 0.35 + 0.65 * soft

A = 0.26          # 인물 흔들림(rad) — 손을 축으로 몸이 크게 휘어진다
BREATH = 0.045    # 고리 전체 호흡
LIFT = 0.028      # 인물별 위아래 율동(반지름 방향)
WAVES = 2         # 한 바퀴(8초) 동안 고리를 따라 도는 파동 수

os.makedirs(OUT, exist_ok=True)
n = int(T * FPS)
for f in range(n):
    t = f / n
    phase = 2 * math.pi * t
    swing = np.sin(WAVES * phase + widx * (2 * math.pi / 5))
    # 고리 전체가 천천히 한 바퀴 도는 듯한 흔들림 + 인물별 큰 율동
    dphi = (A * wgt * swing * soft) + (0.055 * soft * np.sin(phase))
    # 고리 전체가 숨쉬듯 + 인물마다 살짝 들썩
    dr = rr * (BREATH * math.sin(phase * 2)) + rr * LIFT * wgt * np.cos(WAVES * phase + widx * (2 * math.pi / 5) + 1.2) * soft
    # 인물별 들썩임(위아래) — 화면 y 방향 이동을 각도가 아니라 세로 시프트로 준다

    r2 = rr + dr
    p2 = ph + dphi
    mapx = (cx + r2 * np.cos(p2)).astype(np.float32)
    mapy = (cy + r2 * np.sin(p2)).astype(np.float32)
    # 인물 구간별 위아래 들썩임 — 세로 이동 필드를 더한다
    bob = (5.0 * wgt * np.sin(2 * phase + widx * (2 * math.pi / 5))) * soft
    mapy = (mapy + bob).astype(np.float32)
    out = cv2.remap(img, mapx, mapy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT101)
    cv2.imwrite(f'{OUT}/f{f:04d}.png', out)
print('frames', n)
