"""Read native ODB only. Preserve available output precision explicitly."""
import json,sys
from odbAccess import openOdb

odb=openOdb(sys.argv[1],readOnly=True)
rows=[]
for sn,step in odb.steps.items():
    for fr in step.frames:
        item={'step':sn,'time':fr.frameValue,'increment':fr.incrementNumber,'fields':{}}
        keys=['S','E','PE','PEEQ','SDV','U','RF']
        keys += [k for k in fr.fieldOutputs.keys() if k.startswith('SDV') and k!='SDV']
        for key in keys:
            if key not in fr.fieldOutputs: continue
            vals=[]
            for v in fr.fieldOutputs[key].values:
                try: data=v.dataDouble
                except: data=v.data
                try: data=[float(x) for x in data]
                except TypeError: data=float(data)
                vals.append({'element':getattr(v,'elementLabel',None),
                  'node':getattr(v,'nodeLabel',None),'ip':getattr(v,'integrationPoint',None),
                  'precision':str(v.precision),'data':data})
            item['fields'][key]=vals
        rows.append(item)
with open(sys.argv[2],'w') as f: json.dump(rows,f,indent=2)
odb.close()
