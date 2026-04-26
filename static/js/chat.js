document.addEventListener("DOMContentLoaded", () => {
    const socket = io();
    const chatForm = document.getElementById('chatForm');
    const chatInput = document.getElementById('chatInput');
    const chatMessages = document.getElementById('chatMessages');
    
    // Hardcoded receiver for demo purposes
    // In a real app, this would be set dynamically when opening the chat with a specific user
    let activeReceiverId = 2; // e.g. Dr. Ava Smith
    
    // Clear default message when starting
    let isFirstMessage = true;

    socket.on('connect', () => {
        console.log('Connected to Chat Server');
    });

    socket.on('receive_message', (data) => {
        appendMessage(data.content, data.timestamp, 'received');
    });

    socket.on('message_sent', (data) => {
        appendMessage(data.content, data.timestamp, 'sent');
    });

    chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const content = chatInput.value.trim();
        if (content) {
            socket.emit('send_message', {
                receiver_id: activeReceiverId,
                content: content
            });
            chatInput.value = '';
        }
    });

    function appendMessage(content, time, type) {
        if(isFirstMessage) {
            chatMessages.innerHTML = '';
            isFirstMessage = false;
        }
        
        const msgDiv = document.createElement('div');
        msgDiv.classList.add('mb-2', 'p-2', 'rounded');
        
        if (type === 'sent') {
            msgDiv.classList.add('bg-primary', 'text-white', 'ms-auto');
            msgDiv.style.maxWidth = '80%';
            msgDiv.innerHTML = `<div>${content}</div><div class="text-end" style="font-size: 0.7rem; opacity: 0.8;">${time}</div>`;
        } else {
            msgDiv.classList.add('bg-secondary', 'text-white', 'me-auto');
            msgDiv.style.maxWidth = '80%';
            msgDiv.innerHTML = `<div>${content}</div><div class="text-end" style="font-size: 0.7rem; opacity: 0.8;">${time}</div>`;
        }
        
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
});
