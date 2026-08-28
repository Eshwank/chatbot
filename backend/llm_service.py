import os
import logging
import datetime
from google import genai
from google.genai import types
from google.genai.errors import APIError
from dotenv import load_dotenv
from mcp_client import MCPClientManager

logger = logging.getLogger("llm_service")
logging.basicConfig(level=logging.INFO)

# Load environment variables from .env file
load_dotenv()

class LLMService:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        # Check if the key is missing or still set to the placeholder string
        self.is_mock_mode = False
        
        if not self.api_key or self.api_key == "YOUR_GEMINI_API_KEY_HERE" or self.api_key.strip() == "":
            logger.warning("GEMINI_API_KEY is not configured. Running in Mock/Offline Mode.")
            self.is_mock_mode = True
            self.client = None
        else:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.error(f"Failed to initialize Gemini Client: {e}. Falling back to Mock Mode.")
                self.is_mock_mode = True
                
        self.model_name = "gemini-2.5-flash" if not self.is_mock_mode else "Mock LLM Engine (Offline)"

    async def generate_response(self, prompt: str, chat_history: list, mcp_client: MCPClientManager) -> str:
        """
        Generate a response. Falls back to simulated/local tool calling if running in mock mode.
        """
        if self.is_mock_mode:
            return await self._generate_mock_response(prompt, mcp_client)

        # 1. Build the contents list representing the chat history + new prompt
        contents = []
        for msg in chat_history:
            role = msg.get("role")
            text = msg.get("text")
            if role and text:
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))
        
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))

        # 2. Get available tools from the MCP Client
        gemini_tools = None
        try:
            mcp_tools_res = await mcp_client.list_tools()
            declarations = []
            for tool in mcp_tools_res.tools:
                schema_dict = tool.inputSchema
                if hasattr(schema_dict, "model_dump"):
                    schema_dict = schema_dict.model_dump()
                elif not isinstance(schema_dict, dict):
                    schema_dict = dict(schema_dict)
                
                declaration = types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description,
                    parameters_json_schema=schema_dict
                )
                declarations.append(declaration)
            
            if declarations:
                gemini_tools = [types.Tool(function_declarations=declarations)]
                logger.info(f"Loaded {len(declarations)} tools from MCP: {[d.name for d in declarations]}")
        except Exception as e:
            logger.error(f"Error loading tools from MCP client: {e}. Proceeding without tools.")

        # 3. Call Gemini
        config = types.GenerateContentConfig(
            system_instruction="You are a helpful chat assistant. You have access to tools via the Model Context Protocol. Use them when needed to answer questions accurately.",
            tools=gemini_tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True) if gemini_tools else None
        )

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config
            )
            
            loop_count = 0
            while response.function_calls and loop_count < 5:
                loop_count += 1
                logger.info(f"Model requested tool calls: {[fc.name for fc in response.function_calls]}")
                
                model_content = response.candidates[0].content
                contents.append(model_content)
                
                tool_response_parts = []
                for call in response.function_calls:
                    tool_name = call.name
                    tool_args = call.args
                    
                    logger.info(f"Executing MCP Tool: {tool_name} with arguments: {tool_args}")
                    
                    try:
                        mcp_result = await mcp_client.call_tool(tool_name, tool_args)
                        result_text = ""
                        if hasattr(mcp_result, "content"):
                            result_text = "\n".join(
                                item.text for item in mcp_result.content if getattr(item, "type", None) == "text"
                            )
                        else:
                            result_text = str(mcp_result)
                            
                        logger.info(f"MCP Tool {tool_name} returned: {result_text}")
                        
                        part = types.Part.from_function_response(
                            name=tool_name,
                            response={"result": result_text}
                        )
                        tool_response_parts.append(part)
                    except Exception as tool_err:
                        logger.error(f"Error calling tool {tool_name}: {tool_err}")
                        part = types.Part.from_function_response(
                            name=tool_name,
                            response={"error": f"Failed to execute tool: {str(tool_err)}"}
                        )
                        tool_response_parts.append(part)
                
                contents.append(types.Content(role="tool", parts=tool_response_parts))
                
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=config
                )
            
            return response.text if response.text else "I couldn't process that query."
            
        except APIError as api_err:
            logger.error(f"Gemini API Error: {api_err}. Falling back to mock response.")
            return f"⚠️ Gemini API Error (API Key may be invalid or restricted).\n\n[Fallback Response] Simulated reply to: '{prompt}'"
        except Exception as e:
            logger.error(f"Error in generate_response: {e}")
            return f"Error communicating with LLM: {str(e)}"

    async def _generate_mock_response(self, prompt: str, mcp_client: MCPClientManager) -> str:
        """Simulate LLM response and local MCP tool calling when offline or API key is missing."""
        prompt_lower = prompt.lower()
        
        # 1. Simulate tool trigger for time
        if "time" in prompt_lower or "date" in prompt_lower or "day" in prompt_lower:
            logger.info("Mock LLM: Triggering local MCP time tool...")
            try:
                tool_res = await mcp_client.call_tool("get_current_time", {})
                time_str = tool_res.content[0].text if hasattr(tool_res, "content") else str(tool_res)
                return f"🤖 **[Offline Mode - Tool Used]**\n\nI queried the local MCP server time tool to get the current system time:\n\n`{time_str}`"
            except Exception as e:
                return f"🤖 [Offline Mode] Attempted to call local time tool, but encountered an error: {e}"

        # 2. Simulate tool trigger for weather
        elif "weather" in prompt_lower or "temperature" in prompt_lower:
            # Simple city extraction
            city = "London"
            for c in ["new york", "nyc", "tokyo", "paris", "london"]:
                if c in prompt_lower:
                    city = c.title()
                    break
            
            logger.info(f"Mock LLM: Triggering local MCP weather tool for city: {city}...")
            try:
                tool_res = await mcp_client.call_tool("fetch_weather", {"city": city})
                weather_str = tool_res.content[0].text if hasattr(tool_res, "content") else str(tool_res)
                return f"🤖 **[Offline Mode - Tool Used]**\n\nI queried the local MCP weather server to fetch details for **{city}**:\n\n* {weather_str}"
            except Exception as e:
                return f"🤖 [Offline Mode] Attempted to call local weather tool, but encountered an error: {e}"
        
        # 3. Default chat simulation
        return (
            f"🤖 **[Offline Mode]**\n\n"
            f"You asked: *\"{prompt}\"*\n\n"
            f"Since no `GEMINI_API_KEY` is configured in `backend/.env`, I am running in mock mode. "
            f"However, my connection to the **MCP Server** is active! "
            f"To test tool calling, try asking me:\n"
            f"- *\"What is the current time?\"*\n"
            f"- *\"What is the weather in Tokyo?\"*"
        )
