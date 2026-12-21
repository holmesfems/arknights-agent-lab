import json,collections,sys
r=[json.loads(l)for l in open('own340_sim/'+sys.argv[1]+'.jsonl',encoding='utf8') if l.endswith('\n')]
print(len(r),collections.Counter(x[2]for x in r).most_common(6))
h=[x for x in r if x[2]=='hill']
print(len(h),collections.Counter(round(x[1])for x in h))
for x in sorted(h,key=lambda x:-x[1])[:4]:print(x)
if not h:print(collections.Counter(str(x[3])for x in r if len(x)>3).most_common(10))
