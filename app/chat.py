import asyncio
import json
import os
from dotenv import load_dotenv
from openai import OpenAI

from app.mcp_manager import MCPManager
from app.guardrails import input_guardrail

load_dotenv()

MAX_TURNS = int(os.getenv("MAX_TURNS", "8"))
MAX_TOOL_CHARS = int(os.getenv("MAX_TOOL_CHARS", "1200"))
MAX_TOOL_ITERS = int(os.getenv("MAX_TOOL_ITERS", "6"))

OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:8000/v1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "EMPTY")

OPENWEATHER_MCP_URL = os.getenv("OPENWEATHER_MCP_URL", "http://localhost:8001/mcp")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
TAVILY_MCP_URL = f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}" if TAVILY_API_KEY else ""

MODEL = os.getenv("MODEL", "").strip()  
SYSTEM_PROMPT_PATH = os.getenv("SYSTEM_PROMPT_PATH", "app/system_prompt.txt")

SYSTEM_PROMPT = open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8").read()


def trim_messages(messages: list[dict], max_tail: int = MAX_TURNS) -> list[dict]:
    if not messages:
        return messages
    if messages[0].get("role") != "system":
        return messages[-max_tail:]
    if len(messages) <= 1 + max_tail:
        return messages
    return [messages[0]] + messages[-max_tail:]


def shorten_tool_content(text: str, limit: int = MAX_TOOL_CHARS) -> str:
    if text is None:
        return ""
    text = str(text)
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n...[truncated, {len(text)-limit} chars]..."


async def run_chat():
    client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

    servers = {"openweather": OPENWEATHER_MCP_URL}
    if TAVILY_MCP_URL:
        servers["tavily"] = TAVILY_MCP_URL

    async with MCPManager(servers) as mcp:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        print("Trip Planner ready. Type 'exit' to quit.\n")

        while True:
            user = input("You> ").strip()
            if user.lower() in {"exit", "quit"}:
                break

            ok, reason = input_guardrail(user)
            if not ok:
                print("Assistant>", reason)
                continue

            messages.append({"role": "user", "content": user})
            messages = trim_messages(messages)

            for _ in range(MAX_TOOL_ITERS):
                try:
                    resp = client.chat.completions.create(
                        model=MODEL,            
                        messages=messages,
                        tools=mcp.tools,
                        tool_choice="auto",
                        max_completion_tokens=256,
                        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
                    ).choices[0].message
                except Exception as e:
                    msg = str(e)

                    if "maximum context length" in msg or "input_tokens" in msg or "context length" in msg:
                        print("Assistant> ERROR: Prompt too long (context limit). Trimming history more aggressively.")
                        messages = trim_messages(messages, max_tail=4)
                        print("Assistant> Please re-ask in a shorter way (or start a new session).")
                        break

                    print("Assistant> ERROR calling model:", msg)
                    break

                if not getattr(resp, "tool_calls", None):
                    messages.append({"role": "assistant", "content": resp.content or ""})
                    messages = trim_messages(messages)
                    print("Assistant>", resp.content)
                    break

                messages.append(resp)
                messages = trim_messages(messages)

                for tc in resp.tool_calls:
                    name = tc.function.name
                    args = json.loads(tc.function.arguments or "{}")

                    tool_out = await mcp.call_tool(name, args)

                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "name": name,
                            "content": shorten_tool_content(tool_out),
                        }
                    )
                    messages = trim_messages(messages)
            else:
                print("Assistant> ERROR: too many tool iterations. Try rephrasing.")


if __name__ == "__main__":
    asyncio.run(run_chat())