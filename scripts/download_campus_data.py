"""Fetch pinned upstream inputs locally; never redistribute them with this project."""
from pathlib import Path
import hashlib,json,subprocess,urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'bengaluru_integration/third_party/iiitb'
manifest=json.loads((TARGET/'SOURCE_MANIFEST.json').read_text())
base='https://raw.githubusercontent.com/mukund01001/Water-Management-System-IIITB/'+manifest['commit']+'/'
def fetch(item):
    name,expected=item
    destination=TARGET/name
    if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest()==expected:
        return
    content=subprocess.check_output(['curl','--fail','--location','--silent','--show-error','--retry','3','--connect-timeout','10','--max-time','90',base+urllib.parse.quote(name)])
    if hashlib.sha256(content).hexdigest()!=expected:
        raise SystemExit('Checksum mismatch for '+name+'; existing local file was preserved.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(content)
    print('Verified upstream input:',name,flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(fetch,manifest['files_sha256'].items()))
print('Pinned upstream inputs ready locally. No redistribution licence is asserted.')
