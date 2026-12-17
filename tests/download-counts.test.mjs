import test from 'node:test';
import assert from 'node:assert/strict';
import { createHandler } from '../netlify/lib/download-counts.mjs';

function fixture() {
    const entries = new Map();
    let revision = 0;
    const store = {
        async getWithMetadata(key) { return structuredClone(entries.get(key) ?? null); },
        async get(key) { return structuredClone(entries.get(key)?.data ?? null); },
        async setJSON(key, data, options) {
            const existing = entries.get(key);
            if ((options.onlyIfNew && existing) || (options.onlyIfMatch && options.onlyIfMatch !== existing?.etag)) return { modified: false };
            entries.set(key, { data, etag: String(++revision) });
            return { modified: true, etag: String(revision) };
        },
    };
    const handler = createHandler(() => store, { tasks: '/mobile-apps/tasks/tasks.apk', calendar: '/mobile-apps/calendar/calendar.apk', secretary: null });
    const request = (query, options) => handler(new Request(`https://example.com/api/app-downloads?${query}`, options));
    return { request };
}

test('download requests persist across visitors and stay independent for each app', async () => {
    const { request } = fixture();
    assert.deepEqual(await (await request('app=tasks')).json(), { app: 'tasks', downloads: 0 });
    for (let i = 0; i < 2; i++) {
        const response = await request('app=tasks&download=1');
        assert.equal(response.status, 302);
        assert.equal(response.headers.get('Location'), '/mobile-apps/tasks/tasks.apk');
        assert.equal(response.headers.get('Cache-Control'), 'no-store');
    }
    await request('app=calendar&download=1');
    assert.equal((await (await request('app=tasks')).json()).downloads, 2);
    assert.equal((await (await request('app=calendar')).json()).downloads, 1);
});

test('simultaneous downloads do not lose increments', async () => {
    const { request } = fixture();
    const responses = await Promise.all(Array.from({ length: 20 }, () => request('app=tasks&download=1')));
    assert.ok(responses.every(r => r.status === 302));
    assert.equal((await (await request('app=tasks')).json()).downloads, 20);
});

test('page reads, HEAD, prefetch, unavailable apps and invalid names never increment', async () => {
    const { request } = fixture();
    await request('app=tasks');
    await request('app=tasks&download=1', { method: 'HEAD' });
    await request('app=tasks&download=1', { headers: { 'Sec-Purpose': 'prefetch' } });
    assert.equal((await request('app=secretary&download=1')).status, 404);
    assert.equal((await request('app=__proto__&download=1')).status, 404);
    assert.equal((await request('app=tasks', { method: 'POST' })).status, 405);
    assert.equal((await (await request('app=tasks')).json()).downloads, 0);
});

test('storage failure preserves the download redirect without inventing a count', async () => {
    const handler = createHandler(() => { throw new Error('offline'); }, { tasks: '/mobile-apps/tasks/tasks.apk' }, { error() {} });
    assert.equal((await handler(new Request('https://example.com?app=tasks&download=1'))).status, 302);
    assert.equal((await handler(new Request('https://example.com?app=tasks'))).status, 503);
});
