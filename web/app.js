/* CELPIP practice app – front end. Talks to server.py, which saves everything to disk. */
const $ = (s, el = document) => el.querySelector(s);
const app = $('#app');
let Q = null;          // questions.json (+ usage counts)
let STATUS = {};       // /api/status
let PROFILES = null;   // /api/profiles (saved in profiles.json)
let PROFILE = null;    // the person practising right now
let SETTINGS = { target_level: '10-11' };   // the current profile's settings (target level)
let run = null;        // the test currently running
// For testing only: ?speed=20 makes every timer run 20x faster. Normal use never sets this.
const SPEED = Math.max(1, Number(new URLSearchParams(location.search).get('speed')) || 1);

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
const iso = () => {   // local time with UTC offset, e.g. 2026-11-27T15:53:32-08:00
  const d = new Date(), p = n => String(Math.abs(n)).padStart(2, '0'), o = -d.getTimezoneOffset();
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}${o >= 0 ? '+' : '-'}${p(Math.floor(Math.abs(o) / 60))}:${p(Math.abs(o) % 60)}`;
};
const words = t => (t.trim().match(/\S+/g) || []).length;
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function api(path, opts = {}) {
  const r = await fetch(path, opts);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || `Server error ${r.status}`);
  return j;
}
const postJSON = (path, obj) => api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(obj) });

const settings = {
  get spellcheck() { return localStorage.getItem('spellcheck') !== 'off'; },
  set spellcheck(v) { localStorage.setItem('spellcheck', v ? 'on' : 'off'); },
};

/* ------------------------------------------------------------------ router */
window.addEventListener('hashchange', route);
async function route() {
  const h = location.hash || '#/';
  if (run && !h.startsWith('#/run')) {          // leaving a running test via back button
    if (!confirm('Exit the test? Everything answered so far is already saved.')) { location.hash = '#/run'; return; }
    await stopRun();
  }
  if (h.startsWith('#/run')) { if (!run) location.hash = '#/'; return; }
  setChrome(false);
  if (h.startsWith('#/check')) return showCheck();
  // Choosing who is practising is always the first screen.
  if (!PROFILE || h.startsWith('#/profile')) return showProfiles();
  if (h.startsWith('#/sessions')) return showSessions();
  if (h.startsWith('#/session/')) return showSession(decodeURIComponent(h.slice(10)));
  return showHome();
}

function setChrome(inTest, info = '') {
  $('#mainnav').hidden = inTest;
  $('#quitbtn').hidden = !inTest;
  $('#taskinfo').textContent = info;
  if (!inTest) $('#timerbox').hidden = true;
}
$('#quitbtn').onclick = async () => {
  if (!confirm('Exit the test now? Everything answered so far is already saved.')) return;
  const id = run?.sessionId;
  await stopRun();
  location.hash = id ? `#/session/${encodeURIComponent(id)}` : '#/';
};

async function load() {
  [Q, STATUS, PROFILES] = await Promise.all([api(`/api/questions?profile=${encodeURIComponent(PROFILE.id)}`), api('/api/status'), api('/api/profiles')]);
  PROFILE = PROFILES.profiles.find(p => p.id === PROFILE.id) || PROFILE;
  SETTINGS = { target_level: PROFILE.target_level };
  showWho();
}

/* ------------------------------------------------------------------ home */
function pick(key) {
  const list = Q.questions[key];
  const min = Math.min(...list.map(q => Q.usage[q.id] || 0));
  const fresh = list.filter(q => (Q.usage[q.id] || 0) === min);
  return fresh[Math.floor(Math.random() * fresh.length)];
}
const sTask = key => Q.speaking_tasks.find(t => t.key === key);
const wTask = key => Q.writing_tasks.find(t => t.key === key);

function speakingPlan() {
  const plan = [];
  let scene = null;
  for (const t of Q.speaking_tasks) {
    let q = pick(t.key);
    if (t.key === 'scene') scene = q;
    if (t.key === 'predict' && scene) q = Q.questions.predict.find(p => p.id === 'predict-' + scene.id.slice(6)) || q;
    plan.push({ section: 'speaking', task: t, q });
  }
  return plan;
}
const writingPlan = () => Q.writing_tasks.map(t => ({ section: 'writing', task: t, q: pick(t.key) }));

async function showHome() {
  await load();
  const allTasks = [...Q.writing_tasks.map(t => ({ section: 'writing', t })), ...Q.speaking_tasks.map(t => ({ section: 'speaking', t }))];
  app.innerHTML = `
  <h1>Hi ${esc(PROFILE.name)} – CELPIP-General practice</h1>
  <p><span class="phase">Target: CELPIP ${esc(SETTINGS.target_level)}</span> <a href="#/profile" style="font-size:14px;margin-left:8px">Not ${esc(PROFILE.name)}? Switch profile</a></p>
  <p class="muted">Timings match the official CELPIP-General test. Your answers are saved on this Mac in
  <span class="path">${esc(STATUS.sessions_folder)}/${esc(PROFILE.id)}</span>.</p>
  <div class="grid">
    <button class="big" data-mode="writing-test"><b>Writing test</b><span>Task 1 email (27 min) + Task 2 survey (26 min) · 53 minutes</span></button>
    <button class="big" data-mode="speaking-test"><b>Speaking test</b><span>Practice task + Tasks 1–8 with prep and recording timers · about 15–20 minutes</span></button>
    <button class="big" data-mode="full-test"><b>Full test (Writing then Speaking)</b><span>Same order as the real test · about 75 minutes</span></button>
    <a class="big" href="#/sessions" style="text-decoration:none;color:inherit"><b>Past sessions</b><span>Replay recordings, reread answers, see scores</span></a>
    <a class="big" href="#/check" style="text-decoration:none;color:inherit"><b>System check</b><span>1-minute test of the microphone, saving to disk and transcription</span></a>
  </div>
  <h2>Practise a single task</h2>
  <table class="tasklist"><tr><th>Section</th><th>Task</th><th>Timing</th><th>Question</th><th></th></tr>
  ${allTasks.map(({ section, t }) => `<tr>
    <td>${section === 'writing' ? 'Writing' : 'Speaking'} · ${esc(t.label)}</td>
    <td>${esc(t.name)}</td>
    <td>${section === 'writing' ? `${t.minutes} min · ${t.words[0]}–${t.words[1]} words` : (t.choose ? `${t.choose}s choose · ` : '') + `${t.prep}s prep · ${t.response}s speak`}</td>
    <td><select data-key="${t.key}"><option value="">Next unused question</option>${Q.questions[t.key].map((q, i) =>
      `<option value="${q.id}">${i + 1}. ${esc(q.id)}${Q.usage[q.id] ? ` (done ×${Q.usage[q.id]})` : ''}</option>`).join('')}</select></td>
    <td><button class="secondary" data-single="${t.key}" data-section="${section}">Start</button></td></tr>`).join('')}
  </table>
  <h2>Settings</h2>
  <div class="card">
    <label><b>My target level:</b> CELPIP <select id="target">${['7', '8', '9', '9-10', '10', '10-11', '11', '11-12', '12'].map(v =>
      `<option ${v === SETTINGS.target_level ? 'selected' : ''}>${v}</option>`).join('')}</select></label>
    <span class="muted" id="targetsaved"></span>
    <p class="muted" style="margin:6px 0 14px">Written into every SESSION.md, so Claude or ChatGPT tells you exactly what is missing to reach this level.</p>
    <label><input type="checkbox" id="spell" ${settings.spellcheck ? 'checked' : ''}> Spell-check in the writing box</label>
    <p class="muted" style="margin:6px 0 0">The official CELPIP Guidebook lists spell-check as a feature of the computer-delivered test, so it is on by default. Turn it off to practise spelling without help.</p>
    <p class="muted" style="margin:10px 0 0">Speech transcription: ${STATUS.transcriber ? '<b style="color:var(--ok)">ready</b> (offline Whisper model; transcripts appear a few seconds after each recording)' : `<b style="color:var(--warn)">not available</b> – ${esc(STATUS.transcriber_error)}`}</p>
  </div>`;
  $('#spell').onchange = e => settings.spellcheck = e.target.checked;
  $('#target').onchange = async e => {
    PROFILE = await postJSON(`/api/profiles/${encodeURIComponent(PROFILE.id)}`, { target_level: e.target.value });
    SETTINGS = { target_level: PROFILE.target_level };
    $('#targetsaved').textContent = 'Saved.';
  };
  app.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => {
    const m = b.dataset.mode;
    const plan = m === 'writing-test' ? writingPlan() : m === 'speaking-test' ? speakingPlan() : [...writingPlan(), ...speakingPlan()];
    startRun(m, plan);
  });
  app.querySelectorAll('[data-single]').forEach(b => b.onclick = () => {
    const key = b.dataset.single, section = b.dataset.section;
    const sel = app.querySelector(`select[data-key="${key}"]`).value;
    const q = sel ? Q.questions[key].find(x => x.id === sel) : pick(key);
    const task = section === 'writing' ? wTask(key) : sTask(key);
    startRun(`single-${key}`, [{ section, task, q }]);
  });
}

/* ------------------------------------------------------------------ timers */
function countdown(seconds, label, barSel = '.progress > div') {
  return new Promise(resolve => {
    const total = seconds * 1000 / SPEED, end = Date.now() + total;
    const tb = $('#timerbox'); tb.hidden = false; $('#timerlabel').textContent = label;
    let iv;
    const finish = (how = 'time') => { clearInterval(iv); run && (run.skip = null); resolve(how); };
    const tick = () => {
      const left = Math.max(0, end - Date.now());
      $('#timer').textContent = fmt(Math.ceil(left * SPEED / 1000));
      tb.classList.toggle('low', left <= Math.min(10000, total * 0.15));
      const bar = $(barSel); if (bar) bar.style.width = `${100 * (1 - left / total)}%`;
      if (left <= 0) finish('time');
    };
    iv = setInterval(tick, 200); tick();
    run.skip = finish;
  });
}

/* ------------------------------------------------------------------ microphone */
const Rec = {
  async init() {
    if (this.stream) return;
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    this.ctx = new AudioContext();
    const src = this.ctx.createMediaStreamSource(this.stream);
    this.node = this.ctx.createScriptProcessor(4096, 1, 1);
    const mute = this.ctx.createGain(); mute.gain.value = 0;
    src.connect(this.node); this.node.connect(mute); mute.connect(this.ctx.destination);
    this.level = 0; this.recording = false; this.chunks = [];
    this.node.onaudioprocess = e => {
      const d = e.inputBuffer.getChannelData(0);
      let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] * d[i];
      this.level = Math.sqrt(s / (d.length / 4));
      if (this.recording) this.chunks.push(new Float32Array(d));
    };
  },
  start() { this.ctx.resume(); this.chunks = []; this.recording = true; this.t0 = performance.now(); },
  stop() {
    this.recording = false;
    const secs = (performance.now() - this.t0) / 1000;
    return { wav: encodeWav(this.chunks, this.ctx.sampleRate), seconds: Math.round(secs * 10) / 10 };
  },
  // The real test says "Start speaking now" and then records. Fall back to a beep if no voice.
  cue() {
    return new Promise(resolve => {
      if (!('speechSynthesis' in window)) return this.beep().then(resolve);
      const u = new SpeechSynthesisUtterance('Start speaking now.');
      u.lang = 'en-US'; u.rate = 1;
      let done = false; const fin = () => { if (!done) { done = true; setTimeout(resolve, 250); } };
      u.onend = fin; u.onerror = () => this.beep().then(fin);
      speechSynthesis.cancel(); speechSynthesis.speak(u);
      setTimeout(fin, 3000);   // never wait longer than 3 s
    });
  },
  beep() {
    const o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.frequency.value = 880; g.gain.value = 0.15;
    o.connect(g); g.connect(this.ctx.destination);
    o.start(); o.stop(this.ctx.currentTime + 0.35);
    return sleep(450);
  },
};

function encodeWav(chunks, rate) {
  const len = chunks.reduce((n, c) => n + c.length, 0);
  const all = new Float32Array(len); let off = 0;
  for (const c of chunks) { all.set(c, off); off += c.length; }
  const outRate = 16000, ratio = rate / outRate, n = Math.floor(len / ratio);
  const pcm = new Int16Array(n);
  for (let i = 0; i < n; i++) {           // average each block = simple low-pass + downsample
    const a = Math.floor(i * ratio), b = Math.min(len, Math.floor((i + 1) * ratio));
    let s = 0; for (let j = a; j < b; j++) s += all[j];
    const v = Math.max(-1, Math.min(1, s / Math.max(1, b - a)));
    pcm[i] = v < 0 ? v * 32768 : v * 32767;
  }
  const buf = new ArrayBuffer(44 + pcm.length * 2), dv = new DataView(buf);
  const str = (o, s) => [...s].forEach((ch, i) => dv.setUint8(o + i, ch.charCodeAt(0)));
  str(0, 'RIFF'); dv.setUint32(4, 36 + pcm.length * 2, true); str(8, 'WAVE'); str(12, 'fmt ');
  dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
  dv.setUint32(24, outRate, true); dv.setUint32(28, outRate * 2, true); dv.setUint16(32, 2, true); dv.setUint16(34, 16, true);
  str(36, 'data'); dv.setUint32(40, pcm.length * 2, true);
  new Int16Array(buf, 44).set(pcm);
  return new Blob([buf], { type: 'audio/wav' });
}

/* ------------------------------------------------------------------ running a test */
async function startRun(mode, plan) {
  try {
    const s = await postJSON('/api/sessions', { mode, profile: PROFILE.id });
    run = { sessionId: s.id, path: s.path, mode, plan, aborted: false };
  } catch (e) { alert('Could not create the session folder: ' + e.message); return; }
  const R = run;
  location.hash = '#/run';
  setChrome(true, '');
  try {
    let lastSection = null;
    for (const step of plan) {
      if (R.aborted) break;
      if (step.section !== lastSection) {
        await sectionIntro(step.section, plan.filter(p => p.section === step.section));
        lastSection = step.section;
      }
      if (R.aborted) break;
      if (step.section === 'writing') await writingTask(step); else await speakingTask(step);
    }
  } catch (e) {
    if (!R.aborted) { console.error(e); alert('Something went wrong: ' + e.message + '\nYour answers so far are saved.'); }
  }
  if (!R.aborted) {
    const id = R.sessionId;
    await stopRun();
    location.hash = `#/session/${encodeURIComponent(id)}`;
  }
}

async function stopRun() {
  if (!run) return;
  run.aborted = true;
  const R = run;
  R.skip?.('exit');
  await sleep(150);
  await R.saving?.catch(() => {});
  await postJSON(`/api/sessions/${run.sessionId}/finish`, {}).catch(() => {});
  if (Rec.stream) { Rec.stream.getTracks().forEach(t => t.stop()); Rec.ctx.close(); Rec.stream = null; }
  run = null;
  setChrome(false);
}

function waitClick(el) { return new Promise(r => { el.onclick = () => r(); run.skip = () => r(); }); }

async function sectionIntro(section, steps) {
  $('#timerbox').hidden = true;
  if (section === 'writing') {
    setChrome(true, 'Writing Test');
    app.innerHTML = `<div class="card"><h1>Writing Test</h1>
      <p>${steps.length === 1 ? 'There is 1 task.' : `There are ${steps.length} tasks.`} Each task has its own timer. When time runs out, your answer is saved and the test moves on automatically.
      You may also click <b>Next</b> to finish a task early, just as in the real test.</p>
      <ul>${steps.map(s => `<li>${esc(s.task.label)}: ${esc(s.task.name)} – ${s.task.minutes} minutes, ${s.task.words[0]}–${s.task.words[1]} words</li>`).join('')}</ul>
      <p class="muted">Spell-check is <b>${settings.spellcheck ? 'on' : 'off'}</b> (change it on the home page). Your text is saved every few seconds while you type.</p>
      <button id="go">Start writing</button></div>`;
    await waitClick($('#go'));
    return;
  }
  setChrome(true, 'Speaking Test');
  app.innerHTML = `<div class="card"><h1>Speaking Test</h1>
    <p>For each task you will see the question, then a <b>preparation</b> timer. When preparation ends you will hear “Start speaking now” and
    <b>recording starts automatically</b>. Recording stops when the response time is over and the next task begins.</p>
    <ul>${steps.map(s => `<li>${esc(s.task.label)}: ${esc(s.task.name)} – ${s.task.choose ? `${s.task.choose}s to choose, ` : ''}${s.task.prep}s prep, ${s.task.response}s speaking</li>`).join('')}</ul>
    <h2>Microphone check</h2>
    <p id="micmsg">Click <b>Turn on microphone</b>. Your browser will ask for permission – choose <b>Allow</b>.</p>
    <div class="row"><button id="mic" class="secondary">Turn on microphone</button>
    <span class="meter"><div id="lvl"></div></span><span class="muted" id="lvltxt"></span></div>
    <p class="muted">Say a few words: the green bar should move. Speak at your normal volume.</p>
    <button id="go" disabled>Start speaking test</button></div>`;
  const go = $('#go');
  const meter = () => {
    if (!Rec.stream || !$('#lvl')) return;
    $('#lvl').style.width = `${Math.min(100, Rec.level * 400)}%`;
    requestAnimationFrame(meter);
  };
  const enable = async () => {
    try {
      await Rec.init();
      $('#micmsg').innerHTML = '<span class="okmsg">Microphone is on.</span>';
      $('#mic').hidden = true; go.disabled = false; meter();
    } catch (e) {
      $('#micmsg').innerHTML = `<span class="error">Could not use the microphone: ${esc(e.message)}. In your browser's address bar, allow microphone access for this page, then click the button again. On a Mac, also check System Settings → Privacy &amp; Security → Microphone.</span>`;
    }
  };
  $('#mic').onclick = enable;
  if (Rec.stream) enable();
  await waitClick(go);
}

function questionRecord(step) {
  const t = step.task;
  const timing = step.section === 'writing'
    ? { time_limit: `${t.minutes} minutes` }
    : { ...(t.choose ? { choose_time: `${t.choose} seconds` } : {}), preparation_time: `${t.prep} seconds`, speaking_time: `${t.response} seconds` };
  return { ...step.q, section: step.section, task_key: t.key, task_label: t.label, task_name: t.name, timing, ...(t.words ? { word_range: t.words } : {}) };
}

function baseItem(step) {
  const t = step.task;
  return { folder: t.folder, section: step.section, task_key: t.key, task_label: t.label, task_name: t.name, question_id: step.q.id };
}

/* ---------- speaking */
function optionCard(o, cls = '') {
  return `<div class="option ${cls}" data-name="${esc(o.name)}"><h4>${esc(o.label)}: ${esc(o.name)}</h4>${o.details ? `<ul>${o.details.map(d => `<li>${esc(d)}</li>`).join('')}</ul>` : ''}</div>`;
}

function speakingScreen(step, phase, extra = '') {
  const { task: t, q } = step;
  const rec = phase === 'Recording';
  setChrome(true, `Speaking · ${t.label}: ${t.name}`);
  let body = `<p class="prompt">${esc(q.prompt)}</p>`;
  if (q.image) body += `<img class="scene" src="${esc(q.image)}" alt="Picture for this task">`;
  if (q.choices) body += `<p><b>${esc(q.choice_prompt)}</b></p><div class="options">${q.choices.map((c, i) =>
    `<div class="option clickable ${run.choice === c ? 'chosen' : ''}" data-choice="${esc(c)}"><h4>Option ${'AB'[i]}</h4>${esc(c)}</div>`).join('')}</div>`;
  app.innerHTML = `<div class="card">
    <div class="taskhead"><h1>${esc(t.label)}: ${esc(t.name)}</h1>
      <span class="phase ${rec ? 'rec' : ''}">${rec ? '<span class="recdot"></span>Recording' : esc(phase)}</span></div>
    <div class="progress ${rec ? 'rec' : ''}"><div></div></div>
    ${extra || body}
    ${rec ? '<p class="muted">Speak now. Recording stops automatically when time is up.</p>' : '<p class="muted">When preparation time ends you will hear “Start speaking now” and recording starts automatically.</p>'}
  </div>`;
  app.querySelectorAll('[data-choice]').forEach(el => el.onclick = () => {
    run.choice = el.dataset.choice;
    app.querySelectorAll('[data-choice]').forEach(x => x.classList.toggle('chosen', x === el));
  });
}

async function speakingTask(step) {
  const R = run;
  const { task: t, q } = step;
  const item = { ...baseItem(step), prep_seconds: t.prep, response_seconds: t.response, started_at: iso() };
  if (t.choose) item.choose_seconds = t.choose;
  R.choice = null;
  await postJSON(`/api/sessions/${R.sessionId}/item`, { ...item, question: questionRecord(step) });

  let extra = '';
  if (t.key === 'persuade') {
    // Part 1: choose an option (no speaking)
    setChrome(true, `Speaking · ${t.label}: ${t.name}`);
    app.innerHTML = `<div class="card"><div class="taskhead"><h1>${esc(t.label)}: ${esc(t.name)} – Part 1</h1><span class="phase">Choose</span></div>
      <div class="progress"><div></div></div><p class="prompt">${esc(q.prompt)}</p>
      <div class="options">${q.options.map(o => optionCard(o, 'clickable')).join('')}</div>
      <p class="muted">Click the option you prefer. You do not speak in Part 1. If you do not choose, the option on the left is used.</p></div>`;
    app.querySelectorAll('.option').forEach(el => el.onclick = () => {
      R.choice = el.dataset.name;
      app.querySelectorAll('.option').forEach(x => x.classList.toggle('chosen', x === el));
    });
    await countdown(t.choose, 'Choose');
    if (R.aborted) return;
    if (!R.choice) R.choice = q.options[0].name;   // real test picks the left option
    const mine = q.options.find(o => o.name === R.choice);
    extra = `<p class="prompt">${esc(q.part2_prompt)}</p><div class="options">${optionCard({ ...mine, label: 'Your choice' }, 'chosen')}${q.part2_options.map(o => optionCard(o, 'theirs')).join('')}</div>`;
  }
  speakingScreen(step, 'Preparation', extra);
  await countdown(t.prep, 'Preparation');
  if (R.aborted) return;

  speakingScreen(step, 'Recording', extra);
  $('#timerlabel').textContent = 'Recording'; $('#timer').textContent = fmt(t.response);
  await Rec.cue();
  Rec.start();
  await countdown(t.response, 'Recording');
  const { wav, seconds } = Rec.stop();
  Object.assign(item, { recorded_seconds: seconds, ended_at: iso(), ...(R.choice ? { choice: R.choice } : {}) });
  if (R.aborted) item.ended_by = 'exited test';
  $('#timerbox').hidden = true;
  app.innerHTML = `<div class="card"><p>Saving your recording…</p></div>`;
  R.saving = (async () => {
    await api(`/api/sessions/${R.sessionId}/audio?folder=${encodeURIComponent(t.folder)}`, { method: 'PUT', body: wav });
    await postJSON(`/api/sessions/${R.sessionId}/item`, item);
  })();
  try { await R.saving; } catch (e) { alert('Could not save the recording: ' + e.message); }
}

/* ---------- writing */
async function writingTask(step) {
  const R = run;
  const { task: t, q } = step;
  const item = { ...baseItem(step), response_seconds: t.minutes * 60, started_at: iso() };
  await postJSON(`/api/sessions/${R.sessionId}/item`, { ...item, question: questionRecord(step), text: '' });
  setChrome(true, `Writing · ${t.label}: ${t.name}`);
  const left = t.key === 'email'
    ? `<p class="prompt">${esc(q.prompt)}</p><p><b>${esc(q.instructions)}</b></p><ul>${q.bullets.map(b => `<li>${esc(b)}</li>`).join('')}</ul>`
    : `<p class="prompt">${esc(q.prompt)}</p><p><b>${esc(q.instructions)}</b></p>${q.options.map(o => `<div class="option" style="margin:8px 0"><h4>${esc(o.label)}</h4>${esc(o.name)}</div>`).join('')}`;
  app.innerHTML = `<div class="card"><div class="taskhead"><h1>${esc(t.label)}: ${esc(t.name)}</h1><span class="phase">Writing</span></div>
    <div class="progress"><div></div></div>
    <div class="writing"><div>${left}<p class="muted">Write about ${t.words[0]}–${t.words[1]} words.</p></div>
    <div>${t.key === 'survey' ? `<div class="row" style="margin-bottom:8px">${q.options.map(o => `<label><input type="radio" name="opt" value="${esc(o.label)}"> ${esc(o.label)}</label>`).join('')}</div>` : ''}
      <textarea id="answer" spellcheck="${settings.spellcheck}" autocomplete="off" autocorrect="off" autocapitalize="off" placeholder="Type your response here."></textarea>
      <div class="wordcount"><span>Word count: <b id="wc">0</b></span><span id="savestate" class="muted"></span></div>
      <div class="row" style="justify-content:flex-end;margin-top:10px"><button id="next">Next</button></div></div></div></div>`;
  const ta = $('#answer'), wc = $('#wc');
  ta.focus();
  ta.addEventListener('paste', () => {});   // copy/paste inside the box is allowed (the real test has cut/copy/paste)
  ta.oninput = () => { const n = words(ta.value); wc.textContent = n; wc.className = n < t.words[0] || n > t.words[1] ? 'bad' : ''; };
  const choice = () => app.querySelector('input[name="opt"]:checked')?.value;
  let lastSaved = '';
  const save = async (final = false, endedBy) => {
    const text = ta.value;
    if (!final && text === lastSaved) return;
    const t0 = new Date(item.started_at).getTime();
    await postJSON(`/api/sessions/${R.sessionId}/item`, {
      ...item, text, word_count: words(text), ...(choice() ? { choice: choice() } : {}),
      time_used_seconds: Math.round((Date.now() - t0) / 1000),
      ...(final ? { ended_at: iso(), ended_by: endedBy } : { ended_by: 'in progress' }),
    });
    lastSaved = text;
    const ss = $('#savestate'); if (ss) ss.textContent = `Saved ${new Date().toLocaleTimeString()}`;
  };
  const auto = setInterval(() => save().catch(() => { const ss = $('#savestate'); if (ss) ss.textContent = 'Not saved – is the server window still open?'; }), 5000);
  $('#next').onclick = () => { if (confirm('Finish this task and move on? You cannot come back to it.')) R.skip?.('submitted'); };
  const how = await countdown(t.minutes * 60, 'Time remaining');
  clearInterval(auto);
  ta.readOnly = true;
  $('#timerbox').hidden = true;
  R.saving = save(true, how === 'time' ? 'time ran out' : how === 'exit' ? 'exited test' : 'clicked Next');
  try { await R.saving; } catch (e) { alert('Could not save your answer: ' + e.message + '\nPlease copy your text somewhere safe.'); }
}

/* ------------------------------------------------------------------ past sessions */
async function showSessions() {
  if (!Q) await load();
  const list = await api(`/api/sessions?profile=${encodeURIComponent(PROFILE.id)}`);
  app.innerHTML = `<h1>${esc(PROFILE.name)}'s past sessions</h1>
  <p class="muted">Each session is a folder inside <span class="path">${esc(STATUS.sessions_folder || 'sessions')}/${esc(PROFILE.id)}</span>.</p>
  ${list.length ? `<table><tr><th>Date and time</th><th>Type</th><th>Responses</th><th>Score</th><th></th></tr>
  ${list.map(s => `<tr><td>${esc(new Date(s.started_at).toLocaleString())}</td><td>${esc(s.mode)}</td><td>${s.count}</td>
    <td>${s.scored ? '✔ scored' : '<span class="muted">not yet</span>'}</td><td><a href="#/session/${encodeURIComponent(s.id)}">Open</a></td></tr>`).join('')}</table>`
    : '<div class="card">No sessions yet. Start a test from the home page.</div>'}`;
}

const SCORE_PROVIDERS = { claude: 'Claude', chatgpt: 'ChatGPT' };

function reportHTML(markdown) {
  const inline = text => esc(text)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
  const lines = markdown.trim().split(/\r?\n/);
  const html = [];
  const cells = line => line.trim().replace(/^\||\|$/g, '').split('|').map(cell => cell.trim());
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    const heading = /^#{1,6}\s+(.+)$/.exec(line);
    if (heading) {
      html.push(`<h3>${inline(heading[1])}</h3>`);
    } else if (line.startsWith('|') && /^\s*\|?[\s:|-]*---/.test(lines[i + 1] || '') && lines[i + 1].includes('|')) {
      const row = (values, tag) => `<tr>${values.map(value => `<${tag}>${inline(value)}</${tag}>`).join('')}</tr>`;
      const headers = row(cells(line), 'th');
      const body = [];
      i += 2;
      while (i < lines.length && lines[i].trim().startsWith('|')) body.push(row(cells(lines[i++]), 'td'));
      i--;
      html.push(`<div class="score-table" tabindex="0" aria-label="Rubric scores"><table><thead>${headers}</thead><tbody>${body.join('')}</tbody></table></div>`);
    } else if (/^(?:[-*]|\d+\.)\s+/.test(line)) {
      html.push(`<p class="score-point">${inline(line)}</p>`);
    } else if (line && !/^---+$/.test(line)) {
      html.push(`<p>${inline(line)}</p>`);
    }
  }
  return html.join('');
}

function scorePanel(provider, result, ready) {
  const name = SCORE_PROVIDERS[provider];
  const running = result.status === 'running';
  return `<h3 class="score-provider">${name}</h3>
    <div class="row">
      <button data-score-run ${!ready || running ? 'disabled' : ''}>${result.report ? 'Score again' : 'Score with ' + name}</button>
      ${result.report ? '<button class="secondary" data-score-copy>Copy report</button>' : ''}
    </div>
    ${running ? '<p class="muted" role="status">Scoring this session…</p>' : ''}
    ${result.error ? `<p class="error" role="alert">${esc(result.error)}</p>` : ''}
    <p class="error" data-score-error role="alert" hidden></p>
    ${result.report ? `<div class="score-report">${reportHTML(result.report)}</div>`
      : '<p class="muted">No report saved yet.</p>'}
    <details class="score-import"><summary>Paste a ${name} report</summary>
      <form data-score-import>
        <label for="report-${provider}">Score and feedback</label>
        <textarea id="report-${provider}" name="report" rows="6" required></textarea>
        <button class="secondary">Save ${name} report</button>
      </form>
    </details>`;
}

function connectScores(id, initial, ready) {
  const results = $('#score-results');
  const root = `/api/sessions/${encodeURIComponent(id)}`;
  let previous = {};
  const render = scores => {
    for (const provider of Object.keys(SCORE_PROVIDERS)) {
      if (JSON.stringify(scores[provider]) === JSON.stringify(previous[provider])) continue;
      const panel = results.querySelector(`[data-provider="${provider}"]`);
      const draft = panel.querySelector('textarea')?.value;
      const open = panel.querySelector('details')?.open;
      panel.innerHTML = scorePanel(provider, scores[provider], ready);
      if (draft) {
        panel.querySelector('textarea').value = draft;
        panel.querySelector('details').open = open;
      }
    }
    previous = scores;
  };
  const submit = async (panel, data, button) => {
    const error = panel.querySelector('[data-score-error]');
    error.hidden = true;
    button.disabled = true;
    try {
      const scores = await postJSON(`${root}/scores/${panel.dataset.provider}`, data);
      if (data.report) panel.querySelector('textarea').value = '';
      render(scores);
    } catch (e) {
      error.textContent = e.message;
      error.hidden = false;
    } finally {
      if (button.isConnected) button.disabled = false;
    }
  };
  results.addEventListener('click', async event => {
    const button = event.target.closest('button');
    if (!button) return;
    const panel = button.closest('[data-provider]');
    if (!panel) return;
    if (button.hasAttribute('data-score-run')) await submit(panel, {}, button);
    if (button.hasAttribute('data-score-copy')) {
      try {
        await navigator.clipboard.writeText(previous[panel.dataset.provider].report);
        button.textContent = 'Copied';
      } catch {
        const error = panel.querySelector('[data-score-error]');
        error.textContent = 'Clipboard unavailable. You can select and copy the report.';
        error.hidden = false;
      }
    }
  });
  results.addEventListener('submit', event => {
    event.preventDefault();
    const form = event.target;
    if (form.matches('[data-score-import]')) {
      submit(form.closest('[data-provider]'), { report: form.elements.report.value }, form.querySelector('button'));
    }
  });
  render(initial);
  return render;
}

let pollTimer = null;
async function showSession(id) {
  clearTimeout(pollTimer);
  if (!Q) await load();
  let s;
  try { s = await api(`/api/sessions/${encodeURIComponent(id)}`); } catch (e) { app.innerHTML = `<div class="error">${esc(e.message)}</div>`; return; }
  const pending = s.items.some(it => it.has_audio && !it.transcript);
  app.innerHTML = `<p><a href="#/sessions">← All sessions</a></p>
  <h1>Session ${esc(s.id)}</h1>
  <p><span class="phase">${esc((PROFILES.profiles.find(p => p.id === s.profile) || {}).name || s.profile)} · Target: CELPIP ${esc((PROFILES.profiles.find(p => p.id === s.profile) || SETTINGS).target_level)}</span></p>
  <p class="muted">Started ${esc(new Date(s.started_at).toLocaleString())}${s.finished_at ? ` · finished ${esc(new Date(s.finished_at).toLocaleString())}` : ''}<br>
  Folder: <span class="path">${esc(s.path)}</span></p>
  <section id="score-results" aria-label="Scoring results">
    <h2>Scoring results</h2>
    <p class="muted">Both providers use the same CELPIP scoring guide. Speaking listenability is provisional because scoring uses transcripts and delivery statistics.</p>
    <p class="muted">Automatic scoring sends the session text to your signed-in Claude Code or Codex client.</p>
    <div class="score-grid">
      <article class="card score-panel" aria-label="Claude results" data-provider="claude"></article>
      <article class="card score-panel" aria-label="ChatGPT results" data-provider="chatgpt"></article>
    </div>
    <details class="card"><summary>Score in Claude or ChatGPT and import the report</summary>
      <p>Attach SESSION.md and ask “Score this CELPIP practice session using the scoring guide inside the file, and give me detailed feedback.” Paste the report into its matching column.</p>
      <div class="row"><button id="reveal">Show SESSION.md in Finder</button>
        <a class="btn secondary" target="_blank" href="/sessions/${encodeURIComponent(s.profile)}/${encodeURIComponent(s.id)}/SESSION.md">Open SESSION.md</a></div>
    </details>
  </section>
  ${pending ? `<div class="notice">Some transcripts are still being made (they appear automatically). <button class="secondary" id="tx">Transcribe now</button></div>` : ''}
  ${s.items.map(it => {
    const q = it.question || {};
    return `<div class="card"><div class="taskhead"><h2 style="margin:0">${esc(it.section === 'writing' ? 'Writing' : 'Speaking')} · ${esc(it.task_label)}: ${esc(it.task_name)}</h2>
      <span class="muted">${it.section === 'writing' ? `${it.word_count ?? 0} words · ${fmt(it.time_used_seconds || 0)} used of ${fmt(it.response_seconds || 0)}` : `${it.recorded_seconds ?? '–'}s recorded of ${it.response_seconds}s`}</span></div>
      <details><summary>Question</summary>
        <p>${esc(q.prompt)}</p>${q.instructions ? `<p><b>${esc(q.instructions)}</b></p>` : ''}
        ${q.bullets ? `<ul>${q.bullets.map(b => `<li>${esc(b)}</li>`).join('')}</ul>` : ''}
        ${q.options ? `<div class="options">${q.options.map(o => optionCard(o)).join('')}</div>` : ''}
        ${q.part2_prompt ? `<p>${esc(q.part2_prompt)}</p><div class="options">${q.part2_options.map(o => optionCard(o, 'theirs')).join('')}</div>` : ''}
        ${q.choices ? `<ul>${q.choices.map(c => `<li>${esc(c)}</li>`).join('')}</ul>` : ''}
        ${q.image ? `<img class="scene" src="${esc(q.image)}" alt="">` : ''}
      </details>
      ${it.choice ? `<p>Option chosen: <b>${esc(it.choice)}</b></p>` : ''}
      ${it.has_audio ? `<audio controls preload="none" src="/sessions/${encodeURIComponent(s.profile)}/${encodeURIComponent(s.id)}/${encodeURIComponent(it.folder)}/response.wav"></audio>
        ${it.transcript ? `<details open><summary>Transcript (automatic)</summary><pre class="transcript">${esc(it.transcript)}</pre></details>`
        : `<p class="muted">Transcript: ${esc(it.transcript_status || 'not made yet')}</p>`}` : ''}
      ${it.section === 'writing' ? `<pre class="response">${esc(it.text || '(nothing written)')}</pre>` : ''}
      ${it.section === 'speaking' && !it.has_audio ? '<p class="muted">No recording saved for this task.</p>' : ''}
      <p class="muted" style="font-size:13px">Saved in <span class="path">${esc(it.folder)}/</span></p></div>`;
  }).join('')}`;
  const scoredItems = s.items.filter(it => it.folder !== 'speaking-00-practice');
  const ready = scoredItems.some(it => it.transcript || it.text) &&
    !scoredItems.some(it => it.has_audio && !it.transcript);
  const updateScores = connectScores(id, s.scores, ready);
  $('#reveal').onclick = () => postJSON(`/api/sessions/${encodeURIComponent(id)}/reveal`, {});
  const tx = $('#tx');
  if (tx) tx.onclick = async () => { const r = await postJSON(`/api/sessions/${encodeURIComponent(id)}/transcribe`, {}); if (!r.available) alert(r.error); };
  // Re-draw only when a new transcript has arrived, so audio playback is not interrupted.
  const have = s.items.filter(it => it.transcript).length;
  const poll = async () => {
    if (location.hash !== `#/session/${encodeURIComponent(id)}`) return;
    const path = `/api/sessions/${encodeURIComponent(id)}`;
    const now = await api(pending ? path : path + '/scores').catch(() => null);
    if (location.hash !== `#/session/${encodeURIComponent(id)}`) return;
    if (pending && now && now.items.filter(it => it.transcript).length !== have) return showSession(id);
    if (now) updateScores(pending ? now.scores : now);
    pollTimer = setTimeout(poll, 4000);
  };
  pollTimer = setTimeout(poll, 4000);
}

/* ------------------------------------------------------------------ system check */
async function showCheck() {
  setChrome(false);
  const steps = [
    ['server', 'App server', 'The page can talk to the local server that saves your files.'],
    ['voice', '“Start speaking now” cue', 'Your Mac’s voice plays the cue used before each recording. Turn your volume up.'],
    ['mic', 'Microphone', 'Records 5 seconds. When asked, say: “I am practising for my CELPIP speaking test.”'],
    ['disk', 'Saving to disk', 'Sends that recording to the server, which writes it to disk and reads it back.'],
    ['tx', 'Transcription', 'Turns the recording into text on this Mac (offline). Takes about 10–20 seconds.'],
  ];
  app.innerHTML = `<h1>System check</h1>
  <p class="muted">Run this before a practice test, or whenever something seems wrong. It does not create a practice session.</p>
  <table>${steps.map(([k, name, what]) => `<tr><td style="width:34px;font-size:20px" id="st-${k}">⚪</td>
    <td><b>${name}</b><br><span class="muted">${what}</span><div id="out-${k}" style="margin-top:4px"></div></td></tr>`).join('')}</table>
  <div class="row" style="margin-top:16px"><button id="runcheck">Run system check</button>
    <span class="meter" id="chkmeter" hidden><div id="lvl"></div></span><span id="chkmsg" class="muted"></span></div>`;
  const set = (k, ok, html) => { $(`#st-${k}`).textContent = ok === null ? '⏳' : ok ? '✅' : '❌'; if (html !== undefined) $(`#out-${k}`).innerHTML = html; };
  $('#runcheck').onclick = async () => {
    const btn = $('#runcheck'); btn.disabled = true;
    steps.forEach(([k]) => set(k, undefined, '')); steps.forEach(([k]) => $(`#st-${k}`).textContent = '⚪');
    let wav = null;
    try {
      // 1. server
      set('server', null);
      try { STATUS = await api('/api/status'); set('server', true, `<span class="muted">Connected. Sessions are saved in <span class="path">${esc(STATUS.sessions_folder)}</span></span>`); }
      catch (e) { set('server', false, `<span class="error">Cannot reach the server. Is the Terminal window from “Start CELPIP Practice” still open?</span>`); return; }
      // 2. voice cue
      set('voice', null);
      if ('speechSynthesis' in window) {
        await new Promise(r => { const u = new SpeechSynthesisUtterance('Start speaking now.'); u.onend = r; u.onerror = r; speechSynthesis.cancel(); speechSynthesis.speak(u); setTimeout(r, 4000); });
        set('voice', true, '<span class="muted">Played. If you heard nothing, check your volume (the test still works; you will see the recording indicator).</span>');
      } else set('voice', false, '<span class="muted">This browser has no built-in voice; a beep will be used instead.</span>');
      // 3. microphone
      set('mic', null, '<span class="muted">Asking for microphone permission – choose <b>Allow</b>…</span>');
      try { await Rec.init(); } catch (e) {
        set('mic', false, `<span class="error">Microphone blocked: ${esc(e.message)}. Click the microphone/lock icon in the address bar and allow it, and check System Settings → Privacy &amp; Security → Microphone. Then run the check again.</span>`); return;
      }
      $('#chkmeter').hidden = false;
      const meter = () => { if (Rec.stream && $('#lvl')) { $('#lvl').style.width = `${Math.min(100, Rec.level * 400)}%`; requestAnimationFrame(meter); } }; meter();
      let peak = 0; const pk = setInterval(() => peak = Math.max(peak, Rec.level), 50);
      Rec.start();
      for (let i = 5; i > 0; i--) { set('mic', null, `<b style="color:#c0392b"><span class="recdot"></span>Recording – speak now… ${i}</b>`); await sleep(1000); }
      clearInterval(pk);
      const rec = Rec.stop(); wav = rec.wav;
      const url = URL.createObjectURL(wav);
      const loud = peak > 0.01;
      set('mic', loud, `${loud ? '' : '<span class="error">Very little sound was picked up. Check that the right microphone is selected (System Settings → Sound → Input) and speak closer.</span><br>'}
        <span class="muted">Listen back:</span> <audio controls src="${url}"></audio>`);
      // 4. disk
      set('disk', null);
      const w = await api('/api/selftest/write', { method: 'PUT', body: wav });
      set('disk', w.ok && w.sessions_writable, w.ok
        ? `<span class="muted">Wrote and read back ${(w.bytes / 1024).toFixed(0)} KB at <span class="path">${esc(w.path)}</span>. Sessions folder is ${w.sessions_writable ? 'writable' : '<b>NOT writable</b>'}.</span>`
        : `<span class="error">${esc(w.error || 'The file read back from disk did not match.')}</span>`);
      // 5. transcription
      set('tx', null, '<span class="muted">Transcribing…</span>');
      const t = await api('/api/selftest/transcribe', { method: 'POST' });
      set('tx', t.ok, t.ok
        ? `<span class="muted">Heard (in ${t.seconds}s):</span> <b>“${esc(t.text || '[no speech detected]')}”</b><br><span class="muted">${t.stats.word_count} words, ${t.stats.filler_words} fillers, mode: ${esc(t.stats.transcript_mode)}</span>`
        : `<span class="error">${esc(t.error)}</span>`);
      $('#chkmsg').innerHTML = t.ok ? '<b style="color:var(--ok)">All set – you can start practising.</b>' : '';
    } catch (e) {
      $('#chkmsg').innerHTML = `<span class="error">Check stopped: ${esc(e.message)}</span>`;
    } finally {
      btn.disabled = false; btn.textContent = 'Run again';
      if (Rec.stream) { Rec.stream.getTracks().forEach(t => t.stop()); Rec.ctx.close(); Rec.stream = null; }
      $('#chkmeter') && ($('#chkmeter').hidden = true);
    }
  };
}

/* ------------------------------------------------------------------ profiles */
async function showProfiles() {
  setChrome(false);
  PROFILES = await api('/api/profiles');
  const def = PROFILES.default;
  const last = localStorage.getItem('profile') || def;
  app.innerHTML = `<div class="card" style="max-width:560px;margin:40px auto;text-align:center">
    <h1>Who is practising?</h1>
    <p class="muted">Each person's tests, recordings and scores are kept separately.</p>
    <div class="grid" style="grid-template-columns:1fr 1fr;margin-top:18px">
      ${PROFILES.profiles.map(p => `<button class="big profile-btn" data-p="${esc(p.id)}" style="text-align:center${p.id === last ? ';border:2px solid var(--blue2)' : ''}">
        <b style="font-size:24px">${esc(p.name)}</b><span>Target: CELPIP ${esc(p.target_level)}${p.id === def ? ' · default' : ''}</span></button>`).join('')}
    </div>
    <p class="muted" style="font-size:13px;margin-top:14px">Press Enter for ${esc((PROFILES.profiles.find(p => p.id === last) || {}).name)}.</p></div>`;
  const choose = id => {
    PROFILE = PROFILES.profiles.find(p => p.id === id);
    sessionStorage.setItem('profile', id); localStorage.setItem('profile', id);
    document.onkeydown = null;
    if (location.hash === '#/' || location.hash === '') route(); else location.hash = '#/';
  };
  app.querySelectorAll('[data-p]').forEach(b => b.onclick = () => choose(b.dataset.p));
  app.querySelector(`[data-p="${last}"]`)?.focus();
  document.onkeydown = e => { if (e.key === 'Enter' && !e.target.closest('[data-p]')) choose(last); };
}

function showWho() {
  let el = $('#who');
  if (!el) { el = document.createElement('a'); el.id = 'who'; el.href = '#/profile'; el.title = 'Switch profile';
    el.style.cssText = 'color:#fff;background:#ffffff22;border-radius:14px;padding:3px 12px;text-decoration:none;font-size:14px';
    $('#mainnav').prepend(el); }
  el.textContent = `👤 ${PROFILE.name}`;
}

window.addEventListener('beforeunload', e => { if (run) { e.preventDefault(); e.returnValue = ''; } });
(async () => {   // keep the choice while this tab stays open; a fresh start shows the picker
  const id = sessionStorage.getItem('profile');
  if (id) { try { PROFILES = await api('/api/profiles'); PROFILE = PROFILES.profiles.find(p => p.id === id) || null; } catch (e) {} }
  route();
})();
