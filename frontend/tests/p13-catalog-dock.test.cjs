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
  let dirty = false;
  const react = {
    ...React,
    useState: (initial) => {
      const index = stateCursor++;
      if (!(index in states)) states[index] = typeof initial === 'function' ? initial() : initial;
      return [states[index], (value) => {
        const next = typeof value === 'function' ? value(states[index]) : value;
        if (!Object.is(next, states[index])) dirty = true;
        states[index] = next;
      }];
    },
    useEffect: (setup) => {
      const index = effectCursor++;
      if (!effects[index]) effects[index] = setup;
    },
  };
  let tree;
  function rerender() {
    // React re-renders immediately after a state update made during render.
    for (let pass = 0; pass === 0 || (dirty && pass < 25); pass++) {
      dirty = false;
      stateCursor = 0;
      effectCursor = 0;
      tree = render(react);
    }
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

// ---- shared helpers for element-tree assertions ----
function walk(node, visit) {
  if (Array.isArray(node)) return node.forEach((child) => walk(child, visit));
  if (!React.isValidElement(node)) return;
  visit(node);
  walk(node.props.children, visit);
}
function findAll(tree, predicate) {
  const found = [];
  walk(tree, (node) => { if (predicate(node)) found.push(node); });
  return found;
}
function textOf(node) {
  if (typeof node === 'string' || typeof node === 'number') return String(node);
  if (Array.isArray(node)) return node.map(textOf).join('');
  return React.isValidElement(node) ? textOf(node.props.children) : '';
}

function mountModal(contextValue) {
  const tabStub = (name) => ({ __esModule: true, default: Object.defineProperty(() => null, 'name', { value: name }) });
  const state = { context: contextValue };
  const hooks = mountHooks((react) => loadSource('components/product/ProductModal.js', {
    react,
    '@/context/CompareContext': { useCompare: () => state.context },
    '@/lib/useModalDialog': { useModalDialog: () => ({ dialogRef: { current: null }, titleRef: { current: null } }) },
    './TabSpecs': tabStub('TabSpecs'),
    './TabReviews': tabStub('TabReviews'),
    './TabWarranty': tabStub('TabWarranty'),
    './TabValue': tabStub('TabValue'),
  }).default());
  const render = () => hooks.rerender();
  return {
    state,
    render,
    activeTab: () => {
      const tree = render();
      if (!tree) return null;
      const body = findAll(tree, (node) => node.props.role === 'region')[0];
      return findAll(body, (node) => typeof node.type === 'function').map((node) => node.type.name)[0];
    },
    clickTab: (label) => {
      const button = findAll(render(), (node) => node.type === 'button' && textOf(node) === label)[0];
      button.props.onClick();
    },
  };
}

const modalProduct = (id) => ({ id, name: `Produk ${id}`, brand: 'Brand', category: 'smartphone', price: 1000000 });
const modalContext = (extra = {}) => ({
  activeProductModal: modalProduct('pixel'), closeProductModal() {}, addToCompare() {}, isInCompare: () => false, ...extra,
});

test('#55 modal: opening a different product resets the tab to Spesifikasi', () => {
  const modal = mountModal(modalContext());
  assert.equal(modal.activeTab(), 'TabSpecs');
  modal.clickTab('Garansi & Purna Jual');
  assert.equal(modal.activeTab(), 'TabWarranty');
  modal.state.context = modalContext({ activeProductModal: modalProduct('iphone') });
  assert.equal(modal.activeTab(), 'TabSpecs');
});

test('#55 modal: closing and reopening resets the tab; switching tabs inside one product still works', () => {
  const modal = mountModal(modalContext());
  modal.clickTab('User Experience & Review');
  assert.equal(modal.activeTab(), 'TabReviews');
  modal.clickTab('Marketplace Live & Value');
  assert.equal(modal.activeTab(), 'TabValue');
  modal.state.context = modalContext({ activeProductModal: null });
  assert.equal(modal.render(), null);
  modal.state.context = modalContext();
  assert.equal(modal.activeTab(), 'TabSpecs');
});
