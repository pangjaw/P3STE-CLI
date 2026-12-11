// Cek kontrak progres foto Pemeriksaan (0/1/2) vs slot UI (0/50/100), collision,
// serta jalur nyata initAssetPhotos/render -> executeSavePayload. Tanpa framework.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const html = fs.readFileSync(path.join(__dirname, 'app_gui.html'), 'utf8');
const start = html.indexOf('    let assetPhotosState = {};');
const end = html.indexOf('// GEOLOCATION (GPS) ENGINE', start);
assert(start >= 0 && end > start, 'blok state/foto tidak ditemukan di app_gui.html');
const code = html.slice(start, end);

function makeEl() {
  const el = { children: [], _html: '', appendChild(c) { this.children.push(c); this._html += c.innerHTML || ''; } };
  Object.defineProperty(el, 'innerHTML', {
    get() { return this._html; },
    set(v) { this._html = v; if (v === '') this.children = []; }
  });
  return el;
}

function makeRuntime(opts = {}) {
  const hid = opts.hid || '958536';
  const detail = opts.detail || {};
  const store = {};
  if (opts.pref) store[`p3ste_photo_mode_${hid}`] = opts.pref;
  const calls = [];
  const alerts = [];
  const logs = [];
  const elements = { 'assets-photos-container': makeEl() };
  const ctx = {
    console, Date, JSON, Number, String, Object, Array, Math, Set, Map, Promise,
    activeHid: hid,
    activeDetail: detail,
    activeTitle: opts.title || 'WO UJI',
    currentItems: opts.items || [],
    activeTypeId: opts.typeId || 2,
    activeMChecklistId: 1,
    activeDate: '2026-12-11',
    loggedInUserNipp: '72347',
    confirmedPPKAData: null,
    assetFolderPaths: {},
    assetPhotosEpoch: 0,
    assetScanSeq: {},
    assetBatchVersion: 0,
    photoPreviewVersion: 0,
    scannedFolderPhotos: [],
    targetUploadSlot: null,
    window: { addEventListener: () => {} },
    document: {
      getElementById: id => elements[id] || null,
      querySelector: () => null,
      createElement: () => makeEl()
    },
    localStorage: {
      getItem: k => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
      removeItem: k => { delete store[k]; }
    },
    alert: msg => alerts.push(String(msg)),
    log: msg => logs.push(String(msg)),
    fetch: (url, o) => { calls.push({ url, opts: o }); return Promise.resolve({ status: 200, json: async () => ({ status: 200, message: 'ok' }) }); },
    getStoredSelectedPNC: () => [],
    getSubmitTargetLabel: () => 'QC',
    closeFinalConfirmationModal: () => {},
    clearWOCacheForAccount: () => {},
    loadWOs: async () => {},
    loadActiveWODetail: async () => {},
    calculateWorkSchedule: () => [],
    calls, alerts, logs, elements, store
  };
  vm.createContext(ctx);
  vm.runInContext(code, ctx);
  vm.runInContext(`
    globalThis.__test = {
      initAssetPhotos, renderAssetPhotoGrid, executeSavePayload, saveChecklist,
      getActivePhotoContract, apiToSlotProgress, slotToApiProgress,
      storeServerPhoto, resolvePhotoConflict, discardPhotoConflict, blockIfUnresolvedPhotoConflicts,
      getState: () => assetPhotosState,
      getConflicts: () => assetPhotoConflicts,
      setState: s => { assetPhotosState = s; },
      setConflicts: c => { assetPhotoConflicts = c; },
      getMode: () => photoUploadMode,
      setMode: m => { photoUploadMode = m; }
    };
  `, ctx);
  ctx.test = ctx.__test;
  return ctx;
}

const examDetail = (imgs, funclocs) => ({
  id: '958536', tipe_kegiatan: 1, tipe_form: 2,
  funcloc: funclocs || [{ id: 'SIN11735', desc: 'SIN11735' }, { id: 'SIN11736', desc: 'SIN11736' }],
  image_kegiatan: imgs || []
});

const imagesOf = call => JSON.parse(call.opts.body).images;

function slotHtml(markup, id) {
  const at = markup.indexOf(`id="slot-box-${id}"`);
  if (at < 0) return '';
  const open = markup.lastIndexOf('<div', at);
  const re = /<\/?div\b[^>]*>/g;
  re.lastIndex = open;
  let depth = 0, m;
  while ((m = re.exec(markup))) {
    depth += m[0].startsWith('</') ? -1 : 1;
    if (depth === 0) return markup.slice(open, re.lastIndex);
  }
  return '';
}

(async () => {
  // 1. Kontrak hanya dari detail WO aktif yang cocok.
  assert.equal(makeRuntime({ detail: { id: '958536', tipe_kegiatan: 1, tipe_form: 2 } }).test.getActivePhotoContract(), 'pemeriksaan');
  assert.equal(makeRuntime({ detail: { id: '958536', tipe_kegiatan: 1, tipe_form: 1 } }).test.getActivePhotoContract(), 'perawatan');
  assert.equal(makeRuntime({ detail: { id: '958536', tipe_kegiatan: 2, tipe_form: 2 } }).test.getActivePhotoContract(), 'perawatan');
  assert.equal(makeRuntime({ detail: { id: '958536', tipe_kegiatan: 1, tipe_form: 2 }, hid: 'LAIN' }).test.getActivePhotoContract(), 'perawatan');
  assert.equal(makeRuntime({ detail: { id: '958536', tipe_kegiatan: 1 } }).test.getActivePhotoContract(), 'perawatan');

  // 2. Baca 1/2 -> slot 50/100; 0 tetap 0; Perawatan tidak berubah.
  const r = makeRuntime({ detail: examDetail() });
  assert.deepEqual([0, 1, 2, 50, 100].map(p => r.test.apiToSlotProgress(p, 'pemeriksaan')), [0, 50, 100, 50, 100]);
  assert.deepEqual([0, 1, 2, 50, 100].map(p => r.test.apiToSlotProgress(p, 'perawatan')), [0, 1, 2, 50, 100]);

  // 3. Kirim slot 50/100 -> 1/2; Perawatan tidak berubah.
  assert.deepEqual([0, 50, 100].map(p => r.test.slotToApiProgress(p, 'pemeriksaan')), [0, 1, 2]);
  assert.deepEqual([0, 50, 100].map(p => r.test.slotToApiProgress(p, 'perawatan')), [0, 50, 100]);

  // 4. Collision slot 50: foto lama 50 dan foto baru 1 tidak saling menimpa.
  const oldPhoto = { funcloc: 'A1', slotFuncloc: 'A1', progress: 50, source: 'server', rawUrl: 'old' };
  const newPhoto = { funcloc: 'A1', slotFuncloc: 'A1', progress: r.test.apiToSlotProgress(1, 'pemeriksaan'), source: 'server', rawUrl: 'new' };
  r.test.storeServerPhoto(oldPhoto);
  r.test.storeServerPhoto(newPhoto);
  assert.equal(r.test.getState()['A1_50'].rawUrl, 'old');
  assert.equal(r.test.getConflicts()['A1_50'][0].rawUrl, 'new');
  r.test.storeServerPhoto(oldPhoto); // entri ganda (URL sama) bukan konflik
  assert.equal(r.test.getConflicts()['A1_50'].length, 1);

  // 5. User memilih alternatif: jadi foto aktif, konflik selesai.
  r.test.resolvePhotoConflict('A1', 50, 0);
  assert.equal(r.test.getState()['A1_50'].rawUrl, 'new');
  assert.equal(r.test.getConflicts()['A1_50'], undefined);

  // 6. 958536: dua foto cloud progres 50 dengan funcloc, mode global & per aset.
  const w958536 = [
    { funcloc: 'SIN11735', progress: 50, image: 'https://kai/958536/a.jpg' },
    { funcloc: 'SIN11736', progress: 50, image: 'https://kai/958536/b.jpg' }
  ];
  for (const mode of ['global', 'per_asset']) {
    const rt = makeRuntime({ detail: examDetail(w958536), pref: mode });
    rt.test.initAssetPhotos();
    assert.equal(rt.test.getMode(), mode, `preferensi mode ${mode} harus dipertahankan`);
    const st = rt.test.getState();
    assert.equal(st['SIN11735_50'].funcloc, 'SIN11735');
    assert.equal(st['SIN11736_50'].funcloc, 'SIN11736');
    const grid = rt.elements['assets-photos-container'].innerHTML;
    assert(grid.includes('slot-box-SIN11735-50') && grid.includes('slot-box-SIN11736-50'), `kedua foto harus tampil di mode ${mode}`);
    for (const isFinal of [false, true]) {
      rt.calls.length = 0;
      rt.alerts.length = 0;
      await rt.test.executeSavePayload({ isFinal, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
      assert.equal(rt.calls.length, 1, `draft/final ${isFinal} harus mengirim sekali`);
      const imgs = imagesOf(rt.calls[0]);
      assert.deepEqual(imgs.map(i => i.progress).sort(), [1, 1], 'progres 50 dikirim sebagai 1');
      assert.deepEqual(imgs.map(i => i.funcloc).sort(), ['SIN11735', 'SIN11736'], 'funcloc riil dipertahankan');
    }
  }

  // 7. Form 2 0/1/2 per aset: slot 0/50/100, payload 0/1/2 (draft & final).
  const abc = makeRuntime({
    detail: examDetail([
      { funcloc: 'A1', progress: 0, image: 'https://kai/0.jpg' },
      { funcloc: 'A1', progress: 1, image: 'https://kai/1.jpg' },
      { funcloc: 'A1', progress: 2, image: 'https://kai/2.jpg' }
    ], [{ id: 'A1', desc: 'A1' }])
  });
  abc.test.initAssetPhotos();
  assert.deepEqual(Object.keys(abc.test.getState()).sort(), ['A1_0', 'A1_100', 'A1_50']);
  assert.equal(abc.test.getMode(), 'per_asset', 'form 2 dengan aset riil + tanpa preferensi default per aset');
  for (const isFinal of [false, true]) {
    abc.calls.length = 0;
    await abc.test.executeSavePayload({ isFinal, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
    const imgs = imagesOf(abc.calls[0]);
    assert.deepEqual(imgs.map(i => i.progress).sort((a, b) => a - b), [0, 1, 2]);
    imgs.forEach(i => assert.equal(i.funcloc, 'A1'));
  }

  // 8. Perawatan/form1 tidak berubah: default global, progres 50/100 apa adanya.
  for (const tk of [2, 1]) {
    const old = makeRuntime({
      detail: {
        id: '958536', tipe_kegiatan: tk, tipe_form: 1,
        funcloc: [{ id: 'A1', desc: 'A1' }],
        image_kegiatan: [
          { funcloc: 'A1', progress: 50, image: 'https://kai/old50.jpg' },
          { funcloc: 'A1', progress: 100, image: 'https://kai/old100.jpg' }
        ]
      },
      title: 'PEMELIHARAAN CATU DAYA'
    });
    old.test.initAssetPhotos();
    assert.equal(old.test.getMode(), 'global', 'default Perawatan/form1 tetap heuristik lama');
    assert.deepEqual(Object.keys(old.test.getState()).sort(), ['GLOBAL_100', 'GLOBAL_50'], 'mode global lama tetap melebur ke GLOBAL');
    assert.equal(old.test.getState().GLOBAL_50.funcloc, 'A1');
    old.calls.length = 0;
    await old.test.executeSavePayload({ isFinal: false, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
    const imgs = imagesOf(old.calls[0]);
    assert.deepEqual(imgs.map(i => i.progress).sort((a, b) => a - b), [50, 100], 'progres Perawatan tidak dimap');
    imgs.forEach(i => assert.equal(i.funcloc, 'A1'));
  }

  // 9. Campuran kode lawas/baru pada slot sama -> konflik terlihat di kedua mode, save diblokir.
  for (const mode of ['global', 'per_asset']) {
    const mix = makeRuntime({
      detail: examDetail([
        { funcloc: 'A1', progress: 50, image: 'https://kai/old50.jpg' },
        { funcloc: 'A1', progress: 1, image: 'https://kai/new1.jpg' }
      ], [{ id: 'A1', desc: 'A1' }]),
      pref: mode
    });
    mix.test.initAssetPhotos();
    assert.equal(mix.test.getState()['A1_50'].rawUrl, 'https://kai/old50.jpg');
    assert.equal(mix.test.getConflicts()['A1_50'][0].rawUrl, 'https://kai/new1.jpg');
    const grid = mix.elements['assets-photos-container'].innerHTML;
    const slot = slotHtml(grid, 'A1-50');
    assert(slot.includes('foto lain di slot ini'), `konflik harus tampil di dalam kotak slot (mode ${mode})`);
    assert(slot.includes('</div>'), 'markup slot harus utuh');
    mix.calls.length = 0;
    mix.alerts.length = 0;
    await mix.test.executeSavePayload({ isFinal: false, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
    assert.equal(mix.calls.length, 0, 'konflik harus memblokir pengiriman');
    assert(mix.alerts.some(a => a.includes('kandidat')));
    mix.test.resolvePhotoConflict('A1', 50, 0);
    mix.calls.length = 0;
    await mix.test.executeSavePayload({ isFinal: false, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
    const imgs = imagesOf(mix.calls[0]);
    assert.equal(imgs.length, 1, 'satu slot tidak boleh mengirim dua foto');
    assert.equal(imgs[0].progress, 1);
    assert.equal(imgs[0].image, 'https://kai/new1.jpg');
  }

  // 10. Foto GLOBAL historis (funcloc null) dan aset lama tetap tampil di mode per aset.
  const legacy = makeRuntime({
    detail: examDetail([
      { funcloc: null, progress: 0, image: 'https://kai/global0.jpg' },
      { funcloc: 'OLD99', progress: 50, image: 'https://kai/old99.jpg' }
    ], [{ id: 'A1', desc: 'A1' }]),
    pref: 'per_asset'
  });
  legacy.test.initAssetPhotos();
  const legacyGrid = legacy.elements['assets-photos-container'].innerHTML;
  assert(legacyGrid.includes('slot-box-GLOBAL-0'), 'foto global null harus tampil di mode per aset');
  assert(legacyGrid.includes('slot-box-OLD99-50'), 'foto aset lama harus tampil walau tidak ada di daftar aset aktif');
  legacy.calls.length = 0;
  await legacy.test.executeSavePayload({ isFinal: false, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
  const legacyImgs = imagesOf(legacy.calls[0]);
  assert.equal(legacyImgs.find(i => i.progress === 0).funcloc, null, 'funcloc historis null tidak boleh ditebak');
  assert.equal(legacyImgs.find(i => i.progress === 1).funcloc, 'OLD99');

  // 11. Form 2 tanpa aset riil: default tetap global, foto null historis tetap terlihat.
  const noAsset = makeRuntime({
    detail: {
      id: '958536', tipe_kegiatan: 1, tipe_form: 2, funcloc: [],
      image_kegiatan: [{ funcloc: null, progress: 0, image: 'https://kai/global0.jpg' }]
    }
  });
  noAsset.test.initAssetPhotos();
  assert.equal(noAsset.test.getMode(), 'global');
  assert(noAsset.elements['assets-photos-container'].innerHTML.includes('slot-box-GLOBAL-0'));
  noAsset.calls.length = 0;
  await noAsset.test.executeSavePayload({ isFinal: false, orderConf: [], selectedPNC: ['72347'], lat: 'x', lon: 'y' });
  const noAssetImgs = imagesOf(noAsset.calls[0]);
  assert.equal(noAssetImgs.length, 1);
  assert.equal(noAssetImgs[0].funcloc, null);
  assert.equal(noAssetImgs[0].progress, 0);

  console.log('OK: test_photo_contract.js');
})().catch(err => {
  console.error(err);
  process.exit(1);
});
