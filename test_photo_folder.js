// Cek regresi Terapkan Folder / preview foto. Tanpa framework.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const html = fs.readFileSync(path.join(__dirname, 'app_gui.html'), 'utf8');
const start = html.indexOf('    function nextPhotoPreviewUrl(url) {');
const end = html.indexOf('    function openPhotoViewerBySlot(', start);
assert(start >= 0 && end > start, 'blok fungsi folder tidak ditemukan di app_gui.html');
const code = html.slice(start, end);

const flush = () => new Promise(r => setImmediate(r));
const photo = (progress, b64, url = '/api/photo-file?path=C%3A%5Cf%5C0.jpg') => ({
  progress, found: true, b64, url, filename: `${progress}.jpg`, size: '1 KB'
});
const response = body => ({ status: 200, json: async () => body });

function makeRuntime(assets, fetchImpl) {
  const elements = {};
  assets.forEach(a => { elements[`folder-input-${a.id}`] = { value: '' }; });
  const alerts = [];
  const calls = [];
  const ctx = {
    console, Date,
    document: { getElementById: id => elements[id] || null },
    alert: msg => alerts.push(msg),
    log: () => {},
    renderAssetPhotoGrid: () => {},
    getActiveAssetList: () => assets,
    fetch: (url, opts) => {
      calls.push({ url, opts });
      return fetchImpl(url, opts);
    },
    assetPhotosState: {},
    assetFolderPaths: {},
    assetPhotosEpoch: 0,
    assetScanSeq: {},
    assetBatchVersion: 0,
    activeHid: 'HID-TEST',
    photoPreviewVersion: 0,
    elements, alerts, calls
  };
  vm.createContext(ctx);
  vm.runInContext(code, ctx);
  return ctx;
}

(async () => {
  // 1. Path sama: b64 dan URL preview baru, slot yang tidak ditemukan tetap.
  let body = { status: 200, photos: [photo(0, 'AAA'), photo(50, 'BBB')] };
  const same = makeRuntime([{ id: 'A1', desc: 'AXLE' }], async () => response(body));
  same.elements['folder-input-A1'].value = 'C:\\fotos';
  await same.applyFolderToAsset('A1');
  assert.equal(same.assetPhotosState['A1_0'].b64, 'AAA');
  const firstUrl = same.assetPhotosState['A1_0'].url;
  assert(firstUrl.startsWith('/api/photo-file?'), 'URL endpoint foto harus dipertahankan');
  assert(firstUrl.includes('_t='), 'URL preview harus punya versi cache-bust');
  assert.equal(same.calls[0].opts.cache, 'no-store', 'scan harus bypass cache');
  same.assetPhotosState['A1_100'] = { progress: 100, b64: 'OLD' };
  body = { status: 200, photos: [photo(0, 'AAA2')] };
  await same.applyFolderToAsset('A1');
  assert.equal(same.assetPhotosState['A1_0'].b64, 'AAA2');
  assert.notEqual(same.assetPhotosState['A1_0'].url, firstUrl, 'URL preview harus berubah per scan');
  assert.equal(same.assetPhotosState['A1_100'].b64, 'OLD', 'slot tak ditemukan harus dipertahankan');

  // 2. Path berbeda: input aktif dipakai, bukan path state lama.
  const diff = makeRuntime([{ id: 'A1' }], async () => response({ status: 200, photos: [photo(0, 'NEW')] }));
  diff.assetFolderPaths['A1'] = 'C:\\lama';
  diff.elements['folder-input-A1'].value = 'C:\\baru';
  await diff.applyFolderToAsset('A1');
  assert(diff.calls[0].url.includes(encodeURIComponent('C:\\baru')), 'scan harus memakai input aktif');

  // 3. Sama dgn Aset 1 / Samakan Folder: input Aset 1 menang, input kosong tidak pakai state lama.
  const assets = [{ id: 'A1' }, { id: 'A2' }];
  const copy = makeRuntime(assets, async () => response({ status: 200, photos: [photo(0, 'X')] }));
  copy.assetFolderPaths['A1'] = 'C:\\lama';
  copy.elements['folder-input-A1'].value = '';
  copy.copyFolderFromFirst('A2');
  assert.equal(copy.calls.length, 0, 'input Aset 1 kosong tidak boleh memakai state lama');
  assert(copy.alerts.length > 0, 'input Aset 1 kosong harus memberi pesan');

  copy.elements['folder-input-A1'].value = 'C:\\baru';
  copy.elements['folder-input-A2'].value = 'C:\\lama-target';
  copy.copyFolderFromFirst('A2');
  await flush();
  assert(copy.calls[0].url.includes(encodeURIComponent('C:\\baru')), 'copy harus memakai input Aset 1');
  assert.equal(copy.elements['folder-input-A2'].value, 'C:\\baru');

  copy.calls.length = 0;
  copy.elements['folder-input-A1'].value = 'C:\\baru2';
  await copy.applyFolderToAllAssetsFromFirst();
  assert.equal(copy.calls.length, 2);
  copy.calls.forEach(c => assert(c.url.includes(encodeURIComponent('C:\\baru2')), 'samakan harus memakai input Aset 1'));

  // 4. Respons lama diabaikan: scan lebih baru untuk aset sama, dan state WO diinisialisasi ulang.
  const pending = [];
  const stale = makeRuntime([{ id: 'A1' }], () => new Promise(resolve => pending.push(resolve)));
  stale.elements['folder-input-A1'].value = 'C:\\x';
  const oldScan = stale.applyFolderToAsset('A1');
  const newScan = stale.applyFolderToAsset('A1');
  assert.equal(pending.length, 2);
  pending[1](response({ status: 200, photos: [photo(0, 'NEW')] }));
  await newScan;
  pending[0](response({ status: 200, photos: [photo(0, 'OLD')] }));
  await oldScan;
  assert.equal(stale.assetPhotosState['A1_0'].b64, 'NEW', 'respons scan lama tidak boleh menimpa');

  const pendingFail = [];
  const staleFail = makeRuntime([{ id: 'A1' }], () => new Promise(resolve => pendingFail.push(resolve)));
  staleFail.elements['folder-input-A1'].value = 'C:\\x';
  const oldFail = staleFail.applyFolderToAsset('A1');
  const newOk = staleFail.applyFolderToAsset('A1');
  pendingFail[1](response({ status: 200, photos: [photo(0, 'OK')] }));
  await newOk;
  pendingFail[0](response({ status: 404, message: 'Folder tidak ditemukan' }));
  await oldFail;
  assert(staleFail.alerts.length === 0, 'gagal usang tidak boleh memunculkan alert');
  assert.equal(staleFail.assetPhotosState['A1_0'].b64, 'OK');

  const pendingReset = [];
  const reset = makeRuntime([{ id: 'A1' }], () => new Promise(resolve => pendingReset.push(resolve)));
  reset.elements['folder-input-A1'].value = 'C:\\x';
  const beforeReset = reset.applyFolderToAsset('A1');
  reset.assetPhotosEpoch += 1;
  reset.assetScanSeq = {};
  pendingReset[0](response({ status: 200, photos: [photo(0, 'OLD')] }));
  await beforeReset;
  assert.deepEqual(reset.assetPhotosState, {}, 'scan dari WO lama tidak boleh mengisi state baru');

  // 5. Scan lama gagal, lalu folder baru berhasil diterapkan.
  const failThen = makeRuntime([{ id: 'A1' }], async url => {
    if (url.includes(encodeURIComponent('C:\\gagal'))) return response({ status: 404, message: 'Folder tidak ditemukan' });
    return response({ status: 200, photos: [photo(0, 'BARU')] });
  });
  failThen.elements['folder-input-A1'].value = 'C:\\gagal';
  await failThen.applyFolderToAsset('A1');
  assert(failThen.alerts.some(a => a.includes('Gagal')), 'scan gagal harus memberi alert');
  assert.deepEqual(failThen.assetPhotosState, {});
  failThen.elements['folder-input-A1'].value = 'C:\\baru';
  await failThen.applyFolderToAsset('A1');
  assert.equal(failThen.assetPhotosState['A1_0'].b64, 'BARU', 'folder baru harus diterapkan setelah gagal');

  // 6. Batch berhenti bila WO berganti saat scan berjalan.
  const batchPending = [];
  const batch = makeRuntime([{ id: 'A1' }, { id: 'A2' }], () => new Promise(resolve => batchPending.push(resolve)));
  batch.elements['folder-input-A1'].value = 'C:\\batch';
  const batchRun = batch.applyFolderToAllAssetsFromFirst();
  assert.equal(batchPending.length, 1, 'batch harus memindai aset pertama dulu');
  batch.assetPhotosEpoch += 1;
  batch.assetScanSeq = {};
  batch.assetPhotosState = {};
  batchPending[0](response({ status: 200, photos: [photo(0, 'OLDWO')] }));
  await batchRun;
  assert.equal(batchPending.length, 1, 'batch tidak boleh lanjut ke aset WO lama');
  assert.deepEqual(batch.assetPhotosState, {}, 'foto WO lama tidak boleh masuk state WO baru');

  // 7. Batch tidak menimpa aksi scan baru milik user pada aset yang sama.
  const actionPending = [];
  const action = makeRuntime([{ id: 'A1' }, { id: 'A2' }], () => new Promise(resolve => actionPending.push(resolve)));
  action.elements['folder-input-A1'].value = 'C:\\batch';
  const actionRun = action.applyFolderToAllAssetsFromFirst();
  assert.equal(actionPending.length, 1);
  action.elements['folder-input-A2'].value = 'C:\\manual';
  const userScan = action.applyFolderToAsset('A2');
  assert.equal(actionPending.length, 2);
  actionPending[0](response({ status: 200, photos: [photo(0, 'BATCH1')] }));
  await actionRun;
  assert.equal(actionPending.length, 2, 'batch harus melewati aset yang sudah dipindai user');
  actionPending[1](response({ status: 200, photos: [photo(0, 'MANUAL')] }));
  await userScan;
  assert.equal(action.assetPhotosState['A2_0'].b64, 'MANUAL', 'scan user tidak boleh ditimpa batch');

  // 8. Batch baru membatalkan batch lama; batch lama tidak boleh lanjut ke aset kedua.
  const overlapPending = [];
  const overlap = makeRuntime([{ id: 'A1' }, { id: 'A2' }], () => new Promise(resolve => overlapPending.push(resolve)));
  overlap.elements['folder-input-A1'].value = 'C:\\lama';
  const batchOld = overlap.applyFolderToAllAssetsFromFirst();
  assert.equal(overlapPending.length, 1);
  overlap.elements['folder-input-A1'].value = 'C:\\baru';
  const batchNew = overlap.applyFolderToAllAssetsFromFirst();
  assert.equal(overlapPending.length, 2);
  overlapPending[0](response({ status: 200, photos: [photo(0, 'LAMA1')] }));
  await batchOld;
  assert.equal(overlapPending.length, 2, 'batch lama tidak boleh lanjut ke aset kedua');
  assert.deepEqual(overlap.assetPhotosState, {}, 'respons batch lama harus diabaikan');
  overlapPending[1](response({ status: 200, photos: [photo(0, 'BARU1')] }));
  await flush();
  assert.equal(overlapPending.length, 3, 'batch baru harus lanjut ke aset kedua');
  assert(overlap.calls[2].url.includes(encodeURIComponent('C:\\baru')), 'batch baru memakai folder baru');
  overlapPending[2](response({ status: 200, photos: [photo(0, 'BARU2')] }));
  await batchNew;
  assert.equal(overlap.assetPhotosState['A1_0'].b64, 'BARU1');
  assert.equal(overlap.assetPhotosState['A2_0'].b64, 'BARU2');

  // 9. activeHid berubah sebelum initAssetPhotos: respons scan WO lama diabaikan.
  const hidPending = [];
  const hidChange = makeRuntime([{ id: 'A1' }], () => new Promise(resolve => hidPending.push(resolve)));
  hidChange.activeHid = 'HID-LAMA';
  hidChange.elements['folder-input-A1'].value = 'C:\\lama';
  const hidOld = hidChange.applyFolderToAsset('A1');
  hidChange.activeHid = 'HID-BARU';
  hidPending[0](response({ status: 200, photos: [photo(0, 'OLD')] }));
  await hidOld;
  assert.deepEqual(hidChange.assetPhotosState, {}, 'scan WO lama tidak boleh masuk sebelum init');

  // 10. Batch juga berhenti bila activeHid berubah sebelum initAssetPhotos.
  const batchHidPending = [];
  const batchHid = makeRuntime([{ id: 'A1' }, { id: 'A2' }], () => new Promise(resolve => batchHidPending.push(resolve)));
  batchHid.activeHid = 'HID-LAMA';
  batchHid.elements['folder-input-A1'].value = 'C:\\lama';
  const batchHidRun = batchHid.applyFolderToAllAssetsFromFirst();
  batchHid.activeHid = 'HID-BARU';
  batchHidPending[0](response({ status: 200, photos: [photo(0, 'OLD')] }));
  await batchHidRun;
  assert.equal(batchHidPending.length, 1, 'batch WO lama tidak boleh lanjut');
  assert.deepEqual(batchHid.assetPhotosState, {}, 'batch WO lama tidak boleh mengisi state');

  console.log('OK: test_photo_folder.js');
})().catch(err => {
  console.error(err);
  process.exit(1);
});
