import os,time,ctypes,numpy as np,torch
from mhr import MHR
from mhr._torch_rig import _state_multiply
from scipy.spatial.transform import Rotation
from scipy.ndimage import binary_closing,binary_fill_holes,binary_erosion,label
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
torch.set_num_threads(5)
S=np.load('mhr_fit/skeleton_fit.npz')
D=np.load('exmr_data/subject_source_results.npz')
K=D['K_fullimg'][0]; g=float(S['global_scale'][0])
m=MHR.from_files('mhr_fit/assets',device='cpu',lod=3,wants_pose_correctives=True)
C=m.character_torch
samples=np.unique(np.r_[np.arange(0,138,7),137]); n=len(samples)
p=torch.tensor(S['p'][samples]); id0=torch.zeros(1,45)
with torch.no_grad():verts,state=m(id0,p,None)
print('Initial MHR evaluated',verts.shape, 'correctives',m.pose_correctives_model is not None,flush=True)
# exact linear identity derivative under fixed posed skeleton
with torch.no_grad():js=_state_multiply(state,C.linear_blend_skinning.inverse_bind_pose).numpy()
rot=Rotation.from_quat(js[:,:,3:7].reshape(-1,4)).as_matrix().reshape(n,-1,3,3).astype(np.float32)*js[:,:,7:,None]
skin=C.linear_blend_skinning.skin_indices.numpy(); sw=C.linear_blend_skinning.skin_weights.numpy()
A=np.zeros((n,len(skin),3,3),np.float32)
for j in range(skin.shape[1]):A+=rot[:,skin[:,j]]*sw[None,:,j,None,None]
sh=C.blend_shape.shape_vectors[:45].numpy()
# cm -> camera metres coordinate transform
sign=np.array([.01,-.01,-.01],np.float32)
base=((verts.numpy()-state[:,1:2,:3].numpy())*g+S['shift'][samples,None]+S['center'][samples,None])*sign
deriv=np.einsum('nvij,kvj->nvki',A,sh,optimize=True)*g*sign
# rasterizer
f=m.faces.numpy().astype(np.int32); f=np.ascontiguousarray(f)
lib=ctypes.CDLL(os.path.abspath('raster.so')); rain=lib.draw
rain.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_float]
def project(v):return v[:,:2]/v[:,2:]*np.diag(K)[:2]+K[:2,2]
def raster(v):
 xy=project(v)
 ar=np.ascontiguousarray(np.c_[xy,-v[:,2],np.ones(len(v))],dtype=np.float32)
 z=np.full((910,512),-1e5,np.float32); c=np.zeros_like(z)
 rain(512,910,z.ctypes.data,c.ctypes.data,ar.ctypes.data,f.ctypes.data,len(f),None,0,1.)
 return c>0
def native_mask(t):
 a=np.array(Image.open(f'a/{t:03}.png').convert('RGB')).astype(np.float32)
 b=np.array(Image.open(f'mh_mesh/overlay/{t:03}.png').convert('RGB')).astype(np.float32)
 r,G,B=b.transpose(2,0,1)
 mk=(B-r>27)&(G-r>24)&(G>75)&(np.abs(b-a).mean(-1)>14)
 mk[:237]=False;mk[522:]=False;mk[:,:125]=False;mk[:,405:]=False
 mk=binary_fill_holes(binary_closing(mk,iterations=1))
 lab,N=label(mk)
 if N:
  count=np.bincount(lab.ravel());count[0]=0
  mk=count[lab]>15
 return mk
def contour(mk):
 return np.argwhere(mk & ~binary_erosion(mk))[:,::-1].astype(np.float32)
targets=[native_mask(t) for t in samples]
contours=[contour(a) for a in targets]
trees=[cKDTree(a) for a in contours]
def evaluate(c,work=False):
 v=base+np.einsum('nvki,k->nvi',deriv,c)
 mat=[];res=[];io=[]
 for i,verts in enumerate(v):
  uv=project(verts);mask=raster(verts);con=contour(mask)
  io.append(np.sum(mask&targets[i])/max(1,np.sum(mask|targets[i])))
  if not work:continue
  # use boundary vertices from rendered surface with two-way contour correspondence.
  uv_tree=cKDTree(uv)
  dd,ids=uv_tree.query(con[::2]); valid=dd<2.8
  ids=np.unique(ids[valid]); pr=uv[ids]
  d,nearest=trees[i].query(pr)
  match=contours[i][nearest]
  # reciprocal target-> predicted correspondence: prevents shrinkage
  predtree=cKDTree(pr);d2,n2=predtree.query(contours[i][::3])
  ids=np.r_[ids,ids[n2]]; match=np.r_[match,contours[i][::3]]
  pr=uv[ids];delta=match-pr
  vv=verts[ids]; q=deriv[i,ids]
  jac=q[...,:2]*np.diag(K)[:2]/vv[:,None,2:]-q[...,2:]*((vv[:,:2]*np.diag(K)[:2])/vv[:,2:]**2)[:,None,:]
  # Robustly discount local pose/segmentation disagreement (not shape)
  weight=np.sqrt(1/np.maximum(1,np.linalg.norm(delta,axis=1)/3))
  mat.append((jac*weight[:,None,None]).transpose(0,2,1).reshape(-1,45))
  res.append((delta*weight[:,None]).reshape(-1))
 return np.array(io),mat,res
coef=np.zeros(45,np.float32)
orig,_,_=evaluate(coef)
print('initial mean IoU',orig.mean(),flush=True)
for it in range(12):
 io,mat,res=evaluate(coef,True); A1=np.concatenate(mat);B1=np.concatenate(res)
 # prior to regularize weakly-constrained shape modes (normalized coefficients)
 lam=3.0
 step=np.linalg.solve(A1.T@A1+lam*np.eye(45),A1.T@B1-lam*coef)
 coef=np.clip(coef+.65*np.clip(step,-.8,.8),-2.5,2.5).astype(np.float32)
 print(it,'IoU',round(float(io.mean()),4),'shape norm',round(float(np.linalg.norm(coef)),3),flush=True)
end,_,_=evaluate(coef)
print('final IoU',end.mean(),flush=True)
np.savez('mhr_fit/shape_fit.npz',coeff=coef,samples=samples,iou_initial=orig,iou_final=end)
# preview including both target mask and newly fitted MHR region
v=base+np.einsum('nvki,k->nvi',deriv,coef)
out=Image.new('RGB',(960,4*245),(22,25,32))
for j,i in enumerate([0,3,7,10,14,16,19,20]):
 if i>=n:continue
 t=samples[i]
 a=np.array(Image.open(f'a/{t:03}.png').convert('RGB'))
 mask=raster(v[i])
 b=a.copy();b[mask]=(.5*a[mask]+.5*np.array([45,168,230])).astype('uint8')
 x=j%2*480;y=j//2*245
 for k,img in enumerate([a,b]):
  tile=Image.fromarray(img).crop((140,238,395,500)).resize((232,238))
  out.paste(tile,(x+k*236,y))
 ImageDraw.Draw(out).text((x+3,y+3),f'{t+1}',fill='white')
out.save('mhr_fit/shape_preview.jpg')
