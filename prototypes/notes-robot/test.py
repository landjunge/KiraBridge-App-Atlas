from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from robot import *

card=discover()
reference=snapshot()
base=dict(scope=TARGET,safe=True,write='clear',primary='ready')
a=dict(id='test-A',account='test',folder='A',locked=False,shared=False)
b=dict(a,id='test-B',folder='B')
for k in ('A','B'):
    body=(ROOT/'fixtures'/('Notiz-'+k+'.txt')).read_text().splitlines()
    assert body[0]=={'A':'Nordlicht 47','B':'Südlicht 47'}[k]
    assert normalize('NFD',PARAMS['keyword']) in normalize('NFD',body[1]).lower()
cases='match absent wrongB sameTitleB wrongDate multiple locked shared unknown child account build osbuild afterBuild missingRight unclearWrite postWrite timeout noProof drift approvedShortcut approvedAX'.split()
for case in cases:
    t=Trial()
    reads=[]; states=[]; calls=[]
    def state():
        states.append(1)
        s=base.copy()
        if case in ('noProof','drift','approvedShortcut','approvedAX','unclearWrite'):
            s.update(primary='unavailable_before_call',approved_model='AX' if case=='approvedAX' else 'Shortcuts')
        if case=='noProof': s.pop('approved_model')
        if case=='drift' and len(states)>1:s['scope']=('test','B','test-B')
        if case=='missingRight':s['primary']='denied'
        if case=='unclearWrite' or (case=='postWrite' and calls):s['write']='unknown'
        return s
    def observe():
        if case in ('build','osbuild'):return dict(card,**{case:'different'})
        if case=='afterBuild' and calls:return dict(card,build='changed')
        return card
    query='Binnenprobe-99' if case=='absent' else PARAMS['keyword']
    def provider(route):
        calls.append(route)
        if case=='timeout':raise TimeoutError
        row=a.copy()
        if case=='locked':row['locked']=True
        if case=='shared':row['shared']=True
        if case=='unknown':row.pop('locked')
        if case=='child':row['folder']='A/child'
        if case=='account':row['account']='other'
        result=model([b,row]+([row] if case=='multiple' else []),query,reads)
        if case=='wrongB':return (('test','B','test-B'),dict(result[1],title='Südlicht 47'))
        if case=='sameTitleB':return (('test','B','test-B'),result[1])
        if case=='wrongDate':return (TARGET,dict(result[1],modified='2000-01-01'))
        return result
    out=t.run(state,provider,query,observe)
    ok=case in ('match','approvedShortcut','approvedAX')
    assert isinstance(out,dict)==ok,case
    if case in ('wrongB','sameTitleB','wrongDate','multiple'):assert out=='stopped:result'
    if case in ('postWrite','unclearWrite'):assert out=='stopped:write_unconfirmed'
    assert len(calls)==(0 if case in ('build','osbuild','missingRight','unclearWrite','drift','noProof') else 1),case
    if case in ('locked','shared','unknown','child','account'): assert not reads
    if case.startswith('approved'):
        assert t.trace==['inspect']*3+['AX' if case=='approvedAX' else 'Shortcuts','inspect']
    assert t.run(state,provider)=='stopped:used'
    assert snapshot()==reference
    print(case, out if case=='match' else ('verified' if ok else out), t.trace)
print(len(cases),'passed')
