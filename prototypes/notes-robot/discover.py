"""Static inventory only. No account, shortcut library, UI tree or running app access."""
import hashlib, json, plistlib
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path('/System/Applications/Notes.app/Contents')
R = BASE/'Resources'
AX = Path('/System/Library/Frameworks/ApplicationServices.framework/Frameworks/HIServices.framework/Versions/A/Resources/BridgeSupport/HIServices.bridgesupport')

def discover():
    info = plistlib.loads((BASE/'Info.plist').read_bytes())
    os = plistlib.loads(Path('/System/Library/CoreServices/SystemVersion.plist').read_bytes())
    sdef = (R/'Notes.sdef').read_bytes()
    # Do not resolve external references or XIncludes.
    classes = {c.get('name'): sorted(p.get('name') for p in c.findall('property'))
               for c in ET.fromstring(sdef).iter('class') if c.get('name') in ('account','folder','note')}
    need = {'account':{'id'}, 'folder':{'container','id','shared'},
            'note':{'name','id','plaintext','container','modification date','password protected','shared'}}
    raw = (R/'Metadata.appintents/extract.actionsdata').read_bytes()
    intents = json.loads(raw)
    fields = sorted(x['propertyIdentifier'] for x in intents['queries']['VisibleNotesQuery']['parameters'])
    ax = AX.read_bytes()
    return dict(bundle=info['CFBundleIdentifier'],version=info['CFBundleShortVersionString'],
                build=info['CFBundleVersion'],os=os['ProductVersion'],osbuild=os['ProductBuildVersion'],
                digests=[hashlib.sha256(x).hexdigest() for x in (sdef,raw,ax)],
                sdef=classes, terms=all(v.issubset(classes.get(k,[])) for k,v in need.items()),
                shortcuts=dict(cli=Path('/usr/bin/shortcuts').is_file(),filters=fields,
                    opens=intents['actions']['ShowNotesAppSearchResultsLinkAction']['openAppWhenRun'],
                    account_filter='account' in fields,scope_verified=False),
                ax=dict(api=all(t in ax for t in (b'AXUIElementCopyAttributeValue',b'AXIsProcessTrusted')),
                        window_verified=False),
                applescript=dict(compiler=Path('/usr/bin/osacompile').is_file(),
                    component=Path('/System/Library/Components/AppleScript.component').is_dir(),
                    access_verified=False),mode='OFFLINE_MODEL_ONLY')

if __name__ == '__main__':
    print(json.dumps(discover(),sort_keys=True,indent=2))
