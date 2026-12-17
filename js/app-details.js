const downloadCount = document.querySelector('[data-download-count]');
if (downloadCount) {
    let loadingCount = false;
    const refreshDownloads = async () => {
        if (loadingCount || document.hidden) return;
        loadingCount = true;
        try {
            const response = await fetch(`/api/app-downloads?app=${encodeURIComponent(downloadCount.dataset.downloadCount)}`, { cache: 'no-store' });
            if (!response.ok) return;
            const data = await response.json();
            if (Number.isSafeInteger(data.downloads) && data.downloads >= 0) {
                downloadCount.textContent = data.downloads.toLocaleString();
            }
        } catch { /* Keep the last known total when offline. */ }
        finally { loadingCount = false; }
    };
    refreshDownloads();
    document.addEventListener('visibilitychange', refreshDownloads);
    window.addEventListener('pageshow', refreshDownloads);
    setInterval(refreshDownloads, 30000);
    document.querySelector('a.download-button')?.addEventListener('click', () => {
        [1000, 3000, 10000].forEach(delay => setTimeout(refreshDownloads, delay));
    });
}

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
