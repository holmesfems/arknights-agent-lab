"""Build a standalone Japanese quick reference from an observed plan."""
from pathlib import Path
import sys,json,csv
root=Path(__file__).resolve().parent
base=root.parent/'g25_run50'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
events=read(base/'plan.json')['events']
ops={r['step']:events[int(r['event_index'])] for r in csv.DictReader((base/'steps.csv').open(encoding='utf-8-sig')) if r['event_index']}
steps=read(root.parent/'run.json' if sys.argv[1]=='reference71' else root/(sys.argv[1]+'.json'))['steps']
sample=sys.argv[2]
if sample=='Run50':
    log={k:dict(game_t=t,enemies=[n]) for t,k,n,*rest in read(base/'observed.json')['observations']}
else:
    raw=(root.parents[2]/'tmp/cc/film'/sample/'index.jsonl').read_text(encoding='utf8')
    log={r['id']:r for r in map(json.loads,raw.splitlines()) if not r.get('error')}
if sample=='G3S17' and sys.argv[1]=='fox69':
    extra=(root.parents[2]/'tmp/cc/film/G3S17b/index.jsonl').read_text(encoding='utf8').splitlines()
    last=json.loads(extra[0])
    assert last['id']=='last_ascalon' and not last.get('error')
    last['game_t']+=log['finish']['game_t']
    log[last['id']]=last
    sample+=' ＋ G3S17b'
    ops['last_ascalon']=ops['s608_ascalon_s3']
labels={'Center':'指揮センター','Knife':'書刀','Highland':'山を置く','Fortune':'財を置く','Delivery':'配達先を指定','Anchor':'戦術錨点'}
arrows={'left':'←','right':'→','up':'↑','down':'↓'}
cues={
's001':'画面を止めたまま配置。初期DP10、残り5枠を確認',
's002':'影を置く。イネスは自動で手札に戻る',
's004':'初回。使えるようになったら発動',
's006':'DP8以上。支援のクロージャを使う',
's009':'クロージャS2発動後、DP9を確認して配置',
's012':'DP8以上。次のS3で配置費を交換する',
's015':'交換後、マントラの札が11になったら配置',
's017':'DP15以上で左下の山を回収。札が出るまで約1.3秒待つ',
's019':'上の青マスから左に1、下に2の字枠',
's020':'DP9以上まで待つ',
's022':'DP14以上で配置',
's025':'DP15以上を確認',
's027':'左上の財を取る。まだ置かない',
's031':'DP21以上まで待つ',
's033':'DP10以上で交代',
's263':'ホシグマ停止から約3秒。空いたマスを配達先に使う',
's307':'影の向きに注意。今回は右向き',
's335':'財を置いて約3.6秒。移動後のホシグマを選ぶ',
's523':'山を置いた位置。マントラとトラゴーディアはどちらも0コスト',
's175':'3回目の印字後、ゲージが左端に戻って約4秒',
's192':'ホシグマ発動から約6秒後',
's250':'発動中のスキルをタップして止める',
's266':'ホシグマを動かすための配達先',
's296':'残り配置枠が1になった瞬間に発動',
's302':'残り枠が0に戻ったらすぐ撤退。イネスを準備',
's326':'DP35まで待つ',
's329':'直前にイネスを撤退させた字枠',
's350':'コスト36の札の再配置表示が96.3秒以下',
's394':'一番左の札が67.2秒以下で停止',
's421':'一番左の札が55.8秒以下',
's438':'アスカロン発動後、印字ゲージが約4割で発動',
's448':'残り配置枠が2になったら置く',
's457':'一番左の札が54.1秒以下',
's463':'DP22以上で配置',
's474':'DP10を確認したら撤退',
's508':'一番左の札が42秒以下。撃破40以上が目安',
's511':'ケルシー発動後、約0.3秒で使用',
's521':'残り2枠を確認してから再配置',
's533':'錨点への移動後。撃破43が目安。5秒経ったら42でも進む',
's549':'コスト36の札の残り49.2秒が目安',
's583':'旺財の銭が飛び出した瞬間に撤退。早いと標的が変わる',
's585':'銀灰と同じマスにすぐ置く',
's596':'2枚目の銭が飛び出したら着弾前に撤退',
's608':'スキルが使えるようになったら発動',
's653':'DP15以上で配置',
's672':'再配置後、使えるようになったら発動',
's678':'使えるようになったら発動',
's692':'サイラッハ撤退から約5秒後。配置後も57撃破まで見届ける',
's644':'スズランの再配置が終わったらすぐに置く',
}
new_run=sys.argv[1]=='afterines69'
if new_run:
    assert sample=='G3S27'
    ops['last_ascalon']=ops['s608_ascalon_s3']
if new_run or sys.argv[1]=='fox69':
    cues.update(s357='トラゴーディア発動から約2.2秒後に撤退。終盤の再配置を早める',
                s645='印字が終わりゲージが約1割まで進んだら発動。スズランを準備',
                s692='DP15以上。スズランの直後に上の青マスの左下へ。サイラッハは置かない',
                last='56撃破でまだ敵が残っていれば発動。57/57、耐久1と作戦終了を確認')
    cues['s508']='一番左の札が残り42秒。銀灰が残り、配置枠0、撃破40以上が成功例の目印'
    cues['s678']='発動可能になったらすぐ使う。右上のアスカロンが残っているか確認'
    cues['s596']='バグパイプS3から約1.8秒。右上から飛ぶ次の銭が見えたら着弾前に撤退'
    cues['s521']='残り2枠で0コストのマントラを選ぶ。トラゴーディアと札順が逆になる場合あり'
if new_run:
    cues.update(s644='印字後、スズランの再配置が完了したら一時停止して上向きに置く',
                s692='DP15を待って一時停止。イネスを右向きに置く。次はすぐマントラを選択',
                s645='イネス配置に続けて発動。成功例はスズラン配置から戦闘時間で0.30秒',
                s596='右側の旺財から銭が飛んだのを確認して撤退。S3から約1.7秒が目安')
photos={}
if new_run or sys.argv[1]=='fox69':
    import base64
    shots={'s001_deploy_saileach':'team','s296_exusiai_s3':'exusiai_trigger',
           's521_deploy_mantra':'s521_cards','s583_retreat_silverash':'silver',
           's596_retreat_bagpipe':'bagpipe','s692_deploy_ines':'s653_cards',
           'last_ascalon':'finish'}
rows=[]
position={}
hint=''
for s in steps:
    k=s['id']
    hint=cues.get(k[:4],hint)
    if k=='pull_wait':hint='コスト36の札の残り102秒が目安。先に撤退して次に備える'
    if k=='early_wait':hint='上の敵が抜ける前に発動。次にスズランを準備'
    if s['op'] in ['until','run']:continue
    if (new_run or sys.argv[1]=='fox69') and k in shots:
        photos[len(rows)]='data:image/jpeg;base64,'+base64.b64encode((root/('clear27' if new_run else 'clear17')/(shots[k]+'.jpg')).read_bytes()).decode()
    e=ops[k].copy()
    if k=='s644_deploy_suzuran' and s['tx']==645:
        e.update(pos=[2,1],facing='right')
        hint='トラゴーディアの左隣。スズランが戻ったら右向きで配置'
    op=e['op']
    name=e.get('name','')
    p=e.get('pos',position.get(name))
    if k=='s296_exusiai_s3':position['斬業ホシグマ']=[6,1]
    if k=='s511_deploy_anchor':position['ケルシー・エスペランタ']=[5,2]
    assert p and 0<=p[0]<=9 and 0<=p[1]<=5,k
    if op=='deploy':position[name]=p
    if op=='device':action=labels[e['value']]
    if op=='skill':action=name+(' 停止' if k.endswith('stop') else ' S'+str(e['slot']))
    if op=='retreat':action=name+' 撤退'
    if op=='deploy':action=name+' 配置'
    obs=log.get(k,{})
    if new_run or sys.argv[1]=='fox69':assert obs,k
    rows.append([round(obs.get('game_t',e['t']),1),action,p,arrows.get(e.get('facing'),''),hint,obs.get('enemies',[None])[0],op])
    hint=''
out=(root/'guide.template.html').read_text(encoding='utf8').replace('%%%DATA%%%',json.dumps(rows,ensure_ascii=False)).replace('%%%SOURCE%%%',sample).replace('%%%STATUS%%%',sys.argv[3])
if sys.argv[1]=='fox69':
    out=out.replace('支援込み13人。','支援込み13人。分割で1勝、統合後の再試行は中断を含め4戦0勝。').replace('未実施区間は旧Run 50の目安です。','銭の標的と終盤のアスカロン生存に注意。')
if new_run:
    assert len(rows)==69
    out=out.replace('未実施区間は旧Run 50の目安です。','この順番で通し1勝。再現性は未確認です。')
out=out.replace('%%%PHOTOS%%%',json.dumps(photos))
(root/(sys.argv[1]+'.html')).write_text(out,encoding='utf8')
print(len(rows),sample)
