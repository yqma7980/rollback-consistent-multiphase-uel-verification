from __future__ import print_function
import json
import math
import sys
from odbAccess import openOdb

odb = openOdb(path=sys.argv[1], readOnly=True)
out = {"source": sys.argv[1], "steps": [], "fields": []}
offset = 0.0
try:
    for name in odb.steps.keys():
        step = odb.steps[name]
        out["steps"].append({"name": name, "timePeriod": step.timePeriod, "previous_time": offset})
        for frame in step.frames:
            for fieldname in ("U", "RF"):
                if fieldname not in frame.fieldOutputs:
                    continue
                field = frame.fieldOutputs[fieldname]
                values = []
                for value in field.values:
                    precision = str(value.precision)
                    data = value.dataDouble if precision == "DOUBLE_PRECISION" else value.data
                    vals = [float(x) for x in data]
                    if not all(math.isfinite(x) for x in vals):
                        raise ValueError("Non-finite ODB field")
                    values.append({"node": value.nodeLabel, "instance": value.instance.name,
                                   "precision": precision, "data": vals})
                out["fields"].append({"step": name, "increment": frame.incrementNumber,
                                      "step_time": frame.frameValue, "total_time": offset + frame.frameValue,
                                      "field": fieldname, "components": list(field.componentLabels),
                                      "values": values})
        offset += step.timePeriod
finally:
    odb.close()
with open(sys.argv[2], "w") as f:
    json.dump(out, f, indent=2)
print("ODB_READONLY_EXTRACT_COMPLETE", len(out["fields"]))
