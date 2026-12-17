import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync, existsSync } from 'node:fs';
import Public from '../scripts/la-degu-public-data.cjs';

test('public bootstrap preserves menu data without importing staff or schedules', () => {
    const seed = { version: 'test-public', menu: { title: 'Menu' }, menuPages: [{ id: 'public-menu-page' }], recipes: [{ id: 'dish' }], drinks: [{ id: 'drink' }] };
    assert.deepEqual(Object.keys(seed).sort(), ['drinks', 'menu', 'menuPages', 'recipes', 'version']);
    const db = { accounts: [], chefs: [], months: {}, recipes: [], drinks: [] };
    for (const method of Object.values(Public)) assert.equal(method(db, seed), false);
    assert.deepEqual(db.accounts, []);
    assert.deepEqual(db.chefs, []);
    assert.deepEqual(db.months, {});
    assert.equal(db.menuPages.length, 1);
    Public.applyRestaurantSeed(db, seed);
    assert.equal(db.recipes.length, 0);
    assert.equal(db.drinks.length, 1);
    assert.deepEqual(db.tastingMenu, seed.menu);
    seed.menuPages.pop();
    assert.equal(db.menuPages.length, 1);
});

test('public bootstrap also loads as a browser script', () => {
    const context = vm.createContext({ structuredClone });
    vm.runInContext(readFileSync('scripts/la-degu-public-data.cjs', 'utf8'), context);
    const seed = { version: 'test-public', menu: { title: 'Menu' }, menuPages: [], recipes: [], drinks: [] };
    const db = { accounts: [], chefs: [], months: {}, recipes: [], drinks: [] };
    for (const method of Object.values(context.LaDeguPublic)) assert.equal(method(db, seed), false);
    assert.deepEqual(db.accounts, []);
});

test('browser bootstrap and generated engine work together without legacy staff imports', { skip: !existsSync('build/private/la-degu/public-engine.js') }, () => {
    const context = vm.createContext({ structuredClone });
    vm.runInContext(readFileSync('scripts/la-degu-public-data.cjs', 'utf8'), context);
    vm.runInContext(readFileSync('build/private/la-degu/public-engine.js', 'utf8'), context);
    const seed = JSON.parse(readFileSync('build/private/la-degu/public-menu.json', 'utf8'));
    const db = context.Roster.empty();
    for (const name of Object.keys(Public)) context.Roster[name](db, seed);
    assert.equal(Object.keys(db.months).length, 0);
    assert.equal(db.accounts.length, 0);
    assert.equal(db.chefs.length, 0);
    assert.equal(db.menuPages.length, 119);
    context.Roster.prepareMenuCatalogue(db, seed);
    context.Roster.prepareMenuCategories(db);
    assert.equal(db.recipes.length, 0);
    assert.ok(db.drinks.length > 0);
    const app = readFileSync('build/private/la-degu/public-app.js', 'utf8');
    assert.ok(app.includes("KEY='la-degu-public-v1'"));
    assert.ok(!app.includes("localStorage.getItem('ci-chef-roster-v1')"));
});
