"""Offline path comparison on uninterrupted straight corridors, never modify combat."""
from math import dist
from statistics import mean
from goal5_air_gap import Clock,DEST,json,squad

def corners(nodes,early=.5,limit=None):
    """Redirect on entering a corner tile. Preserve start/end and skip non-cardinal paths."""
    def delta(p,q):
        return q[0]-p[0],q[1]-p[1]
    if not 0<=early<=.5 or (limit is not None and limit<1):
        raise ValueError('invalid turn')
    if len(nodes)<3 or any(dist(a,b)!=1 for a,b in zip(nodes,nodes[1:])):
        return list(nodes)
    bends=[i for i in range(1,len(nodes)-1) if delta(nodes[i-1],nodes[i])!=delta(nodes[i],nodes[i+1])]
    route=[nodes[0]]
    start=0
    for i in bends+[len(nodes)-1]:
        if limit and i-start>limit:
            route.append(nodes[start+limit])
        q=nodes[i]
        if i in bends:
            p=route[-1]
            dx,dy=delta(p,q)
            unit=max(abs(dx),abs(dy))
            if unit and dx*delta(q,nodes[i+1])[0]+dy*delta(q,nodes[i+1])[1] < -unit*.99:
                route.append(q)  # U-turn
            else:
                route.append((q[0]-dx*early/unit,q[1]-dy*early/unit))
        else:
            route.append(q)
        start=i
    return route

def walk(route,length):
    for a,b in zip(route,route[1:]):
        d=dist(a,b)
        if d and length<=d:
            return tuple(x+(y-x)*length/d for x,y in zip(a,b))
        length-=d
    return route[-1]

def compare():
    film=json.loads((DEST/'corner_film.json').read_text())
    recorded=json.loads((DEST/'soldier_route.json').read_text())
    film['Run50']=[[p['j'],p['t'],p['B']['bar'],p['B']['xy']] for p in recorded['rows'] if p['j']>=4700 and p['B']]
    b=Clock(dict(squad.inputs(),seed=0))
    b.mode='deployment';b.fish_cost=2;b.calls=[];b.delay='keep'
    b.run(34,pause=22)
    group=sorted((e for e in b.visible() if e['name']=='操戈'),key=lambda e:e['t'])
    e=group[-1]
    steps=list(reversed(e['_path']))
    assert all(k=='MOVE' and done is None for k,p,done in steps[:-1])
    nodes=[e['pos']]+[p for k,p,done in steps]
    b.run(34,pause=27.2)
    pos=e['pos']
    assert pos[0]==nodes[0][0] and pos[1]>3.6
    # Continue at base speed after leaving the shadow. No fitting to individual trials.
    length=dist(nodes[0],pos)
    output=dict(time=b.t,pos=pos,speed=e['_speed'],routes={})
    for key,early,limit in [('grid',0,None),('quarter',.25,None),('entry',.5,None),('entry2',.5,2),('entry3',.5,3)]:
        route=corners(nodes,early,limit)
        stats={}
        for k,rows in film.items():
            def error(row):
                p=walk(route,length+(row[1]-b.t)*e['_speed'])
                return dist(row[3],p)
            stats[k]=[]
            for lo,hi in [(28.8,31.9),(31.9,33.45)]:
                errors=[error(r) for r in rows if lo<=r[1]<hi]
                stats[k].append([len(errors),round(mean(errors),4) if errors else None])
        output['routes'][key]=dict(path=route,errors=stats)
        print(key,route[:5],stats['Run50'],stats['17'])
    return output

def figure(results):
    points=json.loads((DEST/'soldier_route.json').read_text())['rows']
    def project(x,y):return f'{100+(x-7)*205:.2f},{92+(y-3.5)*205:.2f}'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="655" height="550" font-family="sans-serif" fill="#143044">',
         '<rect width="655" height="550" fill="#fafcfe"/>',
         '<text x="28" y="34" font-size="21">操戈 B　右下の曲がり方</text>',
         '<rect x="202.5" y="92" width="205" height="205" fill="#e3e9ed"/>',
         '<text x="265" y="202" font-size="15">地上通行不可</text>']
    for i in range(4):
        x=202.5+(i-1)*205
        svg.append(f'<path d="M{x} 92 v410" stroke="#ccd6dd"/>')
    for y in [92,297,502]:
        svg.append(f'<path d="M0 {y} H612" stroke="#ccd6dd"/>')
    for x in range(7,10):
        for y in [4,5]:
            a,b=project(x,y).split(',')
            svg.append(f'<circle cx="{a}" cy="{b}" r="3"/><text x="{a}" y="{float(b)+25}" font-size="14">({x},{y})</text>')
    svg.append('<defs><clipPath id="view"><rect y="92" width="620" height="410"/></clipPath></defs><g clip-path="url(#view)">')
    for key,color in [('grid','#b7601b'),('entry2','#134ba1')]:
        path=' '.join(project(*p) for p in results['routes'][key]['path'])
        svg.append(f'<polyline points="{path}" stroke="{color}" stroke-width="3.5" fill="none"/>')
    for r in points[::4]:
        if r['B'] and r['j']>=4700:
            a,b=project(*r['B']['xy']).split(',')
            svg.append(f'<circle cx="{a}" cy="{b}" r="2.6" fill="#009b75"/>')
    svg.append('</g><text x="28" y="530" fill="#009b75">● Run50 実測推定</text><text x="240" y="530" fill="#134ba1">進入時に転向（2マス先）</text><text x="488" y="530" fill="#b7601b">R7 格子経路</text></svg>')
    (DEST/'corner.svg').write_text(''.join(svg),'utf8')

if __name__=='__main__':
    data=compare()
    figure(data)
    (DEST/'corner.json').write_text(json.dumps(data,indent=1),'utf8')

