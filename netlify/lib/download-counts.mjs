const headers = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };

export async function increment(store, app) {
    // Conditional writes prevent simultaneous downloads from overwriting each other.
    for (let attempt = 0; attempt < 30; attempt++) {
        const current = await store.getWithMetadata(app, { type: 'json' });
        const count = (current?.data?.count ?? 0) + 1;
        const condition = current ? { onlyIfMatch: current.etag } : { onlyIfNew: true };
        const result = await store.setJSON(app, { count }, condition);
        if (result.modified) return count;
        await new Promise(resolve => setTimeout(resolve, 10 + Math.random() * 40));
    }
    throw new Error('Download counter is busy');
}

export function createHandler(getStore, catalog, logger = console) {
    return async request => {
        const url = new URL(request.url);
        const app = url.searchParams.get('app');
        if (!Object.hasOwn(catalog, app)) {
            return new Response(JSON.stringify({ error: 'Unknown app' }), { status: 404, headers });
        }
        if (!['GET', 'HEAD'].includes(request.method)) {
            return new Response(null, { status: 405, headers: { ...headers, Allow: 'GET, HEAD' } });
        }
        const download = url.searchParams.get('download') === '1';
        if (download && !catalog[app]) {
            return new Response(JSON.stringify({ error: 'App is under development' }), { status: 404, headers });
        }
        // Browsers and link preview tools must not count speculative requests.
        const prefetch = /prefetch|prerender/i.test(`${request.headers.get('purpose')} ${request.headers.get('sec-purpose')}`);
        try {
            if (request.method === 'HEAD') return new Response(null, { headers });
            if (download) {
                if (!prefetch) await increment(getStore(), app);
            } else {
                const count = await getStore().get(app, { type: 'json' });
                return new Response(JSON.stringify({ app, downloads: count?.count ?? 0 }), { headers });
            }
        } catch (error) {
            logger.error('App download counter unavailable', error);
            // A storage outage must never prevent downloading an APK.
            if (!download) return new Response(JSON.stringify({ error: 'Counter unavailable' }), { status: 503, headers });
        }
        return new Response(null, { status: 302, headers: { 'Cache-Control': 'no-store', Location: catalog[app] } });
    };
}
