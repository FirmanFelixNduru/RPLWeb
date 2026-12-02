// Harness minimal untuk merender komponen client dengan hook (useState/useRef/useEffect/useMemo/useCallback)
// tanpa browser. Komponen dimuat lewat load-source.cjs; `render()` menjalankan ulang komponen sampai state stabil.
const React = require('react');
const load = require('./load-source.cjs');

module.exports = function createHarness(entry, overrides = {}, globals = {}, props = {}) {
  const states = [];
  const refs = [];
  const effects = [];
  const memos = [];
  let cursor = { state: 0, ref: 0, effect: 0, memo: 0 };
  let dirty = false;
  let tree = null;

  const changed = (prev, deps) => !prev || !deps || deps.some((d, i) => !Object.is(d, prev.deps[i]));
  const mockReact = {
    ...React,
    useState(initial) {
      const i = cursor.state++;
      if (states.length <= i) states[i] = typeof initial === 'function' ? initial() : initial;
      return [states[i], (value) => {
        const next = typeof value === 'function' ? value(states[i]) : value;
        if (!Object.is(states[i], next)) { states[i] = next; dirty = true; }
      }];
    },
    useRef(initial) {
      const i = cursor.ref++;
      if (!refs[i]) refs[i] = { current: initial };
      return refs[i];
    },
    useEffect(setup, deps) {
      const i = cursor.effect++;
      if (changed(effects[i], deps)) effects[i] = { setup, deps, cleanup: effects[i]?.cleanup, pending: true };
    },
    useMemo(fn, deps) {
      const i = cursor.memo++;
      if (changed(memos[i], deps)) memos[i] = { value: fn(), deps };
      return memos[i].value;
    },
    useCallback(fn, deps) {
      const i = cursor.memo++;
      if (changed(memos[i], deps)) memos[i] = { value: fn, deps };
      return memos[i].value;
    },
  };

  const Component = load(entry, { react: mockReact, ...overrides }, globals).default;

  function render() {
    for (let pass = 0; pass < 25; pass += 1) {
      dirty = false;
      cursor = { state: 0, ref: 0, effect: 0, memo: 0 };
      tree = Component(props);
      for (const effect of effects) {
        if (!effect?.pending) continue;
        effect.pending = false;
        effect.cleanup?.();
        effect.cleanup = effect.setup();
      }
      if (!dirty) return tree;
    }
    throw new Error('Terlalu banyak render ulang di harness');
  }

  render();
  return {
    get tree() { return tree; },
    states,
    render,
    // Tunggu microtask/promise selesai lalu render ulang.
    async settle() { await new Promise((resolve) => setImmediate(resolve)); return render(); },
    unmount() { effects.forEach((effect) => effect?.cleanup?.()); },
  };
};

module.exports.find = function find(node, predicate) {
  if (!React.isValidElement(node)) return [];
  return [...(predicate(node) ? [node] : []), ...React.Children.toArray(node.props.children).flatMap((child) => find(child, predicate))];
};

module.exports.text = function text(node) {
  if (!React.isValidElement(node)) return node == null || typeof node === 'boolean' ? '' : String(node);
  return React.Children.toArray(node.props.children).map(text).join('');
};
