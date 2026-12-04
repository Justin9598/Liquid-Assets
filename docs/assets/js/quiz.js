// Pour Decisions, the flavour quiz page (Plan 20 section 2 and 3). `#/quiz` asks 8 questions, one per screen; `#/quiz/r/<code>` shows the
// result for a set of answers. Everything runs in the browser: nothing is sent anywhere and nothing is stored. The logic is in quizcore.js.
import { cardHTML } from './cards.js';
import { getJSON } from './data.js';
import { icon } from './icons.js';
import { PER_RUN, decode, draw, encode, result, scaleWord, why } from './quizcore.js';
import { RAYS, raysSVG } from './rays.js';
import { crumbsHTML } from './shell.js';
import { $, $$, esc, setTitle } from './util.js';

const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const KEYCAP = ['A', 'B', 'C', 'D'];

function progressHTML(step) {
  const sq = Array.from({ length: PER_RUN }, (_, i) => `<span class="qp-sq${i < step ? ' done' : i === step ? ' now' : ''}"></span>`).join('');
  return `<div class="qp" role="progressbar" aria-label="Question ${step + 1} of ${PER_RUN}" aria-valuemin="1" aria-valuemax="${PER_RUN}" aria-valuenow="${step + 1}">${sq}</div>`;
}

/** The shape, with its six scores as a text list under it. */
export function shapeBlock(profile, opts = {}) {
  const list = RAYS.map((r) => `<li><span>${esc(r.name)}</span> <b class="num">${profile[r.key]}</b></li>`).join('');
  return `${raysSVG(profile, opts)}${opts.list === false ? '' : `<ul class="rays-list">${list}</ul>`}`;
}

export async function mount(root, ctx) {
  const [quiz] = await Promise.all([getJSON('quiz.json')]);
  const { ix } = ctx;
  const code = ctx.segs[0] === 'quiz' && ctx.segs[1] === 'r' ? ctx.segs[2] : null;
  const shared = code ? decode(quiz.questions, code) : null;
  if (shared) return showResult(root, ctx, quiz, shared);
  return play(root, ctx, quiz);
}

// ---- the questions ---------------------------------------------------------------------------------------------------------------------

function play(root, ctx, quiz) {
  setTitle('Pour Decisions');
  const order = draw(quiz.questions);
  const picks = [];
  let step = -1;                                          // -1 is the start screen
  root.innerHTML = `${crumbsHTML([{ label: 'Pour Decisions' }])}<div class="wrap page quiz" id="quiz"></div>`;
  const host = $('#quiz', root);

  function start() {
    host.innerHTML = `<section class="box quiz-card quiz-start">
  <p class="quiz-kicker">The flavour quiz</p>
  <h1 class="quiz-q" tabindex="-1">Pour Decisions</h1>
  <p class="quiz-lede">Eight silly questions. No right answers, no wrong ones. At the end you get a flavour personality and a few bottles from the log that match it.</p>
  <p><button type="button" class="btn quiz-go" id="quiz-go">Start ${icon('arrow-right', 18)}</button></p>
</section>`;
    $('#quiz-go', host).addEventListener('click', () => ask(0));
    $('h1', host).focus({ preventScroll: true });
  }

  function ask(i) {
    step = i;
    const q = quiz.questions[order[i]];
    host.innerHTML = `<section class="box quiz-card" aria-labelledby="quiz-q">
  ${progressHTML(i)}
  <h1 class="quiz-q" id="quiz-q" tabindex="-1"><span class="quiz-n">${i + 1}/${PER_RUN}</span> ${esc(q.text)}</h1>
  <div class="quiz-answers" role="group" aria-labelledby="quiz-q">${q.answers.map((a, k) => `<button type="button" class="quiz-a" data-a="${k}">
    <span class="quiz-ic">${icon(a.icon, 34)}</span><span class="quiz-at">${esc(a.text)}</span><span class="quiz-key" aria-hidden="true">${KEYCAP[k]}</span></button>`).join('')}</div>
  <p class="quiz-nav"><button type="button" class="btn btn--plain btn--small" id="quiz-back">${icon('caret-left', 16)} Back</button></p>
</section>`;
    $$('.quiz-a', host).forEach((b) => b.addEventListener('click', () => choose(b, q, i)));
    $('#quiz-back', host).addEventListener('click', () => (i === 0 ? start() : (picks.pop(), ask(i - 1))));
    $('#quiz-q', host).focus({ preventScroll: true });
  }

  let busy = false;
  function choose(btn, q, i) {
    if (busy) return;
    busy = true;
    picks[i] = { q: order[i], a: +btn.dataset.a };
    picks.length = i + 1;
    $$('.quiz-a', host).forEach((b) => { b.disabled = b !== btn; });
    btn.classList.add('stamped');
    const go = () => {
      busy = false;
      if (i + 1 < PER_RUN) ask(i + 1);
      else location.hash = `#/quiz/r/${encode(picks)}`;
    };
    if (reduced()) go(); else setTimeout(go, 380);
  }

  start();
  return {};
}

// ---- the result ------------------------------------------------------------------------------------------------------------------------

function showResult(root, ctx, quiz, picks) {
  const { ix } = ctx;
  setTitle('Your flavour shape');
  const res = result(quiz, ix.drinks, picks);
  const { t, archetype: arch, top, wild, nearest } = res;
  const code = encode(picks);
  const link = `${location.origin}${location.pathname}#/quiz/r/${code}`;

  const match = (r, opts = {}) => {
    const d = r.d;
    const cap = opts.wild ? `One to stretch you: ${scaleWord(r.scale, d.profile[r.scale])} where you lean the other way` : why(t, d);
    return `<li class="match${opts.wild ? ' match--wild' : ''}" data-id="${esc(d.id)}">
  ${cardHTML(d, ix, { level: 3 })}
  <div class="match-why box">${opts.wild ? `<span class="chip chip--wild">One to stretch you</span>` : ''}<p>${esc(cap)}</p>
    <div class="match-rays">${raysSVG(t.point, { size: 64, mark: d.profile, estimated: d.profileEstimated, title: `Your shape, with this drink's scores marked. ${`Flavour: ${RAYS.map((x) => `${x.name.toLowerCase()} ${d.profile[x.key]}`).join(', ')}`}` })}
    <span class="match-legend">Filled: you. Outlined: this drink.</span></div></div>
</li>`;
  };

  root.innerHTML = `${crumbsHTML([{ label: 'Pour Decisions', href: '#/quiz' }, { label: 'Your result' }])}
<div class="wrap page quiz quiz--result">
  <section class="box quiz-card quiz-arch">
    <p class="quiz-kicker">You are</p>
    <h1 class="quiz-q" tabindex="-1">${esc(arch.name)}</h1>
    <p class="quiz-lines">${arch.lines.map(esc).join('<br>')}</p>
    <div class="quiz-btns">
      <button type="button" class="btn" id="quiz-share">${icon('link', 18)} Share</button>
      <a class="btn btn--plain" href="#/quiz">${icon('caret-left', 16)} Retake</a>
      <button type="button" class="btn btn--plain" id="quiz-more" aria-expanded="false" aria-controls="quiz-near">See all drinks like this</button>
    </div>
    <p class="quiz-copied mono" id="quiz-copied" role="status" aria-live="polite"></p>
  </section>
  <section class="block" aria-labelledby="h-shape">
    <h2 class="sec-h" id="h-shape">Your flavour shape</h2>
    <div class="box spec spec--flavour quiz-shape">${shapeBlock(t.point, { size: 280 })}</div>
  </section>
  <section class="block" aria-labelledby="h-top">
    <h2 class="sec-h" id="h-top">Your top 3 matches</h2>
    <ol class="matches">${top.map((r) => match(r)).join('')}${wild ? match(wild, { wild: true }) : ''}</ol>
  </section>
  <section class="block" id="quiz-near" hidden aria-labelledby="h-near">
    <h2 class="sec-h" id="h-near">The 12 nearest drinks</h2>
    <ol class="matches matches--all">${nearest.map((r) => `<li class="match" data-id="${esc(r.d.id)}">${cardHTML(r.d, ix, { level: 3 })}<div class="match-why box"><div class="match-rays">${raysSVG(r.d.profile, { size: 64, estimated: r.d.profileEstimated })}</div></div></li>`).join('')}</ol>
  </section>
</div>`;

  $('h1', root).focus({ preventScroll: true });
  const more = $('#quiz-more', root);
  more.addEventListener('click', () => {
    const open = $('#quiz-near', root).hidden;
    $('#quiz-near', root).hidden = !open;
    more.setAttribute('aria-expanded', String(open));
    if (open) $('#quiz-near', root).scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth', block: 'start' });
  });
  const note = $('#quiz-copied', root);
  $('#quiz-share', root).addEventListener('click', async () => {
    if (navigator.share) {
      try { await navigator.share({ title: `${arch.name}: my flavour shape`, url: link }); return; } catch { /* cancelled: fall through to copy */ }
    }
    try { await navigator.clipboard.writeText(link); note.textContent = 'Link copied.'; } catch { note.textContent = link; }
  });
  return {};
}
