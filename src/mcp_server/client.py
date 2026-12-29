import asyncio
import json
from uuid import uuid4

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_model_call
from langchain.mcp import MCPAdapter
from langchain.messages import HumanMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

GROQ_MODEL = "openai/gpt-oss-20b"
mcp_adapter = MCPAdapter("http://127.0.0.1:8000/mcp")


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

async def main():

    async with mcp_adapter:
        tools = await mcp_adapter.list_tools()

        for tool in tools:
            print(f"tool's name: {tool.name} tool's description: {tool.description}")

        agent = create_agent(
            model=ChatGroq(model=GROQ_MODEL, temperature=0),
            tools=tools,
            system_prompt="you are a helpful task management assistant",
            middleware=[normalize_tool_messages],
        )

        result = await agent.ainvoke({"messages" : [HumanMessage(content="Find the task titled 'Prepare MCP Demo Slides' in my database and change its status to 'in_progress'. " \
        "Then retrieve the tasks again to verify the change. Do not create any new tasks.")]})

        # tool inspection
        
        for message in result["messages"]:
            for tool_call in getattr(message, "tool_calls", []):
                print("Tool called:", tool_call["name"])
                print("Arguments:", tool_call["args"])

        print(result["messages"][-1].content)

async def main2():

    async with mcp_adapter:
        tools = await mcp_adapter.list_tools()

        agent = create_agent(
            model=ChatGroq(model=GROQ_MODEL, temperature=0),
            tools=tools,
            system_prompt="you are a helpful task management assistant",
            middleware=[normalize_tool_messages],
            checkpointer=InMemorySaver(),
        )

        config = {"configurable": {"thread_id": str(uuid4())}}
        human_question = "can you please help me"

        while human_question != "q":

            result = await agent.ainvoke({"messages" : [HumanMessage(content=human_question)]},config=config)

            print(result["messages"][-1].text)

            human_question = input("please ask your question or type q to exit:\n")



if __name__ == "__main__":
    asyncio.run(main2())
        