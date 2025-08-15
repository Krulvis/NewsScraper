document.addEventListener('DOMContentLoaded', function () {
    // Handle bookmark buttons
    const bookmarkButtons = document.querySelectorAll('.bookmark-btn');

    bookmarkButtons.forEach(button => {
        button.addEventListener('click', function () {
            const tweetId = this.dataset.tweetId;

            // Send AJAX request
            fetch(`/tweet/${tweetId}/bookmark/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': getCookie('csrftoken')
                }
            })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Toggle button appearance
                        if (data.bookmarked) {
                            this.classList.remove('btn-outline-warning');
                            this.classList.add('btn-warning');
                            this.querySelector('i').classList.remove('bi-bookmark');
                            this.querySelector('i').classList.add('bi-bookmark-fill');
                        } else {
                            this.classList.remove('btn-warning');
                            this.classList.add('btn-outline-warning');
                            this.querySelector('i').classList.remove('bi-bookmark-fill');
                            this.querySelector('i').classList.add('bi-bookmark');
                        }
                    }
                });
        });
    });

    // CSRF token helper function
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
});