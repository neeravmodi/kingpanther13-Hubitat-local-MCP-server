"""Calls written without parentheses (name { ... }) to a method that lives in another part. Hits inside description text are harmless."""
import re
def defs(t): return set(re.findall(r'^(?:@\w+\s+)?(?:private |static |final |synchronized )*(?:def|void|[A-Z]\w*(?:<[^>]*>)?(?:\[\])?|boolean|int|long|double)\s+(\w+)\s*\(',t,re.M))
F={n:open(n+'.groovy').read() for n in('main','helper','admin','full')}
allm=defs(F['full'])
for n in('main','helper','admin'):
    d=defs(F[n]); miss={}
    for i,l in enumerate(F[n].split('\n'),1):
        if l.strip().startswith(('//','*')): continue
        for m in re.finditer(r'(?<![\w.\'"$])(\w+)(?=\s*\{|\s+["\'\w\[])',l):
            w=m.group(1)
            if w in allm and w not in d: miss.setdefault(w,[]).append((i,l.strip()[:110]))
        for m in re.finditer(r'this\.&(\w+)|\"(\w+)\"\s*\(',l):
            w=m.group(1) or m.group(2)
            if w in allm and w not in d: miss.setdefault('dyn '+w,[]).append((i,l.strip()[:110]))
    print('==',n,len(d)); [print('  ',w,len(v),v[:2]) for w,v in miss.items()]
