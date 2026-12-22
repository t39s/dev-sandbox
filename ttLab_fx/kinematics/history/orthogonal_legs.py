import numpy as np
from PIL import Image,ImageDraw,ImageFont
from math import sin,cos,pi
from pathlib import Path
out=Path(__file__).parent
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f=ImageFont.truetype(font,16); small=ImageFont.truetype(font,12); title=ImageFont.truetype(font,20)
S=330; X=220; Z=390; Y=570; SX=660
feet=[np.array([-.20,.12,.08]),np.array([.20,-.12,.08])]; ball=np.array([.30,.54,.76]); L=.43
colors=['#367db1','#bd713d']; frames=[]; err=0; angles=[]
for i in range(81):
 t=i/80; u=min(1,t*2); v=max(0,t*2-1); u=u*u*(3-2*u); v=v*v*(3-2*v)
 a=-40*pi/180*v; right=np.array([cos(a),sin(a),0]); forward=np.array([-sin(a),cos(a),0]); p=np.array([.15*u*.44,.15*u*.898,.74]); hips=[p-.15*right,p+.15*right]; knees=[]
 for h,b in zip(hips,feet):
  d=b-h; n=np.linalg.norm(d); assert n<2*L; axis=d/n; pole=np.array([0.,1.,0.]); pole-=axis*np.dot(pole,axis); pole/=np.linalg.norm(pole); k=(h+b)/2+pole*np.sqrt(L*L-n*n/4); knees.append(k); err=max(err,abs(np.linalg.norm(k-h)-L),abs(np.linalg.norm(k-b)-L)); angles.append(180-np.degrees(np.arccos(np.clip(np.dot(h-k,b-k)/L**2,-1,1))))
 im=Image.new('RGB',(960,820),'white'); d=ImageDraw.Draw(im)
 d.text((24,12),'Три ортогональные проекции • единый масштаб',font=title,fill='#17232e')
 d.text((24,40),f'Перемещение {15*u:.1f} см   |   Поворот {40*v:.1f}°   |   1 деление = 10 см',font=f,fill='#344454')
 # front viewed from front: right anatomical appears left. top same horizontal; left view from anatomical right? front observer left = anatomical right, looking -x; forward points right in side view.
 def front(q): return (X-S*q[0],Z-S*q[2])
 def top(q): return (X-S*q[0],Y+S*q[1])
 def side(q): return (SX+S*q[1],Z-S*q[2])
 for name,proj,rect in [('Главный вид',front,(25,80,440,410)),('Вид слева',side,(460,80,935,410)),('Вид сверху',top,(25,425,440,800))]:
  d.rectangle(rect,outline='#c5ccd3'); d.text((rect[0]+8,rect[1]+6),name,font=f,fill='#17232e')
  for j in range(-10,11):
   q=j*.1
   if proj==front or proj==top: xx=X-S*q
   else: xx=SX+S*q
   if rect[0]<xx<rect[2]: d.line((xx,rect[1]+30,xx,rect[3]),fill='#edf0f3')
   yy=Y+S*q if proj==top else Z-S*q
   if rect[1]+30<yy<rect[3]: d.line((rect[0],yy,rect[2],yy),fill='#edf0f3')
  if proj!=top: d.line((rect[0],Z,rect[2],Z),fill='#78838c',width=2)
  for h,k,b,c in zip(hips,knees,feet,colors):
   heel=b+np.array([0,-.07,-.055]); toe=b+np.array([0,.15,-.055]); d.line([proj(heel),proj(toe)],fill=c,width=10); d.line([proj(h),proj(k),proj(b)],fill=c,width=6)
   for q in (h,k,b):
    x,y=proj(q); d.ellipse((x-5,y-5,x+5,y+5),fill=c,outline='white')
  d.line([proj(h) for h in hips],fill='#20252a',width=8)
  x,y=proj(ball); d.ellipse((x-6,y-6,x+6,y+6),fill='#e8ad23',outline='#906a14')
  if proj==top:
   delta=ball-p; mid=p+forward*np.dot(delta,forward); d.line([proj(p),proj(mid)],fill='#367db1',width=3); d.line([proj(mid),proj(ball)],fill='#d18b36',width=3)
 # projection links across gaps
 for q in [*hips,*knees,*feet,ball]:
  x,y=front(q); _,yt=top(q); xs,_=side(q); d.line((x,410,x,425),fill='#a4adb6'); d.line((440,y,460,y),fill='#a4adb6')
 d.text((475,470),'Синий — левая нога',font=f,fill=colors[0]); d.text((475,495),'Коричневый — правая нога',font=f,fill=colors[1]); d.text((475,520),'Жёлтый — точка контакта',font=f,fill='#946b12'); d.text((475,560),'Стопы неподвижны.',font=f,fill='#344454'); d.text((475,585),'Длины бедра и голени: 43 см.',font=f,fill='#344454'); d.text((475,610),'Геометрическая гипотеза.',font=f,fill='#344454')
 frames.append(im)
frames[0].save(out/'orthogonal_legs.gif',save_all=True,append_images=frames[1:]+frames[-2:0:-1],duration=65,loop=0)
frames[40].save(out/'orthogonal_legs.png'); print(err,min(angles),max(angles))
