"""CC870 selected enemy modifiers, keeping distinct contract rows separate."""
from math import prod
from battle import adjusted,RULES

# The old table combined these entries into +200% and +250%, respectively.
LOCAL_ATTACK={'浪裏玄跳':(100,100)}
LOCAL_HP={'旺財':(150,100)}

def stats(key,order,stack):
    row=adjusted(key)
    base,mod,name=row['base'],row['local'],row['name']
    global_def=RULES['enemy_def_flat']
    extra=mod.get('def_flat',0)
    scale=1+mod.get('def_pct',0)/100
    if order=='percent_first':
        defense=base['def']*scale+global_def+extra
    elif order=='global_first':
        defense=(base['def']+global_def)*scale+extra
    else:
        defense=(base['def']+global_def+extra)*scale
    if stack=='add':
        return dict(defense=round(defense),atk=row['estimate']['atk'],hp=row['estimate']['hp'])
    if stack=='hp_multiply':
        hp=LOCAL_HP.get(name,(mod.get('hp_pct',0),))
        return dict(defense=round(defense),atk=row['estimate']['atk'],
                    hp=round(base['max_hp']*prod(1+x/100 for x in hp)))
    global_atk=(40,60) if stack=='multiply' else (RULES['enemy_atk_pct'],)
    attack=global_atk+LOCAL_ATTACK.get(name,(mod.get('atk_pct',0),))
    hp=LOCAL_HP.get(name,(mod.get('hp_pct',0),))
    return dict(defense=round(defense),atk=round(base['atk']*prod(1+x/100 for x in attack)),
                hp=round(base['max_hp']*prod(1+x/100 for x in hp)))
