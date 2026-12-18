#!/usr/bin/env python3
"""Root launcher for the DeepThread Multi-Agent Research Backend API server."""

import os
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
backend_src = os.path.join(root_dir, "Backend", "src")
backend_root = os.path.join(root_dir, "Backend")

if backend_src not in sys.path:
    sys.path.insert(0, backend_src)

# Switch working directory to the backend root so reports/ and .env resolve properly
os.chdir(backend_root)

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    print(f"Starting DeepThread Backend from {backend_root}")
    print(f"Server available at http://{host}:{port}")
    uvicorn.run("multi_agent_research.server:app", host=host, port=port, reload=False)
