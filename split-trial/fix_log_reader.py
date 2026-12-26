"""Keep the past-log reader's timer entry point in main, where its schedule lives. Run after split_code.py."""
L='def runNativeLogFetch(Map job = [:]) { _loadGuardTimed { _runNativeLogFetchBody(job) } }\n'
a=open('admin.groovy').read(); m=open('main.groovy').read()
f='def runNativeLogFetch() { return _admin().runNativeLogFetch() }\ndef runNativeLogFetch(a0) { return _admin().runNativeLogFetch(a0) }\n'
assert a.count(L)==1 and m.count(f)==1
a=a.replace(L,''); m=m.replace(f,L)
fw='def _runNativeLogFetchBody() { return MAIN_LINK._runNativeLogFetchBody() }\ndef _runNativeLogFetchBody(a0) { return MAIN_LINK._runNativeLogFetchBody(a0) }\n'
assert a.count(fw)==1; a=a.replace(fw,'')
open('admin.groovy','w').write(a); open('main.groovy','w').write(m)
