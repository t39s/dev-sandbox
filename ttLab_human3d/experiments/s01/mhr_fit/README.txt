subject — MHR fit, geometric verification
=========================================
MHR v1.2.2 (Meta Platforms, Inc. and affiliates), Apache-2.0.
Official project: https://github.com/facebookresearch/MHR
Official release: https://github.com/facebookresearch/MHR/releases/tag/v1.2.2

Mesh: subject_MHR_Fitted_Mesh.npz
  vertices_camera_m: (138,18439,3) camera XYZ metres (x right, y down, z forward).
  faces: (36874,3) triangular faces; zero-based indices.
  K_fullimg: original ExMR camera intrinsics at 512x910, 30 fps.
  shape_coefficients: one vector of 45 MHR identity coefficients for all frames.
  pose_and_skeletal_scale_parameters: 138x204 MHR parameters; skeletal scale coefficients shared.
  root_shift_cm, root_center_cm and global_scale: transform used to align with ExMR.
  iou_native_smplx: estimated mask IoU for all frames against the native ExMR render.
  iou_visible: same metric above the table edge y=458.

Fit: 62 anatomical correspondences used from the 76 ExMR landmarks. Shape optimization
fits the silhouette extracted by differencing the native SMPL-X render and original image
on 21 sampled frames. It does not independently reconstruct true body shape from the
original video, or validate the hidden joints. The estimate preserves ExMR as the target.
LOD3 (4899 vertices) used during fit; same fitted coefficients evaluated at LOD1
(18439 vertices) with pose correctives enabled for export and the comparison.
No MakeHuman template, no manual proportional adjustments. No quadrilateral retopology,
object compositing or stylistic rendering yet.

Approximate all-frame mean joint error relative to matched ExMR joints: 0.995 cm;
12 large limb joints: 0.742 cm. Approximate mean silhouette IoU relative to the native
ExMR render: 0.8695; above the table edge: 0.8862. These are agreements with an estimated
model, not accuracy against measured 3D ground truth. The silhouette is extracted from
a compressed video; local mismatches remain and clothing/hair are not part of body mesh.

Reproduction: install official MHR 1.2.2 and CPU PyTorch, NumPy, SciPy, Pillow.
Assets: download common, lod3 and lod1 from official release; verify checksums in
mhr-assets-v1.json; extract in mhr_fit/assets. Source files expected from the prior
ExMR experiment: exmr_data/subject_source_results.npz, original frames a/000.png ...
a/137.png and native camera-space ExMR render frames mh_mesh/overlay/000.png ...
137.png (512x910). Compile raster.cpp to raster.so using g++ -O3 -shared -fPIC.
Scripts run from project root, paths mhr_fit/... correspond to this package's scripts.
Execute fit_skeleton.py, shape_fit.py, export_check.py. The last script writes camera-space
mesh in /mnt/data and unencoded diagnostic frames. The source clip is not bundled.
