"""Bundle only explicit research artifacts; never credentials or model binaries."""
from pathlib import Path
import json,zipfile,hashlib

roots=[Path(p) for p in ('hindiprag','configs','scripts','tests','data','pilot/varun','docs','Report','results/exploratory',
 'runs/exploratory-completion','runs/automated-judge-openai-2026-12-02','runs/automated-judge-2026-12-02/pilot',
 'runs/human-pilot-2026-12-01','runs/weak-poc-2026-11-29-v2')]
files=set()
for root in roots:
 for p in root.rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.gguf'):
   files.add(p)
for name in ('README.md','requirements-modeling.txt','requirements-generation.txt','runs/generator-setup/model.json'):
 files.add(Path(name))
# Check manifests for byte-level corruption before packaging.
checked=0
for root in (Path('runs/exploratory-completion'),):
 for p in root.rglob('manifest.json'):
  manifest=json.loads(p.read_text())
  for name,h in manifest.get('files_sha256',{}).items():
   assert Path(name).name==name
   assert hashlib.sha256((p.parent/name).read_bytes()).hexdigest()==h, 'Artifact hash mismatch'
   checked+=1
secrets=[]
if Path('.env.local').exists():
 for line in Path('.env.local').read_text().splitlines():
  if line.startswith('OPENAI_API_KEY='):
   value=line.split('=',1)[1].strip().strip('"').strip("'")
   if value:secrets.append(value.encode())
Path('artifacts').mkdir(exist_ok=True)
manifest={}
with zipfile.ZipFile('artifacts/hindiprag-exploratory.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(files):
  assert '.env' not in p.name and not p.is_symlink()
  content=p.read_bytes()
  assert not any(secret in content for secret in secrets), 'Credential found; packaging aborted.'
  z.writestr(str(p),content)
  manifest[str(p)]=hashlib.sha256(content).hexdigest()
 z.writestr('ARTIFACT_INDEX.json',json.dumps(manifest,indent=2))
p=Path('artifacts/hindiprag-exploratory.zip')
Path('artifacts/hindiprag-exploratory.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n')
with zipfile.ZipFile(p) as z:assert z.testzip() is None
print(f'Packaged {len(files)} files; verified {checked} manifest entries; archive {p.stat().st_size/1024/1024:.1f} MiB. No credentials/model weights included.')
