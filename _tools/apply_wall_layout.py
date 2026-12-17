#!/usr/bin/env python3
"""10실(앞방 5 · 뒷방 5) 벽면 그림 배치를 미술관 큐레이션 기준으로 다시 계산해
data/museum-layout.json 에 쓴다.

규칙
1. 벽마다 액자를 같은 간격(최소 1.3m)·같은 끝 여백으로 가운데 정렬한다.
2. 앞방 정면 벽(Wall-1)은 비밀 문이 차지하는 구간을 뺀 '그림 벽' 안에서만 배치한다
   (문틀·벽 끝에서 최소 1.2m).
3. 뒷방 정면 벽은 히어로를 정확히 가운데(u=0.5)에 두고 좌우 한 점씩을 같은 간격으로 건다.
4. 그림 높이는 엔진(hangHeight)이 눈높이로 맞추고, 여기서는 액자 크기만 정한다
   (히어로는 조금 크게).

앞방(비밀 문이 있는 방): 정면 2점(히어로+짝) · 왼벽 2점 · 오른벽 1점
  — 문이 오른쪽을 차지하므로 정면은 2점만, 나머지는 좌우 벽으로 풀어 방 전체에 분산.
뒷방(문이 없는 방): 정면 3점(가운데 히어로) · 왼벽 1점 · 오른벽 1점
  — 들어서자마자 보이는 도착 벽은 대칭 3점 띠, 좌우 벽에 한 점씩.

사용법: python3 _tools/apply_wall_layout.py [--dry] [--only sapphire,ruby]
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYOUT_PATH = ROOT / 'data/museum-layout.json'
ARTS = json.load(open(ROOT / 'data/artworks.json'))['artworks']

MIN_GAP = 1.3         # 액자 사이 최소 간격
MAX_GAP = 3.0         # 벽이 넓어도 이보다 벌리지 않는다
MIN_EDGE = 1.2        # 벽 끝 여백
MIN_DOOR = 1.2        # 문틀 여백

# 정면 벽 배치 방식: 앞방은 두 점을 벽 끝까지 넓게, 뒷방(도착 벽)은 가운데 띠로
FRONT_WALL_MODE = {'artworks': 'spread', 'backArtworks': 'group'}

# 방마다 벽별 작품 목록 — '벽을 마주본 사람 기준 왼쪽 → 오른쪽'(= 입구 → 안쪽)
PLAN = {
    # ── 앞방: 정면 2 · 왼벽 2 · 오른벽 1 ──────────────────────────────
    'sapphire': {
        'Wall-1': ['school-of-athens', 'mona-lisa'],
        'Wall-3': ['primavera', 'birth-of-venus'],
        'Wall-2': ['girl-pearl'],
    },
    'ruby': {
        'Wall-1': ['luncheon', 'star'],
        'Wall-3': ['galette', 'milkmaid'],
        'Wall-2': ['nightwatch'],
    },
    'emerald': {
        'Wall-1': ['zhao-yuan', 'great-wave'],
        'Wall-3': ['impression-sunrise', 'crows'],
        'Wall-2': ['yan-clouds'],
    },
    'amethyst': {
        'Wall-1': ['broadway', 'dance'],
        'Wall-3': ['composition7', 'three-musicians'],
        'Wall-2': ['joy-of-life'],
    },
    'topaz': {
        'Wall-1': ['water-lilies', 'poppies'],
        'Wall-3': ['irises', 'van-gogh-irises'],
        'Wall-2': ['almond-blossom'],
    },
    # ── 뒷방: 정면 3 · 왼벽 1 · 오른벽 1 ──────────────────────────────
    'sapphire-b': {
        'Wall-1': ['boy-basket', 'chess-girl', 'dog-leash'],
        'Wall-3': ['boy-pipe'],
        'Wall-2': ['monkey-self'],
    },
    'ruby-b': {
        'Wall-1': ['cafe-terrace', 'bedroom-arles', 'two-girls-piano'],
        'Wall-3': ['starry-night'],
        'Wall-2': ['ballet-class'],
    },
    'emerald-b': {
        'Wall-1': ['tres-riches-octobre', 'morning-glories', 'plum-kameido'],
        'Wall-3': ['hunters-snow'],
        'Wall-2': ['woman-parasol'],
    },
    'amethyst-b': {
        'Wall-1': ['goldfish', 'blue-horses', 'i-and-village'],
        'Wall-3': ['dream'],
        'Wall-2': ['sleeping-gypsy'],
    },
    'topaz-b': {
        'Wall-1': ['rousseau-ivy', 'chagall-lovers', 'xie-dance'],
        'Wall-3': ['renoir-vase'],
        'Wall-2': ['wu-128'],
    },
}

# 히어로 대표작은 방의 얼굴이므로 조금 크게 건다 (m)
HERO_HEIGHT = {
    'mona-lisa': 3.1, 'star': 3.0, 'great-wave': 3.2, 'dance': 3.0, 'poppies': 3.0,
    'chess-girl': 2.75, 'bedroom-arles': 2.6, 'morning-glories': 3.0,
    'blue-horses': 2.6, 'chagall-lovers': 2.4,
    # 정면 짝·뒷벽 곁점도 살짝 키워 띠가 눈에 들어오게
    'school-of-athens': 2.6, 'luncheon': 2.4, 'zhao-yuan': 2.9, 'broadway': 2.3,
    'water-lilies': 2.2,
}


def w_of(a):
    """배치 데이터 한 줄의 액자 폭(m)."""
    d = ARTS.get(a['art'], {})
    h = HERO_HEIGHT.get(a['art']) or a.get('height') or d.get('defaultHeight', 2.2)
    return h * d.get('ratio', 0.8)


def distribute(span, widths, mode='even'):
    """span 안에 액자를 놓을 중심 좌표 목록.

    mode='even'   간격과 끝 여백을 같게 (옆벽 1~2점)
    mode='spread' 양 끝 여백은 최소로 두고 두 점을 벽 끝까지 넓게 (앞방 정면 2점)
    mode='group'  1.8m 안팎의 간격으로 가운데 모아 띠처럼 (뒷방 정면 3점)
    """
    lo, hi = span
    L = hi - lo
    n = len(widths)
    total = sum(widths)
    if n == 1:
        return [(lo + hi) / 2]
    if L - total < MIN_GAP * (n - 1):
        raise SystemExit(f'  ! 벽이 좁다: span={L:.2f} 액자합={total:.2f}')
    slack = L - total
    if mode == 'spread':
        gap = min(5.0, slack - 2 * MIN_EDGE)
    elif mode == 'group':
        gap = min(2.0, slack - 2 * MIN_EDGE)
    else:
        gap = slack / (n + 1)
    gap = max(MIN_GAP, min(gap, MAX_GAP if mode != 'spread' else 5.0))
    margin = (slack - gap * (n - 1)) / 2
    if margin < MIN_EDGE - 1e-6:            # 여백이 모자라면 간격을 줄인다
        gap = max(MIN_GAP, (slack - 2 * MIN_EDGE) / (n - 1))
        margin = (slack - gap * (n - 1)) / 2
    out, x = [], lo + margin
    for w in widths:
        out.append(x + w / 2)
        x += w + gap
    return out


def plan_room(slot):
    """한 슬롯(앞방+뒷방)의 u 를 다시 계산한다."""
    r = slot['room']
    W = r['width']
    fd, bd = r['frontDepth'], r['backDepth']
    rows = []

    def do(arts_key, plan, span_front, span_side, axis_front, axis_side):
        by_id = {a['art']: a for a in r[arts_key]}
        listed = set(sum((plan.get(w, []) for w in ('Wall-1', 'Wall-3', 'Wall-2')), []))
        missing = set(by_id) - listed
        if missing:
            raise SystemExit(f'  ! {slot["id"]} {arts_key}: 배치안에 없는 작품 {sorted(missing)}')
        out = []
        for wall in ('Wall-1', 'Wall-3', 'Wall-2'):
            ids = plan.get(wall, [])
            if not ids:
                continue
            # 액자 폭은 데이터의 height(HERO_HEIGHT 반영)를 그대로 쓴다 — 감사 도구와 같은 값
            widths = [w_of(by_id[i]) for i in ids]
            span, axis = (span_front, axis_front) if wall == 'Wall-1' else (span_side, axis_side)
            # 목록은 입구→안쪽 순서인데 distribute 는 벽의 왼쪽(안쪽)부터 놓으므로
            # 폭 목록을 뒤집어 계산한 뒤 결과만 되돌린다 (폭이 다를 때 여백이 틀어지지 않게)
            mode = FRONT_WALL_MODE[arts_key] if wall == 'Wall-1' else 'even'
            centers = distribute(span, widths, mode) if wall == 'Wall-1' else distribute(span, widths[::-1], mode)[::-1]
            for art_id, c in zip(ids, centers):
                a = by_id[art_id]
                a['u'] = round(0.5 + c / axis if wall == 'Wall-1' else 0.5 - c / axis, 4)
                a['wall'] = wall
                if art_id in HERO_HEIGHT:
                    a['height'] = HERO_HEIGHT[art_id]
                rows.append((slot['id'], wall, art_id, a['u'], c))
                out.append(a)
        r[arts_key] = out

    # 앞방 — 정면 그림 벽은 비밀 문 구간을 뺀다
    half = W / 2
    if r.get('doorType') == 'glass-door':
        pw = (r.get('partition') or {}).get('width') or min(W - 7.4, 11.6)
        front_span = (-pw / 2 + 0.55, pw / 2 - 0.55)
    elif r.get('doorX') is not None:
        front_span = (-half + MIN_EDGE, r['doorX'] - r.get('doorW', 2.2) / 2 - MIN_DOOR)
    else:
        front_span = (-half + MIN_EDGE, half - MIN_EDGE)
    do('artworks', PLAN[slot['id']],
       front_span, (-fd / 2 + MIN_EDGE, fd / 2 - MIN_EDGE), W, fd)

    # 뒷방
    if r.get('backArtworks') and slot['id'] + '-b' in PLAN:
        do('backArtworks', PLAN[slot['id'] + '-b'],
           (-half + MIN_EDGE, half - MIN_EDGE), (-bd / 2 + MIN_EDGE, bd / 2 - MIN_EDGE), W, bd)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--only', default='')
    args = ap.parse_args()
    layout = json.load(open(LAYOUT_PATH))
    only = set(x.strip() for x in args.only.split(',') if x.strip())
    for slot in layout['slots']:
        if not slot['room'].get('frontDepth'):
            continue
        if only and slot['id'] not in only:
            continue
        for zone, wall, art, u, c in plan_room(slot):
            print(f'  {zone:<12} {wall:<6} {art:<20} u={u:.3f}  (벽중심 {c:+.2f}m)')
    if args.dry:
        print('(dry) 파일을 쓰지 않았습니다')
        return
    with open(LAYOUT_PATH, 'w') as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('saved', LAYOUT_PATH)


if __name__ == '__main__':
    main()
