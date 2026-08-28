// Configuration
const API_URL = 'http://localhost:8000';
let chatHistory = [];

// DOM Elements
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const clearBtn = document.getElementById('clear-btn');
const mcpStatusText = document.getElementById('mcp-status-text');
const mcpStatusIndicator = document.getElementById('mcp-status-indicator');
const mcpToolsList = document.getElementById('mcp-tools-list');
const modelNameIndicator = document.getElementById('model-name-indicator');

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
    // Initial status check
    checkBackendStatus();
    // Poll status every 5 seconds
    setInterval(checkBackendStatus, 5000);
    
    // Event listeners
    sendBtn.addEventListener('click', sendMessage);
    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    clearBtn.addEventListener('click', clearChat);
});

// Check backend server status & MCP Tools list
async function checkBackendStatus() {
    try {
        const response = await fetch(`${API_URL}/api/status`);
        if (!response.ok) throw new Error('Network response was not ok');
        
        const data = await response.json();
        
        // Update model indicator
        modelNameIndicator.textContent = data.llm_model || 'Offline';
        
        // Update MCP Status Indicator
        if (data.mcp_status === 'active') {
            mcpStatusIndicator.className = 'absolute bottom-0 right-0 w-3 h-3 rounded-full bg-[#30d158] border-2 border-[#17171c] pulse-green';
            mcpStatusText.textContent = 'Active Agent';
            
            // Format tools list to look like iMessage chats
            if (data.available_tools && data.available_tools.length > 0) {
                mcpToolsList.innerHTML = data.available_tools
                    .map(tool => {
                        let displayName = tool;
                        let desc = "Subprocess Tool";
                        let initials = "🛠️";
                        
                        if (tool === "get_current_time") {
                            displayName = "System Clock";
                            desc = "Local date & time fetcher";
                            initials = "🕒";
                        } else if (tool === "fetch_weather") {
                            displayName = "Weather Station";
                            desc = "City forecast details";
                            initials = "☀️";
                        }
                        
                        return `
                            <div class="flex items-center space-x-3 p-3 tool-item select-none cursor-pointer">
                              <div class="w-10 h-10 rounded-full bg-[#24242b] border border-white/5 flex items-center justify-center text-base shadow-inner">
                                ${initials}
                              </div>
                              <div class="flex-1 min-w-0">
                                <div class="flex items-center justify-between">
                                  <span class="text-[12.5px] font-medium text-white truncate">${displayName}</span>
                                  <span class="text-[9px] text-[#30d158] font-medium">Ready</span>
                                </div>
                                <p class="text-[10.5px] text-[#8e8e93] truncate">${desc}</p>
                              </div>
                            </div>
                        `;
                    })
                    .join('');
            } else {
                mcpToolsList.innerHTML = '<div class="text-center py-4 text-xs text-white/20 italic">No tools loaded</div>';
            }
        } else {
            mcpStatusIndicator.className = 'absolute bottom-0 right-0 w-3 h-3 rounded-full bg-[#ff9f0a] border-2 border-[#17171c]';
            mcpStatusText.textContent = `Offline Mode`;
            mcpToolsList.innerHTML = '<div class="text-center py-4 text-xs text-[#ff9f0a]/40 italic">No active tools</div>';
        }
    } catch (error) {
        console.error('Error checking backend status:', error);
        mcpStatusIndicator.className = 'absolute bottom-0 right-0 w-3 h-3 rounded-full bg-[#ff453a] border-2 border-[#17171c]';
        mcpStatusText.textContent = 'Server Offline';
        mcpToolsList.innerHTML = '<div class="text-center py-4 text-xs text-[#ff453a]/40 italic">No backend reachable</div>';
        modelNameIndicator.textContent = 'Offline';
    }
}

// Send a new message
async function sendMessage() {
    const text = chatInput.value.trim();
    if (!text) return;
    
    // Append User message to UI
    appendMessage('user', text);
    chatInput.value = '';
    chatInput.style.height = '34px'; // Reset textarea height
    
    // Set UI Loading state
    setLoadingState(true);
    
    // Append a temporary loading container for typing indicator
    const loadingMessageId = appendLoadingIndicator();
    
    try {
        const payload = {
            message: text,
            history: chatHistory
        };
        
        const response = await fetch(`${API_URL}/api/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) {
            throw new Error(`Server returned error status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Remove typing indicator
        removeLoadingIndicator(loadingMessageId);
        
        // Append AI response
        appendMessage('model', data.response);
        
        // Update history (only save final text turns)
        chatHistory.push({ role: 'user', text: text });
        chatHistory.push({ role: 'model', text: data.response });
        
    } catch (error) {
        console.error('Error in communication:', error);
        removeLoadingIndicator(loadingMessageId);
        appendMessage('system-error', `Connection failed: ${error.message}. Make sure bash start.sh is running.`);
    } finally {
        setLoadingState(false);
    }
}

// Render message to UI
function appendMessage(role, text) {
    const messageContainer = document.createElement('div');
    messageContainer.className = `flex ${role === 'user' ? 'justify-end' : 'justify-start'} mb-4.5 message-animate`;
    
    const maxContentWidth = 'max-w-[85%] md:max-w-[70%]';
    
    if (role === 'user') {
        messageContainer.innerHTML = `
            <div class="${maxContentWidth} bubble-user px-4 py-2 shadow-sm">
                <p class="whitespace-pre-wrap leading-relaxed text-[13px] font-normal">${escapeHTML(text)}</p>
            </div>
        `;
    } else if (role === 'model') {
        const formattedHTML = formatMarkdown(text);
        messageContainer.innerHTML = `
            <div class="${maxContentWidth} bubble-bot px-4 py-2 shadow-sm text-white/95">
                <div class="prose prose-invert max-w-none text-[13px] leading-relaxed">${formattedHTML}</div>
            </div>
        `;
    } else if (role === 'system-error') {
        messageContainer.innerHTML = `
            <div class="mx-auto bg-[#2c1414] border border-[#ff453a]/20 text-[#ff453a] text-[11px] rounded-full px-4 py-1 text-center max-w-[90%] font-medium">
                ${escapeHTML(text)}
            </div>
        `;
    }
    
    chatMessages.appendChild(messageContainer);
    scrollToBottom();
}

// Typing indicator UI helpers
function appendLoadingIndicator() {
    const id = 'loading-' + Date.now();
    const messageContainer = document.createElement('div');
    messageContainer.id = id;
    messageContainer.className = 'flex justify-start mb-4.5 message-animate';
    messageContainer.innerHTML = `
        <div class="bubble-bot px-5 py-3 shadow-sm flex items-center space-x-2">
            <div class="dot-flashing"></div>
        </div>
    `;
    chatMessages.appendChild(messageContainer);
    scrollToBottom();
    return id;
}

// Remove typing indicator from UI
function removeLoadingIndicator(id) {
    const indicator = document.getElementById(id);
    if (indicator) {
        indicator.remove();
    }
}

// Lock/unlock input controls
function setLoadingState(isLoading) {
    chatInput.disabled = isLoading;
    sendBtn.disabled = isLoading;
    if (isLoading) {
        sendBtn.classList.add('opacity-30', 'cursor-not-allowed');
        chatInput.classList.add('opacity-70');
    } else {
        sendBtn.classList.remove('opacity-30', 'cursor-not-allowed');
        chatInput.classList.remove('opacity-70');
        chatInput.focus();
    }
}

// Reset chat view
function clearChat() {
    chatHistory = [];
    chatMessages.innerHTML = `
        <div class="text-center py-24 px-4 my-auto">
          <div class="w-16 h-16 rounded-full bg-[#17171c] border border-white/10 flex items-center justify-center mx-auto mb-4">
            <svg class="w-7 h-7 text-[#0a84ff]" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 2C6.48 2 2 6.02 2 11c0 2.2 1.09 4.19 2.91 5.61L4 21l4.89-1.61c.96.27 1.97.41 3.11.41 5.52 0 10-4.02 10-9s-4.48-9-10-9zm0 15c-.9 0-1.7-.1-2.5-.3l-.4-.1-2.6.9.5-2.2-.2-.3C5.1 13.9 4.5 12.5 4.5 11c0-3.6 3.4-6.5 7.5-6.5s7.5 2.9 7.5 6.5-3.4 6.5-7.5 6.5z"/>
            </svg>
          </div>
          <h2 class="text-xl font-bold tracking-tight text-white mb-1.5">iMessage with Gemini</h2>
          <p class="text-xs text-[#8e8e93] max-w-xs mx-auto leading-relaxed">Send a message to start chatting. Gemini will automatically pull data from your MCP tools (like system time or city weather) when requested.</p>
        </div>
    `;
    checkBackendStatus();
}

// Scroll chat scrollview to bottom
function scrollToBottom() {
    chatMessages.scrollTo({
        top: chatMessages.scrollHeight,
        behavior: 'smooth'
    });
}

// HTML injection sanitization
function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
    );
}

// Simple Markdown Formatter
function formatMarkdown(text) {
    // 1. Parse Code blocks: ```language code ```
    let html = text.replace(/```(\w*)\n([\s\S]*?)```/g, (match, lang, code) => {
        return `
            <div class="relative my-3.5 rounded-lg overflow-hidden border border-white/5 bg-[#000000] font-mono text-[11px] leading-relaxed">
                <div class="bg-[#1c1c1e] px-4 py-1.5 text-[8.5px] text-[#8e8e93] border-b border-white/5 flex justify-between items-center select-none">
                    <span class="uppercase tracking-wider font-semibold">${lang || 'code'}</span>
                    <button onclick="navigator.clipboard.writeText(this.nextElementSibling.innerText); this.textContent='Copied'; setTimeout(() => this.textContent='Copy', 1500)" class="hover:text-white transition-colors">Copy</button>
                    <span class="hidden">${escapeHTML(code.trim())}</span>
                </div>
                <pre class="p-4 overflow-x-auto text-[#f5f5f7]"><code>${escapeHTML(code.trim())}</code></pre>
            </div>
        `;
    });

    // 2. Parse Inline Code: `code`
    html = html.replace(/`([^`\n]+)`/g, '<code class="bg-[#000000] text-purple-300 px-1.5 py-0.5 rounded font-mono text-[10.5px] border border-white/5">$1</code>');

    // 3. Parse Bold: **text**
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong class="font-semibold text-white">$1</strong>');

    // 4. Parse Bullets: * or -
    html = html.replace(/^\s*[-*]\s+(.+)$/gm, '<li class="list-disc ml-4 mb-1 text-white/90">$1</li>');
    
    // Group adjacent lists together
    html = html.replace(/(<li[\s\S]*?<\/li>)/g, '<ul class="my-2">$1</ul>');
    html = html.replace(/<\/ul>\s*<ul class="my-2">/g, '');

    // 5. Paragraphs / Linebreaks
    html = html.replace(/\n\n/g, '</div><div class="mt-2.5">');
    html = html.replace(/\n/g, '<br>');

    return `<div>${html}</div>`;
}
