"""Split the built server into main + two helpers (rules, admin). Calls between parts go through generated forwarders in main."""
import re,sys
from methods import chunks,refs
import os
W=os.environ['SPLIT_REPO'].rstrip('/')+'/'
src=open('full3.groovy').read()
# The hub's buttonLink calls load a Java text class on first use. Deep inside the page walk that overflows the stack and breaks every app page
# on the hub until a restart, so make those calls before the walk starts.
_sig='Map _nfContext(Long id, Map model, String from = null, Map earlier = null) {\n'
if 'nfHubMarks' in src: assert src.count(_sig)==1; src=src.replace(_sig,_sig+'    if (!nfHubMarks) nfHubMarks = _nfButtonMarks()\n')
ch=chunks(src); by={}
for n,t in ch:
    if n: by.setdefault(n,[]).append(t)
names=set(by); sz=lambda s:sum(len(t) for n in s for t in by[n])
SKIP={'mainPage','installed','updated','appButtonHandler','uninstalled'}
def body(t): return t[t.index('('):]
def libs(s):
    o=set()
    for l in s.split():
        o|={n for n,_ in chunks(open(W+'libraries/mcp-%s-lib.groovy'%l).read()) if n and n in by and not re.search(r'_part[A-Z]',n)}
    return o
def lex(t):
    """yield (is_code, text): strings and comments apart from code; ${...} inside a GString counts as code."""
    out=[];i=0;buf='';n=len(t)
    def flush(code):
        nonlocal buf
        if buf: out.append((code,buf)); buf=''
    def string(i,q,interp):
        nonlocal buf
        buf+=q; i+=len(q)
        while i<n:
            if t[i]=='\\': buf+=t[i:i+2]; i+=2; continue
            if t.startswith(q,i): buf+=q; flush(False); return i+len(q)
            if interp and t.startswith('${',i):
                buf+='${'; flush(False); i=code(i+2,True); buf+='}'; i+=1; continue
            buf+=t[i]; i+=1
        flush(False); return i
    def code(i,inner):
        nonlocal buf
        d=0
        while i<n:
            c=t[i]
            if inner and c=='}' and d==0: flush(True); return i
            if t.startswith('//',i) or t.startswith('/*',i):
                flush(True); e=t.find('\n',i) if t[i+1]=='/' else t.find('*/',i)+2
                if e<=1: e=n
                buf=t[i:e]; flush(False); i=e; continue
            for q in("'''",'"""',"'",'"'):
                if t.startswith(q,i): flush(True); i=string(i,q,q[0]=='"'); break
            else:
                if c=='/' and re.search(r'(?:[(,=~:\[!&|?{;]|\breturn)\s*$',buf or (out and out[-1][0] and out[-1][1]) or ''):
                    flush(True); i=string(i,'/',True); continue
                d+=(c=='{')-(c=='}'); buf+=c; i+=1
                continue
        flush(True); return i
    code(0,False); assert ''.join(x for _,x in out)==t; return out
code_only=lambda t:'\n'.join(x if c else '""' for c,x in lex(t))
CODE={n:'\n'.join(code_only(t) for t in by[n]) for n in names}
# fields: name -> (chunk range, text)
FLD={};i=0
while i<len(ch):
    n,t=ch[i]; m=n is None and re.match(r'@(?:groovy\.transform\.)?Field\b.*?(\w+)\s*(?:=|$)',t)
    if m:
        j=i;tx=t
        while tx.count('[')!=tx.count(']') or tx.count('(')!=tx.count(')'): j+=1; tx+='\n'+ch[j][1]
        FLD[m.group(1)]=(range(i,j+1),tx); i=j
    i+=1
usesf=lambda n:{f for f in FLD if re.search(r'(?<![.\w])%s\b(?!\s*:[^:])'%f,CODE[n])}
setsf=lambda n:{f for f in usesf(n) if re.search(r'(?<![.\w])%s\s*(?:=(?!=|~)|\+=|\+\+)'%f,CODE[n])}
def clo(s,inside):
    s=set(s)&inside;todo=list(s)
    while todo:
        n=todo.pop()
        for t in by[n]:
            for r in refs(body(t),inside)-s: s.add(r);todo.append(r)
    return s
RULES=libs('native-rules native-documents native-forms native-model native-runtime app-cloner visual-rules')
ADMIN=libs('code-management item-backups bundles hpm diagnostics system files self-admin dashboards variables rooms debug-logging')
CHILDAPI=set(re.findall(r'parent\??\.(\w+)',open(W+'hubitat-mcp-rule.groovy').read()))&names
# stays in main: what the main app calls outside a tool call, hub_get_info, and the update tools (they must work when versions differ)
core={r for n in names-ADMIN-RULES-{'executeTool'} for t in by[n] for r in refs(body(t),ADMIN)}
CB={m.group(1) for n in names for m in re.finditer(r'(?:runIn\w*|asynchttp\w+)\([^\n]*?"(\w+)"','\n'.join(by[n])) if m.group(1) in names}
stay=clo(core|(CHILDAPI&ADMIN)|{'toolCreateHubBackup','toolGetHubInfo','toolUpdateAppCode','toolGetModes','toolManageMode','toolGetHsmStatus','toolSetHsm','toolUpdatePackage','runPackageDeploy','_runPackageDeployBody','toolUpdateMcpSettings','_validateMcpDeviceScope'}|{n for n in ADMIN if setsf(n)&{'callerClient','mrtrWorkerSliceStartedAt'}},ADMIN)
ADMIN-=stay; ADMIN|={'_movedGuideSections'}; assert not CHILDAPI&(ADMIN|RULES),CHILDAPI&(ADMIN|RULES)
# hub_get_app_config reads pages with the rules helper's form code. From the admin helper every call would go main > admin > main > rules,
# which overflows the hub's small thread stack. So the tool, and whatever only it uses, lives in the rules helper.
PAGE={'toolGetAppConfig','_appConfigPageSecrets','_appConfigStoredSecrets','_appStatusSecrets'}; assert PAGE<=ADMIN,PAGE-ADMIN
while True:
    callers={}
    for n in names:
        for t in by[n]:
            for r in refs(body(t),ADMIN)-{n}: callers.setdefault(r,set()).add(n)
    more={n for n in ADMIN-PAGE if callers.get(n) and callers[n]<=PAGE|RULES}
    if not more: break
    PAGE|=more
print('moved to the rules helper',sorted(PAGE)); ADMIN-=PAGE; RULES|=PAGE
G={'rules':dict(own=RULES,name='MCP Rules Helper',link='_rules()',what='rule'),'admin':dict(own=ADMIN,name='MCP Admin Helper',link='_admin()',what='admin')}
owner={n:g for g in G for n in G[g]['own']}
IMPURE=re.compile(r'(?<![.\w"\'])(atomicState|state|settings|app|location|callerClient|now|log|parent|hubInternal\w*|mcpLog\w*|httpGet|httpPost|asynchttp\w+|getChild\w*|addChild\w*|deleteChild\w*|runIn\w*|synchronized|uploadHubFile|downloadHubFile|deleteHubFile|getSetting|pauseExecution|sendEvent)\b(?!\s*:)|\b[A-Z][A-Z]+_[A-Z_]+\b')
def pure(n,seen=()):
    if n in seen: return True
    if len(by[n])>1: return False
    params=set(re.findall(r'(\w+)\s*(?:[,)=])',by[n][0].split('\n')[0]))
    if any(m.group(0) not in params for m in IMPURE.finditer(body(CODE[n]))): return False
    return all(pure(r,seen+(n,)) for r in refs(body(by[n][0]),names)-{n})
def copies(which,limit=2500):
    out=set()
    for n in which:
        if n in SKIP or not pure(n): continue
        c=clo([n],names)
        if sz(c)<=limit: out|=c
    return out
def split_params(sig):
    d=0;cur='';o=[]
    for c in sig:
        if c in '([{<': d+=1
        if c in ')]}>': d-=1
        if c==',' and d==0: o.append(cur); cur=''
        else: cur+=c
    return o+[cur] if cur.strip() else o
def forward(n,target):
    res=set()
    for t in by[n]:
        l=t.split('\n')[0]; i=l.index(n+'(')+len(n); d=0
        for j in range(i,len(l)):
            d+=(l[j]=='(')-(l[j]==')')
            if d==0: break
        ps=split_params(l[i+1:j]); req=len([p for p in ps if '=' not in p]); assert all('=' not in p for p in ps[:req]),(n,ps)
        res|=set(range(req,len(ps)+1))
    return '\n'.join('def %s(%s) { return %s.%s(%s) }'%(n,', '.join('a%d'%k for k in range(c)),target,n,', '.join('a%d'%k for k in range(c))) for c in sorted(res))
def publ(t):
    if re.match(r'^private\s+\w+\s*\(',t): return re.sub(r'^private','def',t)
    return re.sub(r'^private\s+','',t)
VER=re.search(r'def currentVersion\(\)\s*\{\s*return "([^"]+)"',src).group(1)
CTX={'state':'linkState()','atomicState':'linkAtomic()','settings':'linkSettings()','app':'linkApp()','callerClient':'linkCaller()'}
HUBCALL='runIn|runInMillis|runOnce|unschedule|asynchttpGet|asynchttpPost|getChildDevices|getChildDevice|addChildDevice|deleteChildDevice|getChildApps|getChildAppById|deleteChildApp|createAccessToken'
used_ctx=set()
def relocate(n,t,fields):
    """Point a moved method's use of the app's own state, settings, schedules and children at the main app."""
    c=code_only(t); out=[]
    local={v for v in CTX if re.search(r'\b(?:def|Map|List|String|Object|Closure|Set|Collection|boolean|Boolean|Integer)(?:<[^>]*>)?\s+%s\b'%v,c) or re.search(r'\b%s\s*->|\(\s*%s\s*,.*->'%(v,v),c) or re.search(r'[(,]\s*%s\s*[,)=]'%v,c.split('\n')[0].split(') {')[0]+')')}
    for is_code,x in lex(t):
        if is_code:
            for v,r in CTX.items():
                if v in local: continue
                x,k=re.subn(r'(?<![.\w$])%s\b(?!\s*:(?!:)|\s*\()'%v,'MAIN_LINK.'+r,x)
                if k: used_ctx.add(v)
            for f in fields: x=re.sub(r'(?<![.\w])%s\b(?!\s*:[^:])'%f,'MAIN_LINK.linkField_%s()'%f,x)
            x=re.sub(r'(?<![.\w])(%s)\s*\('%HUBCALL,lambda m:(used_ctx.add(m.group(1)),'MAIN_LINK.link_%s('%m.group(1))[1],x)
        out.append(x)
    return ''.join(out)
def make():
    P={}
    for g,d in G.items():
        H=d['own']; up={r for n in H for t in by[n] for r in refs(body(t),names)-H}
        upc=copies(up-SKIP)-H
        d['ups']=(up|{r for n in upc for r in refs(body(by[n][0]),names)})-H-upc-SKIP
        d['upc']=upc; d['have']=H|upc
    down={g:set() for g in G}
    for n in names:
        for t in by[n]:
            for r in refs(body(t),set(owner)):
                if owner[r]!=owner.get(n): down[owner[r]].add(r)
    for g in G: down[g]|=CB&G[g]['own']
    dnc=copies(down['rules']|down['admin'])&set(owner)
    for g in G: down[g]-=dnc
    inmain=(names-set(owner))|dnc; mainuse=set().union(*(usesf(n) for n in inmain))
    pub=set().union(*(d['ups'] for d in G.values())); links=set(); drop=set(); parts={}
    for g,d in G.items():
        u=set().union(*(usesf(n) for n in d['have']))-{'callerClient'}; other=set().union(*(usesf(n) for k in G if k!=g for n in G[k]['have']))
        mine=u-mainuse-other; shared=u-mine; links|=shared
        bad={n:setsf(n)&shared for n in d['have'] if setsf(n)&shared}; assert not bad,bad
        drop|={k for f in mine for k in FLD[f][0]}
        h=['''/* TRIAL BUILD: generated by the split generator, not for release. */
definition(
    name: "%s",
    namespace: "mcp",
    author: "kingpanther13",
    description: "Trial: %s tools of the MCP Rule Server. Installed by the server itself.",
    category: "Automation",
    parent: "mcp:MCP Rule Server",
    iconUrl: "",
    iconX2Url: ""
)
preferences { page(name: "mainPage") }
def mainPage() {
    dynamicPage(name: "mainPage", title: "%s", install: true, uninstall: true) {
        section { paragraph "This app does the %s work for MCP Rule Server. It has no settings." }
    }
}
def installed() { }
def updated() { }
@groovy.transform.Field def MAIN_LINK = null
def linkMain(mainApp) { MAIN_LINK = mainApp; return this }
String helperVersion() { return "%s" }'''%(d['name'],d['what'],d['name'],d['what'],VER)]+[FLD[f][1] for f in FLD if f in mine]
        for n,t in ch:
            if n in d['have']: h.append(relocate(n,publ(t) if n in down[g] else t,shared))
        parts[g]='\n'.join(h+[forward(n,'MAIN_LINK') for n in sorted(d['ups'])])+'\n'
        d['stat']=dict(kb=len(parts[g])//1024,methods=len(d['own']),copied=len(upc) if 0 else len(d['upc']),to_main=len(d['ups']),from_main=len(down[g]),fields_moved=sorted(mine),fields_shared=sorted(shared))
    m=[]
    for k,(n,t) in enumerate(ch):
        if k in drop or n in owner and n not in dnc: continue
        if n in pub: t=publ(t)
        if n: t=re.sub(r'\bgetChildApps\(\)','_ruleChildApps()',t)
        m.append(t)
    L=['''@groovy.transform.Field def RULES_LINK = null
@groovy.transform.Field def ADMIN_LINK = null
@groovy.transform.Field static final Object HELPER_CREATE_LOCK = new Object()
@groovy.transform.Field static final Map HELPER_CREATED_AT = new java.util.concurrent.ConcurrentHashMap()
@groovy.transform.Field Long EXECUTION_STARTED = new Date().getTime()
@groovy.transform.Field static final Set HELPER_NAMES = ["MCP Rules Helper", "MCP Admin Helper"] as Set
private def _ruleChildApps() {
    Set helpers = [atomicState.rulesHelperId, atomicState.adminHelperId].findAll { it != null }*.toString() as Set
    return getChildApps()?.findAll { !helpers.contains(it.id?.toString()) && !HELPER_NAMES.contains(it.name?.toString()) }
}
private def _rules() { if (RULES_LINK == null) RULES_LINK = _helperLink("MCP Rules Helper", "rulesHelperId", "rule"); return RULES_LINK }
private def _admin() { if (ADMIN_LINK == null) ADMIN_LINK = _helperLink("MCP Admin Helper", "adminHelperId", "admin"); return ADMIN_LINK }
private def _knownHelper(String idKey) {
    String known = atomicState[idKey]?.toString()
    return known == null ? null : getChildApps()?.find { it.id?.toString() == known }
}
private def _helperLink(String name, String idKey, String what) {
    def child = _knownHelper(idKey)
    if (child == null) {
        // Overlapping first calls would otherwise each create a helper.
        synchronized (HELPER_CREATE_LOCK) {
            child = _knownHelper(idKey)
            if (child == null) {
                // The hub caches getChildApps() for the whole execution, so a helper another call made after this one started stays invisible here.
                Long createdAt = HELPER_CREATED_AT.get(atomicState[idKey]?.toString() ?: '') as Long
                if (createdAt != null && createdAt >= EXECUTION_STARTED) throw new IllegalStateException("MCP Rule Server was still setting up its ${name} for another call. Try this call again.")
                child = getChildApps()?.findAll { it.name?.toString() == name }?.min { it.id as Long }
                if (child == null) {
                    try { child = addChildApp("mcp", name, name) }
                    catch (Exception e) { throw new IllegalStateException("This ${what} tool needs the ${name} app code, which this hub does not have: ${e.message}") }
                    HELPER_CREATED_AT.put(child.id.toString(), new Date().getTime())
                }
                atomicState[idKey] = child.id
            }
        }
    }
    String version = child.helperVersion()
    if (version != currentVersion()) throw new IllegalStateException("${name} is version ${version} and MCP Rule Server is ${currentVersion()}. Update both, then retry.")
    return child.linkMain(this)
}''']
    for v in CTX:
        if v in used_ctx: L.append('def %s { return %s }'%(CTX[v],v))
    AR={'runIn':[3],'runInMillis':[3],'asynchttpGet':[2,3],'asynchttpPost':[2,3],'unschedule':[0,1],'getChildDevices':[0],'getChildDevice':[1],'getChildApps':[0],'getChildAppById':[1],'deleteChildDevice':[1],'deleteChildApp':[1],'addChildDevice':[4,5]}
    for v in sorted(used_ctx-set(CTX)):
        for c in AR[v]:
            a=', '.join('a%d'%k for k in range(c)); L.append('def link_%s(%s) { return %s(%s) }'%(v,a,'_ruleChildApps' if v=='getChildApps' else v,a))
    L+=['def linkField_%s() { return %s }'%(f,f) for f in sorted(links)]
    main='\n'.join(m+L+[forward(n,G[g]['link']) for g in G for n in sorted(down[g])])+'\n'
    print('main kb',len(main)//1024,'stay in main kb',sz(stay)//1024,len(stay),'tools kept',sorted(n for n in stay if n.startswith('tool') or n.startswith('_tool')))
    for g in G: print(g,G[g]['stat'])
    print('ctx',sorted(used_ctx)); return main,parts['rules'],parts['admin']
if __name__=='__main__':
    for f,t in zip(('main','helper','admin'),make()): open(f+'.groovy','w').write(t)
