// P13 #50: budget wizard mengikuti kategori. Tanpa browser; hook useState dibuat minimal.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const React = require('react');
const load = require('./helpers/load-source.cjs');

function renderWizard() {
  const states = [];
  let cursor = 0;
  const mockReact = {
    ...React,
    useState(initial) {
      const i = cursor++;
      if (states.length <= i) states[i] = typeof initial === 'function' ? initial() : initial;
      return [states[i], (v) => { states[i] = typeof v === 'function' ? v(states[i]) : v; }];
    },
  };
  const Wizard = load('app/wizard/page.js', {
    react: mockReact,
    '@/lib/api': { scoreRecommendations: async () => ({ results: [] }) },
  }).default;
  const render = () => { cursor = 0; return Wizard(); };
  return { render, states };
}

function find(node, predicate) {
  if (!React.isValidElement(node)) return [];
  return [...(predicate(node) ? [node] : []), ...React.Children.toArray(node.props.children).flatMap((child) => find(child, predicate))];
}

const STEP_BUDGET = 2;
function session() {
  const { render, states } = renderWizard();
  render(); // render pertama menginisialisasi state
  return {
    states,
    select(category) {
      find(render(), (e) => typeof e.props.onSelect === 'function')[0].props.onSelect(category);
    },
    budget() {
      states[0] = STEP_BUDGET; // state 0 = currentStep
      const props = find(render(), (e) => typeof e.props.onChangeMin === 'function')[0].props;
      return [props.budgetMin, props.budgetMax];
    },
  };
}

const middlePreset = {
  tws: [1000000, 2500000],
  laptop: [10000000, 20000000],
  tablet: [7000000, 15000000],
  smartwatch: [3500000, 7000000],
};

for (const [category, expected] of Object.entries(middlePreset)) {
  test(`P13 #50: memilih ${category} mereset budget ke preset tengah kategori`, () => {
    const s = session();
    s.select(category);
    assert.deepEqual(s.budget(), expected);
  });
}

test('P13 #50: kembali ke smartphone dari kategori lain memakai preset tengah smartphone', () => {
  const s = session();
  s.select('tws');
  s.select('smartphone');
  assert.deepEqual(s.budget(), [4500000, 8000000]);
});

test('P13 #50: memilih ulang kategori yang sama tidak menimpa budget yang sudah diatur', () => {
  const s = session();
  s.states[2] = 3500000; // budgetMin
  s.states[3] = 9000000; // budgetMax
  s.select('smartphone');
  assert.deepEqual(s.budget(), [3500000, 9000000]);
});

test('P13 #50: budget hasil reset cocok dengan satu preset aktif dan sejajar langkah slider', () => {
  const { BUDGET_PRESETS, getDefaultBudget } = load('components/wizard/StepBudget.js');
  for (const category of Object.keys(BUDGET_PRESETS)) {
    const { min, max } = getDefaultBudget(category);
    assert.equal(BUDGET_PRESETS[category].filter((p) => p.min === min && p.max === max).length, 1, category);
    assert.equal(min % 100000, 0, category);
    assert.equal(max % 100000, 0, category);
  }
  assert.deepEqual(getDefaultBudget('tidak-dikenal'), getDefaultBudget('smartphone'));
});
