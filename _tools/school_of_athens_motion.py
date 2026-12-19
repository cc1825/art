"""라파엘로 《아테네 학당》(원작 img/028.jpg) — 은서 이야기 영상 ❝아테네 학당 이야기❞

시트 이야기(2026-12-18):
  "이건 학교 입학식이어서 부모님 상담처럼 사람들이 이야기도 나누고 있는거야.
   왼 쪽에 있는 사람이 저기로 가시면 돼요 라고 하고 있고 그 옆 사람이 캠프반 어딨어요? 라고 물어본거야.
   오른쪽 아래 사람은 선생님이고 주위 아이들에게 도형그리기를 알려주는거야."

원작 그림 그대로(1100×853, 비율 1.29 — 액자 비율과 같음) 안에서:
  1) AI 영상(videos --image img/028.jpg)을 SIFT 호모그래피로 원작 좌표에 정렬해,
     오른쪽 아래 선생님·아이들·바닥 도형판이 실제로 움직이는 부분만 원작 위에 자연스럽게 얹는다.
     (8초 루프: 0→4초 정방향, 4→8초 역방향 핑퐁 → 팔을 뻗었다가 돌아오는 동작이 끊김 없이 반복)
  2) 왼쪽: 갈색 옷 남자의 오른팔이 오른쪽을 가리키며 손짓("저기로 가시면 돼요"),
     그 옆 파란 옷 남자가 고개를 끄덕이며 묻는 모습("캠프반 어딨어요?")을
     원작 픽셀의 국소 회전 워프로 움직인다.
  3) 오른쪽 아래 바닥의 도형판에 분필 도형(원·삼각형·사각형)이 그려졌다 지워진다.

출력: _audio/school_frames/%04d.jpg (1100×853) → ffmpeg 으로 living/school-of-athens.mp4 (960×744, 24fps, 8s)
"""
import cv2, numpy as np, math, os, sys

SRC = 'img/028.jpg'
AI = os.environ.get('AI_SRC', '/workspace/downloads/school-of-athens_ai.mp4')
OUT = '_audio/school_frames'
T = 8.0
FPS = 24

O = cv2.imread(SRC)
Hh, Ww = O.shape[:2]
assert (Ww, Hh) == (1100, 853)

# ── 1) AI 영상 프레임 읽기 ──────────────────────────────────────────
cap = cv2.VideoCapture(AI)
ai_frames = []
while True:
    ok, fr = cap.read()
    if not ok:
        break
    ai_frames.append(fr)
cap.release()
print('AI frames:', len(ai_frames), ai_frames[0].shape)
assert len(ai_frames) > 30


def align_ai():
    """SIFT + RANSAC 호모그래피: AI 프레임 → 원작 좌표."""
    g1 = cv2.cvtColor(O, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(ai_frames[0], cv2.COLOR_BGR2GRAY)
    sift = cv2.SIFT_create(4000, contrastThreshold=0.02)
    k1, d1 = sift.detectAndCompute(g1, None)
    k2, d2 = sift.detectAndCompute(g2, None)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    mm = bf.knnMatch(d2, d1, k=2)
    good = [m for m, n in mm if m.distance < 0.75 * n.distance]
    src = np.float32([k2[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    dst = np.float32([k1[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    Hm, mask = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
    print('SIFT inliers %d/%d' % (int(mask.sum()), len(good)))
    return Hm


Hm = align_ai()

# 움직이는 부분(오른쪽 아래 선생님·아이들·도형판)만 AI 프레임으로 바꾼다.
yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
ai_mask = ((xx - 812) / 100.0) ** 2 + ((yy - 612) / 78.0) ** 2
w_ai = np.clip(1.75 - 1.75 * ai_mask, 0, 1).astype(np.float32)   # 중심 1 → 가장자리 0
w_ai = cv2.GaussianBlur(w_ai, (0, 0), 14)
w_ai = np.clip(w_ai * 1.15, 0, 1)[..., None]
O_f = O.astype(np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def local_warp(img_f, cx, cy, rx, ry, ang, px, py, ori=0.0, shift=(0.0, 0.0), feather=0.45):
    """(cx,cy) 둘레 타원(회전 ori 포함) 안쪽 픽셀을 (px,py) 축으로 ang 만큼 돌리고 shift 만큼 민다.
    중심에서 1, 가장자리에서 0 으로 부드럽게 섞는다."""
    pad = 18
    x0 = max(0, int(cx - rx - abs(shift[0]) - pad)); x1 = min(Ww, int(cx + rx + abs(shift[0]) + pad))
    y0 = max(0, int(cy - ry - abs(shift[1]) - pad)); y1 = min(Hh, int(cy + ry + abs(shift[1]) + pad))
    gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    # 타원 좌표계
    co, si = math.cos(ori), math.sin(ori)
    dx = gx - cx; dy = gy - cy
    eu = dx * co + dy * si
    ev = -dx * si + dy * co
    rr = np.sqrt((eu / rx) ** 2 + (ev / ry) ** 2)
    m = 1.0 - smoothstep(1.0 - feather, 1.0, rr)
    m = m.astype(np.float32)[..., None]
    # 축(px,py) 기준 회전 + 평행이동 (목적지 → 원본 역변환)
    ca, sa = math.cos(-ang), math.sin(-ang)
    sx = gx - shift[0] - px; sy = gy - shift[1] - py
    srcx = px + sx * ca - sy * sa
    srcy = py + sx * sa + sy * ca
    warped = cv2.remap(img_f, srcx.astype(np.float32), srcy.astype(np.float32), cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REFLECT)
    patch = img_f[y0:y1, x0:x1]
    out = patch * (1 - m) + warped * m
    img_f[y0:y1, x0:x1] = out


# ── 3) 도형판 (원작 좌표): 어두운 판의 네 모서리 ───────────────────
# 판 내부(844..889, 650..661)를 덮는 사다리꼴. 원근에 맞춰 (u,v) → 픽셀.
SL_TL = np.array([845.0, 651.5]); SL_TR = np.array([886.0, 649.5])
SL_BR = np.array([891.0, 659.0]); SL_BL = np.array([850.0, 661.5])


def slate_pt(u, v):
    top = SL_TL * (1 - u) + SL_TR * u
    bot = SL_BL * (1 - u) + SL_BR * u
    return top * (1 - v) + bot * v


def poly_pts(pts, n=None):
    """pts: [(u,v)...] 도형 꼭짓점 → 이어 그린 픽셀 점 배열 (닫힌 도형)."""
    out = []
    pts = list(pts) + [pts[0]]
    for i in range(len(pts) - 1):
        a = slate_pt(*pts[i]); b = slate_pt(*pts[i + 1])
        for k in range(24):
            tt = k / 24.0
            out.append(a * (1 - tt) + b * tt)
    out.append(slate_pt(*pts[0]))
    return np.array(out, dtype=np.float32)


def circle_pts(cu, cv_, ru, rv, n=40):
    a = np.linspace(0, 2 * math.pi, n + 1)
    return np.array([slate_pt(cu + math.cos(t) * ru, cv_ + math.sin(t) * rv) for t in a], dtype=np.float32)


SHAPES = [
    poly_pts([(0.20, 0.16), (0.34, 0.85), (0.05, 0.85)]),                  # 삼각형 (왼쪽)
    circle_pts(0.50, 0.5, 0.10, 0.36),                                        # 원 (가운데)
    poly_pts([(0.68, 0.18), (0.94, 0.18), (0.94, 0.82), (0.68, 0.82)]),      # 사각형 (오른쪽)
]

# 도형판 주변만 잘라 4배 슈퍼샘플링으로 그린다
SB_X0, SB_Y0, SB_X1, SB_Y1 = 835, 643, 900, 669
SB_S = 4
SLC_MASK = None


def draw_shapes(fr, t):
    """0.6~4.2초 사이 3개 도형이 차례로 그려지고, 4.2~7.3초 유지, 마지막 0.7초에 지워진다."""
    global SLC_MASK
    global_t = t * T
    fade = 1.0 - smoothstep(T - 0.7, T - 0.05, global_t)
    if fade <= 0.01:
        return fr
    bw, bh = SB_X1 - SB_X0, SB_Y1 - SB_Y0
    layer = np.zeros((bh * SB_S, bw * SB_S, 3), np.uint8)
    for i, pts in enumerate(SHAPES):
        t0 = 0.6 + i * 1.25
        t1 = t0 + 1.1
        p = smoothstep(t0, t1, global_t)
        if p <= 0:
            continue
        # 선이 그려지는 느낌: 앞쪽 p 비율만큼 점을 찍는다 (그리기 시작한 꼭짓점에서)
        m = max(2, int(len(pts) * p))
        seg = pts[:m]
        # 촛분필 느낌 — 밝은 크림색, 살짝 반짝임
        flick = 0.86 + 0.14 * math.sin(global_t * 9.0 + i * 2.1)
        col = (int(200 * flick), int(230 * flick), int(244 * flick))   # BGR: 따뜻한 흰색
        q = np.round((seg - [SB_X0, SB_Y0]) * SB_S).astype(np.int32)
        cv2.polylines(layer, [q], False, col, 3, cv2.LINE_AA)
        if m < len(pts):
            p_last = q[-1]
            cv2.circle(layer, (int(p_last[0]), int(p_last[1])), 3, (255, 250, 230), -1, cv2.LINE_AA)
    layer = cv2.resize(layer, (bw, bh), interpolation=cv2.INTER_AREA).astype(np.float32)
    glow = cv2.GaussianBlur(layer, (0, 0), 1.4) * 0.8
    layer = np.clip(layer + glow, 0, 255) * fade
    if SLC_MASK is None:
        q = np.round(np.array([slate_pt(0, 0), slate_pt(1, 0), slate_pt(1, 1), slate_pt(0, 1)])).astype(np.int32)
        mk = np.zeros((Hh, Ww), np.float32)
        cv2.fillPoly(mk, [q], 1.0)
        mk = cv2.GaussianBlur(mk, (0, 0), 0.9)
        SLC_MASK = np.clip(mk * 1.4, 0, 1)[SB_Y0:SB_Y1, SB_X0:SB_X1, None]
    out = fr.astype(np.float32)
    patch = out[SB_Y0:SB_Y1, SB_X0:SB_X1]
    patch += layer * SLC_MASK
    out[SB_Y0:SB_Y1, SB_X0:SB_X1] = patch
    return np.clip(out, 0, 255).astype(np.uint8)


def ai_frame_at(u):
    idx = u * (len(ai_frames) - 1)
    i0 = int(math.floor(idx)); i1 = min(len(ai_frames) - 1, i0 + 1)
    f = idx - i0
    if f <= 0.001:
        return ai_frames[i0]
    return cv2.addWeighted(ai_frames[i0], 1 - f, ai_frames[i1], f, 0)


os.makedirs(OUT, exist_ok=True)
for fn in os.listdir(OUT):
    if fn.endswith('.jpg'):
        os.remove(os.path.join(OUT, fn))

n = int(T * FPS)
two_pi = 2 * math.pi
for f in range(n):
    t = f / n
    # 1) AI 프레임: 8초 동안 0→1→0 (핑퐁) → 팔을 뻗었다 돌아오는 자연스러운 반복
    u = (t / 0.5) if t < 0.5 else ((1 - t) / 0.5)
    u = min(1.0, max(0.0, u))
    ai = ai_frame_at(u)
    ali = cv2.warpPerspective(ai, Hm, (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    fr_f = O_f * (1 - w_ai) + ali.astype(np.float32) * w_ai

    # 2) 왼쪽 인물들 — 국소 워프
    # 2a) 갈색 옷 남자(왼쪽): 어깨(198,393) 축으로 뻗은 오른팔이 위아래로 손짓 (±10°) → "저기로 가시면 돼요"
    ang_arm = math.radians(12.0) * math.sin(two_pi * 2 * t)
    local_warp(fr_f, cx=224, cy=414, rx=27, ry=8.5, ang=ang_arm, px=198, py=398, ori=math.radians(12), feather=0.5)
    # 2b) 그 옆 파란 옷 남자(이마에 손 얹고 두리번): 목(352,404) 축으로 고개를 끄덕이며 묻는다 (±5.5°, 살짝 상하)
    ang_nod = math.radians(6.0) * math.sin(two_pi * 4 * t)
    bob = -2.4 * math.sin(two_pi * 4 * t)
    local_warp(fr_f, cx=353, cy=383, rx=26, ry=25, ang=ang_nod, px=352, py=404, ori=0.0, shift=(0.0, bob), feather=0.55)
    # 2c) 뒤의 붉은 옷 남자: 내민 팔을 살짝 흔들며 함께 안내 (±5°)
    ang_red = math.radians(5.5) * math.sin(two_pi * 2 * t + 0.9)
    local_warp(fr_f, cx=258, cy=364, rx=25, ry=9.5, ang=ang_red, px=287, py=381, ori=math.radians(-28), feather=0.5)

    fr = np.clip(fr_f, 0, 255).astype(np.uint8)
    # 3) 바닥 도형판에 분필 도형
    fr = draw_shapes(fr, t)
    cv2.imwrite(os.path.join(OUT, '%04d.jpg' % f), fr, [cv2.IMWRITE_JPEG_QUALITY, 92])

print('wrote', n, 'frames ->', OUT)
