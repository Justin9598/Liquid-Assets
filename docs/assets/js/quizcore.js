// Pour Decisions, the quiz logic (Plan 20 sections 2.3 and 3). Pure functions with no DOM, so Node runs them in the tests and the smoke check.
//
// A run is 8 questions drawn from the pool of 12 (every scale nudged by at least 2 of them). Each answer carries hidden nudges. The taste point
// starts every scale at 3, adds the nudges and clamps to 1 to 5. Drinks are matched by a weighted distance; a scale the answers pushed hard
// weighs more. A profile that is still an estimate costs 0.15, so researched profiles win a close call. A drink far from the middle of every scale costs up to 0.4
// (0.2 per point of average distance from 3), so two very bold drinks do not take over the results of every bold visitor.

export const SCALES = ['sweet', 'body', 'zing', 'aroma', 'fizz', 'funk'];
export const PER_RUN = 8;
export const MIN_COVER = 2;
export const ESTIMATE_PENALTY = 0.15;
export const EDGE_PENALTY = 0.2;
const clamp = (v) => Math.max(1, Math.min(5, v));

/** Which scales a question can move. */
export const touches = (q) => new Set(q.answers.flatMap((a) => Object.keys(a.nudge)));

/** True when the questions at `idx` nudge every scale at least MIN_COVER times between them. */
export function covers(questions, idx) {
  return SCALES.every((s) => idx.filter((i) => touches(questions[i]).has(s)).length >= MIN_COVER);
}

/** 8 question indexes drawn from the pool with `rand` (0 to 1), redrawn until every scale is covered twice. */
export function draw(questions, rand = Math.random) {
  const n = questions.length;
  for (let tries = 0; tries < 500; tries += 1) {
    const a = [...questions.keys()];
    for (let i = n - 1; i > 0; i -= 1) { const j = Math.floor(rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    const idx = a.slice(0, PER_RUN);
    if (covers(questions, idx)) return idx;
  }
  return [...questions.keys()].slice(0, PER_RUN);
}

/** What a visitor who answered at random would push each scale by, for these questions: the mean nudge of each question's answers, added up.
 * Some scales are nudged mostly upward (Bubbles) and some both ways, so without this a random run would drift. Taking it off puts an
 * average visitor at 3 on every scale, and only the choices they made move them. */
export function drift(questions, qs) {
  const out = Object.fromEntries(SCALES.map((s) => [s, 0]));
  for (const i of qs) for (const a of questions[i].answers) for (const [s, v] of Object.entries(a.nudge)) out[s] += v / questions[i].answers.length;
  return out;
}

/** picks: [{q: pool index, a: answer index}]. Returns the taste point, the push per scale (net of the drift) and the weight of each scale. */
export function taste(questions, picks) {
  const raw = Object.fromEntries(SCALES.map((s) => [s, 0]));
  for (const p of picks) for (const [s, v] of Object.entries(questions[p.q].answers[p.a].nudge)) raw[s] += v;
  const d = drift(questions, picks.map((p) => p.q));
  const net = Object.fromEntries(SCALES.map((s) => [s, raw[s] - d[s]]));
  const point = Object.fromEntries(SCALES.map((s) => [s, clamp(Math.round(3 + net[s]))]));
  const weight = Object.fromEntries(SCALES.map((s) => [s, 0.25 + 0.75 * Math.min(1, Math.abs(net[s]) / 3)]));
  return { point, net, weight };
}

/** Weighted distance from the taste point to a drink's profile, plus the edge and estimate penalties: the weighted mean of the gaps on the six scales.
 * (A weighted root of squares was tried first; it sent one researched drink to 18 percent of runs, and the plain mean gap spreads the picks.) */
export function distance(t, d) {
  let sum = 0; let w = 0;
  for (const s of SCALES) { sum += t.weight[s] * Math.abs(t.point[s] - d.profile[s]); w += t.weight[s]; }
  const edge = SCALES.reduce((n, s) => n + Math.abs(d.profile[s] - 3), 0) / SCALES.length;     // 0 for a drink at 3 everywhere, 2 at the far edge of all six
  return sum / w + EDGE_PENALTY * edge + (d.profileEstimated ? ESTIMATE_PENALTY : 0);
}

/** The archetype whose centre is nearest to the taste point (plain distance; ties go to the earlier one). */
export function archetype(archetypes, point) {
  let best = null; let bd = Infinity;
  for (const a of archetypes) {
    const d = SCALES.reduce((n, s) => n + (point[s] - a.centre[s]) ** 2, 0);
    if (d < bd - 1e-9) { bd = d; best = a; }
  }
  return best;
}

const byScore = (a, b) => a.dist - b.dist || (a.d.id < b.d.id ? -1 : 1);

/** Every drink with a profile, nearest first: [{d, dist}]. */
export function rank(t, drinks) {
  return drinks.filter((d) => d.profile).map((d) => ({ d, dist: distance(t, d) })).sort(byScore);
}

/** How many scales a drink differs from the taste point by 2 or more. */
export const bigGaps = (t, d) => SCALES.filter((s) => Math.abs(t.point[s] - d.profile[s]) >= 2);

/** The wildcard: the best match outside the top picks among drinks that differ by 2 or more on exactly one scale. When no drink does, the
 * one with the fewest big gaps (the nearest to exactly one) that is still close. Never null while there are more drinks than picks. */
export function wildcard(t, ranked, taken) {
  const rest = ranked.filter((r) => !taken.has(r.d.id));
  const exactly = rest.find((r) => bigGaps(t, r.d).length === 1);
  if (exactly) return { ...exactly, scale: bigGaps(t, exactly.d)[0] };
  let best = null; let bs = Infinity;
  for (const r of rest) {
    const gaps = bigGaps(t, r.d);
    const s = Math.abs(gaps.length - 1) * 10 + r.dist;
    if (s < bs) { bs = s; best = { ...r, scale: gaps[0] || SCALES.reduce((m, k) => (Math.abs(t.point[k] - r.d.profile[k]) > Math.abs(t.point[m] - r.d.profile[m]) ? k : m), SCALES[0]) }; }
  }
  return best;
}

/** The whole result for a set of picks: the taste point, its archetype, the top 3, the wildcard and the 12 nearest. */
export function result(quiz, drinks, picks) {
  const t = taste(quiz.questions, picks);
  const ranked = rank(t, drinks);
  const top = ranked.slice(0, 3);
  const wild = wildcard(t, ranked, new Set(top.map((r) => r.d.id)));
  return { t, archetype: archetype(quiz.archetypes, t.point), top, wild, nearest: ranked.slice(0, 12) };
}

// ---- the one line of "why" on a result card ------------------------------------------------------------------------------------------

const WORDS = {
  sweet: ['', 'lusciously sweet', 'gently sweet', 'balanced', 'crisp and dry', 'bone dry'],
  body: ['', 'featherlight', 'light', 'medium-bodied', 'rich', 'full and velvety'],
  zing: ['', 'soft', 'mellow', 'lively', 'bright and sharp', 'electric'],
  aroma: ['', 'floral and fruity', 'fruity', 'easygoing', 'savoury', 'earthy and savoury'],
  fizz: ['', 'still', 'a touch lively', 'softly fizzing', 'bubbly', 'properly fizzy'],
  funk: ['', 'clean', 'tidy', 'a bit wild', 'funky', 'gloriously wild'],
};
export const scaleWord = (scale, score) => WORDS[scale][score];

const MORE = { sweet: ['sweeter', 'drier'], body: ['lighter', 'richer'], zing: ['softer', 'zingier'], aroma: ['fruitier', 'more savoury'], fizz: ['less fizzy', 'fizzier'], funk: ['cleaner', 'funkier'] };

/** The wildcard's line: it names the scale that differs, in plain words. "much" for a gap of 2, "far" for 3 or more: "Close to your shape, but
 * much fizzier" or "Close to your shape, but far more savoury". */
export function wildcardWhy(t, d, scale) {
  const gap = d.profile[scale] - t.point[scale];
  const word = MORE[scale][gap > 0 ? 1 : 0];
  return `Close to your shape, but ${Math.abs(gap) >= 3 ? 'far' : 'much'} ${word}`;
}

/** "Bright and sharp, with a savoury edge": the two scales where the drink is closest to the visitor, weighted by how much the visitor cared.
 * Scales that sit in the middle for both are not interesting, so a scale the visitor pushed counts for more. */
export function why(t, d) {
  const ranked = SCALES.map((s) => ({ s, score: Math.abs(t.point[s] - d.profile[s]) - t.weight[s] * 0.6 - (Math.abs(d.profile[s] - 3) >= 1 ? 0.3 : 0) }))
    .sort((a, b) => a.score - b.score);
  const [a, b] = ranked;
  const first = scaleWord(a.s, d.profile[a.s]);
  const text = `${first[0].toUpperCase()}${first.slice(1)}, with ${/^[aeiou]/.test(scaleWord(b.s, d.profile[b.s])) ? 'an' : 'a'} ${scaleWord(b.s, d.profile[b.s])} edge`;
  return text;
}

// ---- the share code ------------------------------------------------------------------------------------------------------------------
// One character per question asked, in the order asked: (pool index * 4 + answer index) in a 62-letter alphabet. It holds the answers, not the visitor.

const ALPHABET = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ';

export function encode(picks) {
  return picks.map((p) => ALPHABET[p.q * 4 + p.a]).join('');
}

/** The picks for a code, or null when the code does not belong to this question pool. */
export function decode(questions, code) {
  if (typeof code !== 'string' || code.length !== PER_RUN) return null;
  const picks = [];
  const seen = new Set();
  for (const ch of code) {
    const n = ALPHABET.indexOf(ch);
    if (n < 0) return null;
    const p = { q: Math.floor(n / 4), a: n % 4 };
    if (p.q >= questions.length || seen.has(p.q)) return null;
    seen.add(p.q);
    picks.push(p);
  }
  return picks;
}
