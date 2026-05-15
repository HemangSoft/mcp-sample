"""
LangChain MCP client: connects to the MCP server over Streamable HTTP.

Prerequisites:
  - MCP server running (e.g. `node mcp-server/server-port.js`)
  - MCP_SERVER_URL set in mcp-client/.env (base URL; /mcp is appended if needed)
  - Python deps: pip install -r requirements.txt
  - OPENROUTER_API_KEY set in environment

Run from anywhere:
  python client.py
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv


_CLIENT_DIR = Path(__file__).resolve().parent

# Load variables from mcp-client/.env if present.
load_dotenv(_CLIENT_DIR / ".env")


def _mcp_endpoint_url(base_url: str) -> str:
    """Resolve the Streamable HTTP MCP endpoint from a base or full URL."""
    url = base_url.rstrip("/")
    if url.endswith("/mcp"):
        return url
    return f"{url}/mcp"


def _mcp_config() -> dict:
    """Connection spec for MultiServerMCPClient (Streamable HTTP)."""
    base_url = os.environ.get("MCP_SERVER_URL", "").strip()
    if not base_url:
        raise EnvironmentError(
            "MCP_SERVER_URL is not set. "
            "Create mcp-client/.env from .env.example and set MCP_SERVER_URL "
            "(e.g. http://localhost:5000)."
        )
    return {
        "transport": "http",
        "url": _mcp_endpoint_url(base_url),
    }


def _build_model() -> ChatOpenAI:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "OPENROUTER_API_KEY is not set. "
            "Create mcp-client/.env from .env.example and set OPENROUTER_API_KEY."
        )

    return ChatOpenAI(
        model=os.environ.get("OPENROUTER_MODEL", "z-ai/glm-4.5-air:free"),
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
    )


async def run_chat_loop() -> None:
    mcp_cfg = _mcp_config()
    print(f"Connecting to MCP server at {mcp_cfg['url']}")
    client = MultiServerMCPClient({"mcp-py": mcp_cfg})
    tools = await client.get_tools()
    model = _build_model()
    agent = create_agent(model=model, tools=tools)

    history: list[dict[str, str]] = []
    print("MCP Chat is ready. Type 'exit' to quit.")
    print("Ask anything; the agent will use MCP tools when needed.")
    print("Extra commands: /, /resource <uri>")

    async def _list_resources() -> list[Any]:
        if not hasattr(client, "get_resources"):
            return []
        try:
            resources = await client.get_resources()  # type: ignore[attr-defined]
            return resources or []
        except Exception as exc:
            print(f"Failed to list resources: {exc}")
            return []

    async def _read_resource(uri: str) -> str:
        if hasattr(client, "get_resources"):
            try:
                blobs = await client.get_resources(uris=uri)  # type: ignore[attr-defined]
                if not blobs:
                    return f"No resource found for URI: {uri}"

                lines: list[str] = []
                for i, blob in enumerate(blobs, start=1):
                    source = getattr(blob, "source", None)
                    mime_type = getattr(blob, "mimetype", None)
                    text = getattr(blob, "as_string", None)
                    if callable(text):
                        text_value = text()
                    else:
                        text_value = str(blob)
                    lines.append(f"[#{i}] source={source} mime={mime_type}")
                    lines.append(text_value)
                return "\n\n".join(lines)
            except Exception as exc:
                return f"Failed to read resource via get_resources: {exc}"
        return "This langchain-mcp-adapters version does not expose get_resources()."

    while True:
        user_text = input("\nYou: ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"exit", "quit"}:
            print("Bye.")
            break
        if user_text.lower() == "/resources":
            resources = await _list_resources()
            if not resources:
                print("No resources found (or MCP client does not support listing).")
                continue

            print("Resources:")
            for res in resources:
                # Some adapter versions return Blob objects directly.
                source = getattr(res, "source", None) or "unknown-source"
                mime = getattr(res, "mimetype", None) or "unknown-mime"
                preview = ""
                as_string = getattr(res, "as_string", None)
                if callable(as_string):
                    preview = as_string()[:120].replace("\n", " ")
                print(f"  - {source} | {mime} | {preview}")
            continue
        if user_text.lower().startswith("/resource "):
            uri = user_text[len("/resource ") :].strip()
            if not uri:
                print("Usage: /resource <uri>")
                continue
            content = await _read_resource(uri)
            print("Resource content:")
            print(content)
            continue

        history.append({"role": "user", "content": user_text})
        response = await agent.ainvoke({"messages": history})
        assistant_text = response["messages"][-1].content
        print(f"Assistant: {assistant_text}")
        history.append({"role": "assistant", "content": str(assistant_text)})


def main() -> None:
    asyncio.run(run_chat_loop())


if __name__ == "__main__":
    main()
