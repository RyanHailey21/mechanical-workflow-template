"""Opt-in workflow smoke test through MCP; never reads a real design.
Run with an environment containing the MCP Python client:
python scripts/smoke_workflow.py --server-python /path/to/build123d/.venv/python [--freecad]
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

TEMPLATE = Path(__file__).resolve().parents[1]


def cli(root, *args):
    proc=subprocess.run([sys.executable,str(TEMPLATE/"workflow.py"),"--root",str(root),*args],
                        check=True,capture_output=True,text=True,encoding="utf-8")
    return json.loads(proc.stdout)


async def run(args):
    root=Path(tempfile.mkdtemp(prefix="cad-workflow-smoke-"))
    subprocess.run([sys.executable,str(TEMPLATE/"workflow.py"),"init",str(root/"coupon")],
                   check=True,capture_output=True)
    coupon=root/"coupon"
    mechanism=root/"mechanism"
    shutil.copytree(TEMPLATE/"examples/belt-drive",mechanism)
    params=StdioServerParameters(command=args.server_python,
        args=["-c","from build123d_mcp.cli import main; main()"],
        cwd=str(root),env={**os.environ,"PYTHONUTF8":"1"})
    evidence={"workspace":str(root),"operations":[]}
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as client:
            await client.initialize()
            async def call(name,arguments):
                started=time.monotonic()
                response=await client.call_tool(name,arguments)
                assert not response.is_error,response
                value=json.loads(next(c.text for c in response.content if c.type=="text"))
                evidence["operations"].append({"tool":name,"elapsed_s":round(time.monotonic()-started,3),"status":value.get("status"),"results":value.get("results")})
                (root/"smoke-results.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
                return value
            evidence["toolchain"]=await call("toolchain_status",{})
            request=cli(coupon,"build")
            first=await call("build_project",request["arguments"])
            assert first["status"]=="complete" and first["results"][0]["action"]=="built",first
            cached=await call("build_project",request["arguments"])
            assert cached["results"][0]["action"]=="reused",cached
            spec=json.loads((coupon/"project.json").read_text())
            spec["facts"]["width"]["value"]=12
            (coupon/"project.json").write_text(json.dumps(spec),encoding="utf-8")
            changed=await call("build_project",cli(coupon,"build")["arguments"])
            assert changed["results"][0]["action"]=="built",changed
            cli(coupon,"record-check","practical_review","pass","--note","Synthetic workflow smoke test only; not physical validation")
            evidence["package"]=cli(coupon,"package","smoke-test")
            built=await call("build_project",cli(mechanism,"build")["arguments"])
            assert built["status"]=="complete",built
            registry=await call("prepare_assembly",{})
            assert {c["id"]:c["quantity"] for c in registry["bom"]}=={"Pulley":2,"Support":1}
            evidence["registry"]=registry
            if args.freecad:
                received=await call("send_to_freecad",{"assembly_json":"@assembly_spec","filename":str(root/"mechanism.FCStd")})
                evidence["handoff"]=received["handoff"]
                (root/"smoke-results.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
                assert received["handoff"]["status"]=="opened",received["handoff"]
    (root/"smoke-results.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    print(json.dumps(evidence,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--server-python",required=True)
    parser.add_argument("--freecad",action="store_true")
    asyncio.run(asyncio.wait_for(run(parser.parse_args()),timeout=240))

