#!/usr/bin/env python3
"""Throwaway DRAFT for upgrade tests: copies the published listing's live config with the
image tags swapped to NEW, fresh template/service/volume UUIDs, upserts into Auromations,
deploys the draft into My Projects (no projectId). Never deploys the published id.

Env: OLD, NEW (tag strings), EXTRA_VARS_FILE (JSON {service: {VAR: value}} scratch-only values).
Prints draft template id and scratch project id.
"""
import json, os, pathlib, sys, time, uuid
sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402

AUROMATIONS = "fc4796db-2c6c-4354-a564-d4a1d900af53"
MY_PROJECTS = "d10da65a-297f-4ba4-8cef-2fa9bb45fdef"
SRC = "e8802f8e-65e7-4308-b164-d136e341bb92"
OLD = os.environ.get("OLD", "autogpt-platform-beta-v0.12.3")
NEW = os.environ.get("NEW", "autogpt-platform-beta-v0.12.4")
extra = json.loads(pathlib.Path(os.environ["EXTRA_VARS_FILE"]).read_text()) if os.environ.get("EXTRA_VARS_FILE") else {}

cfg = rw.gql("query($id: String!){ template(id:$id){ serializedConfig } }", {"id": SRC})["template"]["serializedConfig"]
services = {}
for sid, svc in cfg["services"].items():
    svc = json.loads(json.dumps(svc))
    new = str(uuid.uuid4())
    if svc.get("volumeMounts"):
        svc["volumeMounts"] = {str(uuid.uuid4()): list(svc["volumeMounts"].values())[0]}
    img = svc["source"]["image"]
    if OLD in img:
        svc["source"]["image"] = img.replace(OLD, NEW)
    for k, v in extra.get(svc["name"], {}).items():
        svc["variables"].setdefault(k, {"isOptional": True})["defaultValue"] = v
    services[new] = svc
cfg = {"buckets": cfg.get("buckets", {}), "services": services}
print("images", {s["name"]: s["source"]["image"] for s in services.values()})
tid = str(uuid.uuid4())
name = "zz-autogpt-bump-draft-" + time.strftime("%m%d%H%M")
saved = rw.gql("mutation($id: String!, $input: TemplateUpsertConfigInput!){ templateUpsertConfig(id:$id, input:$input){ id code } }",
               {"id": tid, "input": {"name": name, "workspaceId": AUROMATIONS, "serializedConfig": cfg, "canvasConfig": {}}},
               internal=True)["templateUpsertConfig"]
print("draft template", saved)
res = rw.gql("mutation($input: TemplateDeployV2Input!){ templateDeployV2(input:$input){ projectId workflowId } }",
             {"input": {"templateId": tid, "workspaceId": MY_PROJECTS, "serializedConfig": cfg}})["templateDeployV2"]
print("scratch project", res["projectId"])
