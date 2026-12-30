"""Keep the past-log reader's timer entry point in main, where its schedule lives, and add the import addresses. Run after split_code.py."""
L='def runNativeLogFetch(Map job = [:]) { _loadGuardTimed { _runNativeLogFetchBody(job) } }\n'
a=open('admin.groovy').read(); m=open('main.groovy').read()
f='def runNativeLogFetch() { return _admin().runNativeLogFetch() }\ndef runNativeLogFetch(a0) { return _admin().runNativeLogFetch(a0) }\n'
assert a.count(L)==1 and m.count(f)==1
a=a.replace(L,''); m=m.replace(f,L)
fw='def _runNativeLogFetchBody() { return MAIN_LINK._runNativeLogFetchBody() }\ndef _runNativeLogFetchBody(a0) { return MAIN_LINK._runNativeLogFetchBody(a0) }\n'
assert a.count(fw)==1; a=a.replace(fw,'')
open('admin.groovy','w').write(a); open('main.groovy','w').write(m)

# Import addresses: the hub's Import button is filled in from importUrl. They point at the built files on the fork's trial branch.
RAW='https://raw.githubusercontent.com/neeravmodi/kingpanther13-Hubitat-local-MCP-server/trial/split-server/split-trial/built/'
for f,name,last in (('main','mcp-rule-server','    singleInstance: true\n)\n'),('helper','mcp-rules-helper','    iconX2Url: ""\n)\n'),('admin','mcp-admin-helper','    iconX2Url: ""\n)\n')):
    t=open(f+'.groovy').read(); at=t.index('\ndefinition('); end=t.index(last,at)
    assert end-at<700 and 'importUrl' not in t[at:end],f
    open(f+'.groovy','w').write(t[:end]+last[:-3]+',\n    importUrl: "'+RAW+name+'.groovy"\n)\n'+t[end+len(last):])
