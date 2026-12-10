"""The server as a client sees it, through a real stdio connection."""

import json
import os
import sys

import anyio
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters
from PySide6.QtGui import QImage

from chareditor.api import EditorApi
from chareditor.mcp_server.server import INSTRUCTIONS, build_server

pytestmark = pytest.mark.filterwarnings("ignore::ResourceWarning")


def _text(result) -> dict:
    assert result.is_error is not True, result
    return json.loads(result.content[0].text)


def _parameters() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "chareditor.mcp_server.server"],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )


def _with_client(body) -> None:
    async def run() -> None:
        async with Client(_parameters()) as client:
            await body(client)

    anyio.run(run)


def test_tools_have_schemas_and_descriptions():
    server = build_server(EditorApi())
    tools = {t.name: t for t in anyio.run(server.list_tools)}
    assert set(tools) == {*EditorApi.tool_names(), "connect_to_app", "disconnect_from_app"}
    rect = tools["create_rect"]
    assert "round the corners" in rect.description
    schema = rect.input_schema
    assert set(schema["required"]) == {"x", "y", "width", "height"}
    assert schema["properties"]["width"]["type"] == "number"
    assert "fill" in json.dumps(schema["$defs"]["StyleSpec"])
    assert "rotation" in json.dumps(tools["key_bones"].input_schema)
    assert "tool" in json.dumps(tools["batch"].input_schema)
    assert "self" not in rect.input_schema["properties"]
    assert "page coordinates" in INSTRUCTIONS


def test_a_session_over_stdio(tmp_path):
    saved = tmp_path / "hero.chrproj"

    async def body(client: Client) -> None:
        listed = await client.list_tools()
        assert len(listed.tools) == len(EditorApi.tool_names()) + 2

        created = _text(
            await client.call_tool(
                "create_rect",
                {"x": 10, "y": 20, "width": 30, "height": 40, "name": "box",
                 "style": {"fill": "#ff0000", "stroke": "none"}},
            )
        )  # fmt: skip
        assert created["name"] == "box"

        batch = _text(
            await client.call_tool(
                "batch",
                {"calls": [
                    {"tool": "create_skeleton", "args": {"name": "Hero"}},
                    {"tool": "add_bone",
                     "args": {"name": "root", "start": [10, 20], "end": [40, 20]}},
                    {"tool": "bind", "args": {"refs": ["box"], "bone": "root"}},
                ]},
            )
        )  # fmt: skip
        assert len(batch["results"]) == 3

        summary = _text(await client.call_tool("get_summary", {}))
        assert summary["nodes"][0]["children"][0]["bone"] == "root"

        preview = await client.call_tool("render_preview", {"max_size": 64})
        assert preview.content[0].type == "image"
        assert preview.content[0].mime_type == "image/png"

        failure = await client.call_tool("delete", {"refs": ["ghost"]})
        assert failure.is_error
        assert "ghost" in failure.content[0].text

        invalid = await client.call_tool("create_rect", {"x": "left"})
        assert invalid.is_error

        _text(await client.call_tool("save_project", {"path": str(saved)}))

    _with_client(body)
    assert saved.is_file()
    reopened = EditorApi()
    reopened.open_project(str(saved))
    assert reopened.get_node("box")["bone"] == "root"


def test_preview_image_decodes():
    async def body(client: Client) -> None:
        import base64

        await client.call_tool(
            "create_rect",
            {"x": 0, "y": 0, "width": 512, "height": 512,
             "style": {"fill": "#00ff00", "stroke": "none"}},
        )  # fmt: skip
        result = await client.call_tool("render_preview", {"max_size": 32})
        image = QImage()
        assert image.loadFromData(base64.b64decode(result.content[0].data), "PNG")
        assert image.pixelColor(16, 16).green() == 255

    _with_client(body)


def test_handlers_run_on_the_thread_that_made_the_session(monkeypatch):
    """Sync tools would run on worker threads, where Qt and the Session must not go."""
    import threading

    api = EditorApi()
    seen = []
    original = api.get_summary

    def spy(detail: str = "full") -> dict:
        seen.append(threading.current_thread())
        return original(detail)

    spy.__doc__ = original.__doc__
    monkeypatch.setattr(api, "get_summary", spy)
    server = build_server(api)

    async def run() -> None:
        async with Client(server) as client:
            await client.call_tool("get_summary", {})

    anyio.run(run)
    assert seen == [threading.current_thread()]
