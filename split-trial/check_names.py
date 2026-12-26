"""Every bare method or field name a part uses must exist in that part. All "missing" lists must be empty."""
import re,sys
from split_code import chunks,code_only
full={n for n,_ in chunks(open('full.groovy').read()) if n}
from split_code import FLD
for f in ('main','helper','admin'):
    t=open(f+'.groovy').read(); have={n for n,_ in chunks(t) if n}; c=code_only(t)
    calls=set(re.findall(r'(?<![.\w])(\w+)\s*\(',c))|set(re.findall(r'(?:this\.&|&)(\w+)',c))
    print(f,'missing methods',sorted((calls&full)-have),'missing fields',[x for x in FLD if re.search(r'(?<![.\w])%s\b(?!\s*:[^:])'%x,c) and not re.search(r'Field\b.*\b%s\b'%x,t)])
    if f!='main': print('   leftover context',set(re.findall(r'(?<![.\w$])(atomicState|state|settings|app|runIn\w*|getChildApps|subscribe|unsubscribe|getSetting)\b(?=[.?(\[])',c)))
