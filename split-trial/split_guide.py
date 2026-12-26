"""Split the tool guide: main keeps the pages needed for updating and repair, the admin helper gets the rest. full.groovy -> full3.groovy"""
import re
s=open('full.groovy').read()
i=s.index('\ndef getToolGuideSections()')+1; j=s.index('\n}\n',i)+3; b=s[i:j]
hs=[(m.start()+1,m.group(1)) for m in re.finditer(r"\n {8}(\w+): (?='''|_)",b)]
end=b.rindex('\n    ]'); ent={}
for k,(p,n) in enumerate(hs):
    q=hs[k+1][0] if k+1<len(hs) else end+1
    ent[n]=b[p:q].rstrip().rstrip(',')
KEEP=['best_practice_reference','backup']
CALL=[n for n,t in ent.items() if re.match(r'\s*\w+: _\w+\(\)$',t)]
t=ent.pop('hub_admin_write'); t=t[t.index("'''")+3:-3]
bl=re.split(r'(?m)^(?=### )',t); assert ''.join(bl)==t
stay=[k for k,x in enumerate(bl) if k==0 or re.match(r'### hub_(update_app|create_app|update_package)\b',x)]
q=lambda ks:'\n'.join("    if (part == %d) return '''%s'''"%(k,bl[k]) for k in ks)
ORDER=[n for _,n in hs]
MOVE=[n for n in ent if n not in KEEP and n not in CALL]
new='''def getToolGuideSections() {
    Map kept = _keptGuideSections()
    Map moved
    String problem = null
    try { moved = _movedGuideSections() } catch (Exception e) { moved = [:]; problem = e.message }
    return [%s].collectEntries { key ->
        def text = kept[key] ?: moved[key]
        if (key == 'hub_admin_write') {
            Map parts = _keptAdminGuideParts() + (moved.adminParts ?: [:])
            text = parts.keySet().sort().collect { parts[it] }.join('')
            if (problem) text += _missingGuideText(key, problem, text)
        }
        String why = problem
        if (text == null) {
            try { text = _linkedGuideSection(key) } catch (Exception e) { why = e.message }
        }
        return [(key): text ?: _missingGuideText(key, why, '')]
    }
}
private String _linkedGuideSection(String key) {
%s
    return null
}
private String _missingGuideText(String key, String problem, String have) {
    String why = "This part of the guide could not be read. ${problem}"
    List parts = have ? [''] : ["## Guide section unavailable\\n\\n${why}"]
    getToolGuideSubSections()[key]?.each { sub, prefixes ->
        prefixes.findAll { !have.contains('### ' + it) }.each { parts << "### ${it}\\n\\n${why}" }
    }
    return parts.join("\\n\\n")
}
Map _keptGuideSections() {
    return [
%s
    ]
}
Map _keptAdminGuideParts() {
    return [
%s
    ]
}
Map _movedGuideSections() {
    return [
%s,
        adminParts: [
%s
        ]
    ]
}
'''
pm=lambda ks:',\n'.join("        (%d): '''%s'''"%(k,bl[k]) for k in ks)
new=new%(', '.join("'%s'"%n for n in ORDER),'\n'.join("    if (key == '%s') return %s"%(n,ent[n].split(': ',1)[1]) for n in CALL),',\n'.join(ent[n] for n in KEEP),pm(stay),',\n'.join(ent[n] for n in MOVE),pm([k for k in range(len(bl)) if k not in stay]))
open('full3.groovy','w').write(s[:i]+new+s[j:])
