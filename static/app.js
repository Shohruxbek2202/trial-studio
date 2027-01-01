// Trial Studio frontend (vanilla). Token bu yerda hech qachon yo'q.
const $ = s => document.querySelector(s);
const api = async (u, o = {}) => {
  const r = await fetch(u, o.body && typeof o.body !== 'string' && !(o.body instanceof FormData)
    ? {...o, body: JSON.stringify(o.body), headers: {'Content-Type': 'application/json'}} : o);
  if (!r.ok) { let d = ''; try { d = (await r.json()).detail } catch {} throw new Error(d || r.status) }
  return r.json();
};
const toast = m => { const t = $('#toast'); t.textContent = m; t.hidden = false; setTimeout(() => t.hidden = true, 4000) };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const fmt = n => n == null ? '–' : Number(n).toLocaleString('ru');
let S = {src: null, gaplar: [], gsel: new Set(), turlar: new Set(), vsel: new Set(), reels: []};

async function poll(id, label) {
  const chip = $('#vazifa'); chip.hidden = false; chip.classList.remove('err');
  for (;;) {
    const v = await api('/api/vazifa/' + id);
    chip.textContent = `${label}: ${v.xabar || v.holat}`;
    if (v.holat === 'tayyor') { setTimeout(() => chip.hidden = true, 1500); return v.natija }
    if (v.holat === 'xato') { chip.classList.add('err'); throw new Error(v.xabar) }
    await new Promise(r => setTimeout(r, 1500));
  }
}

async function loadReels(y) {
  $('#reels').innerHTML = '<div class="mut">Yuklanmoqda…</div>';
  try { S.reels = await api('/api/reels' + (y ? '?yangila=1' : '')) } catch (e) { $('#reels').innerHTML = `<div class="mut">${esc(e.message)}</div>`; return }
  $('#reels').innerHTML = S.reels.map(r => `<div class="reel" data-id="${r.id}"><img loading="lazy" src="/api/thumb/${r.id}"><div class="m">${fmt(r.views)} ko'rish<br>${(r.timestamp || '').slice(0, 10)}</div></div>`).join('') || '<div class="mut">Reels yo\'q</div>';
  document.querySelectorAll('.reel').forEach(e => e.onclick = () => pick(e.dataset.id));
}

async function pick(id) {
  document.querySelectorAll('.reel').forEach(e => e.classList.toggle('sel', e.dataset.id === id));
  try {
    const chip = $('#vazifa'); chip.hidden = false; chip.textContent = 'Video yuklanmoqda…';
    await setSrc(id, await api('/api/source/' + id, {method: 'POST', body: {}}));
    await runAvto(id);
  } catch (e) { toast(e.message) }
}
async function setSrc(id, info) {
  S.src = id; S.gsel.clear(); S.gaplar = [];
  $('#dv-bosh').hidden = true; $('#dv').hidden = false;
  $('#pv').src = `/media/src/${id}.mp4`;
  $('#sifat').innerHTML = `${info.w}×${info.h} · ${info.fps} fps · ${info.davomiylik} s · ${(info.bitrate / 1e6).toFixed(1)} Mbit/s` + (info.ogohlantirish ? `<div class="w">⚠ ${esc(info.ogohlantirish)}</div>` : '');
  const t = await api('/api/stt/' + id); S.gaplar = t.gaplar; drawGaps(); hint();
}
async function runAvto(id) {
  const r = await api('/api/avto/' + id, {method: 'POST'});
  await poll(r.vazifa, 'Avto');
  const t = await api('/api/stt/' + id); S.gaplar = t.gaplar; drawGaps(); loadVar();
}
function drawGaps() {
  $('#gaplar').innerHTML = S.gaplar.map(g => `<div class="gap ${S.gsel.has(g.i) ? 'sel' : ''}" data-i="${g.i}"><small>${g.s.toFixed(1)}s</small><span>${esc(g.matn)}</span></div>`).join('');
  document.querySelectorAll('.gap').forEach(e => e.onclick = () => {
    const i = +e.dataset.i; S.gsel.has(i) ? S.gsel.delete(i) : S.gsel.add(i); drawGaps(); hint();
  });
}
function hint() {
  const t = S.turlar, n = S.gsel.size, m = [];
  if (t.has('cold_open')) m.push(n === 1 ? '' : 'Cold open: bitta gap tanlang');
  if (t.has('qisqa')) m.push(n ? '' : 'Qisqa: gaplarni tanlang');
  if ((t.has('cold_open') || t.has('qisqa') || t.has('bosh_kes')) && !S.gaplar.length) m.push('Avval «Matnga aylantir»');
  $('#hint').textContent = m.filter(Boolean).join(' · ');
  $('#hook').hidden = !t.has('hook_matn');
}
document.querySelectorAll('#turlar button').forEach(b => b.onclick = () => {
  const t = b.dataset.t; S.turlar.has(t) ? S.turlar.delete(t) : S.turlar.add(t); b.classList.toggle('on'); hint();
});
$('#stt').onclick = async () => {
  try { const r = await api('/api/stt/' + S.src, {method: 'POST'}); const o = await poll(r.vazifa, 'Matn'); S.gaplar = o.gaplar; S.gsel.clear(); drawGaps(); hint() } catch (e) { toast(e.message) }
};
$('#lp-ok').onclick = async () => {
  try { await setSrc(S.src, await api('/api/source/' + S.src, {method: 'POST', body: {local_path: $('#lp').value}})); await runAvto(S.src) } catch (e) { toast(e.message) }
};
$('#upload').onchange = async e => {
  const fd = new FormData(); fd.append('file', e.target.files[0]);
  try { const r = await api('/api/upload', {method: 'POST', body: fd}); await setSrc(r.id, r); await runAvto(r.id) } catch (x) { toast(x.message) }
};
$('#yasash').onclick = async () => {
  const t = [...S.turlar], g = [...S.gsel].sort((a, b) => a - b), param = {};
  if (!t.length) return toast('Tur tanlang');
  if (t.includes('cold_open')) { if (g.length !== 1) return toast('Cold open uchun bitta gap'); param.gap_i = g[0] }
  if (t.includes('qisqa')) { if (!g.length) return toast('Qisqa uchun gaplar tanlang'); param.gaplar = g; param.cta_oxirgi = true }
  if (t.includes('hook_matn')) { param.matn = $('#hook').value.trim(); if (!param.matn) return toast('Hook matnini yozing') }
  if (t.includes('tezlik')) param.k = 1.1;
  try {
    const r = await api('/api/variant', {method: 'POST', body: {src: S.src, tur: t, param, izoh: $('#izoh').value}});
    await poll(r.vazifa, 'Variant'); loadVar();
  } catch (e) { toast(e.message) }
};

const TUR = {cold_open: 'Cold open', qisqa: 'Qisqa', hook_matn: 'Hook matn', bosh_kes: 'Bosh kes', tezlik: 'Tezlik'};
async function loadVar() {
  const v = await api('/api/variantlar');
  S.vsel = new Set([...S.vsel].filter(i => v.some(x => x.id === i)));
  $('#variantlar').innerHTML = v.map(x => `<div class="v"><video src="/media/out/${x.id}.mp4" controls muted preload="metadata"></video>
    <div>${x.tur.map(t => `<span class="tag">${TUR[t] || t}</span>`).join('')}</div>
    <div class="inf">${x.davomiylik} s · ${x.w}×${x.h} · ${(x.bitrate / 1e6).toFixed(1)} Mbit/s</div>
    <input data-id="${x.id}" value="${esc(x.izoh)}" placeholder="Izoh">
    <div class="top"><label><input type="checkbox" data-sel="${x.id}" ${S.vsel.has(x.id) ? 'checked' : ''} style="width:auto;margin:0"> Belgilash</label><button class="x" data-del="${x.id}">✕</button></div></div>`).join('') || '<div class="mut">Hali variant yo\'q</div>';
  document.querySelectorAll('[data-sel]').forEach(c => c.onchange = () => { c.checked ? S.vsel.add(c.dataset.sel) : S.vsel.delete(c.dataset.sel); btn() });
  document.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { try { await api('/api/variant/' + b.dataset.del, {method: 'DELETE'}) } catch (e) { toast(e.message) } loadVar() });
  document.querySelectorAll('.v input[data-id]').forEach(i => i.onchange = () => api('/api/variant/' + i.dataset.id, {method: 'PATCH', body: {izoh: i.value}}));
  btn();
}
const btn = () => { $('#joyla').disabled = !S.vsel.size; $('#joyla').textContent = `Trial'ga joylash${S.vsel.size ? ' (' + S.vsel.size + ')' : ''}` };
$('#joyla').onclick = () => {
  $('#mtext').textContent = `${S.vsel.size} ta video trial reels qilib joylanadi. Davom etasizmi?`; $('#modal').hidden = false;
};
$('#m-yoq').onclick = () => $('#modal').hidden = true;
$('#m-ha').onclick = async () => {
  $('#modal').hidden = true;
  const soat = $('#m-soat').value;
  try { const r = await api('/api/joyla', {method: 'POST', body: {variantlar: [...S.vsel], tasdiq: true, soat}}); if (r.vazifa) await poll(r.vazifa, 'Joylash'); S.vsel.clear(); loadVar(); loadNavbat(); loadNatija() } catch (e) { toast(e.message) }
};

async function loadNavbat() {
  const q = await api('/api/navbat');
  $('#navbat').innerHTML = q.map(x => `<div class="nv ${x.holat === 'xato' ? 'err' : ''}"><span>${esc(x.id)} · ${x.holat === 'kutmoqda' ? new Date(x.vaqt * 1000).toLocaleString('ru', {day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'}) : esc(x.holat)}${x.xabar ? '<br>' + esc(x.xabar) : ''}</span><button class="x" data-nv="${esc(x.id)}">✕</button></div>`).join('');
  document.querySelectorAll('[data-nv]').forEach(b => b.onclick = async () => { await api('/api/navbat/' + b.dataset.nv, {method: 'DELETE'}); loadNavbat() });
}
async function loadHolat() {
  const h = await api('/api/holat');
  $('#ulash').textContent = h.username ? '@' + h.username : 'Instagram ulash';
  $('#ulash').classList.toggle('primary', !h.username);
  $('#lp-b').hidden = !h.lokal;
}
$('#ulash').onclick = () => { $('#u-modal').hidden = false; $('#u-token').focus() };
$('#u-yoq').onclick = () => { $('#u-token').value = ''; $('#u-modal').hidden = true };
$('#u-ha').onclick = async () => {
  try { await api('/api/ulash', {method: 'POST', body: {token: $('#u-token').value}}); $('#u-token').value = ''; $('#u-modal').hidden = true; loadHolat(); loadReels(true) } catch (e) { toast(e.message) }
};

async function loadAvto() {
  const {soat} = await api('/api/avto-rejim');
  $('#avto').textContent = soat ? `Avto: har ${soat} soatda` : "Avto: o'chiq";
  $('#avto').classList.toggle('primary', !!soat); if (soat) $('#a-soat').value = soat;
}
$('#avto').onclick = () => $('#a-modal').hidden = false;
$('#a-yoq').onclick = () => $('#a-modal').hidden = true;
$('#a-ha').onclick = async () => {
  try { await api('/api/avto-rejim', {method: 'POST', body: {soat: +$('#a-soat').value, tasdiq: true}}); $('#a-modal').hidden = true; loadAvto(); loadNavbat() } catch (e) { toast(e.message) }
};

async function loadNatija() {
  let n = []; try { n = await api('/api/natija') } catch (e) { toast(e.message) }
  const v = x => (x.insights || {});
  $('#k-joy').textContent = n.length;
  $('#k-views').textContent = fmt(n.reduce((a, x) => a + (v(x).views || 0), 0));
  const best = n.filter(x => v(x).views != null).sort((a, b) => v(b).views - v(a).views)[0];
  $('#k-best').textContent = best ? best.variant : '–';
  $('#nt').innerHTML = n.map(x => { const i = v(x), w = i.ig_reels_avg_watch_time;
    return `<tr class="${best === x ? 'best' : ''}"><td>${esc(x.variant)} <span class="mut">${(x.tur || []).join('+')}</span></td><td>${x.vaqt}</td><td>${fmt(i.views)}</td><td>${fmt(x.asl_views)}</td><td>${fmt(i.reach)}</td><td>${w ? (w / 1000).toFixed(1) : '–'}</td><td>${fmt(i.saved)}</td><td>${fmt(i.shares)}</td><td>${fmt(i.comments)}</td></tr>` }).join('') || '<tr><td colspan="9" class="mut">Hali joylanmagan</td></tr>';
}
$('#yangila').onclick = () => loadReels(true);
$('#n-yangila').onclick = loadNatija;
setInterval(loadNavbat, 60000);
loadHolat(); loadAvto(); loadReels(); loadVar(); loadNavbat(); loadNatija();
