import os
import json
import requests
from openai import OpenAI
from dotenv import load_dotenv
import asyncio
import httpx


from pydantic import AnyUrl

from mcp import ClientSession
from mcp.client.auth import OAuthClientProvider, TokenStorage
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import (
    OAuthClientMetadata,
    OAuthToken,
    OAuthClientInformationFull
)
load_dotenv()
SERPER_API_KEY = os.environ["SERPER_API_KEY"]

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

MODEL = "openrouter/free"

MCP_SERVER_URL = "https://api.alphaxiv.org/mcp/v1"


class FileTokenStorage(TokenStorage):

    def __init__(self):
        self.file = "alphaxiv_token.json"

    async def get_tokens(self):

        if not os.path.exists(self.file):
            return None

        try:

            with open(self.file, "r") as f:
                data = json.load(f)

            if "tokens" not in data:
                return None

            return OAuthToken.model_validate(
                data["tokens"]
            )

        except:
            return None

    async def set_tokens(self, tokens):

        data = {}

        if os.path.exists(self.file):

            with open(self.file, "r") as f:
                data = json.load(f)

        data["tokens"] = tokens.model_dump(
            mode="json"
        )

        with open(self.file, "w") as f:
            json.dump(data, f)

    async def get_client_info(self):

        if not os.path.exists(self.file):
            return None

        try:

            with open(self.file, "r") as f:
                data = json.load(f)

            if "client_info" not in data:
                return None

            return OAuthClientInformationFull.model_validate(
                data["client_info"]
            )

        except:
            return None

    async def set_client_info(
        self,
        client_info
    ):

        data = {}

        if os.path.exists(self.file):

            with open(self.file, "r") as f:
                data = json.load(f)

        data["client_info"] = (
            client_info.model_dump(
                mode="json"
            )
        )

        with open(self.file, "w") as f:
            json.dump(data, f)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web for information. "
                "Use this whenever you need current information "
                "or need to find relevant web pages."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query"
                    }
                },
                "required": ["query"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": (
                "Fetch the contents of a web page given its URL."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL to fetch"
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "discover_papers",
            "description": (
                "Search academic papers using AlphaXiv. "
                "Use this when the user asks about research papers, surveys, "
                "academic work, scientific literature, or recent research."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "Research question"
                    }
                },
                "required": ["question"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_paper_content",
            "description": (
                "Get detailed content and analysis of a paper."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Arxiv paper URL"
                    }
                },
                "required": ["url"]
            }
        }
    }
]

def web_search(query: str):

    url = "https://google.serper.dev/search"

    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "q": query
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload
    )

    
    
    data = response.json()

    results = []

    for item in data.get("organic", [])[:5]:

        results.append(
            {
                "title": item["title"],
                "url": item["link"],
                "snippet": item["snippet"]
            }
        )

    return results
    

def web_fetch(url):
    try:
        

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        response = requests.get(
            url,
            timeout=10
        )

        response.raise_for_status()

        return {
            "url": url,
            "content": response.text[:5000]
        }

    except Exception as e:

        return {
            "error": str(e)
        }

async def discover_papers_mcp(
    question: str
):

    oauth_auth = OAuthClientProvider(

        server_url=MCP_SERVER_URL,

        client_metadata=OAuthClientMetadata(

            client_name="ResearchBot",

            redirect_uris=[
                AnyUrl(
                    "http://localhost:3000/callback"
                )
            ],

            grant_types=[
                "authorization_code",
                "refresh_token"
            ],

            response_types=["code"],

            scope="user"
        ),

        storage=FileTokenStorage()
    )

    async with httpx.AsyncClient(
        auth=oauth_auth,
        follow_redirects=True
    ) as http_client:

        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client
        ) as (read, write, _):

            async with ClientSession(
                read,
                write
            ) as session:

                await session.initialize()

                result = await session.call_tool(
                    "discover_papers",
                    {
                        "keywords": [
                            "AI",
                            "research",
                            "paper"
                        ],
                        "question": question,
                        "difficulty": 3
                    }
                )

                return result.content[0].text

def discover_papers(question: str):

    result = asyncio.run(
        discover_papers_mcp(question)
    )

    return {
        "papers": result
    }

def get_paper_content(
    url: str
):

    result = asyncio.run(
        get_paper_content_mcp(url)
    )

    return {
        "paper_content": result
    }

async def get_paper_content_mcp(
    url: str
):

    oauth_auth = OAuthClientProvider(

        server_url=MCP_SERVER_URL,

        client_metadata=OAuthClientMetadata(

            client_name="ResearchBot",

            redirect_uris=[
                AnyUrl(
                    "http://localhost:3000/callback"
                )
            ],

            grant_types=[
                "authorization_code",
                "refresh_token"
            ],

            response_types=["code"],

            scope="user"
        ),

        storage=FileTokenStorage()
    )

    async with httpx.AsyncClient(
        auth=oauth_auth,
        follow_redirects=True
    ) as http_client:

        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client
        ) as (read, write, _):

            async with ClientSession(
                read,
                write
            ) as session:

                await session.initialize()

                result = await session.call_tool(
                    "get_paper_content",
                    {
                        "url": url
                    }
                )

                return result.content[0].text

TOOL_REGISTRY = {

    "web_search": web_search,
    "web_fetch": web_fetch,
    "discover_papers": discover_papers,
    "get_paper_content": get_paper_content
}

def dispatch(tool_call):

    try:

        name = tool_call.function.name

        arguments = json.loads(
            tool_call.function.arguments
        )

        tool = TOOL_REGISTRY.get(name)

        if tool is None:

            return json.dumps({
                "error": f"Unknown tool: {name}"
            })

        result = tool(**arguments)

        return json.dumps(result)

    except Exception as e:

        return json.dumps({
            "error": str(e)
        })

       
def run_agent(user_message: str):

    messages = [
        {
            "role": "system",
            "content": (
                        """
                        You are a research assistant.

                        For research questions:

                        1. Use discover_papers to find relevant papers.
                        2. Use get_paper_content to read important papers.
                        3. Use web_search and web_fetch only when additional web information is needed.
                        4. Base answers on retrieved evidence.

                        Keep calling tools until you have enough information.
                        """
            )
        },
        {
            "role": "user",
            "content": user_message
        }
    ]

    for _ in range(8):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS
        )

        message = response.choices[0].message
        finish_reason = response.choices[0].finish_reason

        print("\nFinish Reason:")
        print(finish_reason)

        if finish_reason == "tool_calls":

            messages.append(message)

            for tool_call in message.tool_calls:

                print(
                    f"[Tool Call] {tool_call.function.name}"
                )

                result = dispatch(tool_call)

                print(f"[Tool Result] {result[:200]}")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    }
                )

            continue

        if finish_reason == "stop":

            return message.content

    return "[Agent stopped]"

def call_model(prompt: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content



if __name__ == "__main__":

    result = run_agent(
        """
        Find recent papers on Agentic RAG.
        Read the most relevant paper.
        Summarize its key contributions.
        """
    )
    

    print("\nFINAL ANSWER:\n")
    print(result)