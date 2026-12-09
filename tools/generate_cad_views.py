"""Create STEP-derived orthographic line views for the TWIST portfolio.

Reads original STEP geometry without changing it. Curved STEP edges are sampled from
circle definitions where possible; other edges use their actual endpoints. The
exploded layout translates components only for presentation, not a fit analysis.
"""
from pathlib import Path
import re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1] / 'assets' / 'cad'
OUT.mkdir(parents=True, exist_ok=True)
RECORD = re.compile(r'#(\d+)\s*=\s*(.*?);', re.S)
NUM = r'[-+]?\d*\.?\d+(?:E[-+]?\d+)?'

def refs(text): return [int(x) for x in re.findall(r'#(\d+)', text)]
def xyz(text): return np.array([float(x) for x in re.findall(NUM, text)], dtype=float)

def load(path):
    entities = {int(i): value.strip() for i, value in RECORD.findall(path.read_text(errors='ignore'))}
    points = {i: xyz(v.split('CARTESIAN_POINT', 1)[1]) for i,v in entities.items() if v.startswith('CARTESIAN_POINT') and len(xyz(v.split('CARTESIAN_POINT',1)[1])) == 3}
    vectors = {i: xyz(v.split('DIRECTION', 1)[1]) for i,v in entities.items() if v.startswith('DIRECTION') and len(xyz(v.split('DIRECTION',1)[1])) == 3}
    vertices = {i: refs(v)[0] for i,v in entities.items() if v.startswith('VERTEX_POINT')}
    curves = {}
    for i,v in entities.items():
        if v.startswith('CIRCLE'):
            rr = refs(v)
            radius = float(re.findall(NUM, v.split('),')[-1])[0])
            curves[i] = (rr[0], radius)
    segments=[]
    for i,v in entities.items():
        if not v.startswith('EDGE_CURVE'): continue
        rr=refs(v)
        if len(rr)<3 or rr[0] not in vertices or rr[1] not in vertices: continue
        a=points.get(vertices[rr[0]]);b=points.get(vertices[rr[1]])
        if a is None or b is None: continue
        path_pts=np.stack([a,b])
        if rr[2] in curves:
            axis_id,radius=curves[rr[2]]
            ar=refs(entities[axis_id]) if axis_id in entities else []
            if len(ar)>=3 and ar[0] in points and ar[1] in vectors and ar[2] in vectors:
                center=points[ar[0]];normal=vectors[ar[1]];u=vectors[ar[2]]
                normal=normal/np.linalg.norm(normal);u=u/np.linalg.norm(u);vv=np.cross(normal,u)
                alpha=np.arctan2(np.dot(a-center,vv),np.dot(a-center,u))
                beta=np.arctan2(np.dot(b-center,vv),np.dot(b-center,u))
                delta=(beta-alpha+np.pi)%(2*np.pi)-np.pi
                if np.linalg.norm(a-b)<1e-5: delta=2*np.pi
                angles=alpha+np.linspace(0,delta,max(10,int(abs(delta)*18)))
                path_pts=center+radius*(np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*vv)
        segments.append((i,path_pts))
    return segments

def project(points):
    x,y,z=points.T
    return np.column_stack((0.86*x-0.50*y,0.28*x+0.40*y+1.10*z))

def draw(ax, segments, color, offset=(0,0,0), alpha=1, lw=.8):
    shift=np.array(offset,dtype=float)
    lines=[project(s+shift) for _,s in segments if len(s)>1]
    ax.add_collection(LineCollection(lines, colors=color, linewidths=lw, alpha=alpha, capstyle='round'))

def finish(fig,ax,path):
    ax.autoscale();ax.set_aspect('equal');ax.margins(.09);ax.axis('off')
    fig.savefig(path,format='svg',transparent=True,bbox_inches='tight',pad_inches=.06)
    plt.close(fig)

base_path=ROOT/'final iterations'/'TWIST_V36_ASSEMBLY.step'
cover_path=ROOT/'final iterations'/'TWIST_V38_COVER_RIGHT_WINDOW_FIXED.step'
all_edges=load(base_path)
base=[e for e in all_edges if e[0]<2780]
rotor=[e for e in all_edges if 2780<e[0]<12525]
cover36=[e for e in all_edges if e[0]>12525]
cover38=load(cover_path)

fig,ax=plt.subplots(figsize=(11,7));fig.patch.set_alpha(0)
draw(ax,base,'#30332d',lw=.95);draw(ax,rotor,'#c85b3d',lw=1.0);draw(ax,cover36,'#6d8580',alpha=.7,lw=.8)
finish(fig,ax,OUT/'v36-assembly.svg')

fig,ax=plt.subplots(figsize=(11,7));fig.patch.set_alpha(0)
draw(ax,base,'#30332d',lw=.95)
draw(ax,rotor,'#c85b3d',offset=(0,0,17),lw=1.0)
draw(ax,cover36,'#6d8580',offset=(0,0,35),lw=.8)
finish(fig,ax,OUT/'v36-exploded.svg')

fig,ax=plt.subplots(figsize=(11,7));fig.patch.set_alpha(0)
draw(ax,cover38,'#6d8580',lw=1.0)
finish(fig,ax,OUT/'v38-cover.svg')
print('Generated STEP-derived SVGs:', len(base),len(rotor),len(cover36),len(cover38))
