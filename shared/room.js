/* 部屋を作る、集まる、再接続する、回を進める。各ゲームは play / open の画面だけを持つ。
   phase: lobby → play → open → play（次の回）。どこからでも lobby に戻せる */
import { firebaseConfig } from './config.js';
import { initializeApp } from 'https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js';
import { getAuth, signInAnonymously, connectAuthEmulator } from 'https://www.gstatic.com/firebasejs/13.5.1/firebase-auth.js';
import { getDatabase, connectDatabaseEmulator, ref, onValue, get, update, remove, set, onDisconnect, serverTimestamp } from 'https://www.gstatic.com/firebasejs/13.5.1/firebase-database.js';
import { setMute } from './celebrate.js';

export const $ = i => document.getElementById(i);
export const esc = t => String(t).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
/* 偏りのない乱数 */
export const rand = n => { const a = new Uint32Array(1), max = Math.floor(2 ** 32 / n) * n; do crypto.getRandomValues(a); while (a[0] >= max); return a[0] % n; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const store = { get: k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} } };

/* game: フォルダー名。shared: 回ごとに全員へ見せるデータの場所。draw(g): [[名前, HTML], …] を返す。
   acts: data-do で呼ぶ、送信する操作。taps: data-tap で呼ぶ、この端末だけの操作。cards: 1人のカードの枚数を1〜3で選ばせるときの初期値 */
export function party({ game, shared, draw: drawGame, acts: gameActs = {}, taps = {}, submit, themes, cards = 0 }) {
  let db, uid, offset = 0, roomId = null, num = 4, name = store.get('party-name') || '', mute = !!store.get('party-mute');
  let meta, seats = {}, names = {}, online = {}, pub = {}, secret = {};
  let pending = 0, shown = '', seen = false, linked = false, was = null, subs = [], subRound = null, roundSubs = [];
  setMute(mute);

  document.body.insertAdjacentHTML('beforeend', `<div id="net" role="status" hidden>接続が切れました。つなぎ直しています</div><div id="err" role="alert" hidden></div>
<main><p id="msg">つないでいます……</p>
<form id="entry" hidden><div><label for="name">あなたの名前</label><input id="name" maxlength="10" autocomplete="off" placeholder="名前"></div>
<fieldset id="pick"><legend>人数</legend><div class="num" id="nums"></div></fieldset><button class="go" id="enter"></button></form>
<div id="room" hidden><div id="stage"></div><div class="tools row"><button id="snd"></button><button id="abort">待合室に戻る</button><button id="leave">席を立つ</button><button id="close">部屋を解散する</button></div></div></main>`);

  const now = () => Date.now() + offset;
  const R = p => ref(db, `${game}/${roomId}${p ? '/' + p : ''}`);
  const all = () => Array.from({ length: meta.num }, (_, i) => i);
  const me = () => { for (let i = 0; i < 6; i++) if (seats[i] === uid) return i; return null; };
  const nm = i => names[i] || (+i + 1) + '番';
  const message = t => { $('msg').textContent = t; $('msg').hidden = false; $('entry').hidden = $('room').hidden = true; };
  let errT; const fail = t => { $('err').textContent = t; $('err').hidden = false; clearTimeout(errT); errT = setTimeout(() => $('err').hidden = true, 6000); };

  /* 状態を進める。先にだれかが進めていたらルールが断る。
     SDKは返事の前に自分の書き込みを反映するので、返事が来るまで描かない */
  const move = async (next, more = {}) => {
    pending++; let done = false;
    try { await update(R(), { meta: next, ...more }); done = true; } catch { secret = {}; }
    pending--; draw(); return done;
  };
  const kept = () => cards ? { cards: meta.cards } : {};
  const base = phase => ({ num: meta.num, round: meta.round, phase, done: meta.done, wins: meta.wins, ...kept() });
  const lobby = (change = {}) => move({ num: meta.num, round: meta.round, phase: 'lobby', done: 0, wins: 0, ...kept(), ...change });
  const fetchOnce = (key, path) => {
    if (secret[key] !== undefined) return; secret[key] = null; const box = secret;
    (async () => { for (let i = 0; i < 20 && box === secret; i++) { try { const s = await get(R(path)); if (box === secret && s.exists()) { box[key] = s.val(); draw(); return; } } catch {} await sleep(300); } delete box[key]; })();
  };
  /* 部屋ごとに違う順番で、同じお題を続けて出さない */
  const theme = () => {
    let h = 2166136261; for (const c of roomId) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    const next = () => { h = Math.imul(h ^ h >>> 15, 2246822507) + 0x9e3779b9 | 0; return (h ^ h >>> 13) >>> 0; };
    const o = themes.map((_, i) => i); for (let i = o.length - 1; i > 0; i--) { const j = next() % (i + 1); [o[i], o[j]] = [o[j], o[i]]; }
    return themes[o[(meta.round - 1) % o.length]];
  };

  const present = () => { const i = me(); if (i === null || !linked || online[i]) return; const r = R('online/' + i); onDisconnect(r).remove().then(() => set(r, true)).catch(() => {}); };
  const listen = () => {
    const i = me();
    if (i !== was) {
      was = i; subs.splice(0).forEach(f => f()); names = {}; online = {}; subRound = null;
      if (i !== null) {
        subs.push(onValue(R('names'), s => { names = s.val() || {}; draw(); }, () => {}), onValue(R('online'), s => { online = s.val() || {}; present(); draw(); }, () => {}));
        present();
      }
    }
    if (i === null || subRound === meta?.round) return;
    subRound = meta?.round; roundSubs.splice(0).forEach(f => f()); pub = Object.fromEntries(shared.map(k => [k, {}]));
    if (subRound) shared.forEach(k => roundSubs.push(onValue(R(k + '/' + subRound), s => { pub[k] = s.val() || {}; draw(); }, () => {})));
  };
  let loaded = () => false;
  const enterRoom = id => {
    roomId = id; let a = false, b = false; loaded = () => a && b; const ready = () => { if (a && b && !pending) listen(); draw(); };
    onValue(R('meta'), s => { const old = meta; meta = s.val(); a = true; if (meta) seen = true; if (old?.round !== meta?.round) secret = {}; ready(); }, () => message('部屋を開けませんでした。URLを確かめてください。'));
    onValue(R('seats'), s => { seats = s.val() || {}; b = true; ready(); }, () => {});
  };
  const create = async () => {
    const key = 'party-rooms-' + game;
    for (const id of store.get(key) || []) await remove(ref(db, `${game}/${id}`)).catch(() => {});
    const id = Array.from({ length: 12 }, () => 'abcdefghijkmnpqrstuvwxyz23456789'[rand(32)]).join('');
    await update(ref(db, `${game}/${id}`), { info: { host: uid, createdAt: serverTimestamp() }, meta: { num, round: 0, phase: 'lobby', done: 0, wins: 0, ...(cards ? { cards } : {}) }, 'seats/0': uid, 'names/0': name });
    store.set(key, [id]); history.replaceState(null, '', '#r=' + id); enterRoom(id);
  };
  const join = async () => {
    for (let t = 0; t < 8; t++) {
      if (me() !== null) return; const i = all().find(x => !seats[x]); if (i === undefined || meta.phase !== 'lobby') break;
      try { await update(R(), { ['seats/' + i]: uid, ['names/' + i]: name }); return; } catch { await sleep(150 + rand(300)); }
    }
    if (me() === null) fail('参加できませんでした。もう一度押してください。');
  };

  /* 変わったところだけ描き直す。入力中の欄を作り直すと、日本語の変換が途切れるため */
  const blocks = new Map();
  const view = list => {
    for (const [k, e] of blocks) if (!list.some(x => x[0] === k)) { e.el.remove(); blocks.delete(k); }
    list.forEach(([k, html], i) => {
      let e = blocks.get(k); if (!e) { e = { el: document.createElement('div'), html: null }; e.el.dataset.block = k; blocks.set(k, e); }
      if (e.html !== html) { const f = document.activeElement, sel = e.el.contains(f) && (f.dataset.do ? `[data-do="${f.dataset.do}"]${f.dataset.v ? `[data-v="${f.dataset.v}"]` : ''}` : f.id && '#' + f.id); e.html = html; e.el.innerHTML = html; if (sel) e.el.querySelector(sel)?.focus({ preventScroll: true }); }
      if ($('stage').children[i] !== e.el) $('stage').insertBefore(e.el, $('stage').children[i] || null);
    });
  };
  const nums = v => [3, 4, 5, 6].map(k => `<button type="button" data-num="${k}" aria-pressed="${k === v}">${k}人</button>`).join('');
  const people = f => `<ul class="people">${all().map(i => `<li><span>${seats[i] ? esc(nm(i)) + (i === me() ? '（あなた）' : '') : '空席'}</span>${f(i) ?? `<span>${seats[i] && !online[i] ? '切断中' : ''}</span>`}</li>`).join('')}</ul>`;
  const score = () => meta.done ? `<p class="score">${meta.done}回遊んで${meta.wins}回成功</p>` : '';

  const g = {
    get meta() { return meta; }, get me() { return me(); }, get pub() { return pub; }, get secret() { return secret; }, get online() { return online; }, get linked() { return linked; },
    now, all, nm, people, score, theme, fail, fetchOnce, move, base, redraw: () => draw(),
    /* 自分の分を書く。場所は "場所/回/席"。"place/1" のように書くと、その席の1番のカードの分になる */
    put: data => update(R(), Object.fromEntries(Object.entries(data).map(([k, v]) => { const [a, c] = k.split('/'); return [`${a}/${meta.round}/${me()}${c === undefined ? '' : '/' + c}`, v]; }))),
    get: path => get(R(path)),
    next: win => move({ ...base('play'), round: meta.round + 1, done: meta.done + 1, wins: meta.wins + (win ? 1 : 0) }),
    skip: () => move({ ...base('play'), round: meta.round + 1 }),
  };

  function draw() {
    if (!roomId || pending || !loaded()) return;
    listen(); shown = meta ? `${meta.round}-${meta.phase}` : '';
    if (!meta) {
      message(seen ? '部屋は解散しました。' : 'この部屋は見つかりません。URLを確かめるか、新しい部屋を作ってください。');
      $('msg').insertAdjacentHTML('beforeend', '<br><a href="#" id="fresh">新しい部屋を作る</a>');
      $('fresh').onclick = e => { e.preventDefault(); history.replaceState(null, '', location.pathname + location.search); location.reload(); }; return;
    }
    const i = me(), p = meta.phase, full = all().every(x => seats[x]);
    if (i === null) {
      if (p !== 'lobby' || full) { message(p !== 'lobby' ? 'ゲームの途中です。待合室に戻ると参加できます。このまま待っていてください。' : '満席です。人数を増やしてもらうと参加できます。このまま待っていてください。'); return; }
      $('msg').hidden = $('room').hidden = $('pick').hidden = true; $('entry').hidden = false; $('enter').textContent = '参加する'; return;
    }
    $('msg').hidden = $('entry').hidden = true; $('room').hidden = false; $('abort').hidden = p === 'lobby'; $('leave').hidden = $('close').hidden = p !== 'lobby';
    $('snd').textContent = '音：' + (mute ? 'なし' : 'あり'); $('snd').setAttribute('aria-pressed', !mute);
    if (p !== 'lobby') { view(drawGame(g)); return; }
    view([['lobby', `<div><label for="url">このURLを送って、ほかの人を呼びます</label><div class="with url"><input id="url" readonly value="${esc(location.href)}"><button data-do="copy">コピー</button></div></div><div><label>人数</label><div class="num">${nums(meta.num)}</div></div>${cards ? `<div><label>1人のカード</label><div class="num">${[1, 2, 3].map(k => `<button data-do="cards" data-v="${k}" aria-pressed="${k === meta.cards}">${k}枚</button>`).join('')}</div></div>` : ''}`],
      ['people', people(x => seats[x] && x !== i && !online[x] ? `<button data-do="kick" data-v="${x}">席を空ける</button>` : undefined)],
      ['start', `<button class="go" data-do="start" ${full ? '' : 'disabled'}>${full ? 'はじめる' : '全員そろうまで待っています'}</button>`]]);
  }

  const acts = {
    copy: async b => { const u = $('url'); try { await navigator.clipboard.writeText(u.value); } catch { u.select(); document.execCommand('copy'); } b.textContent = 'コピー済み'; setTimeout(() => b.textContent = 'コピー', 2000); },
    kick: b => update(R(), { ['seats/' + b.dataset.v]: null, ['names/' + b.dataset.v]: null }),
    start: () => move({ num: meta.num, round: meta.round + 1, phase: 'play', done: 0, wins: 0, ...kept() }),
    lobby: () => lobby(),
    cards: b => lobby({ cards: +b.dataset.v }),
    ...Object.fromEntries(Object.entries(gameActs).map(([k, f]) => [k, b => f(g, b)])),
  };
  /* 送信中に押された操作は、捨てずに順番に送る。同じボタンの連打は1回にまとめる（data-card が違えば別の操作）。
     待っている間に画面が次へ進んでいたら、古い画面での操作なので送らない */
  let queue = Promise.resolve(); const waiting = new Set();
  const run = (key, f) => {
    if (waiting.has(key)) return; waiting.add(key); const seenAt = shown;
    queue = queue.then(async () => { try { if (shown === seenAt) await f(); } catch { fail('うまく送れませんでした。もう一度押してください。'); } finally { waiting.delete(key); } });
  };
  document.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b || b.disabled) return;
    if (b.dataset.tap) { taps[b.dataset.tap](g, b); draw(); }
    else if (b.dataset.do) run([b.dataset.do, b.dataset.v, b.dataset.card].join(), () => acts[b.dataset.do](b));
    else if (b.dataset.num) {
      const k = +b.dataset.num;
      if (!roomId) { num = k; $('nums').innerHTML = nums(k); }
      else if (k !== meta.num) run('num', async () => { if ([3, 4, 5].some(x => x >= k && seats[x])) fail('座っている人がいるので、この人数には減らせません。'); else await lobby({ num: k }); });
    }
  });
  document.addEventListener('submit', e => {
    e.preventDefault();
    if (e.target.id !== 'entry') { run('submit', () => submit(g, e.target)); return; }
    name = $('name').value.trim(); if (!name) { fail('名前を入れてください。'); $('name').focus(); return; }
    store.set('party-name', name); run('entry', () => roomId ? join() : create());
  });
  $('snd').onclick = () => { mute = !mute; setMute(mute); store.set('party-mute', mute); draw(); };
  /* 取り消せない操作は、5秒以内にもう一度押したときだけ行う */
  const twice = (id, ask, f) => { const b = $(id), label = b.textContent; let t = null; b.onclick = () => { if (!t) { b.textContent = ask; t = setTimeout(() => { t = null; b.textContent = label; }, 5000); return; } clearTimeout(t); t = null; b.textContent = label; run(id, f); }; };
  twice('abort', 'もう一度押すと、全員が待合室に戻ります', acts.lobby);
  twice('leave', 'もう一度押すと、席が空きます', async () => { const i = me(); await onDisconnect(R('online/' + i)).cancel(); await set(R('online/' + i), null); await update(R(), { ['seats/' + i]: null, ['names/' + i]: null }); });
  twice('close', 'もう一度押すと、部屋が消えます', () => remove(R()));
  addEventListener('hashchange', () => location.reload());

  (async () => {
    const emu = ['localhost', '127.0.0.1'].includes(location.hostname) && new URLSearchParams(location.search).has('emu');
    try {
      const app = initializeApp(emu ? { apiKey: 'demo', projectId: 'demo-game-center', databaseURL: 'http://127.0.0.1:9000?ns=demo-game-center-default-rtdb' } : firebaseConfig), auth = getAuth(app);
      db = getDatabase(app);
      if (emu) { connectAuthEmulator(auth, 'http://127.0.0.1:9099', { disableWarnings: true }); connectDatabaseEmulator(db, '127.0.0.1', 9000); }
      await auth.authStateReady(); uid = (auth.currentUser || (await signInAnonymously(auth)).user).uid;
    } catch { message('サーバーにつながりませんでした。通信の状態を確かめて、ページを読み込み直してください。'); return; }
    onValue(ref(db, '.info/serverTimeOffset'), s => offset = s.val() || 0);
    let first = true;
    onValue(ref(db, '.info/connected'), s => { linked = s.val() === true; if (linked) { first = false; online = { ...online, [me()]: undefined }; present(); } $('net').hidden = linked || first; draw(); });
    $('name').value = name; $('nums').innerHTML = nums(num);
    const id = /^#r=([a-z0-9]{12})$/.exec(location.hash)?.[1];
    if (id) enterRoom(id); else { $('msg').hidden = true; $('entry').hidden = false; $('enter').textContent = '部屋を作る'; }
  })();
  return g;
}
