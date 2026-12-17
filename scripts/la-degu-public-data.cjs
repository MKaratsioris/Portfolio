/* Public distribution bootstrap: restaurant menu only, never seeded staff data. */
(function (root) {
    function applyRestaurantSeed(db, seed) {
        for (const kind of ['recipes', 'drinks']) {
            for (const item of seed[kind]) {
                if (!db[kind].some(existing => existing.id === item.id)) db[kind].push(structuredClone(item));
            }
        }
        db.tastingMenu = structuredClone(seed.menu);
        db.restaurantVersion = seed.version;
        return false;
    }
    function prepareRestaurantUpdate(db, seed) {
        db.menuPages = structuredClone(seed.menuPages);
        db.restaurantUpdateVersion = 1;
        return false;
    }
    function preparePeople() { return false; }
    function ensureRestaurantAccount() { return false; }
    function seedPreviewContent() { return false; }
    function resetStaffExamples() { return false; }
    function replaceMenuCollections(db) { db.collectionRefreshVersion = 1; return false; }
    root.LaDeguPublic = { applyRestaurantSeed, prepareRestaurantUpdate, preparePeople, ensureRestaurantAccount, seedPreviewContent, resetStaffExamples, replaceMenuCollections };
    if (typeof module !== 'undefined') module.exports = root.LaDeguPublic;
})(globalThis);
