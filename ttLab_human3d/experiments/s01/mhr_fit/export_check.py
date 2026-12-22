import os,ctypes,json,time,numpy as np,torch
from mhr import MHR
from PIL import Image,ImageDraw
from scipy.ndimage import binary_closing,binary_fill_holes,label,binary_erosion
torch.set_num_threads(5)
S=np.load('mhr_fit/skeleton_fit.npz');Q=np.load('mhr_fit/shape_fit.npz')
D=np.load('exmr_data/subject_source_results.npz')
K=D['K_fullimg'][0];g=float(S['global_scale'][0])
m=MHR.from_files('mhr_fit/assets',device='cpu',lod=1,wants_pose_correctives=True)
f=np.ascontiguousarray(m.faces.numpy(),dtype=np.int32); ALL=[]
with torch.no_grad():
 for start in range(0,138,12):
  p=torch.tensor(S['p'][start:start+12]); v,state=m(torch.tensor(Q['coeff'])[None],p,None)
  v=((v.numpy()-state[:,1:2,:3].numpy())*g+S['shift'][start:start+12,None]+S['center'][start:start+12,None])*np.array([.01,-.01,-.01],np.float32)
  ALL.append(v)
  print('evaluated',start+len(v),flush=True)
V=np.concatenate(ALL)
print('native LOD1 mesh',V.shape,f.shape,flush=True)
lib=ctypes.CDLL(os.path.abspath('raster.so')); rain=lib.draw
rain.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_float]
def native_mask(a,b):
 a=a.astype(np.float32);b=b.astype(np.float32);r,G,B=b.transpose(2,0,1)
 mk=(B-r>27)&(G-r>24)&(G>75)&(np.abs(b-a).mean(-1)>14)
 mk[:237]=False;mk[522:]=False;mk[:,:125]=False;mk[:,405:]=False
 mk=binary_fill_holes(binary_closing(mk,iterations=1));lab,N=label(mk)
 if N:
  count=np.bincount(lab.ravel());count[0]=0;mk=count[lab]>15
 return mk
# Actual triangle surface render: calculate smooth vertex normals. Flat cyan with simple shading.
def render(v):
 pos=v[:,:2]/v[:,2:]*np.diag(K)[:2]+K[:2,2]
 norm=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 N=np.zeros_like(v)
 for q in range(3):np.add.at(N,f[:,q],norm)
 N/=np.maximum(1e-8,np.linalg.norm(N,axis=1,keepdims=True))
 # Orient normals toward viewing direction by absolute normal-light alignment.
 val=.65+.35*np.abs(N@np.array([.2,-.4,-.894],np.float32))
 ar=np.ascontiguousarray(np.c_[pos,-v[:,2],val],dtype=np.float32)
 z=np.full((910,512),-1e5,np.float32); c=np.zeros_like(z)
 rain(512,910,z.ctypes.data,c.ctypes.data,ar.ctypes.data,f.ctypes.data,len(f),None,0,1.)
 mask=c>0
 rgb=(c[:,:,None]*np.array([53,170,237])).clip(0,255).astype('uint8')
 return mask,rgb
os.makedirs('mhr_fit/check_frames',exist_ok=True)
ious=[]; visible=[]
for t,v in enumerate(V):
 a=np.array(Image.open(f'a/{t:03}.png').convert('RGB')); b=np.array(Image.open(f'mh_mesh/overlay/{t:03}.png').convert('RGB'))
 mask,rgb=render(v);target=native_mask(a,b)
 ious.append((mask&target).sum()/(mask|target).sum())
 visible.append((mask[:458]&target[:458]).sum()/(mask[:458]|target[:458]).sum())
 # comparison with identical 50% opacity as native SMPL-X check
 orig=Image.fromarray(a)
 native=Image.blend(orig,Image.fromarray(b),.5)
 c=a.copy();c[mask]=(.5*a[mask]+.5*rgb[mask]).astype(np.uint8)
 # separate panels with same crop, no independent scaling
 im=Image.new('RGB',(1920,720),(20,24,32))
 for k,tile in enumerate([orig,native,Image.fromarray(c)]):
  tile=tile.crop((140,238,396,502)).resize((640,660),Image.Resampling.LANCZOS)
  im.paste(tile,(k*640,60))
 draw=ImageDraw.Draw(im)
 from PIL import ImageFont
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23)
 small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',15)
 for i,labeltext in enumerate(['ОРИГИНАЛ','ExMR / SMPL-X','MHR / оптимизация']):
  draw.text((i*640+320,17),labeltext,font=font,anchor='mt',fill='white')
 draw.text((960,43),f'{t+1:03d}/138',font=small,anchor='mt',fill=(180,194,215))
 draw.line((639,60,639,719),fill=(20,24,32),width=2);draw.line((1279,60,1279,719),fill=(20,24,32),width=2)
 im.save(f'mhr_fit/check_frames/{t:03}.png',compress_level=2)
 if t%30==0:print('render',t,flush=True)
print('all-frame silhouette IoU',float(np.mean(ious)), 'visible',float(np.mean(visible)),flush=True)
# model package: exact sampled camera-space vertex geometry, triangle topology and parameters
np.savez_compressed('/mnt/data/subject_MHR_Fitted_Mesh.npz',vertices_camera_m=V,faces=f,K_fullimg=D['K_fullimg'],fps=np.float32(30),shape_coefficients=Q['coeff'],pose_and_skeletal_scale_parameters=S['p'],global_scale=S['global_scale'],root_shift_cm=S['shift'],root_center_cm=S['center'],mhr_release='1.2.2',model_lod=1,iou_native_smplx=np.array(ious),iou_visible=np.array(visible),mapped_mhr_joint_indices=S['mi'],mapped_exmr_joint_indices=S['ti'])
E=np.linalg.norm(S['mhr_joints'][:,S['mi']]-(D['joints_incam'][:,S['ti']]-D['joints_incam'][:,0:1])*np.array([100,-100,-100]),axis=-1)
major=np.array([p[1] in ('left_hip','right_hip','left_knee','right_knee','left_ankle','right_ankle','left_shoulder','right_shoulder','left_elbow','right_elbow','left_wrist','right_wrist') for p in S['pairs']])
print('All matched joints',E.mean(),'major',E[:,major].mean(),'p95',np.percentile(E,95),flush=True)
