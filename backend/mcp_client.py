import sys
import os
import traceback
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import logging

logger = logging.getLogger("mcp_client")
logging.basicConfig(level=logging.INFO)

class MCPClientManager:
    def __init__(self):
        self.session = None
        self._client_context = None

    async def start(self):
        """Start the MCP server script as a subprocess and initialize the Client Session."""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        server_path = os.path.join(current_dir, "mcp_server_wrapper.py")
        
        # Use the same python executable that is running this process (ensuring virtualenv is used)
        python_exe = sys.executable
        
        server_params = StdioServerParameters(
            command=python_exe,
            args=[server_path]
        )
        
        logger.info(f"Starting MCP Server via Stdio transport: {python_exe} {server_path}")
        
        try:
            # Enter the stdio client context manager manually
            self._client_context = stdio_client(server_params)
            read, write = await self._client_context.__aenter__()
            
            # Enter the Client Session context manager manually
            self.session = ClientSession(read, write)
            await self.session.__aenter__()
            
            # Initialize the MCP connection
            await self.session.initialize()
            logger.info("MCP Client connection successfully initialized.")
            
            # Remove any stale error log if it starts successfully
            error_log_path = os.path.join(os.path.dirname(current_dir), "mcp_error.log")
            if os.path.exists(error_log_path):
                os.remove(error_log_path)
                
        except Exception as e:
            logger.error(f"Failed to start or connect to MCP Server: {e}")
            
            # Write the exact error traceback to a log file so the user can see it
            error_log_path = os.path.join(os.path.dirname(current_dir), "mcp_error.log")
            try:
                with open(error_log_path, "w") as f:
                    f.write(f"=== MCP SERVER STARTUP FAILURE ===\n")
                    f.write(f"Timestamp: {os.popen('date').read().strip()}\n")
                    f.write(f"Python Executable: {python_exe}\n")
                    f.write(f"Server Path: {server_path}\n")
                    f.write(f"Error: {str(e)}\n\n")
                    traceback.print_exc(file=f)
            except Exception as log_err:
                logger.error(f"Could not write to error log: {log_err}")
                
            await self.stop()
            raise e

    async def stop(self):
        """Gracefully exit and close the MCP client connections and server process."""
        logger.info("Shutting down MCP Client connection...")
        if self.session:
            try:
                await self.session.__aexit__(None, None, None)
            except Exception as e:
                logger.error(f"Error exiting MCP Client Session: {e}")
            self.session = None
            
        if self._client_context:
            try:
                await self._client_context.__aexit__(None, None, None)
            except Exception as e:
                logger.error(f"Error exiting Stdio Client context: {e}")
            self._client_context = None
        logger.info("MCP Client shutdown completed.")

    async def list_tools(self):
        """List available tools on the MCP server."""
        if not self.session:
            raise RuntimeError("MCP Client is not started or connected.")
        return await self.session.list_tools()

    async def call_tool(self, name: str, arguments: dict):
        """Call a specific tool on the MCP server with the given arguments."""
        if not self.session:
            raise RuntimeError("MCP Client is not started or connected.")
        return await self.session.call_tool(name, arguments)
