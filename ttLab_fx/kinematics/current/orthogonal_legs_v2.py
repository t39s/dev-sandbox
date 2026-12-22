"""Diagnostic kinematics (not an experimentally validated stroke).
x: anatomical right in initial pelvis frame; y: initial forward; z: up.
Fixed feet, prescribed pelvis path, two-link geometrical IK.
Run: python orthogonal_legs_v2.py [--test-only]
Dependencies: numpy, Pillow.
"""
import argparse
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

L = .43
FEET = np.array([[-.20,.12,.08],[.20,-.12,.08]])
BALL = np.array([.30,.54,.76])
SHIFT = np.array([-.121,.088,0.])
PELVIS0 = np.array([0.,0.,.74])
YAW = math.radians(40)
HIP_HALF = .15
COL = ['#367db1','#bd713d']
def smooth(t):
    t = np.clip(t,0.,1.)
    return t*t*(3-2*t)

def state(t):
    """Two deliberately isolated movements, followed in animation by rewind."""
    u,v = smooth(2*t),smooth(2*t-1)
    p = PELVIS0 + u*SHIFT
    a = YAW*v
    r = np.array([math.cos(a),math.sin(a),0.])
    f = np.array([-math.sin(a),math.cos(a),0.])
    hips = np.array([p-HIP_HALF*r,p+HIP_HALF*r])
    knees,angles = [],[]
    for h,b in zip(hips,FEET):
        d=b-h; n=np.linalg.norm(d)
        if not 0 < n < 2*L:
            raise ValueError('Unreachable hip position')
        axis=d/n
        pole=np.array([0.,1.,0.])
        pole-=axis*np.dot(pole,axis)
        if np.linalg.norm(pole)<1e-10:
            raise ValueError('Undefined knee plane')
        pole/=np.linalg.norm(pole)
        k=(h+b)/2+pole*np.sqrt(L*L-n*n/4)
        knees.append(k)
        angles.append(180-math.degrees(math.acos(np.clip(np.dot(h-k,b-k)/L**2,-1,1))))
    return dict(p=p,r=r,f=f,hips=hips,knees=np.array(knees),angles=angles,
                u=u,v=v,front=np.dot(BALL-p,f),right=np.dot(BALL-p,r))

# First-angle orthographic layout, fixed global scale. The observer retains
# the initial frontal view; the camera does not rotate with the pelvis.
S,X,Z,Y,SX=320.,205.,378.,619.,540.
def front(q): return (X-S*q[0],Z-S*q[2])
def top(q): return (X-S*q[0],Y+S*q[1])
def side(q): return (SX+S*q[1],Z-S*q[2])
def test():
    states=[state(i/80) for i in range(81)]
    err=0.; angles=[]
    for s in states:
        for h,k,b in zip(s['hips'],s['knees'],FEET):
            err=max(err,abs(np.linalg.norm(k-h)-L),abs(np.linalg.norm(k-b)-L))
        angles+=s['angles']
        for q in [*s['hips'],*s['knees'],*FEET,BALL]:
            x,z=front(q); xt,yt=top(q); ys,zs=side(q)
            assert abs(x-xt)<1e-9 and abs(z-zs)<1e-9
            assert abs((yt-Y)-(ys-SX))<1e-9
        # Calculated contact decomposition must reconstruct horizontal position.
        delta=BALL-s['p']; rec=s['front']*s['f']+s['right']*s['r']
        assert np.linalg.norm(delta[:2]-rec[:2])<1e-12
    assert err<1e-12
    assert np.allclose([states[0]['front'],states[0]['right']],[.54,.30])
    assert np.allclose([states[40]['front'],states[40]['right']],[.452,.421])
    assert np.allclose([states[-1]['front'],states[-1]['right']],[.0756385046117451,.6130447101314055])
    assert np.allclose(states[-1]['p']-states[0]['p'],SHIFT)
    direction=FEET[0]-FEET[1]
    angle=math.degrees(math.acos(np.clip(np.dot(SHIFT,direction)/np.linalg.norm(SHIFT)/np.linalg.norm(direction),-1,1)))
    print(f'81 states; length error {err:.3g} m; knee flexion {min(angles):.2f}..{max(angles):.2f} deg; shift/support-axis angle {angle:.2f} deg')
    print('Contact (forward/right, cm):',[(round(100*states[i]['front'],2),round(100*states[i]['right'],2)) for i in (0,40,80)])
    return states

FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False): return ImageFont.truetype(FONTB if b else FONT,n)
F,F16,F14,F22=font(18),font(16),font(14),font(22,True)
def render(s,back=False):
    im=Image.new('RGB',(860,842),'white'); d=ImageDraw.Draw(im)
    d.text((24,12),'Три ортогональные проекции',font=F22,fill='#17232e')
    stage='Обратный просмотр (не восстановление)' if back else ('1. Перемещение таза' if s['v']==0 else '2. Поворот таза')
    d.text((24,43),stage,font=F,fill='#344454')
    d.text((24,67),f'Смещение {np.linalg.norm(SHIFT)*100*s["u"]:.1f} см  ·  Поворот {math.degrees(YAW)*s["v"]:.1f}°',font=F16,fill='#344454')
    panels=[('Главный вид',front,(24,98,390,400)),('Вид слева',side,(415,98,836,400)),('Вид сверху',top,(24,423,390,818))]
    for name,proj,rect in panels:
        x0,y0,x1,y1=rect; d.rectangle(rect,outline='#c5ccd3')
        d.text((x0+9,y0+7),name,font=F16,fill='#17232e')
        for j in range(-10,11):
            q=j*.1; xx=X-S*q if proj!=side else SX+S*q
            if x0<xx<x1:d.line((xx,y0+30,xx,y1),fill='#edf0f3')
            yy=Y+S*q if proj==top else Z-S*q
            if y0+30<yy<y1:d.line((x0,yy,x1,yy),fill='#edf0f3')
        if proj!=top:d.line((x0,Z,x1,Z),fill='#78838c',width=2)
        for h,k,b,c in zip(s['hips'],s['knees'],FEET,COL):
            # Foot is a fixed schematic sole and ankle, not a contact-force model.
            heel=b+np.array([0,-.07,-.08]); toe=b+np.array([0,.15,-.08])
            d.line([proj(heel),proj(toe)],fill=c,width=11)
            d.line([proj(b),proj(b-np.array([0,0,.08]))],fill=c,width=5)
            d.line([proj(h),proj(k),proj(b)],fill=c,width=7)
            for q in (h,k,b):
                x,y=proj(q);d.ellipse((x-5,y-5,x+5,y+5),fill=c,outline='white')
        d.line([proj(h) for h in s['hips']],fill='#20252a',width=8)
        x,y=proj(BALL);d.ellipse((x-7,y-7,x+7,y+7),fill='#e8ad23',outline='#906a14')
        if proj==top:
            p=s['p'];mid=p+s['front']*s['f']
            d.line([proj(PELVIS0),proj(p)],fill='#919ba4',width=2)
            d.line([proj(p),proj(mid)],fill='#367db1',width=4)
            d.line([proj(mid),proj(BALL)],fill='#d18b36',width=4)
            # Direction of forward axis: small dashed extension for short projection.
            d.line([proj(p),proj(p+.12*s['f'])],fill='#367db1',width=2)
            x,y=proj(p);d.ellipse((x-4,y-4,x+4,y+4),fill='#20252a')
    for q in [*s['hips'],*s['knees'],*FEET,BALL]:
        x,y=front(q);d.line((x,400,x,423),fill='#a4adb6');d.line((390,y,415,y),fill='#a4adb6')
    xx=430
    d.text((xx,433),'Мяч относительно таза',font=F22,fill='#17232e')
    d.text((xx,474),'Вперёд',font=F16,fill='#367db1')
    d.text((xx,496),f'{s["front"]*100:.1f} см',font=font(32,True),fill='#367db1')
    d.text((xx,543),'Вправо',font=F16,fill='#bd713d')
    d.text((xx,565),f'{s["right"]*100:.1f} см',font=font(32,True),fill='#bd713d')
    d.line((xx,613,804,613),fill='#d4dae0')
    d.text((xx,630),'Синий — левая нога',font=F16,fill=COL[0])
    d.text((xx,653),'Коричневый — правая нога',font=F16,fill=COL[1])
    d.text((xx,676),'Жёлтый — фиксированный мяч',font=F16,fill='#946b12')
    d.text((xx,707),'1 деление = 10 см',font=F16,fill='#344454')
    d.text((xx,733),f'Колени: Л {s["angles"][0]:.1f}° / П {s["angles"][1]:.1f}°',font=F16,fill='#344454')
    d.text((xx,765),'Гипотетическая кинематика',font=F16,fill='#344454')
    d.text((xx,789),'Не модель серийного удара',font=F14,fill='#344454')
    return im

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--test-only',action='store_true')
    args=parser.parse_args()
    states=test()
    if args.test_only:return
    # Render one shared state per frame, then explicit reverse for viewing.
    indices=list(range(0,81,2))
    seq=[(i,False) for i in indices]+[(i,True) for i in indices[-2:0:-1]]
    frames=[render(states[i],b).convert('P',palette=Image.Palette.ADAPTIVE,colors=128) for i,b in seq]
    duration=[85]*len(frames);duration[0]=650;duration[len(indices)-1]=950
    path=Path(__file__).with_suffix('.gif')
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=duration,loop=0,disposal=2)
    with Image.open(path) as im:assert im.n_frames==len(seq) and im.size==(860,842)
    print(f'GIF verified: {len(seq)} frames; {path.stat().st_size} bytes')
if __name__=='__main__':main()
