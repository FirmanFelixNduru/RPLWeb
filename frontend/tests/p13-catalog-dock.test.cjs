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
  const alerts = [];
  const globals = { localStorage, window: win, queueMicrotask: (fn) => fn(), console: { warn() {} }, alert: (message) => alerts.push(message) };
  const hooks = mountHooks((react) => {
    const loaded = loadSource('context/CompareContext.js', { react }, globals);
    return loaded.CompareProvider({ children: null });
  });
  return {
    listeners,
    alerts,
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

const FULL_MESSAGE = 'Dock penuh: maksimal 4 produk. Hapus salah satu produk untuk menambah yang lain.';
const buttonsByText = (tree, label) => findAll(tree, (node) => node.type === 'button' && textOf(node) === label);

test('#56 dock: adding a fifth product is refused without alert() and reports a full dock', () => {
  const store = new Map();
  const tab = makeTab(store);
  for (const id of ['a', 'b', 'c']) tab.ctx().addToCompare(item(id));
  assert.equal(tab.ctx().isCompareFull, false);
  tab.ctx().addToCompare(item('d'));
  assert.equal(tab.ctx().isCompareFull, true);
  assert.equal(tab.ctx().compareFullMessage, FULL_MESSAGE);
  assert.equal(tab.ctx().addToCompare(item('e')), false);
  assert.deepEqual(ids(tab.ctx().compareList), ['a', 'b', 'c', 'd']);
  assert.equal(tab.alerts.length, 0, 'alert() must not be used');
  tab.ctx().removeFromCompare('a');
  assert.equal(tab.ctx().isCompareFull, false);
});

test('#56 modal: product already in the dock offers the real action, Hapus dari Dock', () => {
  const calls = [];
  const modal = mountModal(modalContext({ isInCompare: () => true, addToCompare: (p) => calls.push(p.id) }));
  const tree = modal.render();
  assert.equal(buttonsByText(tree, 'Hapus dari Dock').length, 2, 'desktop and mobile buttons');
  assert.equal(buttonsByText(tree, 'Tersimpan di Dock').length + buttonsByText(tree, 'Tersimpan di Dock Komparasi').length, 0);
  buttonsByText(tree, 'Hapus dari Dock')[0].props.onClick();
  assert.deepEqual(calls, ['pixel']);
});

test('#56 modal: full dock disables Tambah ke Komparasi and announces it inline via aria-live', () => {
  const modal = mountModal(modalContext({ isCompareFull: true, compareFullMessage: FULL_MESSAGE }));
  const tree = modal.render();
  const add = buttonsByText(tree, 'Tambah ke Komparasi');
  assert.equal(add.length, 2);
  for (const button of add) {
    assert.equal(button.props.disabled, true);
    assert.equal(button.props['aria-describedby'], 'product-dock-status');
  }
  const status = findAll(tree, (node) => node.props.id === 'product-dock-status')[0];
  assert.equal(status.props.role, 'status');
  assert.equal(status.props['aria-live'], 'polite');
  assert.equal(textOf(status), FULL_MESSAGE);
});

test('#56 modal: a full dock does not block removing the product already in it; free dock keeps add enabled', () => {
  const inDock = buttonsByText(mountModal(modalContext({ isCompareFull: true, isInCompare: () => true })).render(), 'Hapus dari Dock');
  assert.equal(inDock.length, 2);
  for (const button of inDock) assert.ok(!button.props.disabled);
  const free = mountModal(modalContext({ isCompareFull: false }));
  const tree = free.render();
  for (const button of buttonsByText(tree, 'Tambah ke Komparasi')) assert.ok(!button.props.disabled);
  assert.equal(textOf(findAll(tree, (node) => node.props.id === 'product-dock-status')[0]), '');
});

function renderCard(context) {
  const ProductCard = loadSource('components/catalog/ProductCard.js', {
    '@/context/CompareContext': { useCompare: () => context },
  }).default;
  const tree = ProductCard({ product: { ...modalProduct('card-1'), specs: {}, scores: {} } });
  return findAll(tree, (node) => node.type === 'button' && Object.hasOwn(node.props, 'aria-pressed'))[0];
}

test('#56 card: the add button is disabled when the dock is full, but the in-dock card can still remove', () => {
  const base = { addToCompare() {}, openProductModal() {}, compareFullMessage: FULL_MESSAGE };
  assert.equal(renderCard({ ...base, isInCompare: () => false, isCompareFull: true }).props.disabled, true);
  assert.ok(!renderCard({ ...base, isInCompare: () => false, isCompareFull: false }).props.disabled);
  assert.ok(!renderCard({ ...base, isInCompare: () => true, isCompareFull: true }).props.disabled);
});

test('#56 floating dock: shows an aria-live status with the message only when the dock is full', () => {
  const render = (isCompareFull) => loadSource('components/layout/FloatingDock.js', {
    'next/link': { __esModule: true, default: () => null },
    'next/navigation': { usePathname: () => '/catalog' },
    '@/context/CompareContext': { useCompare: () => ({
      compareList: [item('a')], removeFromCompare() {}, clearCompare() {}, isCompareFull, compareFullMessage: FULL_MESSAGE,
    }) },
  }).default();
  for (const [full, expected] of [[true, FULL_MESSAGE], [false, '']]) {
    const status = findAll(render(full), (node) => node.props.role === 'status')[0];
    assert.equal(status.props['aria-live'], 'polite');
    assert.equal(textOf(status), expected);
  }
});

// ---- #57 catalog brand scope ----
const catalogItem = (id, brand, category, price = 5000000) => ({
  id, brand, category, price, name: `${brand} ${id}`, description: 'Deskripsi', tags: [],
});
const CATALOG = [
  catalogItem('sm-1', 'Samsung', 'smartphone'),
  catalogItem('sm-2', 'Xiaomi', 'smartphone'),
  catalogItem('lp-1', 'Lenovo', 'laptop'),
  catalogItem('lp-2', 'Apple', 'laptop'),
  catalogItem('tw-1', 'Sony', 'tws'),
];

function pageTree(products, states = {}, onState = () => {}) {
  let index = 0;
  const values = { 0: products, 1: false, ...states };
  const Page = loadSource('app/catalog/page.js', {
    react: {
      ...React,
      useState: (initial) => {
        const at = index++;
        return [Object.hasOwn(values, at) ? values[at] : initial, (value) => onState(at, value)];
      },
      useEffect: () => {},
      useMemo: (compute) => compute(),
      useRef: (current) => ({ current }),
    },
    'next/navigation': { usePathname: () => '/catalog' },
    '@/lib/api': { getProducts: () => { throw new Error('Unexpected API request'); } },
    '@/context/CompareContext': { useCompare: () => ({ compareList: [] }) },
  }).default;
  return Page();
}
const desktopFilter = (tree) => findAll(tree, (node) => typeof node.type === 'function' && node.props.onResetFilters)[0];
const toPlain = (list) => Array.from(list);

test('#57 catalog: brand options are scoped to the selected category', () => {
  const all = desktopFilter(pageTree(CATALOG)).props;
  assert.deepEqual(toPlain(all.availableBrands), ['Apple', 'Lenovo', 'Samsung', 'Sony', 'Xiaomi']);
  const laptop = desktopFilter(pageTree(CATALOG, { 3: 'laptop' })).props;
  assert.deepEqual(toPlain(laptop.availableBrands), ['Apple', 'Lenovo']);
  assert.deepEqual(toPlain(laptop.brands), ['Apple', 'Lenovo', 'Samsung', 'Sony', 'Xiaomi'], 'all brands stay listed');
});

test('#57 catalog: brand buttons without products in the category are disabled, the others stay active', () => {
  const FilterPanel = loadSource('components/catalog/FilterPanel.js').default;
  const render = (extra) => FilterPanel({
    selectedCategory: 'laptop', selectedBrand: '', selectedPriceRange: { min: 0, max: null }, sortBy: 'score',
    brands: ['Apple', 'Lenovo', 'Samsung'], availableBrands: ['Apple', 'Lenovo'], totalFound: 2, ...extra,
  });
  const brandButton = (tree, name) => findAll(findAll(tree, (node) => node.props['aria-label'] === 'Merek / Brand')[0],
    (node) => node.type === 'button' && textOf(node) === name)[0];
  const tree = render();
  assert.equal(brandButton(tree, 'Samsung').props.disabled, true);
  assert.equal(brandButton(tree, 'Lenovo').props.disabled, false);
  assert.equal(brandButton(tree, 'Semua Brand').props.disabled, undefined);
  // Without scoping information (legacy callers) every brand stays enabled.
  assert.equal(brandButton(render({ availableBrands: null }), 'Samsung').props.disabled, false);
  // The currently selected brand is never disabled, so it can always be cleared.
  assert.equal(brandButton(render({ selectedBrand: 'Samsung' }), 'Samsung').props.disabled, false);
});

test('#57 catalog: changing category clears a brand that has no products there, keeps a compatible one', () => {
  const calls = [];
  const choose = (states, category) => {
    calls.length = 0;
    desktopFilter(pageTree(CATALOG, states, (i, v) => calls.push([i, v]))).props.onSelectCategory(category);
    return calls.map(([i, v]) => `${i}:${v}`);
  };
  assert.deepEqual(choose({ 4: 'Samsung' }, 'laptop'), ['3:laptop', '4:']);
  assert.deepEqual(choose({ 4: 'Samsung' }, 'smartphone'), ['3:smartphone']);
  assert.deepEqual(choose({ 4: 'Samsung' }, ''), ['3:']);
  assert.deepEqual(choose({}, 'laptop'), ['3:laptop']);
});

test('#57 catalog: Laptop then Samsung can no longer end in an empty result', () => {
  // The only reachable brands under Laptop are brands that have laptops.
  const props = desktopFilter(pageTree(CATALOG, { 3: 'laptop' })).props;
  for (const brand of props.brands.filter((b) => props.availableBrands.includes(b))) {
    const shown = findAll(pageTree(CATALOG, { 3: 'laptop', 4: brand }), (n) => typeof n.type === 'function' && n.props.product);
    assert.ok(shown.length > 0, brand);
  }
});

test('#57 catalog: active-filter badge shows the clean category label', () => {
  const tree = pageTree(CATALOG, { 3: 'tws' });
  const badge = findAll(tree, (node) => node.type === 'span' && textOf(node).startsWith('Kategori:'))[0];
  assert.match(textOf(badge), /^Kategori: TWS \/ Audio/);
  assert.ok(!textOf(badge).includes('tws'));
  const remove = findAll(badge, (node) => node.type === 'button')[0];
  assert.equal(remove.props['aria-label'], 'Hapus filter kategori: TWS / Audio');
  const laptop = findAll(pageTree(CATALOG, { 3: 'laptop' }), (node) => node.type === 'span' && textOf(node).startsWith('Kategori:'))[0];
  assert.match(textOf(laptop), /^Kategori: Laptop/);
});
