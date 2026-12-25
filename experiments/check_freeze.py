"""Recompute the freeze hash. The audit record ('verify') was attached after freezing and is excluded."""
import json,hashlib
F=json.load(open("results/frozen.json")); s=F.pop("sha256"); F.pop("frozen_at")
for c in [F["champion"],F["simplified"],*F["all"]]: c.pop("verify",None)
ok=hashlib.sha256(json.dumps(F,sort_keys=True).encode()).hexdigest()==s; print("freeze hash verified:",ok); assert ok
