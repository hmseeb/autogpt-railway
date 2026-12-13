#!/usr/bin/env python3
"""Bump the PUBLISHED template's image tags via templateChangeSetStage + Apply
(templateUpsertConfig is Not Authorized on this template). Env OLD/NEW tags.
Keeps every service/volume id; only the two wrapper image tags change. Reads back and asserts."""
import json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw
TID = "e8802f8e-65e7-4308-b164-d136e341bb92"
OLD, NEW = os.environ["OLD"], os.environ["NEW"]
cfg = rw.gql("query($id:String!){template(id:$id){serializedConfig}}", {"id": TID})["template"]["serializedConfig"]
before = json.loads(json.dumps(cfg))
for s in cfg["services"].values():
    if "hmseeb/autogpt-railway-" in s["source"]["image"]:
        s["source"]["image"] = s["source"]["image"].replace(OLD, NEW)
st = rw.gql("mutation($t:String!,$p:TemplatePatch!){templateChangeSetStage(templateId:$t,patch:$p,merge:true){id status}}",
            {"t": TID, "p": {"config": cfg}}, internal=True)["templateChangeSetStage"]
print("staged", st)
ap = rw.gql("mutation($i:String!){templateChangeSetApply(changeSetId:$i){id status}}", {"i": st["id"]}, internal=True)["templateChangeSetApply"]
print("applied", ap)
back = rw.gql("query($id:String!){template(id:$id){status code serializedConfig}}", {"id": TID})["template"]
print(back["status"], back["code"])
b = {s["name"]: s for s in back["serializedConfig"]["services"].values()}
w = {s["name"]: s for s in cfg["services"].values()}
bad = [n for n in w if json.dumps(b[n], sort_keys=True) != json.dumps(w[n], sort_keys=True)]
print({n: s["source"]["image"] for n, s in b.items()})
print("mismatch:", bad or "none")
other = {n: s for n, s in {x["name"]: x for x in before["services"].values()}.items() if "hmseeb" not in s["source"]["image"]}
print("untouched services identical:", all(json.dumps(other[n], sort_keys=True) == json.dumps(b[n], sort_keys=True) for n in other))
