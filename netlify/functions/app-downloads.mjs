import { getStore } from '@netlify/blobs';
import catalog from '../lib/download-catalog.json' with { type: 'json' };
import { createHandler } from '../lib/download-counts.mjs';

export default createHandler(
    () => getStore({ name: 'mobile-app-downloads', consistency: 'strong' }),
    catalog,
);
