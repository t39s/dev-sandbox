import os,time,numpy as np,torch
from scipy.spatial.transform import Rotation
from mhr import MHR
torch.set_num_threads(5)
D=np.load('exmr_data/subject_source_results.npz')
RIG=np.load('mhr_fit/assets/rig.npz')
m=MHR.from_files('mhr_fit/assets',device='cpu',lod=3,wants_pose_correctives=False)
C=m.character_torch
names=list(RIG['joint_names']);sn=list(D['joint_names'])
# Anatomical correspondence, not direct vertex transfer.
pairs=[('root','pelvis',.8),('c_neck','neck',.5),('c_head','head',.8),('r_eye','right_eye_smplhf',1),('l_eye','left_eye_smplhf',1),('c_spine1','spine1',.18),('c_spine2','spine2',.18),('c_spine3','spine3',.18)]
for s,side in [('l','left'),('r','right')]:
 for a,b,w in [('upleg','hip',1.5),('lowleg','knee',2),('foot','ankle',2),('ball','foot',.8),('uparm','shoulder',2),('lowarm','elbow',2),('wrist','wrist',2)]:
  pairs.append((s+'_'+a,side+'_'+b,w))
 for f in ['index','middle','ring','pinky','thumb']:
  for j in (1,2,3): pairs.append((s+'_'+f+str(j),side+'_'+f+str(j),.45 if j==1 else .27))
  pairs.append((s+'_'+f+'_null',side+'_'+f,.45))
mi=[names.index(a) for a,b,w in pairs];ti=[sn.index(b) for a,b,w in pairs];w=torch.tensor([w for a,b,w in pairs])
X=D['joints_incam']*np.array([100,-100,-100],np.float32)
T=torch.tensor(X[:,ti]); center=torch.tensor(X[:,0])
T=T-center[:,None,:]
n=len(T)
# Camera-to-MHR orientation: x same, up and forward reversed. 
RR=np.diag([1,-1,-1])@Rotation.from_rotvec(D['smplx_incam_global_orient']).as_matrix()
euler=np.unwrap(Rotation.from_matrix(RR).as_euler('xyz'),axis=0)
p=torch.zeros((n,136));p[:,3:6]=torch.tensor(euler,dtype=torch.float32)
# Use positive knee/elbow bend seed.
p[:,[36,46,53,62]]=0.4
p.requires_grad_()
s=torch.zeros(1,68,requires_grad=True);g=torch.zeros(1,requires_grad=True);shift=torch.zeros(n,3,requires_grad=True)
limitlo=torch.full((204,),-6.);limithi=torch.full((204,),6.)
ix=RIG['limit_parameter_index'];limitlo[ix]=torch.tensor(RIG['limit_min']);limithi[ix]=torch.tensor(RIG['limit_max'])
# Keep fixed model parameters fixed. Rigid translation via external shift.
mask=torch.ones(136);mask[:3]=0;mask[6:]=(limithi[6:136]-limitlo[6:136]>1e-5)
smask=(limithi[136:]-limitlo[136:]>1e-5).float()
pri=torch.tensor(euler,dtype=torch.float32)
def params():
 return torch.cat([p*mask,s.expand(n,-1)*smask],1)
def evaluate():
 par=params()
 j=C.joint_parameters_to_skeleton_state(C.model_parameters_to_joint_parameters(torch.nn.functional.pad(par,(0,117))))[:,:,:3]
 j=(j-j[:,1:2])*g.exp()+shift[:,None]
 return j
opt=torch.optim.Adam([{'params':[p],'lr':.045},{'params':[s,g],'lr':.018},{'params':[shift],'lr':.2}])
start=time.time()
for it in range(401):
 opt.zero_grad()
 j=evaluate();err=(j[:,mi]-T)
 # balance key joints against hand landmarks, robust cm errors
 loss=(torch.sqrt(err.square().sum(-1)+4)-2).mul(w).sum(1).mean()/w.sum()
 pp=params()
 limits=((pp-limitlo).clamp(max=0).square()+(pp-limithi).clamp(min=0).square()).mean()
 vel=(p[1:,3:]-p[:-1,3:]).square().mean()
 accel=(p[2:,3:]-2*p[1:-1,3:]+p[:-2,3:]).square().mean()
 prior=(p[:,3:6]-pri).square().mean()
 reg=(s.square().mean()+g.square()*.3)
 loss=loss+limits*15+vel*.3+accel*1.5+prior*.15+reg*.5+shift.square().mean()*.008+p[:,6:].square().mean()*.07
 loss.backward();opt.step()
 with torch.no_grad():
  s.clamp_(limitlo[136:],limithi[136:]);g.clamp_(-.35,.2)
  p[:,6:].clamp_(limitlo[6:136],limithi[6:136])
 if it in (0,25,50,100,150,200,300,400):
  e=err.detach().norm(dim=-1).numpy()
  print(it,'loss',round(loss.item(),3),'mean cm',round(e.mean(),2),'large joints',round(e[:,:22].mean(),2),'scale',g.exp().item(),'sec',round(time.time()-start,1),flush=True)
 if it==200:
  for group in opt.param_groups:group['lr']*=.45
 if it in (100,200,300,400):
  np.savez('mhr_fit/skeleton_fit.npz',p=params().detach().numpy(),global_scale=g.exp().detach().numpy(),shift=shift.detach().numpy(),center=center.numpy(),mhr_joints=evaluate().detach().numpy(),pairs=np.array(pairs,dtype=str),mi=mi,ti=ti,weights=w.numpy())
