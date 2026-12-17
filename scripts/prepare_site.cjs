// Resolve APKs from Git LFS before publishing; never serve pointer text as a download.
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const apps = JSON.parse(fs.readFileSync(path.join(root, 'mobile-apps/manifest.json'), 'utf8'));
const files = apps.filter(app => app.apk).map(app => path.join(root, app.apk.replace(/^\//, '')));
function header(file) {
    const fd = fs.openSync(file, 'r');
    try {
        const bytes = Buffer.alloc(128);
        const length = fs.readSync(fd, bytes, 0, bytes.length, 0);
        return bytes.subarray(0, length);
    } finally { fs.closeSync(fd); }
}
if (files.some(file => !fs.existsSync(file) || header(file).toString().startsWith('version https://git-lfs.github.com/spec/'))) {
    const result = spawnSync('git', ['lfs', 'pull', '--include=mobile-apps/**/*.apk'], { cwd: root, stdio: 'inherit' });
    if (result.error || result.status !== 0) {
        throw new Error('Unable to fetch APKs from Git LFS. Enable GIT_LFS_ENABLED=true and GIT_LFS_FETCH_INCLUDE=*.apk in the Netlify environment settings.');
    }
}
for (const file of files) {
    if (!fs.existsSync(file) || !header(file).subarray(0, 4).equals(Buffer.from([0x50, 0x4b, 0x03, 0x04]))) {
        throw new Error(`Missing or invalid APK: ${path.relative(root, file)}`);
    }
}
console.log(`Ready to publish: ${files.length} APK files verified as binary archives.`);
