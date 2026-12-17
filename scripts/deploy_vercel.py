import hashlib, json, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response
BASE="https://api.vercel.com"; TEAM="team_W6BCMyswGF43NrxzbYuxklla"
PROJECT="bank-marketing-mon"
SRC="/home/hatch/workspace/github-repos/bank-marketing-mon/web/index.html"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused")
def call(method,path,body=None,raw=None,headers=None):
    data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req=urllib.request.Request(BASE+path,data=data,method=method)
    if raw is not None: req.add_header("Content-Type","application/octet-stream")
    elif data is not None: req.add_header("Content-Type","application/json")
    for k,v in (headers or {}).items(): req.add_header(k,v)
    add_surrogate_to_request(req,"custom.vercel",allowed_hosts=["api.vercel.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=300) as r:
            ct=r.headers.get("Content-Type","")
            return read_json_response(r) if "application/json" in ct else r.read()
    except urllib.error.HTTPError as e:
        return {"_http_error":e.code,"_body":e.read().decode(errors="replace")[:500]}
# find or create project
projects=call("GET",f"/v9/projects?teamId={TEAM}&limit=100")
proj=[p for p in projects.get("projects",[]) if p["name"]==PROJECT]
if proj:
    pid=proj[0]["id"]; print("project exists",pid)
else:
    created=call("POST",f"/v11/projects?teamId={TEAM}",{"name":PROJECT,"framework":None})
    pid=created.get("id"); print("project created",pid,created.get("_http_error",""))
data=open(SRC,"rb").read(); sha=hashlib.sha1(data).hexdigest()
up=call("POST",f"/v2/files?teamId={TEAM}",raw=data,headers={"x-vercel-digest":sha,"Content-Length":str(len(data))})
print("upload",up if isinstance(up,dict) and "_http_error" in up else "ok",len(data))
dep=call("POST",f"/v13/deployments?teamId={TEAM}&skipAutoDetectionConfirmation=1",
  {"name":PROJECT,"project":pid,"target":"production",
   "files":[{"file":"index.html","sha":sha,"size":len(data)}]})
print("deployment",dep.get("id") or dep)
did=dep.get("id")
for _ in range(30):
    time.sleep(5)
    lst=call("GET",f"/v6/deployments?projectId={pid}&teamId={TEAM}&limit=1")
    d=lst["deployments"][0]
    print("state",d["readyState"],d["url"])
    if d["readyState"] in ("READY","ERROR","CANCELED"): break
