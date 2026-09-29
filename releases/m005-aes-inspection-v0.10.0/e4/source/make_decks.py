import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CFG=json.loads((ROOT/'config.json').read_text())


def deck(arm='A',reject=False,builtin=False,heldout=False):
    # Unit cube, or two adjacent cubes. All affine displacement DOFs prescribed.
    nx=2 if heldout else 1
    nodes=[]
    def nid(x,y,z): return 1+x+(nx+1)*y+2*(nx+1)*z
    for z in range(2):
        for y in range(2):
            for x in range(nx+1): nodes.append((nid(x,y,z),x,y,z))
    elems=[]
    for x in range(nx):
        elems.append((x+1,nid(x,0,0),nid(x+1,0,0),nid(x+1,1,0),nid(x,1,0),
                     nid(x,0,1),nid(x+1,0,1),nid(x+1,1,1),nid(x,1,1)))
    t=['*Heading','M005 E4 constructed J2 ownership/tangent study; not a historical defect',
       '*Node']
    t += [','.join(map(str,n)) for n in nodes]
    t += ['*Element,type=C3D8,elset=BODY']+[','.join(map(str,e)) for e in elems]
    t += ['*Nset,nset=ALLN,generate','1,%d,1'%len(nodes),
          '*Solid Section,elset=BODY,material=MAT',',','*Material,name=MAT']
    if builtin:
        t+=['*Elastic','210000,0.3','*Plastic','250,0','2250,1']
    else:
        own=int(arm in 'BD'); tangent=int(arm in 'CD')
        t+=['*Depvar','7','*User Material,constants=3','%d,%d,%d'%(own,tangent,reject)]
    t+=['*Boundary','ALLN,1,3,0']
    strains=CFG['heldout_strains'] if heldout else [[e,0,0,0,0,0] for e in CFG['axial_levels']]
    for k,e in enumerate(strains,1):
        dt=1.0 if (k==1 or (k==2 and reject)) else 0.5
        t+=['*Step,name=LOAD%d,nlgeom=NO,inc=100'%k,'*Static','%g,1,1e-6,%g'%(dt,dt),
            '*Boundary,op=NEW']
        for n,x,y,z in nodes:
            u=[e[0]*x+.5*e[3]*y+.5*e[4]*z,
               .5*e[3]*x+e[1]*y+.5*e[5]*z,
               .5*e[4]*x+.5*e[5]*y+e[2]*z]
            for d,v in enumerate(u,1): t.append('%d,%d,%d,%.17g'%(n,d,d,v))
        t+=['*Output,field,frequency=1','*Node Output','U,RF','*Element Output',
             'S,E,PE,PEEQ' if builtin else 'S,E,SDV','*End Step']
    return '\n'.join(t)+'\n'


if __name__=='__main__':
    out=ROOT/'decks_v2';out.mkdir(exist_ok=False)
    for a in 'ABCD':
        for p in [0,1]: (out/('%s_P%d.inp'%(a,p))).write_text(deck(a,bool(p)),encoding='ascii')
    (out/'BUILTIN.inp').write_text(deck(builtin=True),encoding='ascii')
    (out/'H_BUILTIN.inp').write_text(deck(builtin=True,heldout=True),encoding='ascii')
    for a in ['A','B']:
        for p in [0,1]:
            (out/('H_%s_P%d.inp'%(a,p))).write_text(deck(a,bool(p),heldout=True),encoding='ascii')
    print('Decks created without solving')
