// Cek regresi Konfirmasi PPKA Organik. Tanpa framework, hanya stdlib Node.
const assert = require('assert');
const eq = assert.strictEqual, deq = assert.deepEqual, ok = assert.ok;
const fs = require('fs'), path = require('path'), vm = require('vm');
const html = fs.readFileSync(path.join(__dirname, 'app_gui.html'), 'utf8');
const cut = (a, b) => {
  const s = html.indexOf(a), e = html.indexOf(b, s);
  assert(s >= 0 && e > s, `blok tidak ditemukan: ${a}`);
  return html.slice(s, e);
};
const ppkaCode = cut('    let confirmedPPKAData = null;', '    async function saveChecklist(type) {');
const selectCode = cut('    async function selectWO(', '    let activeDetail = {};');
const resp = (status, body) => ({ ok: status >= 200 && status < 300, status, json: async () => body });
const okBody = (nipp, nama, jabatan) => ({
  status: 200, ok: true, result: 'success', message: 'PPKA terverifikasi.',
  data: { nipp, nama, jabatan, email: 'x@kai.id' }
});
const el = (extra = {}) => {
  const c = new Set();
  return Object.assign({ value: '', textContent: '', className: '', disabled: false,
    classList: { add: x => c.add(x), remove: x => c.delete(x), contains: x => c.has(x),
      toggle: (x, f) => { if (f === undefined) f = !c.has(x); f ? c.add(x) : c.delete(x); return f; } }
  }, extra);
};
function runtime(fetchImpl) {
  const ids = ['ppka-nipp', 'ppka-organic-name', 'ppka-organic-position', 'ppka-name-display', 'ppka-nonorg-name', 'ppka-nonorg-email', 'ppka-organic-section', 'ppka-nonorg-section', 'btn-confirm-ppka', 'btn-final-label', 'work-date', 'empty-wo-placeholder', 'active-wo-container', 'active-wo-title', 'active-wo-desc', 'active-wo-badge', 'active-wo-rejected-banner'];
  const elements = {};
  ids.forEach(id => { elements[id] = el(); });
  elements['ppka-organic-position'].value = 'PPKA Stasiun';
  elements['ppka-nonorg-email'].value = '-';
  const radios = { organic: { value: 'organic', checked: true }, 'non organic': { value: 'non organic', checked: false } };
  const calls = [], storage = {}, writes = [], alerts = [], logs = [];
  const ctx = {
    console, Date, activeHid: '976965', elements, radios, calls, storage, writes, alerts, logs, onLoad: null,
    document: {
      getElementById: id => elements[id] || null,
      querySelector: sel => {
        if (sel === 'input[name="ppka-type"]:checked') return Object.values(radios).find(r => r.checked) || null;
        const m = sel.match(/^input\[name="ppka-type"\]\[value="(.+)"\]$/);
        return m ? (radios[m[1]] || null) : null;
      }
    },
    localStorage: { getItem: k => (k in storage ? storage[k] : null), setItem: (k, v) => { storage[k] = String(v); writes.push(k); } },
    fetch: (url, opts) => { calls.push({ url, opts }); return fetchImpl(url, opts); },
    alert: m => alerts.push(String(m)), log: m => logs.push(String(m)),
    updateSubmitButtonLabel: () => {}, updateWorkTimeSummary: () => {},
    loadActiveWODetail: hid => (ctx.onLoad ? ctx.onLoad(hid) : Promise.resolve())
  };
  vm.createContext(ctx);
  vm.runInContext(ppkaCode, ctx);
  vm.runInContext(selectCode, ctx);
  ctx.get = e => vm.runInContext(e, ctx);
  ctx.setRadio = v => Object.keys(radios).forEach(k => { radios[k].checked = k === v; });
  return ctx;
}
(async () => {
  // 1. Sukses eksplisit: POST JSON, field terisi, teks tepat 'OTP Valid', persist aktif.
  let r = runtime(async () => resp(200, okBody('64789', 'Budi Santoso', 'PPKA Stasiun')));
  r.elements['ppka-nipp'].value = '64789';
  await r.confirmPPKAOrganik();
  eq(r.calls.length, 1); eq(r.calls[0].url, '/api/ppka/confirm'); eq(r.calls[0].opts.method, 'POST');
  eq(r.calls[0].opts.headers['Content-Type'], 'application/json');
  deq(JSON.parse(r.calls[0].opts.body), { hid: '976965', nipp: '64789' });
  eq(r.elements['ppka-organic-name'].value, 'Budi Santoso');
  eq(r.elements['ppka-organic-position'].value, 'PPKA Stasiun');
  eq(r.elements['ppka-name-display'].textContent, 'OTP Valid');
  deq(r.get('confirmedPPKAData'), { nipp: '64789', name: 'Budi Santoso', position: 'PPKA Stasiun' });
  eq(JSON.parse(r.storage['p3ste_ppka_976965']).name, 'Budi Santoso');
  eq(r.elements['btn-confirm-ppka'].disabled, false);
  // 2. Ditolak: pesan server tampil, tanpa field/persist, tombol aktif lagi.
  r = runtime(async () => resp(422, { status: 422, ok: false, result: 'rejected', message: 'NIPP tidak cocok.' }));
  r.elements['ppka-nipp'].value = '64789';
  await r.confirmPPKAOrganik();
  ok(r.elements['ppka-name-display'].textContent.includes('NIPP tidak cocok.'));
  eq(r.elements['ppka-organic-name'].value, ''); eq(r.get('confirmedPPKAData'), null);
  eq(r.writes.length, 0); eq(r.elements['btn-confirm-ppka'].disabled, false);
  // 3. Malformed/profil mismatch: tanpa coercion object/list, tanpa message sukses, tanpa persist.
  for (const body of [
    { status: 200, ok: true, result: 'success', message: 'PPKA terverifikasi.', data: { nipp: '64789', nama: ['Budi'], jabatan: { x: 1 } } },
    okBody('11111', 'Orang Lain', 'PPKA Stasiun')
  ]) {
    r = runtime(async () => resp(200, body));
    r.elements['ppka-nipp'].value = '64789';
    await r.confirmPPKAOrganik();
    eq(r.elements['ppka-organic-name'].value, ''); eq(r.get('confirmedPPKAData'), null);
    ok(!r.elements['ppka-name-display'].textContent.includes('OTP Valid'));
    ok(!r.elements['ppka-name-display'].textContent.includes('terverifikasi'));
    eq(r.writes.length, 0);
  }
  // 4. Draft/detail: isi field saja; detail WO nonaktif diabaikan; Non-Organik tetap terisi.
  r = runtime(async () => resp(200, okBody('64789', 'X', 'Y')));
  r.applyPPKADataToPanel('976965', { type: 'organic', nipp: '64789', name: 'Draft Lokal', position: 'PPKA Draft' });
  eq(r.elements['ppka-nipp'].value, '64789'); eq(r.elements['ppka-organic-name'].value, 'Draft Lokal');
  eq(r.elements['ppka-organic-position'].value, 'PPKA Draft');
  eq(r.elements['ppka-name-display'].textContent, ''); eq(r.get('confirmedPPKAData'), null);
  r.elements['ppka-nipp'].value = '22222';
  r.applyPPKADataToPanel('999999', { type: 'organic', nipp: '64789', name: 'WO Lama', position: 'Lama' });
  eq(r.elements['ppka-nipp'].value, '22222');
  r.applyPPKADataToPanel('976965', { type: 'non organic', name: 'Petugas Non', email: 'non@kai.id' });
  eq(r.elements['ppka-nonorg-name'].value, 'Petugas Non'); eq(r.elements['ppka-nonorg-email'].value, 'non@kai.id');
  // 5. selectWO asli: panel lama dibersihkan saat detail WO baru masih dimuat.
  r = runtime(async () => resp(200, okBody('64789', 'X', 'Y')));
  r.activeHid = 'WO-A'; r.elements['ppka-nipp'].value = '64789';
  r.elements['ppka-organic-name'].value = 'WO Lama'; r.elements['ppka-name-display'].textContent = 'OTP Valid';
  let release; r.onLoad = () => new Promise(res => { release = res; });
  const loadB = r.selectWO('WO-B', 'Judul', 'WO-2');
  eq(r.activeHid, 'WO-B'); eq(r.elements['ppka-nipp'].value, '');
  eq(r.elements['ppka-organic-name'].value, ''); eq(r.elements['ppka-name-display'].textContent, '');
  r.applyPPKADataToPanel('WO-A', { type: 'organic', nipp: '64789', name: 'WO Lama', position: 'Lama' });
  eq(r.elements['ppka-nipp'].value, '');
  release(); await loadB;
  // 6. Replay NIPP A-B-A: respons lama tidak mengisi panel/storage, tombol aktif.
  let resolveFn;
  r = runtime(() => new Promise(res => { resolveFn = res; }));
  r.elements['ppka-nipp'].value = '64789';
  const abaRun = r.confirmPPKAOrganik();
  r.elements['ppka-nipp'].value = '11111'; r.onPPKANippInput();
  r.elements['ppka-nipp'].value = '64789'; r.onPPKANippInput();
  const writesBefore = r.writes.length;
  resolveFn(resp(200, okBody('64789', 'Respons Lama', 'PPKA Stasiun')));
  await abaRun;
  eq(r.elements['ppka-organic-name'].value, ''); eq(r.get('confirmedPPKAData'), null);
  eq(r.elements['ppka-name-display'].textContent, ''); eq(r.writes.length, writesBefore);
  eq(r.elements['btn-confirm-ppka'].disabled, false);
  // 7. WO berganti dan tipe berganti saat menunggu: respons lama diabaikan.
  r = runtime(() => new Promise(res => { resolveFn = res; }));
  r.elements['ppka-nipp'].value = '64789';
  const woRun = r.confirmPPKAOrganik();
  const switchWO = r.selectWO('WO-B', 'Judul', 'WO-2');
  resolveFn(resp(200, okBody('64789', 'WO Lama', 'PPKA')));
  await woRun; await switchWO;
  eq(r.elements['ppka-organic-name'].value, ''); eq(r.get('confirmedPPKAData'), null);
  r = runtime(() => new Promise(res => { resolveFn = res; }));
  r.elements['ppka-nipp'].value = '64789';
  const typeRun = r.confirmPPKAOrganik();
  r.setRadio('non organic'); r.onPPKATypeChange('non organic');
  resolveFn(resp(200, okBody('64789', 'Tipe Lama', 'PPKA')));
  await typeRun;
  eq(r.elements['ppka-organic-name'].value, ''); eq(r.get('confirmedPPKAData'), null);
  // 8. Klik/Enter ganda: hanya satu request.
  r = runtime(() => new Promise(res => { resolveFn = res; }));
  r.elements['ppka-nipp'].value = '64789';
  const d1 = r.confirmPPKAOrganik(), d2 = r.confirmPPKAOrganik();
  eq(r.calls.length, 1);
  resolveFn(resp(200, okBody('64789', 'Budi', 'PPKA Stasiun')));
  await Promise.all([d1, d2]);
  eq(r.elements['ppka-name-display'].textContent, 'OTP Valid');
  // 9. Request lebih baru menang; respons lama tidak menimpa.
  const pending = [];
  r = runtime(() => new Promise(res => pending.push(res)));
  r.elements['ppka-nipp'].value = '64789';
  const oldRun = r.confirmPPKAOrganik();
  r.elements['ppka-nipp'].value = '64465'; r.onPPKANippInput();
  const newRun = r.confirmPPKAOrganik();
  eq(r.calls.length, 2);
  pending[1](resp(200, okBody('64465', 'Petugas Baru', 'PPKA Baru'))); await newRun;
  pending[0](resp(200, okBody('64789', 'Petugas Lama', 'PPKA Lama'))); await oldRun;
  eq(r.elements['ppka-organic-name'].value, 'Petugas Baru');
  eq(r.get('confirmedPPKAData').nipp, '64465');
  eq(r.elements['ppka-name-display'].textContent, 'OTP Valid');
  // 10. Edit manual nama/jabatan menghapus indikator dan fallback.
  r.elements['ppka-organic-name'].value = 'Diedit';
  r.onPPKAProfileInput();
  eq(r.get('confirmedPPKAData'), null); eq(r.elements['ppka-name-display'].textContent, '');
  console.log('OK: test_ppka_confirm.js');
})().catch(err => { console.error(err); process.exit(1); });
