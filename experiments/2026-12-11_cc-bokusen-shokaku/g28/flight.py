"""Re-estimate velocities from raw pixel coordinates, without fitted world tracks."""
import json,statistics
from pathlib import Path
base=Path('gemini_review_g275_out/phase2_flying')
tracks=json.loads((base/'phase2_velocity_summary.json').read_text('utf8'))['tracks']
# The ground trapezoid has horizontal edge lengths 966 and 1204.
def denom(y):return 1+(966/1204-1)*y/6
def proj(y):return 173+536*y/6*denom(6)/denom(y)
scale=(108/(proj(4.5)-proj(3.5))+119/(proj(5.5)-proj(4.5)))/2
unit=96.6*scale/denom(4.5)
rows=[]
for label,paths in tracks.items():
    for k,start,axis,m in [('route7_mid',32.65,'xl',unit),('route8_top',33.65,'cy',108),('route9_bot',36.15,'cy',-119)]:
        for a,b in [(start,100)]+([(start,34.95),(37,39.15)] if axis=='xl' else []):
            pts=[(v['gt'],v[axis]/m) for v in paths[k] if a<=v['gt']<=b]
            t,x=zip(*pts)
            v=statistics.linear_regression(t,x).slope
            rows.append([label,k,min(t),max(t),len(t),round(v,5)])
            print(rows[-1])
Path('g28/flight.json').write_text(json.dumps(dict(scale=scale,unit=unit,rows=rows),indent=2),'utf8')
