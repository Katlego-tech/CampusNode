document.addEventListener('DOMContentLoaded', function () {
    const sidebar = document.getElementById('chatbot-sidebar');
    const toggleBtn = document.getElementById('chatbot-toggle-btn');
    const closeBtn = document.getElementById('chatbot-close-btn');
    const sendBtn = document.getElementById('chatbot-send-btn');
    const input = document.getElementById('chat-input');
    const messagesContainer = document.querySelector('.chatbot-messages');

    // --- Storage Strategy ---
    // Technicians get persistent memory (localStorage)
    // Students/Guests get temporary memory (sessionStorage)
    const storage = (typeof IS_TECHNICIAN !== 'undefined' && IS_TECHNICIAN) ? localStorage : sessionStorage;

    console.log(`Chatbot initialized with ${storage === localStorage ? 'Persistent' : 'Temporary'} memory.`);

    // State Management
    let currentSessionId = storage.getItem('chatbotSessionId');

    function setSidebarState(isOpen) {
        if (isOpen) {
            sidebar.classList.add('open');
            sidebar.classList.remove('collapsed');
            document.body.classList.add('chatbot-open');
            storage.setItem('chatbotOpen', 'true');
        } else {
            sidebar.classList.remove('open');
            sidebar.classList.add('collapsed');
            document.body.classList.remove('chatbot-open');
            storage.setItem('chatbotOpen', 'false');
        }
    }

    // Initialize state
    const savedState = storage.getItem('chatbotOpen');

    // Default to open if no state saved, or respect saved state
    if (savedState === 'true') {
        setSidebarState(true);
    } else {
        setSidebarState(false);
    }

    // Event Listeners
    toggleBtn.addEventListener('click', () => setSidebarState(true));
    closeBtn.addEventListener('click', () => setSidebarState(false));

    // Basic Message Handling
    function addMessage(text, isUser = false) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${isUser ? 'user' : 'bot'}`;

        // Render markdown for bot responses if available (simple implementation or use library if present)
        // For now, we trust the backend to send raw text or we can simple-parse
        // But since we are just appending textContent for now in the original code:
        if (!isUser) {
            msgDiv.innerHTML = text; // Allow HTML from backend (markdown rendered there? No, backend sends text)
            // Wait, backend sends "response" which is text.
            // If we want markdown on frontend we need a lib. 
            // For now, let's keep textContent to be safe or innerHTML if we trust it.
            // Original code used textContent. Let's stick to textContent for safety unless we have a markdown lib.
            // Actually, backend template renders markdown. API returns JSON.
            // We'll stick to textContent for now to match original behavior.
            msgDiv.textContent = text;
        } else {
            msgDiv.textContent = text;
        }

        // Improve: Backend sends markdown, frontend should render it. 
        // But we don't have a JS markdown lib loaded. 
        // For now, just display text.

        messagesContainer.appendChild(msgDiv);
        messagesContainer.scrollTo({ top: messagesContainer.scrollHeight, behavior: 'smooth' });
    }

    async function handleSend() {
        const text = input.value.trim();
        if (!text) return;

        // 1. Show User Message
        addMessage(text, true);
        input.value = '';
        const originalBtnText = sendBtn.innerHTML;
        sendBtn.disabled = true;

        // 2. Show Loading Indicator
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'typing-indicator';
        loadingDiv.innerHTML = `
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        `;
        messagesContainer.appendChild(loadingDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;

        try {
            // 3. Call API
            const response = await fetch('/api/chat/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify({
                    message: text,
                    session_id: currentSessionId
                })
            });

            // Remove loading indicator
            if (loadingDiv.parentNode) messagesContainer.removeChild(loadingDiv);

            if (response.ok) {
                const data = await response.json();

                // 4. Show AI Response
                // Note: If data.response contains Markdown, we ideally render it.
                // For now, we display raw text as per previous implementation.
                addMessage(data.response);

                // 5. Update Session ID if new
                if (data.session_id) {
                    currentSessionId = data.session_id;
                    storage.setItem('chatbotSessionId', currentSessionId);
                }
            } else {
                addMessage("Error: Could not connect to AI service.");
            }
        } catch (error) {
            console.error('Chat error:', error);
            if (loadingDiv.parentNode) messagesContainer.removeChild(loadingDiv);
            addMessage("Network error. Please try again.");
        } finally {
            sendBtn.disabled = false;
        }
    }

    // CSRF Helper
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    sendBtn.addEventListener('click', handleSend);
    input.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handleSend();
    });
});
