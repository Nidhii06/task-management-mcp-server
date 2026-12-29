import argparse
import asyncio
import json
import os
from uuid import uuid4

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_model_call
from langchain.mcp import MCPAdapter
from langchain.messages import HumanMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_TEMPERATURE = float(os.getenv("GROQ_TEMPERATURE", "0"))
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")
SYSTEM_PROMPT = "You are a helpful task management assistant."


@wrap_model_call
async def normalize_tool_messages(request, handler):
    """Ensure ToolMessage content is a plain string, which Groq requires."""
    messages = []
    for message in request.messages:
        if isinstance(message, ToolMessage) and not isinstance(message.content, str):
            text_parts = [
                block["text"]
                for block in message.content
                if isinstance(block, dict)
                and block.get("type") == "text"
                and "text" in block
            ]
            if text_parts:
                content = "\n".join(text_parts)
            elif (
                isinstance(message.artifact, dict)
                and "structured_content" in message.artifact
            ):
                content = json.dumps(message.artifact["structured_content"])
            else:
                content = json.dumps(message.content)
            message = message.model_copy(update={"content": content})
        messages.append(message)
    return await handler(request.override(messages=messages))


async def run_client(prompt: str | None = None) -> None:
    """Connect to the MCP server and run either a one-shot prompt or interactive CLI."""
    async with MCPAdapter(MCP_SERVER_URL) as mcp_adapter:
        tools = await mcp_adapter.list_tools()

        agent = create_agent(
            model=ChatGroq(model=GROQ_MODEL, temperature=GROQ_TEMPERATURE),
            tools=tools,
            system_prompt=SYSTEM_PROMPT,
            middleware=[normalize_tool_messages],
            checkpointer=InMemorySaver(),
        )
        config = {"configurable": {"thread_id": str(uuid4())}}

        if prompt is not None:
            for tool in tools:
                print(f"Tool: {tool.name} - {tool.description}")

            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=prompt)]},
                config=config,
            )

            for message in result["messages"]:
                for tool_call in getattr(message, "tool_calls", []):
                    print("Tool called:", tool_call["name"])
                    print("Arguments:", tool_call["args"])

            print(result["messages"][-1].text)
            return

        while True:
            human_question = input("You (or type 'q' to exit):\n").strip()
            if human_question.lower() == "q":
                break
            if not human_question:
                continue

            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=human_question)]},
                config=config,
            )
            print(result["messages"][-1].text)


def main() -> None:
    """Parse CLI arguments and start the LangChain MCP client."""
    parser = argparse.ArgumentParser(
        description="Interactive or one-shot LangChain + Groq client for the Task Management MCP server."
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default=None,
        help="Run a single prompt and print tool calls instead of starting interactive mode.",
    )
    args = parser.parse_args()
    asyncio.run(run_client(prompt=args.prompt))


if __name__ == "__main__":
    main()
