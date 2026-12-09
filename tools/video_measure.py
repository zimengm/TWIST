"""Traceable preliminary video tracking for TWIST contact-sheet clips.

Outputs candidate *image-space* circle centers relative to the visible frame.
This is not silicone surface displacement, rotor angle, or millimeters. The
script deliberately does not calculate eta or a 1 mm threshold without
independent marker, scale, and angle annotations.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, hashlib, json, os, subprocess
import numpy as np
from PIL import Image
from scipy import ndimage as ndi, signal
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'data'
OUT=DATA/'analysis';OUT.mkdir(exist_ok=True)
PLOTS=ROOT/'Final_portfolio'/'assets'/'measurements';PLOTS.mkdir(parents=True,exist_ok=True)
FFROOT=Path('/opt/miniconda3/pkgs/ffmpeg-9.0.2-gpl_h8e94241_107/bin')
ENV=os.environ.copy()
ENV['DYLD_FALLBACK_LIBRARY_PATH']=':'.join(str(p/'lib') for p in Path('/opt/miniconda3/pkgs').iterdir() if p.is_dir() and (p/'lib').is_dir())
FPS=10

def run(cmd):
    p=subprocess.run(cmd,env=ENV,capture_output=True,text=True,timeout=120)
    if p.returncode:raise RuntimeError(p.stderr[:1000])
    return p.stdout

def frame_bbox(im):
    dark=np.max(im,axis=2)<80
    labels,_=ndi.label(dark)
    sizes=np.bincount(labels.ravel());sizes[0]=0
    if len(sizes)<2 or sizes.max()<5000:return None
    ys,xs=np.where(labels==sizes.argmax())
    x0,x1=int(xs.min()),int(xs.max());y0=int(ys.min());width=x1-x0
    if width<160 or width>500:return None
    return x0,y0,width

def circle_candidate(im,bbox):
    x0,y0,width=bbox
    gray=ndi.gaussian_filter(im.mean(2).astype(float),1)
    edge=np.hypot(ndi.sobel(gray,axis=0),ndi.sobel(gray,axis=1))
    y1=max(0,y0);y2=min(im.shape[0],y0+width+20)
    x1=max(0,x0);x2=min(im.shape[1],x0+width+20)
    crop=edge[y1:y2,x1:x2]
    best=None
    for radius in range(round(width*.16),round(width*.23)+1,3):
        kernel=np.zeros((2*radius+5,2*radius+5))
        for angle in np.linspace(0,2*np.pi,180,endpoint=False):
            xx=round(radius+2+radius*np.cos(angle));yy=round(radius+2+radius*np.sin(angle))
            kernel[yy,xx]=1
        score=signal.fftconvolve(crop,kernel,mode='same')/kernel.sum()
        yy,xx=np.indices(score.shape)
        mid=width/2
        valid=(abs(xx+x1-x0-mid)<width*.18)&(abs(yy+y1-y0-mid)<width*.18)
        score[~valid]=0
        iy,ix=np.unravel_index(score.argmax(),score.shape)
        candidate=(float(score[iy,ix]),int(ix+x1),int(iy+y1),radius)
        if best is None or candidate[0]>best[0]:best=candidate
    return best

videos=sorted(DATA.glob('*.mov'))
rows=[];manifest=[];keyframes={}
for video in videos:
    sha=hashlib.sha256(video.read_bytes()).hexdigest()
    info=json.loads(run([str(FFROOT/'ffprobe'),'-v','error','-show_entries','format=duration:stream=r_frame_rate','-of','json',str(video)]))
    duration=float(info['format']['duration'])
    with TemporaryDirectory(prefix='twist-frames-') as tmp:
        folder=Path(tmp)
        run([str(FFROOT/'ffmpeg'),'-hide_banner','-loglevel','error','-i',str(video),'-vf',f'fps={FPS},scale=720:540','-q:v','3','-y',str(folder/'frame_%04d.jpg')])
        files=sorted(folder.glob('*.jpg'))
        manifest.append({'video':video.name,'sha256':sha,'duration_s':duration,'sample_fps':FPS,'sampled_frames':len(files),'size_px':[720,540]})
        for k,path in enumerate(files):
            im=np.asarray(Image.open(path).convert('RGB'))
            bbox=frame_bbox(im)
            if bbox is None:continue
            candidate=circle_candidate(im,bbox)
            if candidate is None:continue
            score,cx,cy,radius=candidate;x0,y0,width=bbox
            rows.append({'video':video.name,'source_sha256':sha,'sample_frame':k,'time_s':round(k/FPS,3),'frame_left_px':x0,'frame_top_px':y0,'frame_width_px':width,'candidate_x_px':cx,'candidate_y_px':cy,'candidate_radius_px':radius,'candidate_x_rel_px':round(cx-(x0+width/2),2),'candidate_y_rel_px':round(cy-(y0+width/2),2),'candidate_x_norm':round((cx-x0)/width,5),'candidate_y_norm':round((cy-y0)/width,5),'ring_edge_score':round(score,2),'review_status':'UNREVIEWED_CANDIDATE'})
            if k in (round(len(files)*.25),round(len(files)*.5),round(len(files)*.75)):
                keyframes[(video.name,k)]=(im,bbox,candidate)

# Geometry screening: reject candidates on the frame edge, gross frame-size errors,
# and weak circular edges. Screening is not manual marker verification.
for row in rows:
    w=row['frame_width_px'];x=row['candidate_x_rel_px'];y=row['candidate_y_rel_px'];score=row['ring_edge_score']
    ok=280<=w<=350 and abs(x)<.12*w and abs(y)<.12*w and score>75
    row['geometry_screened']=int(ok)
    row['approx_mm_per_px']=round(65/w,6)
    row['candidate_x_rel_mm']=round(x*65/w,4)
    row['candidate_y_rel_mm']=round(y*65/w,4)
    row['circle_diameter_check_mm']=round(2*row['candidate_radius_px']*65/w,3)
    row['review_status']='GEOMETRY_SCREENED_NOT_SURFACE' if ok else 'REJECTED_CANDIDATE'

with (OUT/'tracking_candidates.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
screened=[r for r in rows if r['geometry_screened']]
with (OUT/'screened_patch_centers.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(screened)
(OUT/'source_manifest.json').write_text(json.dumps({'sources':manifest,'calibration':{'frame_outer_edge_mm':65,'disc_outer_diameter_mm':25,'source':'user approximation, 2026-11-30','scale_status':'approximate, image-plane only'},'metric_definition':'visible circular patch center relative to frame; not silicone surface tangential displacement or rotor angle'},indent=2))

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=False)
for study_number,(ax,video) in enumerate(zip(axes.flat,videos),start=1):
    data=[r for r in screened if r['video']==video.name]
    ax.plot([r['time_s'] for r in data],[r['candidate_x_rel_mm'] for r in data],'.-',color='#c85b3d',lw=1,ms=3,label='horizontal offset')
    ax.plot([r['time_s'] for r in data],[r['candidate_y_rel_mm'] for r in data],'.-',color='#647c77',lw=1,ms=3,label='vertical offset')
    ax.set_title(f'Contact video {study_number:02d}  ·  {len(data)} screened frames',loc='left',fontweight='bold',fontsize=10)
    ax.set_xlabel('Video time (s)');ax.set_ylabel('Frame-relative center (approx. mm)');ax.grid(color='#ddd9d0',lw=.5)
axes.flat[0].legend(frameon=False,fontsize=8)
fig.suptitle('Visible patch center · exploratory image-space tracking',x=.07,ha='left',fontsize=15)
fig.text(.07,.005,'Scale from user-reported 65 mm outer frame; circular patch is not a silicone-surface marker. No angle or transfer ratio inferred.',fontsize=8,color='#676b65')
fig.tight_layout(rect=(0,.025,1,.95));fig.savefig(PLOTS/'patch-center-traces.svg',bbox_inches='tight');plt.close(fig)

# Overlay a screen-relative trajectory from one clip onto its actual source frame.
from matplotlib.patches import Rectangle,Circle
name='IMG_0044 2.mov'
track=[r for r in screened if r['video']==name]
if track:
    mid=track[len(track)//2]
    with TemporaryDirectory(prefix='twist-reference-') as tmp:
        ref=Path(tmp)/'frame.jpg'
        run([str(FFROOT/'ffmpeg'),'-hide_banner','-loglevel','error','-ss',str(mid['time_s']),'-i',str(DATA/name),'-vf','scale=720:540','-frames:v','1','-q:v','3','-y',str(ref)])
        im=np.asarray(Image.open(ref).convert('RGB'))
    fig,ax=plt.subplots(figsize=(9,6));ax.imshow(im)
    x0,y0,w=mid['frame_left_px'],mid['frame_top_px'],mid['frame_width_px']
    coords=np.array([[x0+w/2+r['candidate_x_rel_px']*w/r['frame_width_px'],y0+w/2+r['candidate_y_rel_px']*w/r['frame_width_px']] for r in track])
    ax.add_patch(Rectangle((x0,y0),w,w,fill=False,ec='#c85b3d',lw=1.7))
    ax.plot(coords[:,0],coords[:,1],color='#c85b3d',lw=2,alpha=.85)
    ax.scatter(coords[0,0],coords[0,1],s=45,c='#647c77',edgecolors='white',zorder=4)
    ax.scatter(coords[-1,0],coords[-1,1],s=45,c='#c85b3d',edgecolors='white',zorder=4)
    ax.annotate('',xy=coords[-1],xytext=coords[0],arrowprops={'arrowstyle':'->','color':'#c85b3d','lw':2})
    ax.text(15,25,f'Contact video 03 · sampled frame {mid["sample_frame"]} · t={mid["time_s"]:.1f}s',color='white',fontsize=10,bbox={'facecolor':'#292c27','edgecolor':'none','pad':6})
    ax.text(15,515,'Automated visible-patch center path, registered approximately to outer frame · not sheet deformation',color='white',fontsize=8,bbox={'facecolor':'#292c27','edgecolor':'none','pad':5})
    ax.set_axis_off();fig.tight_layout();fig.savefig(PLOTS/'tracking-visualization.png',dpi=160,bbox_inches='tight');plt.close(fig)

print('Videos:',len(videos),'candidates:',len(rows),'geometry-screened:',len(screened))
