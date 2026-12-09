"""Generate TWIST performance plots only from verified frame-level measurements.

The input CSV starts empty. No plot is emitted until independently measured
rotor angle and a distinct silicone-surface marker displacement are supplied.
"""
from pathlib import Path
import csv, math
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
INPUT=ROOT/'data'/'analysis'/'verified_measurements.csv'
OUT=ROOT/'Final_portfolio'/'assets'/'measurements'
OUT.mkdir(parents=True,exist_ok=True)
REQUIRED=['video','trial_id','texture','start_frame','end_frame','sheet_marker_id','rotor_angle_deg','contact_radius_mm','frame_outer_width_px','sheet_dx_registered_px','sheet_dy_registered_px','tangent_unit_x','tangent_unit_y']
with INPUT.open(newline='') as f: rows=list(csv.DictReader(f))
if not rows:
    print('No verified rows: retained candidate tracking only; no performance plots generated.')
    raise SystemExit(0)
for row in rows:
    missing=[k for k in REQUIRED if not row.get(k)]
    if missing:raise ValueError(f"Missing {missing} for {row.get('video','unknown video')} trial {row.get('trial_id','?')}")
    for k in REQUIRED[6:]:row[k]=float(row[k])
    if row['frame_outer_width_px']<=0 or row['contact_radius_mm']<=0:raise ValueError('Scale and radius must be positive')
    norm=math.hypot(row['tangent_unit_x'],row['tangent_unit_y'])
    if abs(norm-1)>.02:raise ValueError('Tangent axis must be a unit vector')
    theta=math.radians(row['rotor_angle_deg'])
    if abs(theta)<1e-6:raise ValueError('A nonzero independently measured angle is required for eta')
    row['measured_tangent_mm']=(row['sheet_dx_registered_px']*row['tangent_unit_x']+row['sheet_dy_registered_px']*row['tangent_unit_y'])*65/row['frame_outer_width_px']
    row['ideal_no_slip_mm']=row['contact_radius_mm']*math.sin(theta)
    if abs(row['ideal_no_slip_mm'])<1e-8:raise ValueError('Ideal reference is zero')
    row['eta']=row['measured_tangent_mm']/row['ideal_no_slip_mm']
    row['angle_bin']=round(row['rotor_angle_deg'],3)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
colors=['#c85b3d','#647c77','#456d8d','#ad956e','#866995']
textures=sorted({r['texture'] for r in rows});palette={t:colors[i%len(colors)] for i,t in enumerate(textures)}

fig,ax=plt.subplots(figsize=(8.5,5.2))
radii=np.array([r['contact_radius_mm'] for r in rows]);theta=np.linspace(0,max(r['rotor_angle_deg'] for r in rows)*1.05,100)
if np.ptp(radii)<.25:
    ax.plot(theta,np.median(radii)*np.sin(np.deg2rad(theta)),color='#456d8d',lw=1.7,label=f'Ideal no-slip at r={np.median(radii):.1f} mm (calculated)')
for texture in textures:
    r=[q for q in rows if q['texture']==texture]
    groups=defaultdict(list)
    for q in r:groups[q['angle_bin']].append(q['measured_tangent_mm'])
    xs=sorted(groups);means=[np.mean(groups[x]) for x in xs];std=[np.std(groups[x],ddof=1) if len(groups[x])>1 else 0 for x in xs]
    ax.errorbar(xs,means,yerr=std,fmt='o-',capsize=3,color=palette[texture],label=f'{texture} · measured mean ± SD')
ax.axhline(1,color='#777',ls='--',lw=1,label='1.0 mm provisional target')
ax.set(xlabel='Measured rotor angle (degrees)',ylabel='Measured sheet tangent displacement (mm)',title='Rotation → compliant-surface transfer')
ax.legend(frameon=False,fontsize=8);ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/'angle-vs-surface-displacement.svg');plt.close(fig)

fig,ax=plt.subplots(figsize=(8.5,5.2))
for texture in textures:
    r=[q for q in rows if q['texture']==texture]
    groups=defaultdict(list)
    for q in r:groups[q['angle_bin']].append(q['eta'])
    xs=sorted(groups);means=[np.mean(groups[x]) for x in xs];std=[np.std(groups[x],ddof=1) if len(groups[x])>1 else 0 for x in xs]
    ax.errorbar(xs,means,yerr=std,fmt='o-',capsize=3,color=palette[texture],label=texture)
ax.axhline(1,color='#777',ls='--',lw=1,label='No-slip reference')
ax.set(xlabel='Measured rotor angle (degrees)',ylabel='η = measured sheet tangent / [r sin(θ)]',title='Motion transfer ratio')
ax.legend(frameon=False);ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/'motion-transfer-ratio.svg');plt.close(fig)

fig,ax=plt.subplots(figsize=(8.5,max(3.4,len(textures)*.65+1.5)))
for y,texture in enumerate(textures):
    groups=defaultdict(list)
    for q in rows:
        if q['texture']==texture:groups[q['angle_bin']].append(q['measured_tangent_mm'])
    passed=[angle for angle,vals in groups.items() if np.mean(vals)>=1]
    if passed:
        first=min(passed);ax.scatter([first],[y],color=palette[texture],s=85,zorder=3)
        ax.text(first+.4,y,f'first tested point ≥ 1 mm: {first:g}°',va='center',fontsize=9)
    else:
        xmax=max(groups);ax.scatter([xmax],[y],facecolors='none',edgecolors=palette[texture],s=85,zorder=3)
        ax.text(xmax+.4,y,'not reached in tested angles',va='center',fontsize=9)
ax.set_yticks(range(len(textures)),textures);ax.set_xlim(0,max(r['rotor_angle_deg'] for r in rows)*1.4+2)
ax.set(xlabel='Measured rotor angle (degrees)',title='1.0 mm engineering target · tested angles only')
ax.grid(axis='x',alpha=.2);fig.tight_layout();fig.savefig(OUT/'threshold-comparison.svg');plt.close(fig)
print('Generated 3 performance plots from',len(rows),'verified measurements.')
