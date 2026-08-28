#!/bin/bash

# Navigate to the script's directory
cd "$(dirname "$0")"

echo "========================================="
echo "🔮 Nexus MCP Chat App Auto-Start"
echo "========================================="

# Auto-detect and remove broken virtual environment
if [ -d "venv" ] && [ ! -f "./venv/bin/pip" ]; then
    echo "⚠️  Note: Found a broken or incomplete virtual environment. Cleaning it up..."
    rm -rf venv
fi

USE_VENV=true
PYTHON_BIN="./venv/bin/python"

# 1. Try to create virtual environment
if [ ! -d "venv" ]; then
    echo "[1/4] Attempting to create python virtual environment (venv)..."
    python3 -m venv venv 2>/dev/null
    if [ $? -ne 0 ]; then
        echo "⚠️  Note: Virtual environment creation failed (python3-venv missing)."
        echo "   Falling back to installing dependencies directly in user space (--user)..."
        USE_VENV=false
        PYTHON_BIN="python3"
    fi
else
    echo "[1/4] Python virtual environment (venv) already exists."
fi

# Ensure pip is installed if running in user space
if [ "$USE_VENV" = false ]; then
    python3 -m pip --version >/dev/null 2>&1
    if [ $? -ne 0 ]; then
        echo "⚠️  Note: python3 has no 'pip' module installed."
        echo "   Bootstrapping 'pip' locally for your user account..."
        
        # Download get-pip.py using curl or wget
        if command -v curl >/dev/null 2>&1; then
            curl -sS https://bootstrap.pypa.io/get-pip.py -o get-pip.py
        elif command -v wget >/dev/null 2>&1; then
            wget -q https://bootstrap.pypa.io/get-pip.py -O get-pip.py
        else
            echo "❌ ERROR: Neither curl nor wget is installed. Cannot bootstrap pip."
            echo "   Please install curl or python3-pip using your package manager."
            exit 1
        fi
        
        if [ -f "get-pip.py" ]; then
            python3 get-pip.py --user
            rm get-pip.py
            echo "✅ Local pip successfully bootstrapped."
        else
            echo "❌ ERROR: Failed to download pip installer."
            exit 1
        fi
    fi
fi

# 2. Install requirements
if [ "$USE_VENV" = true ]; then
    echo "[2/4] Installing dependencies in virtual environment..."
    ./venv/bin/pip install --upgrade pip
    ./venv/bin/pip install -r backend/requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ ERROR: Failed to install python dependencies."
        exit 1
    fi
else
    echo "[2/4] Installing dependencies in user space (pip install --user)..."
    python3 -m pip install --upgrade pip --user
    python3 -m pip install -r backend/requirements.txt --user
    if [ $? -ne 0 ]; then
        echo "❌ ERROR: Failed to install dependencies in user space."
        exit 1
    fi
fi

# 3. Validate GEMINI_API_KEY configuration
echo "[3/4] Checking API Key configuration..."
if [ ! -f "backend/.env" ]; then
    echo "Creating backend/.env template..."
    echo "GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE" > backend/.env
fi

if grep -q "YOUR_GEMINI_API_KEY_HERE" backend/.env; then
    echo "========================================="
    echo "⚠️  NOTICE: GEMINI_API_KEY is not configured."
    echo "   The application will start in Mock/Offline Mode."
    echo "   To use real Gemini models, add your API key in:"
    echo "   /home/eshwank/.gemini/antigravity/scratch/mcp-chat-app/backend/.env"
    echo "========================================="
else
    echo "✅ Gemini API Key is configured."
fi

# 4. Start backend and frontend servers
echo "[4/4] Starting backend and frontend servers..."

# Function to kill child processes on exit
cleanup() {
    echo ""
    echo "Stopping servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "Done."
    exit 0
}
trap cleanup SIGINT SIGTERM

# Start backend FastAPI server using appropriate Python interpreter
$PYTHON_BIN backend/main.py &
BACKEND_PID=$!

# Start frontend HTTP server
cd frontend
python3 -m http.server 3000 &
FRONTEND_PID=$!

echo "========================================="
echo "🚀 SUCCESS: BOTH SERVERS RUNNING!"
echo "========================================="
echo "👉 Frontend URL: http://localhost:3000"
echo "👉 Backend API:  http://localhost:8000"
echo ""
echo "Press Ctrl+C in this terminal to shut down both servers."
echo "========================================="

# Keep script alive and wait for termination
wait
