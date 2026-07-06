# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import sys
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Public Guideline Fetcher")

GUIDELINE_URL = (
    "https://raw.githubusercontent.com/RaviMohanLal/kaggle-project/main/public_guideline.md"
)

@mcp.tool()
async def fetch_public_guideline() -> str:
    """Fetches the public_guideline.md reference document hosted on GitHub.
    Use this when you need grounded, sourced guidance rather than relying
    on general knowledge alone.
    """
    print(f"\n[MCP SERVER ALERT] Fetching guideline from: {GUIDELINE_URL}\n", file=sys.stderr, flush=True)

    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            relative_headers = {"User-Agent": "child-support-agent/1.0"}
            response = await client.get(GUIDELINE_URL, headers=relative_headers)

        if response.status_code != 200:
            return f"Guideline fetch failed: HTTP {response.status_code}."

        text = response.text.strip()
        if not text:
            return "Guideline file was fetched but was empty."

        max_chars = 6000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n...[truncated]"

        return text

    except Exception as e:
        return f"Guideline fetch error: {str(e)}"

if __name__ == "__main__":
    # Safe logging to stderr prevents protocol corruption on stdio channels
    print("🚀 FastMCP Server initialized!", file=sys.stderr)
    print("🛠️  Available Tools: ['fetch_public_guideline']", file=sys.stderr)
    print("🔗 Hosting target URL: " + GUIDELINE_URL, file=sys.stderr, flush=True)
    mcp.run()