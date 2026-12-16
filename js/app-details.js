const shareButton = document.querySelector('[data-share]');
shareButton?.addEventListener('click', async () => {
    const feedback = document.querySelector('.share-feedback');
    const url = document.querySelector('link[rel="canonical"]').href;
    const title = document.getElementById('app-title').textContent;
    try {
        if (navigator.share) {
            await navigator.share({ title, url });
        } else if (navigator.clipboard?.writeText) {
            await navigator.clipboard.writeText(url);
            feedback.textContent = 'Link copied.';
        } else {
            feedback.textContent = url;
        }
    } catch (error) {
        if (error.name !== 'AbortError') feedback.textContent = `Share this link: ${url}`;
    }
});
