"""Link the JP run's own screenshots and recordings. Output is local only."""
import html
import os
import re
from pathlib import Path
from urllib.parse import quote

from audit_run import records
from stages import HERE, RAW, load

LOCAL = RAW.parent
FACE = dict(up='上', down='下', right='右', left='左')
OP = dict(deploy='配置', retreat='撤退', skill='発動')


def escape(value):
    return html.escape(str(value))


def link(name, target):
    path = LOCAL / target
    if not path.is_file():
        raise FileNotFoundError(path)
    return f'<a href="{quote(Path(target).as_posix())}">{escape(name)}</a>'


def chart_link(caption, filename):
    return link(caption, os.path.relpath(HERE / filename, LOCAL))


def changes():
    for r in records():
        shots = []
        for ref in re.findall(r'[0-9]+', r['evidence']):
            image = ref + ('.png' if (LOCAL / (ref+'.png')).is_file() else 'stop.png')
            shots.append(link('#'+ref, image))
        detail = ''.join(f'<dt>{text}</dt><dd>{escape(r[field])}</dd>'
                         for text, field in [('観測', 'state'), ('選択肢', 'choices'), ('理由', 'reason'),
                                             ('予測', 'predicted'), ('実測', 'actual')])
        yield (f'<details class="decision" data-node="{escape(r["node"])}">'
               f'<summary><b>{escape(r["node"])}</b> {escape(r["action"])}</summary>'
               f'<dl>{detail}<dt>証跡</dt><dd>{"　".join(shots)}</dd></dl></details>')


def format_step(step):
    pos = step.get('pos')
    cell = f'[{pos[0]}, {pos[1]}]' if pos else ''
    way = FACE.get(step.get('facing'), '')
    return f'{OP[step["op"]]}　{escape(step["name"])} {cell} {way}'


def timeline(index, filename, actual):
    for step in load(HERE / filename)['steps']:
        label = format_step(step)
        if actual:
            img = int(step['id'][3:])
            seg = index[img]
            dest = f'<button data-time="{seg["sec"]}">{label}</button>'
            proof = link(f'#{img}', f'{img}.png')
            if seg['kind'] == 'still':
                proof += ' 静止'
        else:
            dest = label
            proof = ''
        cls = ' class="texas"' if step['name'] == '血掟テキサス' else ''
        yield f'<li{cls}><time>{step["at"]:.1f}</time><span>{dest}</span><small>{proof}</small></li>'


def comparisons(run):
    longest = max(max(b['model']['sec'] + [b['actual']['sec_approx']]) for b in run['battles'])
    for b in run['battles']:
        value = b['actual']
        result = value['sec_approx']
        times = b['model']['sec']
        key = b['battle_id']
        labels = ' / '.join(f'{v:g}' for v in times)
        losses = ' / '.join(str(v) for v in b['model']['loss'])
        marks = ''.join(f'<i style="left:{v*100/longest:.3f}%"></i>' for v in times)
        bar = f'<span class="bar">{marks}<em style="left:{result*100/longest:.3f}%"></em></span>'
        links = [link('実機', value['evidence']), chart_link('案', b['plan']),
                 link('録画', f'{key}/recording-review.html')]
        yield (f'<tr><td><small>{key} ／ {b["floor"]}層</small><strong>{escape(b["name"])}</strong>'
               f'<div class="links">{"　".join(links)}</div></td><td class="timing">'
               f'{bar}<small>予測 {labels}秒</small></td>'
               f'<td><strong>{result:.1f}秒</strong>{" / ".join(map(str, value["display"]))}</td>'
               f'<td><small>損失予測 {losses}</small>{escape(b["observation"])}</td></tr>')


def render():
    run = load(HERE / 'run.json')
    movie = load(LOCAL / 'b09/review-index.json')
    index = {q['image']: q for q in movie['clips']}
    chapters = [(915, '梁の爆発'), (935, '梁を迎撃'), (981, '初回配置'),
                (985, '撤退'), (1001, '2回目'), (1015, '易を撃破'),
                (1023, '3回目'), (1034, '4回目'), (1036, '作戦終了')]
    repl = {
        'run': escape(run['run_id']), 'battles': '\n'.join(comparisons(run)),
        'chapters': ''.join(f'<button data-time="{index[n]["sec"]}">{title}</button>'
                            for n, title in chapters),
        'steps': '\n'.join(timeline(index, 'b09actual.chart.json', True)),
        'initial': '\n'.join(timeline(index, 'b09check/initial.chart.json', False)),
        'decisions': '\n'.join(changes()), 'count': str(len(records())),
        'report': chart_link('研究記録', 'README.md'),
        'comparison': chart_link('比較表と感度', 'comparison.md'),
        'handoff': chart_link('入力と再現方法', 'reproduce.md'),
    }
    page = (HERE / 'review.template.html').read_text(encoding='utf8')
    for key, value in repl.items():
        page = page.replace('@@'+key+'@@', value)
    if '@@' in page:
        raise ValueError('missing template value')
    return page


if __name__ == '__main__':
    doc = render()
    target = LOCAL / 'review.html'
    if target.exists() and target.read_text(encoding='utf8') != doc:
        raise FileExistsError(target)
    if not target.exists():
        target.write_text(doc, encoding='utf8', newline='\n')
    print('review', target)
