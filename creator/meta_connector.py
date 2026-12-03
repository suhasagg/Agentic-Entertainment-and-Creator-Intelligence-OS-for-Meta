"""Meta AI / Muse connector candidate: MCP Streamable HTTP with external OAuth.
No public registration or Meta acceptance is implied. Read-only tools plus a draft-only brief.
"""
import os,json,re
from urllib.parse import urlsplit
import httpx
from pydantic import AnyHttpUrl
from mcp.server.fastmcp import FastMCP
from mcp.server.auth.provider import AccessToken,TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.types import ToolAnnotations

SCOPE="creator.read"
def https(name):
    value=os.environ[name];u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.fragment:raise ValueError(name+" must be HTTPS")
    return value
class Verifier(TokenVerifier):
    async def verify_token(self,token:str):
        try:
            issuer=https("CONNECTOR_ISSUER");resource=https("CONNECTOR_RESOURCE_URL")
            async with httpx.AsyncClient(timeout=10,follow_redirects=False) as c:
                r=await c.post(https("CONNECTOR_INTROSPECTION_URL"),data={"token":token},
                    auth=(os.environ["CONNECTOR_CLIENT_ID"],os.environ["CONNECTOR_CLIENT_SECRET"]))
                r.raise_for_status();data=r.json()
            aud=data.get("aud",[]);aud=[aud] if isinstance(aud,str) else aud
            scopes=data.get("scope","").split()
            import time
            if data.get("active") is not True or data.get("iss")!=issuer or resource not in aud or SCOPE not in scopes or int(data.get("exp",0))<=time.time():return None
            # Explicit issuer-subject mapping to existing workspace users; no auto-provisioning.
            user=json.loads(os.getenv("CONNECTOR_SUBJECTS","{}")).get(data.get("sub"))
            keys=json.loads(os.getenv("CREATOR_KEYS","{}"))
            if not user or user not in keys:return None
            return AccessToken(token=token,client_id=user,scopes=scopes,expires_at=int(data["exp"]),resource=resource)
        except (ValueError,KeyError,TypeError,httpx.HTTPError,AttributeError):return None
def build():
    server=FastMCP("Creator Intelligence for Meta AI",host=os.getenv("CONNECTOR_HOST","127.0.0.1"),
        port=int(os.getenv("CONNECTOR_PORT","8001")),stateless_http=True,json_response=True,
        token_verifier=Verifier(),auth=AuthSettings(issuer_url=AnyHttpUrl(https("CONNECTOR_ISSUER")),
        resource_server_url=AnyHttpUrl(https("CONNECTOR_RESOURCE_URL")),required_scopes=[SCOPE]))
    async def read(path):
        access=get_access_token()
        if not access or SCOPE not in access.scopes:raise ValueError("Authorization required")
        key=json.loads(os.environ["CREATOR_KEYS"]).get(access.client_id)
        if not key:raise ValueError("Unlinked workspace")
        base=os.getenv("CONNECTOR_API_BASE","http://127.0.0.1:8000")
        async with httpx.AsyncClient(timeout=20,follow_redirects=False) as c:
            response=await c.get(base.rstrip("/")+"/api"+path,headers={"Authorization":"Bearer "+key})
            if response.is_error:raise ValueError("Workspace request unavailable")
            return response.json()
    def pid(value):
        if not re.fullmatch(r"[0-9a-f]{32}",value):raise ValueError("Invalid project id")
        return value
    ro=ToolAnnotations(readOnlyHint=True,destructiveHint=False,openWorldHint=False)
    @server.tool(annotations=ro)
    async def list_projects():
        """List linked account's accessible projects without returning private media."""
        rows=await read("/projects")
        return [{"id":r["id"],"title":r["brief"]["title"],"experience":r["brief"]["experience"],"revision":r["revision"],"approved":r["approved"]} for r in rows[:50]]
    @server.tool(annotations=ro)
    async def get_production_status(project_id:str):
        """Return scene count and approval status, not personal media or raw memory."""
        p=await read("/projects/"+pid(project_id))
        return {"title":p["brief"]["title"],"revision":p["revision"],"scenes":len(p["result"]["plan"]["scenes"]),"render_ready":p["render_ready"],"approved":p["approved"]}
    @server.tool(annotations=ro)
    async def get_creator_intelligence(project_id:str):
        """Read aggregate metrics and suggestions for an accessible project."""
        return await read("/projects/"+pid(project_id)+"/intelligence")
    @server.tool(annotations=ro)
    async def get_production_jobs(project_id:str):
        """Read owner-authorized job progress with external IDs removed."""
        return [{k:r[k] for k in ("kind","scene","revision","state","artifact_ready")} for r in (await read("/projects/"+pid(project_id)+"/jobs"))[:50]]
    @server.tool(annotations=ro)
    async def get_creative_space(project_id:str):
        """Return a compact workspace summary suitable for an assistant dashboard; not a native Muse Space creation API."""
        p=await read("/projects/"+pid(project_id))
        return {"title":p["brief"]["title"],"experience":p["brief"]["experience"],"revision":p["revision"],"scene_count":len(p["result"]["plan"]["scenes"]),"render_ready":p["render_ready"],"approved":p["approved"],"next_step":"Review approved media" if p["approved"] else ("Review current render" if p["render_ready"] else "Render or assemble scenes")}
    @server.tool(annotations=ro)
    def draft_creative_brief(experience:str,title:str,premise:str):
        """Prepare a local draft for user review; never create, spend, publish or attest rights."""
        from .models import Brief
        b=Brief(experience=experience,title=title,premise=premise)
        return {"draft":b.model_dump(mode="json"),"next":"Review in linked Creator OS; personally confirm rights and consent before generating."}
    return server
if __name__=="__main__":build().run(transport="streamable-http")
