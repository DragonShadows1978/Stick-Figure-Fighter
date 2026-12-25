"""Check script samples, ground contacts and the phase on gait entries."""
from collections import Counter
import sys

from stagekit import BASE, PS3, load, save, setup
from measure import rows
from fighter_animation import FEET, SOLE, STRIDE
from fighter_rig import HEAD_R, pose_at
from sprite_system import SCALE

F = PS3/'final'


# Prior art — SFF Full_Assets rig.js (2026), PS1 foot_line, PS3 M1 and M5.
# PS3 checks recorded contacts and distances including gait entries. No prior art known to me for this exact audit.
def screen(row):
    j = row['joints']
    top = row['anchor'][1]-SOLE-SCALE*max(j[k][1] for k in FEET)
    return {k:(row['anchor'][0]+SCALE*row['facing_scale']*u,top+SCALE*v) for k,(u,v) in j.items()}


def margin(row, area):
    x,y,w,h = area
    return min(min(a-x,x+w-a,b-y,y+h-b)-(HEAD_R*SCALE+2.6 if k=='headCenter' else 8.)
               for k,(a,b) in screen(row).items())


def check():
    paired = rows(F,'pair_draws')
    old = rows(BASE,'pair_draws')
    indexed = {}
    errors = []
    for a,b in zip(old,paired,strict=True):
        assert all(a[k]==b[k] for k in ('tick','shot','state','palette','move','position','floor','facing_right'))
        assert a['facing_scale']==b['facing_scale']==(1 if b['facing_right'] else -1)
        indexed[b['palette'],b['move'],('left','right')[b['facing_right']],b['tick']]=b
        if not b['blend']:
            ref = pose_at(b['move'],b['phase'])
            errors.append(max(abs(complex(*v)-(ref[k]-ref['pelvis'])) for k,v in b['joints'].items()))
    data = rows(F,'motion')
    ground = []
    for shot in (paired,data):
        distances = []
        for r in shot:
            if r['grounded']:
                points = screen(r)
                distances.append(abs(max(points[k][1] for k in FEET)+SOLE-r['camera'][1]-r['floor']))
        ground.append(dict(count=len(distances),max_vertical_error_px=max(distances)))
    sheets = []
    for c in load(F/'cells.json')['cells']:
        if c['arm']=='PS3':
            row=indexed[c['palette'],c['move'],c['direction'],c['tick']]
            sheets.append(margin(row,c['crop']))
    reel = []
    for sec in load(F/'move_reel.json')['sections']:
        if sec['speed']==1:
            for pal,s in sec['sources'].items():
                for i,area in enumerate(s['crops']):
                    reel.append(margin(indexed[pal,sec['move'],s['direction'],i],area))
    phase_errors = []
    for player in range(2):
        phase = 0.
        for a,b in zip(data[player::2], data[player+2::2]):
            if b['move']=='run':
                if b['grounded'] and a['grounded']:
                    phase=(phase+abs(b['position'][0]-a['position'][0])/STRIDE)%1
                phase_errors.append(abs(phase-b['phase']))
    assert len(indexed)==4080 and len(errors)==4072 and max(errors)<=.01
    assert len(phase_errors)==112 and max(phase_errors)<1e-12
    assert min(sheets)>0 and min(reel)>0
    return dict(script_draws=len(indexed),script_exposed=len(errors),max_error=max(errors),
                blended_moves=Counter(r['move'] for r in paired if r['blend']),
                grounded_script=ground[0],grounded_match=ground[1],
                sheet_crops=len(sheets),sheet_joint_margin_px=min(sheets),
                reel_ticks=len(reel),reel_joint_margin_px=min(reel),
                gait_ticks=len(phase_errors),gait_clock_max_error=max(phase_errors))


if __name__=='__main__':
    folder = setup(sys.argv[1])
    result = check()
    print(result)
    save(folder/'pose_review.json',result)
