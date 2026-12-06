"""
The check_plan MCP tool, called through a real MCP client session (in-process transport):
it must return which resource addresses are missing landlord_account_id, not just an exit code.
"""
from pathlib import Path

import anyio
from mcp import Client

from mcp_server.server import build_server

REPO_ROOT = Path(__file__).resolve().parent.parent


def call_check_plan(plan_root: Path, path: str):
    async def go():
        async with Client(build_server(plan_root)) as client:
            return await client.call_tool("check_plan", {"path": path})

    return anyio.run(go)


def test_check_plan_tool_returns_missing_addresses():
    result = call_check_plan(REPO_ROOT, "fixtures/plan.json")

    assert not result.is_error
    data = result.structured_content
    assert data["passed"] is False
    assert data["checked_resources"] == 7
    assert [m["address"] for m in data["missing_tag"]] == [
        "aws_lambda_function.mls_feed_sync",
        "aws_s3_bucket.listing_media",
        "aws_s3_bucket.scratch",
    ]
    assert all("landlord_account_id" in m["reason"] for m in data["missing_tag"])


def test_check_plan_tool_refuses_paths_outside_its_root(tmp_path):
    # The path argument comes from the model: it must not be able to read outside the root.
    root = tmp_path / "plans"
    root.mkdir()
    (tmp_path / "outside.json").write_text('{"resource_changes": []}')
    (root / "link.json").symlink_to(tmp_path / "outside.json")

    for path in ["../outside.json", str(tmp_path / "outside.json"), "link.json"]:
        result = call_check_plan(root, path)
        assert result.is_error, path
        assert "outside" in result.content[0].text
