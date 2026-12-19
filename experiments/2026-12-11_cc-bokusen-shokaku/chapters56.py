"""Prepare a review for a completed single run or joined segments.
Named comparison points stay out of the reviewer's editable annotations."""
from review_v8 import *
import re
def chapters56(name):
    if not re.fullmatch('V8JP[0-9]+[a-z]*',name):raise ValueError(name)
    path=CC/'film'/name/'battle.mp4'
    r=Movie(DEFAULT)
    v=Movie(path)
    index=[json.loads(l) for l in path.with_name('index.jsonl').read_text(encoding='utf8').splitlines()]
    ids={a['id']:a for a in index if not a.get('error') and 'wall_s'in a and a.get('life')==1}
    def point(event,dt=0):
        return v.nearest(ids[event]['wall_s']+dt)
    # Operations in both routes can occur at different clock readings.
    # Synchronize on the same actions. Extra Texas has no CN counterpart.
    pts=[]
    more=[('closure2',6472),('center2',6511),('closure_s2',6534),('after_center',6580),
          ('closure_out2',6704),('ines2',6738),('ines5',6768),
          ('after_asc',7208),('read_cards',7406),('fortune_bait',7495),
          ('fortune_out',7629),('cat5',7850),('ethan_s2_2',7984)]
    for event,cn in KEYS+more:
        if event not in ids:continue
        pair=[cn,point(event)]
        if not pts or (pts[-1][0]<cn and pts[-1][1]<pair[1]):pts.append(pair)
    marks=[]
    if name=='V8JP45full':
        for label,cn,jp in [('ケルシー初弾',3211,5610),('ブロック前',3719,6366),
            ('バグパイプ生存',4017,6630),('上段の漏れ直前',7508,10866)]:
            marks.append(dict(label=label,at=[cn,jp]))
            pts.append([cn,jp])
        pts.sort()
    if name=='V8JP44':
        for label,cn,jp in [('操戈の位置',2751,4967),('ケルシー初弾',3211,5652),
            ('ブロック前',3719,6398),('バグパイプS3',3931,6574),
            ('2回目の被弾付近',4017,6660)]:
            marks.append(dict(label=label,at=[cn,jp]))
            pts.append([cn,jp])
        pts.sort()
    def mark(event,cn,label,dt=0):
        if event in ids:
            marks.append(dict(label=label,at=[cn,point(event,dt)]))
    mark('ethan',4808,'イーサン配置',-.65)
    mark('texas_stun',5290,'テキサスS2')
    mark('ethan_s2',5591,'イーサン初撃',1.15)
    mark('cat4',6060,'猫④配置')
    mark('lured4',6156,'猫④起爆')
    mark('fifth',6337,'5回目印字')
    mark('closure2',6472,'クロージャ')
    mark('after_center',6580,'旺財の1投目')
    mark('closure_out2',6696,'旺財の2投目',-1.04)
    mark('ines5',6768,'イネスS2')
    if name=='V8JP42full':
        # #545 of JP42b. The first frames of damage and of the later leak
        # are not operations and therefore invisible in index.jsonl.
        marks.append(dict(label='5027の着弾',at=[6780,9074+545]))
        mark('eyja_s3',7044,'エイヤS3')
    mark('after_asc',7208,'上段の魚')
    if name=='V8JP42full':
        marks.append(dict(label='漏れ直前',at=[7350,10635+260]))
    mark('read_cards',7406,'右下の鳥')
    mark('cat5',7850,'猫⑤配置')
    mark('ethan_s2_2',7984,'イーサン再発動')
    mark('bag2',3658,'バグパイプ')
    mark('cat3',3879,'猫③')
    mark('m2',4251,'マントラS3')
    mark('bag_ret',4575,'最初の銭')
    mark('a0',288,'開幕')
    ident=[(str(m.path),m.path.stat().st_size,m.path.stat().st_mtime_ns)for m in (r,v)]
    key=hashlib.sha256(repr(ident).encode()).hexdigest()[:12]
    folder=CC/'reviews'/key
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/'review.json'
    doc=dict(revision=1,sources=[str(m.path)for m in (r,v)],anchors=pts,notes=[])
    check(doc,[r,v])
    if not out.exists():
        with out.open('x',encoding='utf8') as f:json.dump(doc,f,ensure_ascii=False,indent=2)
    (folder/'chapters.json').write_text(json.dumps(marks,ensure_ascii=False,indent=2),encoding='utf8')
    print(key,len(pts),[(k['label'],k['at']) for k in marks])
    r.cap.release();v.cap.release()
    return folder
if __name__=='__main__':chapters56(sys.argv[1])
