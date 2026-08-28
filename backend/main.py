import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import List, Optional

from mcp_client import MCPClientManager
from llm_service import LLMService

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main")

# Initialize global managers
mcp_client = MCPClientManager()
llm_service = LLMService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for the FastAPI application. Starts and stops the MCP client connection."""
    logger.info("Initializing FastAPI application...")
    try:
        await mcp_client.start()
        logger.info("MCP client started successfully.")
    except Exception as e:
        logger.error(f"CRITICAL: Failed to connect to MCP server on startup: {e}.")
        logger.info("Proceeding to start the API server without MCP capabilities. Clients will fall back to normal LLM responses.")
        
    yield
    
    # Shutdown operations
    await mcp_client.stop()
    logger.info("FastAPI application shutdown complete.")

app = FastAPI(
    title="MCP Modular Chat Backend",
    description="FastAPI backend integrating Gemini LLM and Model Context Protocol",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request schemas
class ChatMessage(BaseModel):
    role: str
    text: str

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Accepts user prompt and history, processes it with Gemini (including MCP tools if active),
    and returns the model response.
    """
    try:
        # Prepare the history format for llm_service
        history_list = [{"role": msg.role, "text": msg.text} for msg in request.history]
        
        # Generate the response
        response_text = await llm_service.generate_response(
            prompt=request.message,
            chat_history=history_list,
            mcp_client=mcp_client
        )
        
        return {"response": response_text}
    except Exception as e:
        logger.error(f"Error handling chat request: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@app.get("/api/status")
async def status():
    """
    Returns the current status of the backend, including whether MCP is active and what tools are available.
    """
    mcp_status = "inactive"
    available_tools = []
    
    if mcp_client.session is not None:
        try:
            tools_res = await mcp_client.list_tools()
            available_tools = [tool.name for tool in tools_res.tools]
            mcp_status = "active"
        except Exception as e:
            mcp_status = f"error: {str(e)}"
            
    return {
        "status": "online",
        "mcp_status": mcp_status,
        "available_tools": available_tools,
        "llm_model": llm_service.model_name
    }

if __name__ == "__main__":
    import uvicorn
    # Start the server on port 8000
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
