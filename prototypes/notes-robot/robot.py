"""L06 offline-only policy. No native dispatch, dynamic commands or mutation adapter."""
from pathlib import Path
import hashlib, json, stat, sys
from datetime import datetime, timezone
from unicodedata import normalize

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from checks import search
from discover import discover

CARD_HASH = '7e1bd0f3296e88b21eeee0efc59e640a394f61def39274deb7a8198e29b9209e'
SHA = {'A':'1ef3185f75d4054739b926b3fbad8296df428174f8b87da1e8924bd6ee0f7bdd',
       'B':'72c0e7bb28dd9f548db1e5ac381f89c25b432f3e2e019db06ebad14a9afa0f4d'}
PARAMS = dict(account='test', folder='A', keyword='küstenprobe-47')
TARGET = ('test','A','test-A')
# The independent reference uses only pinned files and fixed expected identities.
def snapshot():
    data = {}
    for k in ('A','B'):
        p = ROOT/'fixtures'/('Notiz-'+k+'.txt')
        st = p.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or p.resolve()!=p
                or hashlib.sha256(p.read_bytes()).hexdigest()!=SHA[k]):
            raise ValueError('fixture')
        data[k] = (st.st_dev,st.st_ino,st.st_mtime_ns)
    return data

def verify(result, baseline, query):
    # No provider receipt, title-only comparison or adapter timestamp as oracle.
    if snapshot()!=baseline or normalize('NFD',query.lower())!=normalize('NFD','Küstenprobe-47'.lower()):
        return False
    expected = datetime.fromtimestamp(baseline['A'][2]/1e9,timezone.utc).isoformat()
    return result == (TARGET, {'title':'Nordlicht 47','modified':expected})

def model(rows, query, reads):
    def read(key):
        if key!='test-A':
            raise ValueError('unexpected_id')
        reads.append(key)
        p=ROOT/'fixtures/Notiz-A.txt'
        title,body=p.read_text().split('\n',1)
        stamp=datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()
        return title,body,None,stamp
    result,_=search(dict(PARAMS,keyword=query), rows, read)
    if isinstance(result,tuple):
        return (('test','A',result[0]),result[1])
    return result

class Trial:
    def __init__(self):
        self.used=False
        self.trace=[]

    def run(self, state, lookup, query=PARAMS['keyword'], observe=discover):
        if self.used:
            return 'stopped:used'
        self.used=True
        raw=(ROOT/'card.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=CARD_HASH:
            return 'stopped:card'
        card=json.loads(raw)
        def current():
            return card==observe() and card['terms'] and card['bundle']=='com.apple.Notes'
        try:
            if not current():
                return 'stopped:build'
            baseline=snapshot()
            def check():
                self.trace.append('inspect')
                s=state()
                if not current() or snapshot()!=baseline or s.get('scope')!=TARGET:
                    raise ValueError('drift')
                if s.get('write')!='clear':
                    raise ValueError('write_unconfirmed')
                if s.get('safe') is not True:
                    raise ValueError('unsafe')
                return s
            initial=check()
            route='AppleScript'
            if initial.get('primary')=='unavailable_before_call':
                # Only a fresh, independent observation can authorize an alternative.
                fresh=check()
                if fresh!=initial or fresh.get('approved_model') not in ('Shortcuts','AX'):
                    return 'stopped:alternative'
                route=fresh['approved_model']
            elif initial.get('primary')!='ready':
                return 'stopped:permission'
            if check()!=initial:
                return 'stopped:changed'
            self.trace.append(route)
            result=lookup(route)
            if check()!=initial:
                return 'stopped:changed'
            if not verify(result,baseline,query):
                return 'stopped:result'
            return result[1]
        except ValueError as exc:
            if exc.args == ("write_unconfirmed",):
                return "stopped:write_unconfirmed"
            return "stopped:unsafe_state"
        except (OSError, KeyError, TypeError):
            return 'stopped:uncertain'
