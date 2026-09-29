"""Two information-matched rule implementations; not external validation."""
import math

WINDOW = (1e-3, 3e-4, 1e-4, 3e-5, 1e-5)

def metric(a, b):
    na = math.sqrt(sum(x*x for x in a)); nb = math.sqrt(sum(x*x for x in b))
    err = math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
    cosine = sum(x*y for x,y in zip(a,b))/(na*nb) if na*nb else (1.0 if na==nb==0 else 0.0)
    ok = (na<=1e-10 and nb<=1e-10) or (err/max(na,nb,1e-300)<=1e-5 and cosine>=.99999)
    return {"relative_l2": err/max(na,nb,1e-300), "cosine": cosine, "pass": ok}

def numerical_status(record, key):
    statuses = []
    for channel in record["channels"]:
        by_h = {round(v["h"],12): metric(v[key],v["kv"])["pass"] for v in channel["levels"]}
        checks = [by_h[round(h,12)] for h in WINDOW]
        statuses.append(any(all(checks[i:i+3]) for i in range(3)))
    return "CONSISTENT_IN_TESTED_DIRECTIONS" if all(statuses) else "MISMATCH_OR_UNRESOLVED"

def conventional(record):
    meta = record["metadata"]
    if any(meta.get(k) is None for k in ("source", "state_plus", "state_minus", "state_base")):
        return {"admission": "INSUFFICIENT_PROVENANCE", "raw_derivative": "NOT_ADMISSIBLE", "matched_derivative": "NOT_ADMISSIBLE"}
    if not meta["smooth_interior"] or not meta["replay_exact"]:
        return {"admission": "BRANCH_OR_REPLAY_UNRESOLVED", "raw_derivative": "NOT_ADMISSIBLE", "matched_derivative": "NOT_ADMISSIBLE"}
    matrix_ok = meta["supplied_object"]==meta["requested_object"] or meta["declared_correction_applied"]
    same_state = meta["state_plus"]==meta["state_minus"]==meta["state_base"]
    if not matrix_ok:
        return {"admission": "MATRIX_OBJECT_MISMATCH", "raw_derivative": "NOT_ADMISSIBLE", "matched_derivative": "NOT_ADMISSIBLE"}
    return {"admission": "ADMITTED" if same_state else "CONTEXT_MISMATCH_REEVALUATE",
            "raw_derivative": numerical_status(record,"raw") if same_state else "NOT_ADMISSIBLE",
            "matched_derivative": numerical_status(record,"matched")}

def structured(record):
    m = record["metadata"]
    requirements = [m.get(k) is not None for k in ["source","state_plus","state_minus","state_base"]]
    if not all(requirements):
        status = "INSUFFICIENT_PROVENANCE"
    elif not all([m["smooth_interior"],m["replay_exact"]]):
        status = "BRANCH_OR_REPLAY_UNRESOLVED"
    elif m["supplied_object"] != m["requested_object"] and not m["declared_correction_applied"]:
        status = "MATRIX_OBJECT_MISMATCH"
    elif len({m["state_plus"],m["state_minus"],m["state_base"]})!=1:
        status = "CONTEXT_MISMATCH_REEVALUATE"
    else:
        status = "ADMITTED"
    result = {"admission": status, "raw_derivative": "NOT_ADMISSIBLE", "matched_derivative": "NOT_ADMISSIBLE"}
    if status in ("ADMITTED","CONTEXT_MISMATCH_REEVALUATE"):
        result["matched_derivative"] = numerical_status(record,"matched")
        if status == "ADMITTED":
            result["raw_derivative"] = numerical_status(record,"raw")
    return result
