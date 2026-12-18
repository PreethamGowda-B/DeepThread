#!/usr/bin/env python3
"""Entry point script to start the DeepThread Multi-Agent Research API server."""

import os
import sys

# Ensure src is on Python module search path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, "src")
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    print(f"Starting DeepThread Multi-Agent Research API on http://{host}:{port} ...")
    uvicorn.run("multi_agent_research.server:app", host=host, port=port, reload=False)
