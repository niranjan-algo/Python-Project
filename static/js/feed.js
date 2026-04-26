document.addEventListener('DOMContentLoaded', function() {
    // Like button functionality
    document.querySelectorAll('.like-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const postId = this.getAttribute('data-post-id');
            const icon = this.querySelector('i');
            const countSpan = this.querySelector('.likes-count');
            
            fetch(`/api/like/${postId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'ok') {
                    countSpan.textContent = data.likes;
                    icon.classList.remove('bi-hand-thumbs-up');
                    icon.classList.add('bi-hand-thumbs-up-fill', 'text-primary');
                }
            });
        });
    });

    // Comment toggle functionality
    document.querySelectorAll('.comment-toggle').forEach(btn => {
        btn.addEventListener('click', function() {
            const postId = this.getAttribute('data-post-id');
            const section = document.getElementById(`comments-${postId}`);
            const list = document.getElementById(`comment-list-${postId}`);
            
            if (section.classList.contains('d-none')) {
                // Load comments
                fetch(`/api/comments/${postId}`)
                .then(response => response.json())
                .then(comments => {
                    list.innerHTML = '';
                    if (comments.length === 0) {
                        list.innerHTML = '<p class="text-muted small">No comments yet.</p>';
                    } else {
                        comments.forEach(c => {
                            const div = document.createElement('div');
                            div.className = 'mb-2 p-2 rounded bg-light border-start border-primary border-3';
                            div.innerHTML = `
                                <div class="d-flex justify-content-between">
                                    <strong>${c.author}</strong>
                                    <small class="text-muted">${c.timestamp}</small>
                                </div>
                                <p class="mb-0 small">${c.content}</p>
                            `;
                            list.appendChild(div);
                        });
                    }
                    section.classList.remove('d-none');
                });
            } else {
                section.classList.add('d-none');
            }
        });
    });

    // Comment submission functionality
    document.querySelectorAll('.comment-form').forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            const postId = this.getAttribute('data-post-id');
            const input = this.querySelector('input');
            const content = input.value;
            const list = document.getElementById(`comment-list-${postId}`);
            
            const formData = new FormData();
            formData.append('content', content);
            
            fetch(`/api/comment/${postId}`, {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'ok') {
                    const div = document.createElement('div');
                    div.className = 'mb-2 p-2 rounded bg-light border-start border-primary border-3';
                    div.innerHTML = `
                        <div class="d-flex justify-content-between">
                            <strong>${data.comment.author}</strong>
                            <small class="text-muted">${data.comment.timestamp}</small>
                        </div>
                        <p class="mb-0 small">${data.comment.content}</p>
                    `;
                    
                    // Remove "No comments yet" if it exists
                    if (list.querySelector('.text-muted')) {
                        list.innerHTML = '';
                    }
                    
                    list.appendChild(div);
                    input.value = '';
                }
            });
        });
    });
});
