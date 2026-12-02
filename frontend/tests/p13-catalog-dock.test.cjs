const assert = require('node:assert/strict');
const { test } = require('node:test');
const React = require('react');
const loadSource = require('./helpers/load-source.cjs');

const item = (id, price = 1000000) => ({ id, name: `Produk ${id}`, price });

// Minimal hook runtime: real useState/useEffect semantics for one mounted component.
function mountHooks(render) {
  const states = [];
  const effects = [];
  const cleanups = [];
  let stateCursor = 0;
  let effectCursor = 0;
  const react = {
    ...React,
    useState: (initial) => {
      const index = stateCursor++;
      if (!(index in states)) states[index] = typeof initial === 'function' ? initial() : initial;
      return [states[index], (value) => { states[index] = typeof value === 'function' ? value(states[index]) : value; }];
    },
    useEffect: (setup) => {
      const index = effectCursor++;
      if (!effects[index]) effects[index] = setup;
    },
  };
  let tree;
  function rerender() {
    stateCursor = 0;
    effectCursor = 0;
    tree = render(react);
    effects.forEach((setup, index) => {
      if (setup && !cleanups[index]) cleanups[index] = { cleanup: setup() };
    });
    return tree;
  }
  rerender();
  return {
    rerender,
    unmount: () => cleanups.forEach((entry) => entry?.cleanup?.()),
  };
}

// Two browser tabs share one localStorage but each keeps its own memory and window.
function makeTab(store) {
  const listeners = [];
  const localStorage = {
    getItem: (key) => (store.has(key) ? store.get(key) : null),
    setItem: (key, value) => store.set(key, String(value)),
  };
  const win = {
    addEventListener: (type, fn) => listeners.push({ type, fn }),
    removeEventListener: (type, fn) => {
      const at = listeners.findIndex((entry) => entry.type === type && entry.fn === fn);
      if (at >= 0) listeners.splice(at, 1);
    },
  };
  const globals = { localStorage, window: win, queueMicrotask: (fn) => fn(), console: { warn() {} }, alert: () => {} };
  const hooks = mountHooks((react) => {
    const loaded = loadSource('context/CompareContext.js', { react }, globals);
    return loaded.CompareProvider({ children: null });
  });
  return {
    listeners,
    ctx: () => hooks.rerender().props.value,
    emit: (event) => listeners.filter((entry) => entry.type === 'storage').forEach((entry) => entry.fn(event)),
    unmount: hooks.unmount,
  };
}

const stored = (store) => JSON.parse(store.get('comparebuy_dock') || '[]').map((p) => p.id);
const ids = (list) => Array.from(list, (p) => p.id);

test('#51 dock: second tab writing does not overwrite the first tab (lost update)', () => {
  const store = new Map();
  const tabA = makeTab(store);
  const tabB = makeTab(store);
  tabA.ctx().addToCompare(item('sm-001'));
  // Tab B never received a storage event and still has an empty in-memory list.
  assert.equal(tabB.ctx().compareList.length, 0);
  tabB.ctx().addToCompare(item('sm-004'));
  assert.deepEqual(stored(store), ['sm-001', 'sm-004']);
  assert.deepEqual(ids(tabB.ctx().compareList), ['sm-001', 'sm-004']);
});

test('#51 dock: removal in a stale tab keeps products added by another tab', () => {
  const store = new Map();
  const tabA = makeTab(store);
  const tabB = makeTab(store);
  tabA.ctx().addToCompare(item('a'));
  tabB.ctx().addToCompare(item('b'));
  tabA.ctx().removeFromCompare('a');
  assert.deepEqual(stored(store), ['b']);
});

test('#51 dock: a storage event from another tab updates the open tab', () => {
  const store = new Map();
  const tabA = makeTab(store);
  const tabB = makeTab(store);
  assert.ok(tabA.listeners.some((entry) => entry.type === 'storage'), 'dock must listen to the storage event');
  tabB.ctx().addToCompare(item('sm-004'));
  tabA.emit({ key: 'comparebuy_dock' });
  assert.deepEqual(ids(tabA.ctx().compareList), ['sm-004']);
  tabA.emit({ key: 'other_key' });
  assert.deepEqual(ids(tabA.ctx().compareList), ['sm-004']);
  store.delete('comparebuy_dock');
  tabA.emit({ key: null });
  assert.equal(tabA.ctx().compareList.length, 0);
  const count = tabA.listeners.length;
  tabA.unmount();
  assert.equal(tabA.listeners.length, count - 1, 'listener must be removed on unmount');
});

test('#51 dock: storage content stays validated, deduplicated and capped at four', () => {
  const store = new Map();
  const tab = makeTab(store);
  store.set('comparebuy_dock', JSON.stringify([item('a'), item('a'), { id: 'bad' }, item('b'), item('c'), item('d'), item('e')]));
  tab.emit({ key: 'comparebuy_dock' });
  assert.deepEqual(ids(tab.ctx().compareList), ['a', 'b', 'c', 'd']);
  assert.equal(tab.ctx().addToCompare(item('z')), false);
  assert.deepEqual(ids(tab.ctx().compareList), ['a', 'b', 'c', 'd']);
  store.set('comparebuy_dock', '{broken');
  tab.ctx().addToCompare(item('y'));
  assert.deepEqual(ids(tab.ctx().compareList), ['a', 'b', 'c', 'd']);
});
