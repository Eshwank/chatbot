# Nexus MCP - Modular Full-Stack Chat Application

Nexus MCP is a modular, full-stack chat application built as a study assignment. It demonstrates how to integrate a Large Language Model (**Google Gemini**) with local tools and datasets using the **Model Context Protocol (MCP)**. 

The application is structured strictly as separate, decoupled backend (Python/FastAPI) and frontend (HTML/CSS/JS) modules.

---

## 🏗️ Repository Structure

This repository strictly matches the architectural pattern required by the assignment guidelines:

```
project-root/
├── backend/
│   ├── main.py          # FastAPI application entry point, CORS config, lifespan setup
│   ├── llm_service.py   # Gemini API client wrapper & manual tool invocation loop
│   ├── mcp_client.py    # MCP Client managing stdio connection lifecycle
│   ├── mcp_server.py    # Local MCP Server containing helper tools (time, weather)
│   ├── requirements.txt # Python package dependencies
│   └── .env             # API key configurations (Do not commit to GitHub)
├── frontend/
│   ├── index.html       # Markup skeleton (Tailwind CSS, Inter Font, macOS Windows layout)
│   ├── css/
│   │   └── styles.css   # macOS iMessage-style design system, animations, bubble shapes
│   └── js/
│       └── chat_logic.js# Front-end chat history, loading indicators, API polling
└── README.md            # Detailed instructions and operations manual
```

---

## ⚡ Setup & Launch Instructions

First, make sure you have Python 3.10+ installed.

### Step 1: Virtual Environment & Dependencies Setup
Navigate to the project root and set up a Python Virtual Environment:
```bash
cd mcp-chat-app
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
```

### Step 2: Configure API Key (Optional)
Open the `backend/.env` file and insert your Gemini API Key from Google AI Studio:
```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
```
*Note: If no API key is provided, the application will automatically start in **Mock/Offline Mode** so you can test all local MCP tool-calling capabilities out-of-the-box!*

---

## 🚀 Running the Deliverables

### 1. Launching the Backend API
Run the FastAPI application from within your virtual environment:
```bash
python backend/main.py
```
*The FastAPI server will start on [http://localhost:8000](http://localhost:8000).*

### 2. Launching the MCP Server Dependency
The FastAPI backend **automatically manages the lifecycle of the MCP server** as a background subprocess using Stdio transport upon startup (defined in the `lifespan` hook in `backend/main.py`).

**To run the MCP Server Standalone for testing:**
If you want to run or debug the MCP Server standalone over standard input/output (stdio), make sure your virtual environment is active and execute:
```bash
python backend/mcp_server.py
```

### 3. Serving the Frontend Files
To prevent browser CORS policy restrictions from blocking local HTTP calls, serve the `frontend/` folder using Python's built-in HTTP server:
```bash
# Open a new terminal tab
cd mcp-chat-app/frontend
python3 -m http.server 3000
```
Open **[http://localhost:3000](http://localhost:3000)** in your web browser.

---

## 💡 Testing MCP Agentic Actions

Once both servers are running and the browser page is open:
1. Observe the **Active Agent** (green dot) indicator in the sidebar, which lists the discovered local tools: `get_current_time` and `fetch_weather`.
2. **Query the System Clock:** Type `"What is the current time?"`
   - *Gemini detects the need for a tool, invokes `get_current_time` via the MCP Client, gets the system timestamp, and formats a human response.*
3. **Query the Weather Station:** Type `"What is the weather in Tokyo?"`
   - *Gemini executes `fetch_weather(city='Tokyo')` on the local server, returning the mock weather forecast.*
4. **Test Graceful Fallback:** Stop the backend server or disable the MCP client connection. The frontend will gracefully transition the status light to **Offline Mode**, demonstrating robust error handling.
