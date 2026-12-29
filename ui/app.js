'use strict';
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const waiting = new Map();
let number = 0, state, status = 'off', allMods = [], kind = '', lines = [], onlyProblems = false, signing;

async function ask(what, args = {}) {
  if (window.pywebview) {
    const answer = await window.pywebview.api.ask(what, args);
    if ('error' in answer) throw new Error(answer.error);
    return answer.ok;
  }
  return new Promise((done, failed) => {
    waiting.set(++number, [done, failed]);
    window.webkit.messageHandlers.launcher.postMessage({id: number, what, with: args});
  });
}
function answered(id, answer) {
  const [done, failed] = waiting.get(id);
  waiting.delete(id);
  'error' in answer ? failed(new Error(answer.error)) : done(answer.ok);
}
function heard(event, value) {
  if (event === 'progress') { state.progress = value; return drawPlay(); }
  if (event === 'status' && value !== status) { status = value; drawPlay(); if (value === 'off') loadRecent(); }
}
function toast(text) {
  const box = $('#toast');
  box.textContent = text; box.classList.add('on');
  clearTimeout(box.timer); box.timer = setTimeout(() => box.classList.remove('on'), 4500);
}
const tried = work => work.catch(error => toast(error.message));

function make(tag, props = {}, ...inside) {
  const made = Object.assign(document.createElement(tag), props);
  made.append(...inside);
  return made;
}
function picture(icon, name) {
  return icon ? make('img', {className: 'pic', src: icon, alt: ''}) : make('span', {className: 'pic', textContent: (name.trim()[0] || '?').toUpperCase()});
}
const two = (first, second) => make('div', {className: 'two'}, make('b', {textContent: first}), make('span', {textContent: second}));

/* Pages */
function show(page) {
  $$('section').forEach(s => s.hidden = s.id !== page);
  $$('nav [data-page]').forEach(b => b.classList.toggle('on', b.dataset.page === page));
  document.body.classList.toggle('inside', page !== 'home');
  ({home: loadRecent, mods: loadMods, worlds: loadWorlds, log: loadLog})[page]?.();
}
$$('nav [data-page]').forEach(b => b.onclick = () => show(b.dataset.page));
$('#tune').onclick = () => show('speed');
$$('[data-window]').forEach(b => b.onclick = () => ask('window', {how: b.dataset.window}));
// The window has no border of its own: the empty part of the top bar moves it.
// Windows: the page says which part of the window was pressed. Linux finds that out by itself.
const edgeAt = e => (e.clientY < 6 ? 'top' : e.clientY > innerHeight - 6 ? 'bottom' : '') + (e.clientX < 6 ? 'left' : e.clientX > innerWidth - 6 ? 'right' : '');
const onBar = e => e.target.closest('nav') && !e.target.closest('button');
addEventListener('mousemove', e => {
  if (!state?.windows) return;
  const edge = edgeAt(e);
  document.documentElement.style.cursor = {top: 'ns-resize', bottom: 'ns-resize', left: 'ew-resize', right: 'ew-resize',
    topleft: 'nwse-resize', bottomright: 'nwse-resize', topright: 'nesw-resize', bottomleft: 'nesw-resize'}[edge] || '';
});
addEventListener('mousedown', e => {
  if (!state?.windows || e.button) return;
  const edge = edgeAt(e);
  if (!edge && !onBar(e)) return;
  e.preventDefault();
  if (!edge && e.detail === 2) ask('window', {how: 'big'});
  else ask('drag', {edge: edge || 'move'});
}, true);
let grip = false;
addEventListener('mousemove', event => {
  const now = event.clientY < 76 && !event.target.closest('button');
  if (now !== grip) ask('grip', {on: grip = now});
});
const art = () => { $('#land').hidden = $('#back').naturalWidth > 0; $('#back').hidden = !$('#land').hidden; };
if ($('#back').complete) art(); else $('#back').onload = $('#back').onerror = art;
$$('[data-folder]').forEach(b => b.onclick = () => tried(ask('folder', {which: b.dataset.folder})));

/* Home */
const WORDS = {preparing: ['Getting ready', 'Prism is checking the game files. The very first start takes a few minutes.'],
  loading: ['Starting', 'Minecraft is loading its mods.'], running: ['Playing', 'The game is running.']};
function drawPlay() {
  const button = $('#play'), busy = status !== 'off';
  const signedIn = state.account;
  const getting = state.progress && !state.ready;
  button.disabled = busy || getting;
  button.classList.toggle('busy', getting || status === 'preparing' || status === 'loading');
  button.firstChild.textContent = busy ? WORDS[status][0] : getting ? 'Installing' : !state.ready ? 'Install' : !state.prism ? 'Get Prism' : signedIn ? 'Launch' : 'Sign in';
  $('#note').textContent = busy ? WORDS[status][1]
    : getting ? `${state.progress[0]} of ${state.progress[1]} files.`
    : !state.ready ? 'Gets the mods from Modrinth, about 90 MB.'
    : !state.prism ? 'You need the free Prism Launcher for signing in. Install it, then open this launcher again.' : signedIn ? '' : 'Prism opens and gives you a code for your browser. You only do this once.';
  $('#stop').hidden = status !== 'loading' && status !== 'running';
}
function drawWho() {
  const face = $('.face');
  face.replaceChildren();
  $('.who .name').textContent = state.account ? state.account.name : 'Sign in';
  if (state.account?.skin) {
    const image = new Image(), canvas = make('canvas', {width: 8, height: 8});
    image.onload = () => {
      const pen = canvas.getContext('2d');
      pen.drawImage(image, 8, 8, 8, 8, 0, 0, 8, 8);
      pen.drawImage(image, 40, 8, 8, 8, 0, 0, 8, 8);
      face.append(canvas);
    };
    image.src = state.account.skin;
  }
}
async function signIn() {
  await ask('prism');
  toast(state.account ? 'Change accounts at the top right of Prism.' : 'Sign in in the Prism window, then come back here.');
  clearInterval(signing);
  const before = state.account?.name;
  let tries = 0;
  signing = setInterval(async () => {
    state.account = await ask('account');
    if (state.account?.name !== before || ++tries > 400) { clearInterval(signing); if (state.account) toast(`Hi ${state.account.name}, you're ready to play.`); }
    drawWho(); drawPlay();
  }, 1500);
}
async function install() {
  state.progress = [0, 1]; drawPlay();
  try { await ask('install'); } catch (error) { state.progress = null; drawPlay(); throw error; }
  state = await ask('state');
  drawIntro(); drawSpeed(); drawPlay(); loadRecent();
}
async function play(args = {}) {
  if (!state.ready) return install();
  if (!state.prism) return ask('getprism');
  if (!state.account) return signIn();
  if (status !== 'off') return toast('The game is already open.');
  show('home');
  status = 'preparing'; drawPlay();
  try { await ask('play', args); } catch (error) { status = 'off'; drawPlay(); throw error; }
}
$('#play').onclick = () => tried(play());
$('#rustmode').onclick = () => tried((async () => {
  await save({rust: !state.settings.rust});
  toast(status !== 'off' ? 'That counts from the next start.' : state.settings.rust ? 'Rust mode is on.' : 'Rust mode is off.');
})());
$('#who').onclick = () => tried(signIn());
$('#stop').onclick = () => {
  const button = $('#stop');
  if (button.dataset.sure) { delete button.dataset.sure; button.textContent = 'Force close'; return tried(ask('stop')); }
  button.dataset.sure = 1; button.textContent = 'Sure? Click again';
  setTimeout(() => { delete button.dataset.sure; button.textContent = 'Force close'; }, 3000);
};
async function loadRecent() {
  const [worlds, servers] = await Promise.all([ask('worlds'), ask('servers')]);
  const mine = worlds.filter(w => w.from === 'velkryn').slice(0, 2), all = make('button', {className: 'more', ariaLabel: 'All worlds and servers', onclick: () => show('worlds')}, make('i'));
  const items = [...mine.map(w => [w, w.mode + ' world', {world: w.folder}]), ...servers.slice(0, 3 - mine.length).map(s => [s, 'Server', {server: s.ip}])];
  $('#recent').replaceChildren(...items.map(([thing, text, args], i) =>
    make('button', {onclick: () => tried(play(args))}, make('img', {className: 'fill', src: `card${i + 1}.webp`, alt: '', onerror() { this.remove(); }}), picture(thing.icon, thing.name), two(thing.name, text))), all);
}

/* A blocky evening landscape, drawn once per size, so it costs nothing afterwards */
function drawLand() {
  if ($('#land').hidden) return;
  const canvas = $('#land'), wide = canvas.clientWidth, high = canvas.clientHeight;
  if (!wide || canvas.width === wide && canvas.height === high && canvas.color === state.settings.accent) return;
  canvas.width = wide; canvas.height = high; canvas.color = state.settings.accent;
  const pen = canvas.getContext('2d'), accent = [1, 3, 5].map(i => parseInt(canvas.color.slice(i, i + 2), 16));
  const mix = (a, b, t) => `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * t))})`, night = [11, 14, 21];
  const sky = pen.createLinearGradient(0, 0, 0, high);
  sky.addColorStop(0, mix(night, accent, .04)); sky.addColorStop(.72, mix(night, accent, .42)); sky.addColorStop(1, mix(night, accent, .2));
  pen.fillStyle = sky; pen.fillRect(0, 0, wide, high);
  let seed = 9; const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < 90; i++) { pen.fillStyle = `rgba(255,255,255,${.1 + random() * .5})`; const s = random() < .15 ? 3 : 2; pen.fillRect(random() * wide | 0, random() * high * .5 | 0, s, s); }
  pen.fillStyle = mix(accent, [255, 255, 255], .82); pen.fillRect(wide * .76 | 0, high * .15 | 0, 58, 58);
  pen.fillStyle = mix(accent, [255, 255, 255], .68); pen.fillRect((wide * .76 | 0) + 10, (high * .15 | 0) + 12, 14, 14); pen.fillRect((wide * .76 | 0) + 34, (high * .15 | 0) + 32, 12, 12);
  [[.5, .17, .34, 10], [.62, .12, .22, 14], [.76, .08, .11, 20]].forEach(([base, swing, light, size], layer) => {
    for (let x = 0; x < wide; x += size) {
      const at = x / 260 + layer * 7;
      const y = Math.round(high * (base - swing * (Math.sin(at) * .55 + Math.sin(at * 2.3 + 1) * .3 + Math.sin(at * 5.1) * .15)) / size) * size;
      pen.fillStyle = mix(night, accent, light); pen.fillRect(x, y, size, high - y);
      pen.fillStyle = mix(night, accent, light * 1.45); pen.fillRect(x, y, size, Math.max(3, size / 4));
      if (layer === 2 && random() < .13) {
        pen.fillStyle = mix(night, accent, light * .7); pen.fillRect(x, y - size * 3, size, size * 3);
        pen.fillStyle = mix(night, accent, light * 1.2); pen.fillRect(x - size, y - size * 5, size * 3, size * 2); pen.fillRect(x, y - size * 6, size, size);
      }
    }
  });
  const shade = pen.createLinearGradient(0, 0, wide * .7, 0);
  shade.addColorStop(0, 'rgba(11,14,21,.72)'); shade.addColorStop(1, 'rgba(11,14,21,0)');
  pen.fillStyle = shade; pen.fillRect(0, 0, wide, high);
}
addEventListener('resize', () => { if (state) drawLand(); });

/* Mods */
async function loadMods() { allMods = await ask('mods'); drawMods(); }
function drawMods() {
  const find = $('#find').value.toLowerCase();
  const shown = allMods.filter(m => (!kind || m.kind === kind) && (m.name + ' ' + m.text + ' ' + m.id).toLowerCase().includes(find));
  $('#count').textContent = `${allMods.filter(m => m.on).length} of ${allMods.length} on`;
  $$('#kinds button').forEach(b => b.classList.toggle('on', b.dataset.kind === kind));
  $('#modlist').replaceChildren(...shown.map(mod => {
    const box = make('input', {type: 'checkbox', checked: mod.on, ariaLabel: mod.name});
    const row = make('label', {className: 'row' + (mod.on ? '' : ' off')}, two(mod.name, mod.text || mod.version), box);
    row.prepend(picture(mod.icon, mod.name));
    box.onchange = async () => {
      try {
        const users = await ask('switch', {file: mod.file, on: box.checked});
        if (users.length) { box.checked = true; return toast(`${users.slice(0, 3).join(', ')}${users.length > 3 ? ` and ${users.length - 3} more` : ''} can't run without ${mod.name}. Switch ${users.length > 1 ? 'those' : 'that'} off first.`); }
        mod.on = box.checked;
        row.classList.toggle('off', !mod.on);
        $('#count').textContent = `${allMods.filter(m => m.on).length} of ${allMods.length} on`;
      } catch (error) { box.checked = mod.on; toast(error.message); }
    };
    return row;
  }));
  if (!shown.length) $('#modlist').append(make('p', {className: 'empty', textContent: 'No mod matches that.'}));
}
$('#find').oninput = drawMods;
$$('#kinds button').forEach(b => b.onclick = () => { kind = b.dataset.kind; drawMods(); });
$('#add').onclick = () => tried(ask('add').then(count => { if (count) { toast(count === 1 ? 'Mod added.' : `${count} mods added.`); return loadMods(); } }));

/* Worlds and servers */
async function loadWorlds() {
  const [worlds, servers] = await Promise.all([ask('worlds'), ask('servers')]);
  $('#worldlist').replaceChildren(...worlds.map(w => {
    const here = w.from === 'velkryn';
    const button = make('button', {className: 'plain', textContent: here ? 'Play' : 'Copy over'});
    button.onclick = () => here ? tried(play({world: w.folder})) : tried((async () => {
      button.disabled = true; button.textContent = 'Copying';
      try { await ask('copy', {folder: w.folder}); toast(`${w.name} is copied. The one in OneClient stays as it is.`); } finally { await loadWorlds(); }
    })());
    const row = make('div', {className: 'row'}, two(w.name, here ? `${w.mode}, last played ${new Date(w.played).toLocaleDateString()}` : 'In OneClient'), button);
    row.prepend(picture(w.icon, w.name));
    return row;
  }));
  if (!worlds.length) $('#worldlist').append(make('p', {className: 'empty', textContent: 'No worlds yet. Press Play and make one.'}));
  $('#serverlist').replaceChildren(...servers.map(s => {
    const row = make('div', {className: 'row'}, two(s.name, s.ip), make('button', {className: 'plain', textContent: 'Join', onclick: () => tried(play({server: s.ip}))}));
    row.prepend(picture(s.icon, s.name));
    return row;
  }));
  if (!servers.length) $('#serverlist').append(make('p', {className: 'empty', textContent: 'Servers you add in the game show up here.'}));
}

/* Speed */
const PRESETS = [['max', 'Max FPS', 'Everything that costs FPS is off or low.'], ['balanced', 'Balanced', 'Clouds, soft biome colors and entities further away.'], ['keep', 'My settings', 'Leaves your video settings alone.']];
const COLORS = ['#4c6fff', '#17a2d4', '#12a594', '#2f9e5b', '#d98a06', '#ec7325', '#e5484d', '#d6409f', '#8757f0'];
async function save(changes) { state.settings = await ask('save', changes); drawSpeed(); drawLand(); }
function drawSpeed() {
  const now = state.settings;
  document.documentElement.style.setProperty('--accent', now.accent);
  $('#presets').replaceChildren(...PRESETS.map(([id, name, text]) => make('button', {className: id === now.preset ? 'on' : '', onclick: () => tried(save({preset: id}))}, make('b', {textContent: name}), make('span', {textContent: text}))));
  $('#distancerow').hidden = now.preset === 'keep';
  $('#memory').max = state.most;
  for (const [id, text] of [['distance', v => v + ' chunks'], ['memory', v => (v / 1024).toFixed(2).replace(/\.?0+$/, '') + ' GB']]) {
    const input = $('#' + id), out = input.nextElementSibling;
    input.value = now[id]; out.textContent = text(now[id]);
    input.oninput = () => out.textContent = text(+input.value);
    input.onchange = () => tried(save({[id]: +input.value}));
  }
  $('#rustmode').setAttribute('aria-pressed', now.rust);
  document.body.classList.toggle('rusty', now.rust);
  $('#powerrow').hidden = $('#moderow').hidden = state.windows;
  $('#version').textContent = `You have version ${state.version}.`;
  $('#ramtext').textContent = `Your PC has ${(state.ram / 1024).toFixed(1)} GB in total. More than the game needs makes it slower, not faster.`;
  for (const id of ['power', 'gamemode', 'save_memory', 'updates', 'rust']) {
    const box = $('#' + id);
    box.checked = now[id] && state[id] !== false; box.disabled = state[id] === false;
    box.onchange = () => tried(save({[id]: box.checked}));
  }
  $('#colors').replaceChildren(...COLORS.map(c => make('button', {className: c === now.accent ? 'on' : '', style: 'background:' + c, ariaLabel: 'Color ' + c, onclick: () => tried(save({accent: c}))})));
}

/* Log */
async function loadLog() {
  lines = await ask('log');
  const box = $('#logtext'), low = box.scrollHeight - box.scrollTop - box.clientHeight < 40 || !box.childElementCount;
  let type = '';
  const rows = [];
  for (const line of lines) {
    if (/^\[/.test(line)) type = /\/(ERROR|FATAL)\]/.test(line) ? 'bad' : /\/WARN\]/.test(line) ? 'warn' : '';
    if (!onlyProblems || type) rows.push(make('div', {className: type, textContent: line}));
  }
  box.replaceChildren(...rows);
  if (!rows.length) box.append(make('p', {className: 'empty', textContent: lines.length ? 'No problems in the log.' : 'The log shows up here once you have played.'}));
  if (low) box.scrollTop = box.scrollHeight;
}
$('#problems').onclick = () => { onlyProblems = !onlyProblems; $('#problems').setAttribute('aria-pressed', onlyProblems); loadLog(); };
setInterval(() => { if (!$('#log').hidden && status !== 'off' && !getSelection().toString()) loadLog(); }, 2000);

const drawIntro = () => $('#what').textContent = 'Velkryn Client' + (state.ready ? ` · ${state.mods} mods` : '');
(async () => {
  if (!window.webkit?.messageHandlers?.launcher && !window.pywebview?.api?.ask) await new Promise(ready => addEventListener('pywebviewready', ready, {once: true}));
  state = await ask('state');
  status = state.status;
  document.body.classList.toggle('windows', state.windows);
  drawIntro();
  drawSpeed(); drawWho(); drawPlay(); show('home'); drawLand();
  // No internet or nothing new: it just tries again at the next start.
  const fresh = await ask('update').catch(() => null);
  if (fresh) {
    $('#fresh').textContent = `Update ${fresh} is ready. Restart`;
    $('#fresh').hidden = false;
    $('#fresh').onclick = () => tried(ask('restart'));
  }
})();
