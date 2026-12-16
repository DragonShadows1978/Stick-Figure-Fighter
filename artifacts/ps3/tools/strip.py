"""Before/after strips of consecutive in-match presents."""
import sys

from stagekit import BASE, PS3, ROOT, art, digest, paste, pixels, png, save, setup
from measure import rows
from review import DARK, SILVER, RULE, MINT, PALETTES, label, rect


# Prior art — SFF PS1/PS2 capture sheets (2026), Cairo (Worth & Packard 2005).
# PS3 uses complete endpoint turns and the first sampled hit freeze. Unverified — lead to check "Cairo PNG".
def make(out):
    c = art.Surface(1488, 1616)
    c.clear(DARK)
    rect(c,0,0,1488,5,MINT)
    label(c,26,36,'STICK FIGURE FIGHTER     /     BATTLEFIELD     /     60 FPS',14,SILVER)
    label(c,26,81,'Match in motion',36)
    label(c,1460,45,'PS1   Before      /      PS3   Live rig',21,align=1)
    label(c,1460,79,'Consecutive presents   ·   Native game pixels   ·   Fixed crops',17,SILVER,1,False)
    idx = []
    for arm,path,ink,dy in [('PS1',BASE,SILVER,0),('PS3',PS3/'final',MINT,205)]:
        records = rows(path)

        def cell(tick,player,src,xy):
            name = path/'match_frames'/f'{tick:04}.png'
            pose = records[(tick-1)*2+player]
            assert pose['tick']==tick and pose['player']==player
            x,y,w,h = src
            image = pixels(name)[y:y+h,x:x+w]
            assert image.shape==(h,w,4)
            paste(c,image,*xy)
            idx.append(dict(arm=arm,game=str(name.relative_to(ROOT)),crop=src,sheet_xy=xy,tick=tick,
                            player=player,bgr_sha256=digest(image[...,:3].tobytes()),
                            facing_scale=pose['facing_scale'],tint=pose['tint'],shake=pose['shake']))
            return pose

        for player,(key,first,left) in enumerate([('rush',102,735),('zone',105,883)]):
            top = 104+player*490
            y = top+60+dy
            if not dy:
                rect(c,26,top,1434,1,RULE)
                label(c,26,top+39,key.upper(),20,PALETTES[key])
            label(c,26,y+78,arm,28,ink)
            label(c,26,y+190,'Facing scale',15,SILVER,0,False)
            for j in range(8):
                tick = first+j
                x = 192+160*j
                pose = cell(tick,player,(left,394,148,166),(x,y))
                if not dy:
                    label(c,x+74,top+39,f"{tick}    {pose['move'].title()}",16,align=.5)
                label(c,x+74,y+190,f"{pose['facing_scale']:+.2f}",16,ink,.5)

        y = 1144+dy*1.12
        y = round(y)
        if not dy:
            rect(c,26,1084,1434,1,RULE)
            label(c,26,1123,'Hit freeze',23)
            label(c,26,1180,'ZONE takes a hit',20,PALETTES['zone'])
            label(c,26,1215,'Tint measures the white mix.',17,SILVER,0,False)
            label(c,26,1240,'Shake gives the vertical offset',17,SILVER,0,False)
            label(c,26,1265,'before camera movement.',17,SILVER,0,False)
            label(c,26,1329,'Tint    /    Shake',17,MINT)
            label(c,26,1380,'Presents 547 through 549 show',17,SILVER,0,False)
            label(c,26,1405,'game frame 547 as the freeze',17,SILVER,0,False)
            label(c,26,1430,'counts down from 2 to 0.',17,SILVER,0,False)
        label(c,438,y+104,arm,28,ink,1)
        for j in range(4):
            t = 546+j
            x = 464+252*j
            pose = cell(t,1,(1040,280,240,190),(x,y))
            if not dy:
                label(c,x+120,1123,f'{t}',16,align=.5)
            label(c,x+120,y+215,f"{pose['tint'][0]:.2f}    /    {pose['shake'][1]:+.1f} px",16,ink,.5)
    path = out/'motion_examples.png'
    png(path,c)
    image = pixels(path)
    for entry in idx:
        x,y = entry['sheet_xy']
        sx,sy,w,h = entry['crop']
        raw = pixels(ROOT/entry['game'])[sy:sy+h,sx:sx+w,:3]
        assert digest(raw.tobytes())==entry['bgr_sha256']==digest(image[y:y+h,x:x+w,:3].tobytes())
    print('MATCH EXAMPLES',path.name,len(idx),'crops',len({i['game'] for i in idx}),'source files')
    save(out/'motion_examples.json',dict(sheet=path.name,cells=idx))


if __name__ == '__main__':
    make(setup(sys.argv[1]))
