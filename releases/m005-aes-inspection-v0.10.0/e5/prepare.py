"""Create derived decks and preserve qualified inputs; no solver execution."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'M005_E4_MECHANISM_AND_J2_20260929'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    for folder in ['src','reference','decks','results']:(ROOT/folder).mkdir(exist_ok=True)
    for rel in ['src/j2core.for','src/umat.for','reference/j2_reference.py','extract_odb.py']:
        if (ROOT/rel).exists(): raise RuntimeError('Refuse overwrite '+rel)
        shutil.copy2(OLD/rel,ROOT/rel)
    q=json.loads((OLD/'results/qualification.json').read_text())
    if not q['pass'] or sha(ROOT/'src/j2core.for')!=q['core_sha256']:raise RuntimeError('Stale qualification')
    shutil.copy2(OLD/'results/qualification.json',ROOT/'results/inherited_kernel_qualification.json')
    nodes='1,0,0,0\n2,1,0,0\n3,0,1,0\n4,1,1,0\n5,0,0,1\n6,1,0,1\n7,0,1,1\n8,1,1,1'
    for arm in ['BUILTIN','A','B','C','D']:
      for path in ([0] if arm=='BUILTIN' else [0,1]):
        name=f'{arm}_P{path}'
        s='*Heading\nE5 constructed J2 force-control; four unknown axial nodal displacements\n*Node\n'+nodes+'\n'
        s+='*Element,type=C3D8,elset=BODY\n1,1,2,4,3,5,6,8,7\n*Nset,nset=ALLN,generate\n1,8,1\n*Nset,nset=LEFT\n1,3,5,7\n*Solid Section,elset=BODY,material=MAT\n,\n*Material,name=MAT\n'
        if arm=='BUILTIN':s+='*Elastic\n210000,0.3\n*Plastic\n250,0\n2250,1\n'
        else:s+=f'*Depvar\n7\n*User Material,constants=3\n{int(arm in ["B","D"])},{int(arm in ["C","D"])},{path}\n'
        s+='*Boundary\nALLN,2,3,0\nLEFT,1,1,0\n'
        for step,force in enumerate([100,900,50],1):
            dt=1 if step==1 or (step==2 and path==1) else .5
            s+=f'*Step,name=LOAD{step},nlgeom=NO,inc=100\n*Static\n{dt},1,1e-6,{dt}\n*Cload,op=NEW\n'
            s+=''.join(f'{node},1,{force/4}\n' for node in [2,4,6,8])
            s+='*Output,field,frequency=1\n*Node Output\nU,RF\n*Element Output\nS,E,'+('PE,PEEQ' if arm=='BUILTIN' else 'SDV')+'\n*End Step\n'
        (ROOT/'decks'/f'{name}.inp').write_text(s,encoding='ascii')
    paths=[ROOT/'PROTOCOL.md',ROOT/'prepare.py',ROOT/'host.py',ROOT/'analyze.py']
    paths+=list((ROOT/'src').glob('*'))+list((ROOT/'reference').glob('*.py'))+list((ROOT/'decks').glob('*.inp'))+[ROOT/'extract_odb.py']
    (ROOT/'inputs_frozen.json').write_text(json.dumps({str(p.relative_to(ROOT)):sha(p) for p in paths},indent=2))
if __name__=='__main__': main()
