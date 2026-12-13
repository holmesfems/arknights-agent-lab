"""Plan-only prior selection. No result-file content accessed."""
from pathlib import Path
import json, hashlib

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
ATTEMPTS = LAB.parents[1]/"tmp/cc/seven/attempts"
OLD = LAB/"g25_next/reserve.json"

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

if __name__ == '__main__':
    old = json.loads(OLD.read_text())
    docs = ''.join(p.read_text(encoding='utf-8-sig', errors='replace') for p in LAB.glob('**/*')
                   if p.suffix in ('.md','.py') and 'g275' not in p.parts)
    include, exclude = {}, {}
    for key, info in old.items():
        path = ATTEMPTS/key/'plan.json'
        assert digest(path) == info['files']['plan.json']
        p = json.loads(path.read_text(encoding='utf-8-sig'))
        x = [s['id'] for s in p['steps'] if s['op']=='deploy']
        if info['group']!='excluded':
            exclude[key] = 'secondary screening'
        elif key in docs:
            exclude[key] = 'known ID'
        elif 'muelsyse' not in x or 'texas' in x or p['name']!='870-jp-five-ice':
            exclude[key] = 'other lineup'
        else:
            include[key] = info['files']
    with (HERE/'reserved.json').open('x') as f:
        json.dump(dict(source=digest(OLD),include=include,exclude=exclude),f,indent=1)
    print(len(include),sum(len(v)-1 for v in include.values()),digest(HERE/'reserved.json'))
