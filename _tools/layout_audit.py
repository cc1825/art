#!/usr/bin/env python3
"""10실 벽면 그림 배치 도면 감사 — 벽별 구간(미터)·문 구간·간격·여백·대칭을 출력한다.

사용법: python3 _tools/layout_audit.py [--json]
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYOUT = json.load(open(ROOT / 'data/museum-layout.json'))
ARTS = json.load(open(ROOT / 'data/artworks.json'))['artworks']

MIN_GAP = 1.2          # 액자 사이 최소 간격 (m)
MIN_MARGIN = 0.8       # 벽 끝·문틀에서 최소 여백 (m)
EYE_BOTTOM = 1.45      # 그림 아랫변 기준 높이 (m)


def art_size(a):
    d = ARTS.get(a['art'], {})
    ratio = d.get('ratio', 0.8)
    dh = d.get('defaultHeight', 2.2)
    h = a.get('height') or dh
    return h * ratio, h, d.get('title', a['art'])


def wall_len(room, wall, subD, W):
    return W if wall in ('Wall-1', 'Wall-4') else subD


def room_walls(slot, back=False):
    """벽별 (좌→우) 미터 구간과 문 구간을 돌려준다."""
    r = slot['room']
    W, D = r['width'], r['depth']
    fd, bd = r['frontDepth'], r['backDepth']
    if back:
        subD = bd
        arts = r.get('backArtworks', [])
        door = None
    else:
        subD = fd
        arts = r.get('artworks', [])
        door = None
        if r.get('doorType') == 'glass-door':
            pw = (r.get('partition') or {}).get('width') or min(W - 7.4, 11.6)
            door = {'kind': 'partition', 'a': -pw / 2, 'b': pw / 2,
                    'gaps': [(-(W / 2 - 0.06) , -(pw / 2)), ((pw / 2), (W / 2 - 0.06))]}
        elif r.get('doorX') is not None:
            dx, dw = r['doorX'], r.get('doorW', 2.2)
            door = {'kind': 'door', 'a': dx - dw / 2, 'b': dx + dw / 2, 'x': dx, 'w': dw}
    out = {}
    for wall in ('Wall-1', 'Wall-2', 'Wall-3', 'Wall-4'):
        L = wall_len(r, wall, subD, W)
        box = []
        for a in arts:
            if (a.get('wall') or 'Wall-1') != wall:
                continue
            w, h, title = art_size(a)
            u = a.get('u', 0.5)
            if wall in ('Wall-1', 'Wall-4'):
                c = (u - 0.5) * W
            else:
                # wallPlacementSub: z = zc + (0.5 - u) * subD → 벽 왼쪽(입구 쪽)부터
                c = (u - 0.5) * subD
            box.append({'art': a['art'], 'title': title, 'u': u, 'w': w, 'h': h,
                        'c': c, 'a': c - w / 2, 'b': c + w / 2,
                        'bottom': a.get('v', 0.5)})
        box.sort(key=lambda x: x['a'])
        out[wall] = {'len': L, 'items': box}
    return out, door


def analyse(name, slot, back=False):
    r = slot['room']
    H = r.get('height', 10)
    walls, door = room_walls(slot, back)
    issues = []
    print(f"\n=== {name}  W={r['width']} D={r['depth']} H={H} "
          f"{'(뒷방)' if back else ''}")
    if door:
        if door['kind'] == 'door':
            print(f"    비밀 문 x={door['x']:.2f} 폭{door['w']} → 차지 {door['a']:.2f}…{door['b']:.2f}"
                  f" | 벽 오른쪽 남는 폭 {r['width']/2 - door['b']:.2f}m, 왼쪽 {door['a'] + r['width']/2:.2f}m")
        else:
            print(f"    가벽 {door['a']:.2f}…{door['b']:.2f} + 양옆 유리문 틈 "
                  f"{door['gaps'][0][0]:.2f}…{door['gaps'][0][1]:.2f},{door['gaps'][1][0]:.2f}…{door['gaps'][1][1]:.2f}")
    for wall, d in walls.items():
        items = d['items']
        if not items:
            continue
        L = d['len']
        print(f"  {wall}  길이 {L:.1f}m  {len(items)}점")
        for it in items:
            print(f"     {it['title'][:24]:<26} u={it['u']:.3f} 차지 {it['a']:+.2f}…{it['b']:+.2f} (폭 {it['w']:.2f})"
                  f" 아랫변 {it['bottom']:.2f}")
        # 벽 안에서의 위치 (0=왼쪽 끝, 1=오른쪽 끝)
        half = L / 2
        # 앞방 정면 벽은 오른쪽 끝이 벽이 아니라 '문틀'이다 → 문틀까지의 여백으로 잰다
        left_edge, right_edge = -half, half
        if door and wall == 'Wall-1':
            if door['kind'] == 'door':
                right_edge = door['a']
            else:                                   # 5관: 가벽 폭 안에서만 건다
                left_edge, right_edge = door['a'], door['b']
        margins = [items[0]['a'] - left_edge, right_edge - items[-1]['b']]
        gaps = [items[i + 1]['a'] - items[i]['b'] for i in range(len(items) - 1)]
        print(f"     끝 여백 좌 {margins[0]:.2f}m / 우 {margins[1]:.2f}m"
              + (f" | 간격 {', '.join(f'{g:.2f}' for g in gaps)}" if gaps else ''))
        if margins[0] < 0 or margins[1] < 0:
            issues.append(f'{wall}: 벽 밖으로 나감')
        if margins[0] < MIN_MARGIN - 0.01 or margins[1] < MIN_MARGIN - 0.01:
            issues.append(f'{wall}: 끝 여백 부족({margins[0]:.2f}/{margins[1]:.2f})')
        if gaps and min(gaps) < MIN_GAP:
            issues.append(f'{wall}: 간격 좁음({min(gaps):.2f})')
        if gaps and max(gaps) - min(gaps) > 0.6:
            issues.append(f'{wall}: 간격 불균등({min(gaps):.2f}~{max(gaps):.2f})')
        if abs(margins[0] - margins[1]) > 0.8:
            issues.append(f'{wall}: 좌우 여백 불균형({margins[0]:.2f}/{margins[1]:.2f})')
        # 문과의 관계
        if door and wall == 'Wall-1':
            if door['kind'] == 'door':
                dgap = door['a'] - items[-1]['b']
                print(f"     마지막 그림 → 문틀 여백 {dgap:.2f}m")
                if dgap < MIN_MARGIN:
                    issues.append(f'{wall}: 문틀과 붙음({dgap:.2f})')
                # 그림이 몰려 있는지: 그림 띠의 중심과 그림 놓을 수 있는 구간 중심 비교
                spanL, spanR = -half + MIN_MARGIN, door['a'] - MIN_MARGIN
                mid_span = (spanL + spanR) / 2
                mid_art = (items[0]['a'] + items[-1]['b']) / 2
                print(f"     그림 놓을 수 있는 구간 {spanL:.2f}…{spanR:.2f} 중심 {mid_span:.2f} | 그림 띠 중심 {mid_art:.2f}"
                      f" (치우침 {mid_art - mid_span:+.2f}m)")
                if abs(mid_art - mid_span) > 0.8:
                    issues.append(f'{wall}: 문 쪽으로 치우침({mid_art - mid_span:+.2f})')
    # 높이
    for wall, d in walls.items():
        for it in d['items']:
            if it['h'] / 2 + EYE_BOTTOM > H - 0.5:
                issues.append(f"{wall}/{it['art']}: 천장에 붙음")
    print('  → ' + ('문제 없음' if not issues else ' / '.join(issues)))
    return issues


def main():
    total = []
    for slot in LAYOUT['slots']:
        if not slot['room'].get('frontDepth'):
            continue
        e = analyse(f"{slot['index']} {slot['name']}", slot, False)
        total += [(slot['index'] + ' ' + i) for i in e]
        if slot['room'].get('backArtworks'):
            e = analyse(f"{slot['index']} {slot['name']} · 뒷방", slot, True)
            total += [(slot['index'] + '-b ' + i) for i in e]
    print('\n\n########## 요약 ##########')
    print(f'{len(total)}건')
    for t in total:
        print(' -', t)


if __name__ == '__main__':
    main()
