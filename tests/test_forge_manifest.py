from __future__ import annotations

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "forge-app" / "manifest.yml"
INDEX_JS_PATH = ROOT / "forge-app" / "src" / "index.js"


def test_forge_manifest_schema_and_modules():
    assert MANIFEST_PATH.exists(), "forge-app/manifest.yml must exist"
    manifest = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert manifest["app"]["runtime"]["name"] == "nodejs22.x"
    assert manifest["app"]["id"].startswith("ari:cloud:ecosystem::app/")

    modules = manifest["modules"]
    assert len(modules.get("jira:issuePanel", [])) >= 1
    assert len(modules.get("jira:dashboardGadget", [])) >= 1
    assert len(modules.get("rovo:agent", [])) >= 1

    rovo_agent = modules["rovo:agent"][0]
    declared_actions = {a["key"]: a for a in modules.get("action", [])}
    declared_functions = {f["key"]: f for f in modules.get("function", [])}

    # Every action referenced by the Rovo agent must exist and point to a valid function
    for action_key in rovo_agent["actions"]:
        assert action_key in declared_actions, f"Missing action module: {action_key}"
        fn_key = declared_actions[action_key]["function"]
        assert fn_key in declared_functions, f"Missing function module: {fn_key}"
        assert declared_actions[action_key]["actionVerb"] in {"GET", "CREATE", "UPDATE", "DELETE"}

    # Every function handler in index.js must be exported in forge-app/src/index.js
    index_src = INDEX_JS_PATH.read_text(encoding="utf-8")
    for fn in declared_functions.values():
        module_name, export_name = fn["handler"].split(".")
        assert module_name == "index"
        assert f"exports.{export_name}" in index_src, f"Missing export {export_name} in index.js"

    # Required scopes and Atlassian MCP external fetch permission
    scopes = set(manifest["permissions"]["scopes"])
    assert {"read:jira-work", "read:confluence-content.all", "write:confluence-content"}.issubset(scopes)
    assert "https://mcp.atlassian.com" in manifest["permissions"]["external"]["fetch"]["backend"]

    # Every declared resource file must exist on disk
    for resource in manifest.get("resources", []):
        res_path = ROOT / "forge-app" / resource["path"]
        assert res_path.exists(), f"Missing Forge resource file: {res_path}"
