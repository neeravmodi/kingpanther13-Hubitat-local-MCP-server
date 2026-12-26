"""Read a built Groovy app as top-level methods, and find which methods a piece of code refers to."""
import re
DECL=re.compile(r'^(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:private|protected|public|static|final|synchronized|def)\s+)*(?:[\w.]+(?:<.*?>)?(?:\[\])?\s+)?(\w+)\s*\(.*$')
KW={'if','for','while','switch','return','definition','preferences','mappings','library','else','try','catch'}
def chunks(src):
    """[(name|None, text)]: column-0 methods by name, everything else None."""
    out=[];L=src.split('\n');i=0
    while i<len(L):
        m=DECL.match(L[i]) if L[i] and L[i][0] not in ' \t}/*)]' else None
        if m and m.group(1) not in KW and not re.match(r'^\w+\s*\(',L[i]) :
            j=i
            if not (L[i].rstrip().endswith('}') and L[i].count('{')==L[i].count('}')):
                q=None
                while j<len(L) and (q or L[j]!='}'):
                    p=0
                    while True:
                        if q: k=L[j].find(q,p)
                        else:
                            c=[(L[j].find(x,p),x) for x in ("'''",'"""') if L[j].find(x,p)>=0]; k=min(c)[0] if c else -1
                        if k<0: break
                        q=None if q else min(c)[1]; p=k+3
                    j+=1
            out.append((m.group(1),'\n'.join(L[i:j+1]))); i=j+1
        else: out.append((None,L[i])); i+=1
    return out
CALL=re.compile(r'\b(\w+)\s*\(|["\'](\w+)["\']|&\s*(\w+)')
def refs(t,names):
    r={g for m in CALL.finditer(t) for g in m.groups() if g}
    r|={w for w in re.findall(r'\bthis\.(\w+)',t)}
    return r&names
