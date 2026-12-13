"""Container entry point for managed agent platforms.

Serves the review workbench and the AgentCore HTTP contract on one port:
  GET  /            -> HTML review workbench
  GET  /ping        -> {"status": "Healthy"}
  POST /invocations -> {"case": "A"|"B"|"C"|"D"|"E"|"F"}  (server-side model mode)
  POST /api/quote   -> {"case": "...", "mode": "offline"|"qwen"}

Reads DASHSCOPE_API_KEY from the platform environment. No .env file is required.
"""

import os

import uvicorn

from src.env import load_dotenv
from src.webapp import app

load_dotenv()

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8080")),
        lifespan="off",
    )
