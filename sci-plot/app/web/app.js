/* sci-plot Studio frontend */
const $ = (id) => document.getElementById(id);

const state = {
  engine: 'auto',
  rAvailable: false,
  palettes: [],
  currentPalette: 'NPG',
  paletteCat: '全部',
  paletteQuery: '',
  fontSize: 11,
  width: 7.0,
  height: 5.5,
  lockAspect: false,
  aspect: 7.0 / 5.5,
  dsId: null,
  dsName: '',
  candidates: [],
  candChecked: new Set(),
  cards: new Map(), // cid -> {cid, name, source, reason, status, result, err, paramsKey}
  selectedCid: null,
  batchId: null,
  batchCids: [],
  viewMode: 'split',
  panels: [],
  selectedPanelId: null,
  panelSeq: 1,
  activeModalTab: 'fromdrawn',
  modalChecked: new Set(),
  galCurrent: null, // {name, source, code}
  galPalette: 'NPG',
  galFont: 11,
  galW: 7.0,
  galH: 5.5,
  featuredItems: [],
  onlineItems: [],
  heroPdfPath: null,
  galPdfPath: null,
  galPngPath: null,
};

async function api(path, method = 'GET', body = null) {
  const opt = { method, headers: {} };
  if (body !== null) {
    opt.headers['Content-Type'] = 'application/json';
    opt.body = JSON.stringify(body);
  }
  const r = await fetch(path, opt);
  const data = await r.json();
  return data;
}

function debounce(fn, ms) {
  let t = null;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), ms);
  };
}

function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function stripHtml(colors) {
  if (!colors || !colors.length) return '';
  return colors.map((c) => `<span style="background:${escapeHtml(c)}"></span>`).join('');
}

/* ---------------- Tabs ---------------- */
document.querySelectorAll('.main-tab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.main-tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    const tab = btn.dataset.tab;
    document.querySelectorAll('.tab-view').forEach((v) => v.classList.remove('active'));
    $(`view-${tab}`).classList.add('active');
    if (tab === 'compose') renderPanelsDom();
  });
});

document.querySelectorAll('.vsw-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.vsw-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    state.viewMode = btn.dataset.cview;
    $('centerScroll').classList.toggle('grid-only', state.viewMode === 'grid');
  });
});

/* ---------------- Init ---------------- */
async function init() {
  const st = await api('/api/status');
  if (st.ok) {
    state.rAvailable = st.r_available;
    if (st.r_available) {
      $('engineDot').classList.remove('no-r');
      $('engineStatusWrap').style.background = '#f0fdf4';
      $('engineStatusWrap').title = `本机 R ${st.r_version} 路径: ${st.r_path}。策略：有 R 优先用 R 绘图，无 R 才用 Python。`;
      document.querySelector('#globalEngineSelect option[value="auto"]').textContent = `自动引擎（优先 R ${st.r_version}）`;
    } else {
      $('engineDot').classList.add('no-r');
      $('engineStatusWrap').style.background = '#fffbeb';
      $('engineStatusWrap').style.borderColor = '#fde68a';
      $('engineStatusWrap').title = '未检测到 R，当前使用 Python 绘图';
      document.querySelector('#globalEngineSelect option[value="auto"]').textContent = '自动引擎（Python）';
    }
  }

  // Palettes
  const p = await api('/api/palettes');
  if (p.ok) {
    state.palettes = p.palettes;
    if (!state.palettes.find((x) => x.name === 'NPG')) {
      if (state.palettes.length) state.currentPalette = state.palettes[0].name;
    }
    renderPaletteList();
    updateCurrentPaletteDisplay();
    fillPaletteSelects();
  }

  // Engine select
  $('globalEngineSelect').addEventListener('change', (e) => {
    state.engine = e.target.value;
    refreshAllVisibleFigures(true);
    if (state.galCurrent) renderGalleryCurrent();
  });

  // Demos
  const dm = await api('/api/demos');
  if (dm.ok) {
    const sel = $('demoSelect');
    dm.demos.forEach((d) => {
      const opt = document.createElement('option');
      opt.value = d.key;
      opt.textContent = d.label;
      sel.appendChild(opt);
    });
  }

  // Default export dir placeholder: Desktop
  $('heroExportDir').value = '';
  $('heroExportDir').placeholder = '留空保存到桌面';

  bindDataEvents();
  bindStyleEvents();
  bindComposeEvents();
  bindGalleryEvents();
  loadFeatured();
  loadBookFigures();
  loadOnlineGallery();
}

function fillPaletteSelects() {
  const opts = state.palettes.map((p) => `<option value="${escapeHtml(p.name)}">${escapeHtml(p.label || p.name)}</option>`).join('');
  $('selPanelPalette').innerHTML = opts;
  $('galPaletteSelect').innerHTML = opts;
  $('galPaletteSelect').value = state.galPalette;
}

/* ---------------- Palettes ---------------- */
function renderPaletteList() {
  const list = $('paletteList');
  const q = state.paletteQuery.toLowerCase();
  const items = state.palettes.filter((p) => {
    const okCat = state.paletteCat === '全部' || p.category === state.paletteCat;
    const okQ = !q || p.name.toLowerCase().includes(q) || (p.label || '').toLowerCase().includes(q);
    return okCat && okQ;
  });
  list.innerHTML = items.slice(0, 120).map((p) => `
    <div class="pal-item ${p.name === state.currentPalette ? 'active' : ''}" data-pal="${escapeHtml(p.name)}" title="${escapeHtml(p.label || p.name)} · ${escapeHtml(p.category)}">
      <div class="palette-strip">${stripHtml(p.colors)}</div>
      <div class="pal-item-label">${escapeHtml(p.label || p.name)}</div>
    </div>
  `).join('');
  list.querySelectorAll('.pal-item').forEach((el) => {
    el.addEventListener('click', () => setGlobalPalette(el.dataset.pal));
  });
}

function updateCurrentPaletteDisplay() {
  const pal = state.palettes.find((p) => p.name === state.currentPalette);
  $('currentPaletteName').textContent = state.currentPalette;
  $('currentPaletteStrip').innerHTML = pal ? stripHtml(pal.colors) : '';
}

function setGlobalPalette(name) {
  state.currentPalette = name;
  updateCurrentPaletteDisplay();
  renderPaletteList();
  // Immediate hero update + sync all generated cards to the new palette (silky: cached renders are instant)
  refreshAllVisibleFigures(false, true);
}

document.querySelectorAll('.cat-tab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.cat-tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    state.paletteCat = btn.dataset.pcat;
    renderPaletteList();
  });
});

$('paletteSearch').addEventListener('input', (e) => {
  state.paletteQuery = e.target.value;
  renderPaletteList();
});

/* ---------------- Data loading & recommendations ---------------- */
function bindDataEvents() {
  const dz = $('dropzone');
  const fi = $('fileInput');
  dz.addEventListener('click', () => fi.click());
  dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('dragover'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
  dz.addEventListener('drop', (e) => {
    e.preventDefault(); dz.classList.remove('dragover');
    if (e.dataTransfer.files && e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
  });
  fi.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length) uploadFile(e.target.files[0]);
  });

  $('loadDemoBtn').addEventListener('click', () => {
    if ($('demoSelect').value) loadDemo($('demoSelect').value);
  });
  document.querySelectorAll('.quick-demo-btn').forEach((b) => {
    b.addEventListener('click', () => {
      loadDemo(b.dataset.key);
    });
  });

  $('selectAllCand').addEventListener('click', () => { state.candidates.forEach((c) => state.candChecked.add(c.recipe_id)); renderCandidateList(); });
  $('selectTopCand').addEventListener('click', () => { state.candChecked.clear(); state.candidates.filter((c) => c.tier === 'top').forEach((c) => state.candChecked.add(c.recipe_id)); renderCandidateList(); });
  $('selectNoneCand').addEventListener('click', () => { state.candChecked.clear(); renderCandidateList(); });
  $('drawSelectedBtn').addEventListener('click', () => drawSelectedCandidates());
}

async function uploadFile(file) {
  $('batchStatusText').textContent = `正在解析 ${file.name} ...`;
  const r = await fetch(`/api/upload?filename=${encodeURIComponent(file.name)}&palette=${encodeURIComponent(state.currentPalette)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: file,
  });
  const data = await r.json();
  if (!data.ok) {
    $('batchStatusText').textContent = '数据解析失败：' + (data.error || '未知错误');
    return;
  }
  applyDatasetProfile(data);
}

async function loadDemo(key) {
  $('batchStatusText').textContent = '正在加载演示数据并推荐图型…';
  const data = await api('/api/load_demo', 'POST', { key, palette: state.currentPalette });
  if (!data.ok) {
    $('batchStatusText').textContent = '加载失败：' + (data.error || '');
    return;
  }
  applyDatasetProfile(data);
}

function applyDatasetProfile(data) {
  state.dsId = data.ds_id;
  state.dsName = data.name;
  state.candidates = data.recommendations || [];
  state.candChecked = new Set();
  state.candidates.forEach((c) => { state.candChecked.add(c.recipe_id); });

  $('dataSummarySec').style.display = 'block';
  $('candidateSec').style.display = 'block';
  $('emptyDataState').style.display = 'none';
  $('dataSummaryName').textContent = data.name;
  $('statRows').textContent = data.rows;
  $('statCols').textContent = data.cols;
  const nNum = data.columns.filter((c) => c.kind === 'numeric').length;
  $('statNumCols').textContent = `${nNum} 数值列`;
  renderDataPreview(data);
  renderCandidateList();
  // Auto-draw selected candidates immediately when user provides data!
  drawSelectedCandidates();
}

function renderDataPreview(data) {
  const tbl = $('dataPreviewTable');
  const cols = data.columns.slice(0, 6);
  let html = '<thead><tr>' + cols.map((c) => `<th title="${escapeHtml(c.name)} (${c.kind})">${escapeHtml(c.name)}</th>`).join('') + '</tr></thead><tbody>';
  (data.preview || []).slice(0, 4).forEach((row) => {
    html += '<tr>' + cols.map((c) => `<td>${escapeHtml(row[c.name])}</td>`).join('') + '</tr>';
  });
  html += '</tbody>';
  tbl.innerHTML = html;
}

function renderCandidateList() {
  $('candCountBadge').textContent = `${state.candChecked.size}/${state.candidates.length}`;
  const list = $('candidateList');
  list.innerHTML = state.candidates.map((c) => `
    <label class="cand-item" title="${escapeHtml(c.reason)}">
      <input type="checkbox" data-rid="${escapeHtml(c.recipe_id)}" ${state.candChecked.has(c.recipe_id) ? 'checked' : ''} />
      <div class="cand-item-body">
        <div class="cand-item-title"><span>${escapeHtml(c.name)}</span><span class="cand-score">${c.score}</span></div>
        <div class="cand-item-reason">${escapeHtml(c.reason)}</div>
      </div>
    </label>
  `).join('');
  list.querySelectorAll('input[type=checkbox]').forEach((inp) => {
    inp.addEventListener('change', () => {
      if (inp.checked) state.candChecked.add(inp.dataset.rid);
      else state.candChecked.delete(inp.dataset.rid);
      $('candCountBadge').textContent = `${state.candChecked.size}/${state.candidates.length}`;
    });
  });
}

async function drawSelectedCandidates() {
  if (!state.dsId || !state.candidates.length) return;
  const selected = state.candidates.filter((c) => state.candChecked.has(c.recipe_id));
  if (!selected.length) {
    $('batchStatusText').textContent = '请先勾选要绘制的图型';
    return;
  }
  $('batchStatusText').textContent = `正在并行绘制 ${selected.length} 张图（引擎：${state.engine}）…`;

  // Create or update cards (key includes dsId + recipe_id so same recipe updated in place)
  const batchCards = [];
  selected.forEach((cand, idx) => {
    const cid = `fig_${cand.recipe_id}`;
    const entry = {
      cid,
      name: cand.name,
      source: cand.source,
      reason: cand.reason,
      status: 'pending',
      result: null,
      paramsKey: '',
      order: idx,
    };
    state.cards.set(cid, entry);
    batchCards.push(entry);
  });
  state.cards.forEach((c) => { if (!batchCards.find((b) => b.cid === c.cid)) c.order = 9999; });
  if (batchCards.length && (!state.selectedCid || !batchCards.find((b) => b.cid === state.selectedCid))) {
    state.selectedCid = batchCards[0].cid;
  }
  renderFiguresGrid();
  selectHeroCard(state.selectedCid, true);

  const cids = batchCards.map((c) => c.cid);
  const reqCands = batchCards.map((c) => ({ cid: c.cid, name: c.name, source: c.source }));
  const resp = await api('/api/render_batch', 'POST', {
    candidates: reqCands,
    ds_id: state.dsId,
    palette: state.currentPalette,
    font_size: state.fontSize,
    width: state.width,
    height: state.height,
    engine: state.engine,
  });
  if (resp.ok) {
    pollBatch(resp.batch_id, cids);
  }
}

let batchPollTimer = null;
function pollBatch(batchId, cids) {
  clearInterval(batchPollTimer);
  batchPollTimer = setInterval(async () => {
    const resp = await api('/api/batch_status', 'POST', { batch_id: batchId, cids });
    if (!resp.ok) return;
    let done = 0, okCount = 0;
    Object.entries(resp.tasks || {}).forEach(([cid, t]) => {
      const card = state.cards.get(cid);
      if (!card) return;
      if (t.status === 'done') {
        done++;
        if (t.result && t.result.ok) okCount++;
        const newKey = `${state.currentPalette}|${state.fontSize}|${state.width}|${state.height}`;
        if (card.status !== 'done' || card.paramsKey !== newKey || (t.result && t.result.preview_url !== card.previewUrl)) {
          card.status = 'done';
          card.result = t.result;
          card.previewUrl = t.result.preview_url;
          card.paramsKey = newKey;
          updateCardDom(cid);
        }
      } else if (t.status === 'error') {
        done++;
        card.status = 'error';
        card.result = t.result;
        updateCardDom(cid);
      }
    });
    $('batchStatusText').textContent = `已绘制 ${done}/${cids.length} 张（成功 ${okCount} 张）`;
    if (done >= cids.length) {
      clearInterval(batchPollTimer);
    }
  }, 650);
}

function renderFiguresGrid() {
  const grid = $('figuresGrid');
  const items = Array.from(state.cards.values()).sort((a, b) => (a.order || 999) - (b.order || 999));
  grid.innerHTML = items.map((c) => `
    <div class="fig-card ${c.cid === state.selectedCid ? 'selected' : ''}" data-cid="${escapeHtml(c.cid)}" id="card_${escapeHtml(c.cid)}" title="${escapeHtml(c.reason)}">
      <div class="fig-card-head">
        <div class="fig-card-title">${escapeHtml(c.name)}</div>
        <span class="engine-badge" data-role="eng" style="display:none"></span>
      </div>
      <div class="fig-card-thumb" data-role="thumb"><div class="thumb-skeleton"></div></div>
      <div class="fig-card-foot"><span>${escapeHtml(c.reason).slice(0, 24)}</span><span data-role="foot-right">绘制中</span></div>
    </div>
  `).join('');
  grid.querySelectorAll('.fig-card').forEach((el) => {
    el.addEventListener('click', () => selectHeroCard(el.dataset.cid, false));
    el.addEventListener('dblclick', () => {
      const c = state.cards.get(el.dataset.cid);
      if (c && c.previewUrl) openLightbox(c.previewUrl);
    });
  });
  state.cards.forEach((c) => { if (c.status === 'done' && c.result && c.result.ok) updateCardDom(c.cid); });
}

function updateCardDom(cid) {
  const c = state.cards.get(cid);
  const el = document.getElementById(`card_${cid}`);
  if (!c || !el) return;
  const thumbBox = el.querySelector('[data-role="thumb"]');
  const engBadge = el.querySelector('[data-role="eng"]');
  const footR = el.querySelector('[data-role="foot-right"]');
  if (c.status === 'done' && c.result && c.result.ok) {
    const img = document.createElement('img');
    img.alt = c.name;
    img.onload = () => { img.classList.add('loaded'); const sk = thumbBox.querySelector('.thumb-skeleton'); if (sk) sk.remove(); };
    img.src = c.result.preview_url;
    thumbBox.innerHTML = '';
    thumbBox.appendChild(img);
    engBadge.style.display = 'inline-block';
    engBadge.textContent = c.result.engine_used || 'R';
    engBadge.className = 'engine-badge' + (c.result.engine_used === 'Python' ? ' py' : '');
    footR.textContent = `${state.width.toFixed(1)}×${state.height.toFixed(1)}in`;
  } else if (c.status === 'error') {
    thumbBox.innerHTML = `<div style="color:#b91c1c;font-size:11px;padding:10px;text-align:center;line-height:1.4">该图型与当前数据结构不完全匹配<br/>点击查看其他适配图型</div>`;
    footR.textContent = '跳过';
  }
}

let heroReqSeq = 0;
function selectHeroCard(cid, forceRender) {
  const c = state.cards.get(cid);
  if (!c) return;
  state.selectedCid = cid;
  document.querySelectorAll('.fig-card').forEach((el) => el.classList.toggle('selected', el.dataset.cid === cid));
  $('heroCard').style.display = 'block';
  $('emptyDataState').style.display = 'none';
  $('heroName').textContent = c.name;
  $('heroExportName').value = c.name.replace(/[\\/:*?"<>|\s]+/g, '_');
  $('heroDimBadge').textContent = `${state.width.toFixed(2)} × ${state.height.toFixed(2)} in`;

  if (c.result && c.result.ok && c.previewUrl) {
    $('heroImg').src = c.result.preview_url;
    $('heroEngineBadge').textContent = c.result.engine_used || 'R';
    $('heroEngineBadge').className = 'engine-badge' + (c.result.engine_used === 'Python' ? ' py' : '');
    if ($('heroPdfLink')) { $('heroPdfLink').href = c.result.pdf_url || '#'; $('heroPdfLink').style.display = 'inline-flex'; }
    state.heroPdfPath = c.result.pdf;
    if (forceRender) renderHeroWithParams();
  } else {
    renderHeroWithParams();
  }
}

async function renderHeroWithParams() {
  const c = state.cards.get(state.selectedCid);
  if (!c) return;
  const seq = ++heroReqSeq;
  $('heroError').style.display = 'none';
  if (!$('heroImg').src || c.status !== 'done') $('heroLoading').style.display = 'flex';
  else $('heroImg').classList.add('updating');
  $('heroLoadingText').textContent = `正在用${state.engine === 'python' ? 'Python' : (state.rAvailable ? 'R（优先）' : 'Python')}绘制…`;
  $('heroDimBadge').textContent = `${Number(state.width).toFixed(2)} × ${Number(state.height).toFixed(2)} in`;

  const res = await api('/api/render_one', 'POST', {
    source: c.source, ds_id: state.dsId, palette: state.currentPalette,
    font_size: state.fontSize, width: state.width, height: state.height, engine: state.engine,
  });
  if (seq !== heroReqSeq) return; // a newer request superseded this one
  $('heroLoading').style.display = 'none';
  $('heroImg').classList.remove('updating');
  if (res.ok) {
    const img = $('heroImg');
    img.onload = () => { img.classList.remove('updating'); };
    img.src = res.preview_url + (res.cached ? '' : `?t=${Date.now()}`);
    $('heroEngineBadge').textContent = res.engine_used;
    $('heroEngineBadge').className = 'engine-badge' + (res.engine_used === 'Python' ? ' py' : '');
    if ($('heroPdfLink')) { $('heroPdfLink').href = res.pdf_url; $('heroPdfLink').style.display = 'inline-flex'; }
    state.heroPdfPath = res.pdf;
    c.result = res; c.previewUrl = res.preview_url; c.status = 'done';
    c.paramsKey = `${state.currentPalette}|${state.fontSize}|${state.width}|${state.height}`;
    updateCardDom(c.cid);
  } else {
    $('heroError').style.display = 'block';
    $('heroError').textContent = `绘制未完成：${res.error || '当前图型不适用该数据结构'}。可在下方切换其他图型。`;
  }
}

// Silky real-time refresh: hero immediately, plus cards in parallel (cached renders return instantly)
let refreshCardsInFlight = false;
const debounceHero = debounce(() => renderHeroWithParams(), 170);
const debounceCardsSync = debounce(() => refreshCardsSync(), 450);

function refreshAllVisibleFigures(includeSize, onlyPalette = false) {
  debounceHero();
  if (!onlyPalette) {
    // for font size / engine changes, sync cards too after a short delay
  }
  debounceCardsSync();
}

async function refreshCardsSync() {
  if (refreshCardsInFlight) return;
  const cands = Array.from(state.cards.values()).filter((c) => c.status === 'done').slice(0, 14);
  if (!cands.length) return;
  refreshCardsInFlight = true;
  try {
    // batch render all visible cards with current palette/font/size
    const reqCands = cands.map((c) => ({ cid: c.cid, name: c.name, source: c.source }));
    const resp = await api('/api/render_batch', 'POST', {
      candidates: reqCands, ds_id: state.dsId, palette: state.currentPalette,
      font_size: state.fontSize, width: state.width, height: state.height, engine: state.engine,
    });
    if (resp.ok) {
      await new Promise((resolve) => {
        const timer = setInterval(async () => {
          const st = await api('/api/batch_status', 'POST', { batch_id: resp.batch_id, cids: reqCands.map((x) => x.cid) });
          let finished = 0;
          if (st.ok) {
            Object.entries(st.tasks).forEach(([cid, t]) => {
              const card = state.cards.get(cid);
              if (!card) return;
              if (t.status === 'done' || t.status === 'error') {
                finished++;
                if (t.status === 'done' && t.result && t.result.ok) {
                  card.result = t.result; card.previewUrl = t.result.preview_url; card.status = 'done';
                  updateCardDom(cid);
                  // Also update hero image silently if this card is selected (avoids flicker)
                  if (state.selectedCid === cid) {
                    $('heroImg').src = t.result.preview_url;
                    $('heroEngineBadge').textContent = t.result.engine_used;
                  }
                }
              }
            });
          }
          if (finished >= reqCands.length) { clearInterval(timer); resolve(); }
        }, 600);
      });
    }
  } finally {
    refreshCardsInFlight = false;
  }
}

function bindStyleEvents() {
  // Font size slider + number sync
  $('fontSizeSlider').addEventListener('input', (e) => {
    state.fontSize = parseFloat(e.target.value);
    $('fontSizeNum').value = state.fontSize;
    refreshAllVisibleFigures(false);
  });
  $('fontSizeNum').addEventListener('change', (e) => {
    state.fontSize = parseFloat(e.target.value) || 11;
    $('fontSizeSlider').value = Math.min(28, Math.max(6, state.fontSize));
    refreshAllVisibleFigures(false);
  });

  // Width & height
  const onDimChange = (isW, val) => {
    const v = Math.max(1.5, Math.min(20, parseFloat(val) || 7));
    if (isW) {
      state.width = v;
      if (state.lockAspect) state.height = +(v / state.aspect).toFixed(2);
    } else {
      state.height = v;
      if (state.lockAspect) state.width = +(v * state.aspect).toFixed(2);
    }
    state.aspect = state.width / state.height;
    syncDimInputs();
    updateDimCm();
    debounceHero();
  };
  $('widthNum').addEventListener('input', (e) => onDimChange(true, e.target.value));
  $('heightNum').addEventListener('input', (e) => onDimChange(false, e.target.value));
  $('lockAspect').addEventListener('change', (e) => { state.lockAspect = e.target.checked; state.aspect = state.width / state.height; });
  document.querySelectorAll('.size-preset').forEach((b) => {
    b.addEventListener('click', () => {
      state.width = parseFloat(b.dataset.w);
      state.height = parseFloat(b.dataset.h);
      state.aspect = state.width / state.height;
      syncDimInputs(); updateDimCm();
      debounceHero();
    });
  });
  $('applySizeBtn').addEventListener('click', () => { renderHeroWithParams(); debounceCardsSync(); });

  // Hero action buttons
  $('zoomHeroBtn').addEventListener('click', () => { if ($('heroImg').src) openLightbox($('heroImg').src); });
  $('heroImg').addEventListener('dblclick', () => { if ($('heroImg').src) openLightbox($('heroImg').src); });

  $('exportPdfBtn').addEventListener('click', () => exportHero(['pdf']));
  $('exportPngBtn').addEventListener('click', () => exportHero(['png']));
  $('exportBothBtn').addEventListener('click', () => exportHero(['pdf', 'png']));
  $('batchExportBtn').addEventListener('click', () => exportAllCards());
  $('addHeroToCompose').addEventListener('click', () => {
    const c = state.cards.get(state.selectedCid);
    if (!c) return;
    addPanel({ name: c.name, source: c.source, ds_id: c.source.type === 'recipe' ? state.dsId : null });
    switchToTab('compose');
    showToastInCompose('已添加当前图到组图面板');
  });
}

function syncDimInputs() {
  $('widthNum').value = Number(state.width).toFixed(2).replace(/\.00$/, '.0');
  $('heightNum').value = Number(state.height).toFixed(2).replace(/\.00$/, '.0');
}

function updateDimCm() {
  $('dimCmText').textContent = `${(state.width * 2.54).toFixed(1)} cm × ${(state.height * 2.54).toFixed(1)} cm`;
}

async function exportHero(formats) {
  if (!state.heroPdfPath) {
    $('exportFeedback').style.display = 'block';
    $('exportFeedback').textContent = '请先成功绘制一张图再导出。';
    return;
  }
  const files = {};
  if (formats.includes('pdf')) files.pdf = state.heroPdfPath;
  if (formats.includes('png')) {
    // find high-dpi PNG from last hero card result (state cards store png)
    const c = state.cards.get(state.selectedCid);
    const pngP = (c && c.result && c.result.png) || state.heroPngPath || state.heroPdfPath.replace(/\.pdf$/i, '_600dpi.png');
    files.png = pngP;
  }
  const res = await api('/api/export_files', 'POST', {
    files, save_dir: $('heroExportDir').value.trim(), basename: $('heroExportName').value.trim() || 'sci_plot_figure',
  });
  $('exportFeedback').style.display = 'block';
  if (res.ok) {
    const lines = Object.values(res.saved || {}).map((p) => `✔ 已保存: ${p}`);
    $('exportFeedback').innerHTML = lines.map(escapeHtml).join('<br/>');
  } else {
    $('exportFeedback').textContent = '导出失败：' + (res.error || '');
  }
}

async function exportAllCards() {
  const files = {};
  let i = 1;
  const outDir = $('heroExportDir').value.trim() || '';
  let cnt = 0;
  for (const c of state.cards.values()) {
    if (c.result && c.result.ok) {
      const r = await api('/api/export_files', 'POST', {
        files: { pdf: c.result.pdf, png: c.result.png },
        save_dir: outDir,
        basename: `${String(i).padStart(2, '0')}_${c.name.replace(/[\\/:*?"<>|\s]+/g, '_')}`,
      });
      if (r.ok) cnt++;
    }
    i++;
  }
  $('exportFeedback').style.display = 'block';
  $('exportFeedback').innerHTML = `✔ 已批量导出 ${cnt} 张图（矢量 PDF + 高清 PNG）到：${escapeHtml(outDir || '桌面')}，文件名前缀 01_、02_…`;
}

function switchToTab(tab) {
  const lb = document.getElementById('lightbox'); if (lb) lb.style.display = 'none';
  const modal = document.getElementById('addPanelModal'); if (modal) modal.style.display = 'none';
  document.querySelectorAll('.main-tab').forEach((b) => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.tab-view').forEach((v) => v.classList.toggle('active', v.id === `view-${tab}`));
  if (tab === 'compose') renderPanelsDom();
}

/* ---------------- Lightbox ---------------- */
function openLightbox(url) {
  $('lightboxImg').src = url;
  $('lightbox').style.display = 'flex';
}
$('closeLightbox').addEventListener('click', () => { $('lightbox').style.display = 'none'; });
$('lightbox').addEventListener('click', (e) => { if (e.target === $('lightbox')) $('lightbox').style.display = 'none'; });

/* ---------------- Scientific Composer (panels) ---------------- */
function computePanelLabelText(idx, p) {
  const style = (document.querySelector('input[name="labelStyle"]:checked') || {}).value || 'upper';
  const prefix = $('labelPrefix').value || '';
  const suffix = $('labelSuffix').value || '';
  if (p.label_text && p.label_text.trim()) return p.label_text;
  let core = '';
  if (style === 'upper') core = String.fromCharCode(65 + (idx % 26));
  else if (style === 'lower') core = String.fromCharCode(97 + (idx % 26));
  else if (style === 'number') core = String(idx + 1);
  else if (style === 'roman') {
    const map = [[10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I']];
    let n = idx + 1, out = '';
    map.forEach(([v, s]) => { while (n >= v) { out += s; n -= v; } });
    core = out;
  } else if (style === 'none') return '';
  return `${prefix}${core}${suffix}`;
}

function addPanel(cfg) {
  const n = state.panels.length;
  const defaultW = 5.4, defaultH = 4.2;
  // Auto-place into grid cells of the canvas
  const cw = parseFloat($('canvasWIn').value) || 12;
  const ch = parseFloat($('canvasHIn').value) || 9;
  const cols = Math.max(1, Math.floor(cw / (defaultW + 0.6)));
  const col = n % cols, row = Math.floor(n / cols);
  const x = +(0.35 + col * ((cw - 0.7) / cols)).toFixed(2);
  const y = +(0.35 + row * ((ch - 0.7) / Math.max(1, Math.ceil((n + 1) / cols)))).toFixed(2);

  const p = {
    id: `panel_${state.panelSeq++}`,
    name: cfg.name || `子图 ${n + 1}`,
    source: cfg.source || { type: 'recipe', recipe: 'box_jitter' },
    code: cfg.code || null,
    ds_id: cfg.ds_id || null,
    palette: cfg.palette || state.currentPalette,
    font_size: cfg.font_size || state.fontSize,
    width: cfg.width || Math.min(defaultW, (cw - 0.8) / Math.max(1, cols)),
    height: cfg.height || Math.min(defaultH, (ch - 0.8) / 2),
    x, y,
    label_text: '',
    preview_url: cfg.preview_url || null,
  };
  // Expand canvas height if rows overflow
  const neededH = y + p.height + 0.4;
  if (neededH > ch) {
    $('canvasHIn').value = Math.ceil(neededH * 2) / 2;
  }
  state.panels.push(p);
  state.selectedPanelId = p.id;
  renderPanelsDom();
  loadPanelPreview(p);
  return p;
}

async function loadPanelPreview(p) {
  const res = await api('/api/render_one', 'POST', {
    source: p.source, ds_id: p.ds_id, palette: p.palette, font_size: p.font_size,
    width: p.width, height: p.height, engine: state.engine,
  });
  const cur = state.panels.find((x) => x.id === p.id);
  if (cur && res.ok) {
    cur.preview_url = res.preview_url;
    const box = document.getElementById(cur.id);
    if (box) {
      const bodyEl = box.querySelector('.panel-box-body');
      if (bodyEl) {
        const badge = bodyEl.querySelector('.panel-label-badge');
        bodyEl.innerHTML = `<img class="p-img" src="${res.preview_url}" alt="${escapeHtml(cur.name)}" />`;
        if (badge) bodyEl.appendChild(badge);
      }
    }
  }
}

function getPxPerIn() {
  return 96 * (parseFloat($('canvasZoom').value) / 100);
}

function renderPanelsDom() {
  const canvas = $('composeCanvas');
  const pxIn = getPxPerIn();
  const cw = parseFloat($('canvasWIn').value) || 12;
  const ch = parseFloat($('canvasHIn').value) || 9;
  canvas.style.width = `${cw * pxIn}px`;
  canvas.style.height = `${ch * pxIn}px`;
  $('panelCountPill').style.display = state.panels.length ? 'inline-block' : 'none';
  $('panelCountPill').textContent = state.panels.length;

  // Remove old panel elements
  canvas.querySelectorAll('.panel-box').forEach((el) => el.remove());
  $('composeEmptyHint').style.display = state.panels.length ? 'none' : 'block';

  state.panels.forEach((p, idx) => {
    const box = document.createElement('div');
    box.className = 'panel-box' + (p.id === state.selectedPanelId ? ' selected' : '');
    box.id = p.id;
    box.style.left = `${p.x * pxIn}px`;
    box.style.top = `${p.y * pxIn}px`;
    box.style.width = `${p.width * pxIn}px`;
    box.style.height = `${p.height * pxIn}px`;
    box.style.zIndex = String(10 + idx);

    const lblText = computePanelLabelText(idx, p);
    const lblSize = parseFloat($('labelFontSize').value) || 16;
    const lblBold = $('labelBold').checked;

    box.innerHTML = `
      <div class="panel-box-bar">
        <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escapeHtml(p.name)}</span>
        <span style="font-size:10px;opacity:0.8">${p.width.toFixed(1)}×${p.height.toFixed(1)}</span>
      </div>
      <div class="panel-box-body">
        ${p.preview_url ? `<img class="p-img" src="${p.preview_url}" alt="${escapeHtml(p.name)}" />` : `<div class="p-placeholder" style="color:#94a3b8;font-size:11px;padding:10px">正在加载预览…</div>`}
        ${lblText ? `<div class="panel-label-badge" style="font-size:${lblSize}px;font-weight:${lblBold ? 800 : 500};top:4px;left:5px">${escapeHtml(lblText)}</div>` : ''}
      </div>
      <div class="panel-resize-handle" title="拖动修改宽高"></div>
    `;
    canvas.appendChild(box);

    // Click to select
    box.addEventListener('pointerdown', (e) => {
      if (state.selectedPanelId !== p.id) {
        state.selectedPanelId = p.id;
        canvas.querySelectorAll('.panel-box').forEach((b) => b.classList.toggle('selected', b.id === p.id));
        syncSelectedPanelInputs();
      }
    });

    // Drag move via bar or body (excluding resize handle)
    const bar = box.querySelector('.panel-box-bar');
    bar.addEventListener('pointerdown', (e) => startPanelDrag(e, p.id, 'move'));
    box.querySelector('.panel-box-body').addEventListener('pointerdown', (e) => {
      if (!e.target.classList.contains('panel-resize-handle')) startPanelDrag(e, p.id, 'move');
    });
    box.querySelector('.panel-resize-handle').addEventListener('pointerdown', (e) => startPanelDrag(e, p.id, 'resize'));
  });

  syncSelectedPanelInputs();
}

function startPanelDrag(e, pid, mode) {
  e.preventDefault();
  e.stopPropagation();
  const p = state.panels.find((x) => x.id === pid);
  if (!p) return;
  const el = $(pid);
  const startX = e.clientX, startY = e.clientY;
  const origX = p.x, origY = p.y, origW = p.width, origH = p.height;
  const snap = $('snapGrid').checked;
  const pxIn = getPxPerIn();
  let rafId = null;

  const onMove = (ev) => {
    if (rafId) return;
    rafId = requestAnimationFrame(() => {
      rafId = null;
      const dxIn = (ev.clientX - startX) / pxIn;
      const dyIn = (ev.clientY - startY) / pxIn;
      if (mode === 'move') {
        let nx = Math.max(0, origX + dxIn);
        let ny = Math.max(0, origY + dyIn);
        if (snap) { nx = Math.round(nx * 5) / 5; ny = Math.round(ny * 5) / 5; }
        el.style.left = `${nx * pxIn}px`;
        el.style.top = `${ny * pxIn}px`;
        p.x = nx; p.y = ny;
      } else {
        let nw = Math.max(1.5, origW + dxIn);
        let nh = Math.max(1.5, origH + dyIn);
        if (snap) { nw = Math.round(nw * 5) / 5; nh = Math.round(nh * 5) / 5; }
        el.style.width = `${nw * pxIn}px`;
        el.style.height = `${nh * pxIn}px`;
        p.width = nw; p.height = nh;
        const dimSpan = el.querySelector('.panel-box-bar span:last-child');
        if (dimSpan) dimSpan.textContent = `${p.width.toFixed(1)}×${p.height.toFixed(1)}`;
      }
      $('selPanelX').value = p.x.toFixed(2);
      $('selPanelY').value = p.y.toFixed(2);
      $('selPanelW').value = p.width.toFixed(2);
      $('selPanelH').value = p.height.toFixed(2);
    });
  };

  const onUp = () => {
    window.removeEventListener('pointermove', onMove);
    window.removeEventListener('pointerup', onUp);
  };
  window.addEventListener('pointermove', onMove);
  window.addEventListener('pointerup', onUp);
}

function syncSelectedPanelInputs() {
  const p = state.panels.find((x) => x.id === state.selectedPanelId);
  if (!p) {
    $('noPanelSelectedTip').style.display = 'block';
    $('panelPropsBody').style.display = 'none';
    return;
  }
  $('noPanelSelectedTip').style.display = 'none';
  $('panelPropsBody').style.display = 'block';
  $('selPanelName').textContent = p.name;
  $('selPanelW').value = p.width.toFixed(2);
  $('selPanelH').value = p.height.toFixed(2);
  $('selPanelX').value = p.x.toFixed(2);
  $('selPanelY').value = p.y.toFixed(2);
  $('selPanelFont').value = p.font_size;
  $('selPanelPalette').value = p.palette;
  $('selPanelLabelText').value = p.label_text || '';
}

function bindComposeEvents() {
  $('canvasWIn').addEventListener('change', renderPanelsDom);
  $('canvasHIn').addEventListener('change', renderPanelsDom);
  $('canvasZoom').addEventListener('input', () => { $('zoomText').textContent = `${$('canvasZoom').value}%`; renderPanelsDom(); });
  $('snapGrid').addEventListener('change', () => {});

  document.querySelectorAll('input[name="labelStyle"]').forEach((r) => r.addEventListener('change', () => renderPanelsDom()));
  ['labelPrefix', 'labelSuffix', 'labelFontSize', 'labelBold'].forEach((id) => {
    $(id).addEventListener('input', () => renderPanelsDom());
  });

  // Selected panel property inputs (no image reload on x/y/width/height -> smooth)
  const updatePosSize = () => {
    const p = state.panels.find((x) => x.id === state.selectedPanelId);
    if (!p) return;
    p.width = Math.max(1, parseFloat($('selPanelW').value) || p.width);
    p.height = Math.max(1, parseFloat($('selPanelH').value) || p.height);
    p.x = Math.max(0, parseFloat($('selPanelX').value) || 0);
    p.y = Math.max(0, parseFloat($('selPanelY').value) || 0);
    const pxIn = getPxPerIn();
    const el = $(p.id);
    if (el) {
      el.style.left = `${p.x * pxIn}px`; el.style.top = `${p.y * pxIn}px`;
      el.style.width = `${p.width * pxIn}px`; el.style.height = `${p.height * pxIn}px`;
      const span = el.querySelector('.panel-box-bar span:last-child');
      if (span) span.textContent = `${p.width.toFixed(1)}×${p.height.toFixed(1)}`;
    }
  };
  ['selPanelW', 'selPanelH', 'selPanelX', 'selPanelY'].forEach((id) => $(id).addEventListener('input', updatePosSize));

  $('selPanelPalette').addEventListener('change', (e) => {
    const p = state.panels.find((x) => x.id === state.selectedPanelId);
    if (p) { p.palette = e.target.value; loadPanelPreview(p); }
  });
  $('selPanelLabelText').addEventListener('input', (e) => {
    const p = state.panels.find((x) => x.id === state.selectedPanelId);
    if (p) {
      p.label_text = e.target.value;
      const idx = state.panels.indexOf(p);
      const badge = $(p.id).querySelector('.panel-label-badge');
      const t = computePanelLabelText(idx, p);
      if (badge) badge.textContent = t;
      else if (t) renderPanelsDom();
    }
  });
  $('applyPanelFontBtn').addEventListener('click', () => {
    const p = state.panels.find((x) => x.id === state.selectedPanelId);
    if (p) { p.font_size = parseFloat($('selPanelFont').value) || 11; loadPanelPreview(p); }
  });
  $('selPanelFont').addEventListener('change', () => {
    const p = state.panels.find((x) => x.id === state.selectedPanelId);
    if (p) { p.font_size = parseFloat($('selPanelFont').value) || 11; loadPanelPreview(p); }
  });
  $('removeSelPanelBtn').addEventListener('click', () => {
    state.panels = state.panels.filter((x) => x.id !== state.selectedPanelId);
    state.selectedPanelId = state.panels.length ? state.panels[state.panels.length - 1].id : null;
    renderPanelsDom();
  });

  // Demo 2x2
  $('demo2x2Btn').addEventListener('click', () => {
    state.panels = [];
    state.selectedPanelId = null;
    $('canvasWIn').value = 12; $('canvasHIn').value = 9;
    const demos = [
      { name: 'A · 分组箱线', source: { type: 'recipe', recipe: 'box_jitter' }, x: 0.35, y: 0.35 },
      { name: 'B · 散点拟合', source: { type: 'recipe', recipe: 'scatter_fit' }, x: 6.1, y: 0.35 },
      { name: 'C · 相关热图', source: { type: 'recipe', recipe: 'heatmap_basic' }, x: 0.35, y: 4.55 },
      { name: 'D · 火山图', source: { type: 'recipe', recipe: 'volcano_plot' }, x: 6.1, y: 4.55 },
    ];
    demos.forEach((d) => {
      const p = addPanel({ ...d, width: 5.5, height: 4.05 });
      p.x = d.x; p.y = d.y;
    });
    renderPanelsDom();
    showToastInCompose('');
  });

  $('openAddPanelModal').addEventListener('click', () => openAddPanelModal());
  $('closeAddPanelModal').addEventListener('click', () => { $('addPanelModal').style.display = 'none'; });
  document.querySelectorAll('[data-addsrc]').forEach((b) => {
    b.addEventListener('click', () => {
      state.activeModalTab = b.dataset.addsrc;
      document.querySelectorAll('[data-addsrc]').forEach((x) => x.classList.toggle('active', x === b));
      renderModalList();
    });
  });
  $('confirmAddPanelsBtn').addEventListener('click', () => {
    let pool = [];
    if (state.activeModalTab === 'fromdrawn') {
      pool = Array.from(state.cards.values()).filter((c) => state.modalChecked.has(c.cid)).map((c) => ({
        name: c.name, source: c.source, ds_id: c.source.type === 'recipe' ? state.dsId : null,
      }));
    } else if (state.activeModalTab === 'fromfeatured') {
      pool = state.featuredItems.filter((x) => state.modalChecked.has(`ft_${x.key}`)).map((x) => ({
        name: x.title, source: x.source,
      }));
    } else {
      pool = QUICK_RECIPES.filter((r) => state.modalChecked.has(`qr_${r.r}`)).map((r) => ({
        name: r.n, source: { type: 'recipe', recipe: r.r },
      }));
    }
    pool.forEach((item) => addPanel(item));
    $('addPanelModal').style.display = 'none';
    renderPanelsDom();
  });

  $('composeExportBtn').addEventListener('click', exportComposition);
}

const QUICK_RECIPES = [
  { n: '箱线散点叠加图', r: 'box_jitter' }, { n: '小提琴组合图', r: 'violin_box' },
  { n: '散点回归拟合图', r: 'scatter_fit' }, { n: '边际分布散点图', r: 'scatter_marginal' },
  { n: '气泡图', r: 'scatter_bubble' }, { n: '火山图', r: 'volcano_plot' },
  { n: '聚类热图', r: 'heatmap_basic' }, { n: '相关性矩阵图', r: 'corr_matrix' },
  { n: '柱状误差棒图', r: 'bar_error' }, { n: '分组柱状图', r: 'bar_grouped' },
  { n: '森林图', r: 'forest_plot' }, { n: '生存曲线', r: 'km_survival' },
  { n: '河流/流图 Streamgraph', r: 'area_stream' }, { n: '山脊密度图', r: 'density_ridge' },
  { n: '饼图', r: 'pie_basic' }, { n: '南丁格尔玫瑰图', r: 'rose_basic' },
];

function openAddPanelModal() {
  state.modalChecked = new Set();
  $('addPanelModal').style.display = 'flex';
  renderModalList();
}

function renderModalList() {
  const box = $('addPanelList');
  let items = [];
  if (state.activeModalTab === 'fromdrawn') {
    items = Array.from(state.cards.values()).map((c) => ({ id: c.cid, name: c.name, sub: c.reason.slice(0, 20) }));
  } else if (state.activeModalTab === 'fromfeatured') {
    items = state.featuredItems.map((x) => ({ id: `ft_${x.key}`, name: x.title, sub: x.tag }));
  } else {
    items = QUICK_RECIPES.map((r) => ({ id: `qr_${r.r}`, name: r.n, sub: r.r }));
  }
  if (!items.length) {
    box.innerHTML = '<div class="muted-tip" style="grid-column:1/-1">暂无已画出的图。可切换到「常用图型快速添加」或「从精选高级图选择」。</div>';
    return;
  }
  box.innerHTML = items.map((it) => `
    <label class="add-item" data-mid="${escapeHtml(it.id)}">
      <input type="checkbox" value="${escapeHtml(it.id)}" />
      <div><div>${escapeHtml(it.name)}</div><div style="font-size:10.5px;color:#7c8799;font-weight:400">${escapeHtml(it.sub)}</div></div>
    </label>
  `).join('');
  box.querySelectorAll('label.add-item').forEach((lb) => {
    lb.addEventListener('click', (e) => {
      e.preventDefault();
      const id = lb.dataset.mid;
      const inp = lb.querySelector('input');
      inp.checked = !inp.checked;
      if (inp.checked) { state.modalChecked.add(id); lb.classList.add('checked'); }
      else { state.modalChecked.delete(id); lb.classList.remove('checked'); }
    });
  });
}

async function exportComposition() {
  if (!state.panels.length) {
    $('composeExportFeedback').style.display = 'block';
    $('composeExportFeedback').textContent = '请先添加子图再合成导出。';
    return;
  }
  $('composeExportFeedback').style.display = 'block';
  $('composeExportFeedback').innerHTML = '<span class="spinner" style="display:inline-block;width:14px;height:14px;vertical-align:middle;margin-right:6px"></span> 正在按各子图独立宽高与字号渲染矢量 PDF，并合成 600 dpi 高清图…';
  const payload = {
    panels: state.panels.map((p) => ({
      source: p.source, ds_id: p.ds_id, palette: p.palette, font_size: p.font_size,
      width: p.width, height: p.height, x: p.x, y: p.y, label_text: p.label_text,
      engine: state.engine,
    })),
    canvas_width: parseFloat($('canvasWIn').value) || 12,
    canvas_height: parseFloat($('canvasHIn').value) || 9,
    label_style: (document.querySelector('input[name="labelStyle"]:checked') || {}).value || 'upper',
    label_bold: $('labelBold').checked,
    label_font_size: parseFloat($('labelFontSize').value) || 16,
    label_prefix: $('labelPrefix').value || '',
    label_suffix: $('labelSuffix').value || '',
    label_dx: 0.06, label_dy: 0.06,
    palette: state.currentPalette,
    save_dir: $('composeSaveDir').value.trim(),
    basename: $('composeBaseName').value.trim() || 'Figure_Composite',
  };
  const res = await api('/api/compose', 'POST', payload);
  if (res.ok) {
    const savedLine = res.saved_pdf_path
      ? `<br/>PDF 保存位置：<b>${escapeHtml(res.saved_pdf_path)}</b><br/>600 dpi PNG：<b>${escapeHtml(res.saved_png_path)}</b>`
      : '';
    $('composeExportFeedback').innerHTML = `✔ 组图合成成功（序号样式已写入矢量文本对象）！${savedLine}<br/><a href="${res.pdf_url}" target="_blank" style="color:#047857;font-weight:600">浏览器打开矢量 PDF</a> · <a href="${res.png_url}" target="_blank" style="color:#047857;font-weight:600">查看 600 dpi PNG</a>`;
    openLightbox(res.preview_url);
  } else {
    $('composeExportFeedback').textContent = '组图导出失败：' + (res.error || '');
  }
}

function showToastInCompose(msg) {
  const t = $('composeExportFeedback');
  if (msg) {
    t.style.display = 'block';
    t.innerHTML = escapeHtml(msg);
  }
}

/* ---------------- Gallery: featured / book / online ---------------- */
function bindGalleryEvents() {
  document.querySelectorAll('.sub-tab').forEach((b) => {
    b.addEventListener('click', () => {
      document.querySelectorAll('.sub-tab').forEach((x) => x.classList.remove('active'));
      b.classList.add('active');
      document.querySelectorAll('.gtab-pane').forEach((p) => p.classList.remove('active'));
      $(`gtab-${b.dataset.gtab}`).classList.add('active');
    });
  });

  const debLoadBook = debounce(loadBookFigures, 220);
  $('bookChapterFilter').addEventListener('change', loadBookFigures);
  $('bookSearchInput').addEventListener('input', debLoadBook);

  const debOnline = debounce(loadOnlineGallery, 220);
  $('onlineFamilyFilter').addEventListener('change', loadOnlineGallery);
  $('onlineSearchInput').addEventListener('input', debOnline);

  // Gallery live controls
  $('galPaletteSelect').addEventListener('change', (e) => { state.galPalette = e.target.value; renderGalleryCurrent(); });
  $('galFontSlider').addEventListener('input', (e) => { state.galFont = parseFloat(e.target.value); $('galFontText').textContent = `${state.galFont}pt`; debounceGal(); });
  $('galApplyDimBtn').addEventListener('click', () => { state.galW = parseFloat($('galWidthIn').value) || 7; state.galH = parseFloat($('galHeightIn').value) || 5.5; renderGalleryCurrent(); });

  $('galAddCompose').addEventListener('click', () => {
    if (!state.galCurrent) return;
    addPanel({ name: state.galCurrent.name, source: state.galCurrent.source, palette: state.galPalette, font_size: state.galFont });
    switchToTab('compose');
  });

  $('viewCodeBtn').addEventListener('click', () => {
    const box = $('galCodeBox');
    box.style.display = box.style.display === 'none' ? 'block' : 'none';
  });

  $('galExportBoth').addEventListener('click', async () => {
    if (!state.galPdfPath) return;
    const res = await api('/api/export_files', 'POST', {
      files: { pdf: state.galPdfPath, png: state.galPngPath },
      save_dir: '', basename: (state.galCurrent ? state.galCurrent.name : 'gallery_fig').replace(/[\\/:*?"<>|\s]+/g, '_'),
    });
    $('galExportFeedback').style.display = 'block';
    if (res.ok) {
      $('galExportFeedback').innerHTML = Object.values(res.saved).map((p) => `✔ 已保存: ${escapeHtml(p)}`).join('<br/>');
    } else {
      $('galExportFeedback').textContent = '导出失败：' + (res.error || '');
    }
  });
}
const debounceGal = debounce(() => renderGalleryCurrent(), 180);

async function loadFeatured() {
  const list = $('featuredList');
  list.innerHTML = '<div class="muted-tip">正在加载高级案例…</div>';
  const data = await api('/api/showcase');
  state.galleryItems = data.items || [];
  list.innerHTML = '';
  state.galleryItems.forEach((it, idx) => {
    const card = document.createElement('div');
    card.className = 'sc-card sc-card-cover' + (state.galCurrent && state.galCurrent.key === it.key ? ' active' : '');
    card.dataset.idx = idx;
    card.innerHTML = `
      <div class="sc-cover-wrap">
        ${it.cover_url ? `<img class="sc-cover-img" src="${it.cover_url}" loading="lazy" alt="${escapeHtml(it.title)}"/>` : ''}
        <span class="sc-order-badge">${idx + 1}</span>
      </div>
      <div class="sc-card-body">
        <div class="sc-card-top"><span class="sc-tag">${escapeHtml(it.tag || it.title)}</span><span class="sc-key">图 ${escapeHtml(it.key)}</span></div>
        <div class="sc-title">${escapeHtml(it.title)}</div>
        <div class="sc-desc">${escapeHtml(it.desc || '')}</div>
      </div>`;
    card.addEventListener('click', () => selectGalleryItem(it, card));
    list.appendChild(card);
  });
  if (state.galleryItems.length && !state.galCurrent) {
    const firstCard = list.querySelector('.sc-card');
    selectGalleryItem(state.galleryItems[0], firstCard);
  }
}

function selectGalleryItem(it, cardEl) {
  document.querySelectorAll('#featuredList .sc-card').forEach((x) => x.classList.remove('active'));
  if (cardEl) cardEl.classList.add('active');
  state.galCurrent = { ...it, name: `${it.title || it.tag}`, is_cover_mode: true };
  const img = $('galHeroImg');
  if (it.cover_url) {
    img.src = it.cover_url;
    img.style.display = 'block';
    $('galEmptyHint').style.display = 'none';
  }
  $('galLoading').style.display = 'none';
  $('galError').style.display = 'none';
  $('galHeroName').textContent = `${it.order ? it.order + '. ' : ''}${it.title}（图 ${it.key}）`;
  const badge = $('galHeroEngine');
  badge.textContent = 'R 4.3.0';
  badge.classList.remove('py');
  $('galCodeBox').style.display = 'none';
  if (it.default_width && it.default_height) {
    state.galW = it.default_width;
    state.galH = it.default_height;
    $('galWidthIn').value = it.default_width.toFixed(1);
    $('galHeightIn').value = it.default_height.toFixed(1);
  }
  state.galFont = parseFloat($('galFontSlider').value) || 11;
  state.galPdfPath = it.cover_pdf_path || '';
  state.galPngPath = it.cover_png_path || '';
  state.galPdfUrl = it.cover_pdf_url || '';
  state.galPdfIsLocal = true;
  if (it.cover_pdf_url) { $('galPdfLink').style.display = 'inline-flex'; $('galPdfLink').href = it.cover_pdf_url; }
}

async function loadBookFigures() {
  const ch = $('bookChapterFilter').value || '';
  const q = $('bookSearchInput').value || '';
  const res = await api(`/api/book_figures?chapter=${encodeURIComponent(ch)}&q=${encodeURIComponent(q)}`);
  if (!res.ok) return;
  const box = $('bookList');
  box.innerHTML = res.items.map((it) => `
    <div class="book-item" data-fid="${escapeHtml(it.fid)}">
      <div class="book-item-title">图 ${escapeHtml(it.fid)}</div>
      <div class="book-item-sub">${escapeHtml((it.title || '').slice(0, 40))}</div>
    </div>
  `).join('');
  box.querySelectorAll('.book-item').forEach((el) => {
    el.addEventListener('click', () => {
      box.querySelectorAll('.book-item').forEach((x) => x.classList.remove('active'));
      el.classList.add('active');
      const fid = el.dataset.fid;
      const it = res.items.find((x) => x.fid === fid);
      state.galCurrent = { name: `图 ${fid} ${(it.title || '').slice(0, 28)}`, source: { type: 'book', fid }, code: null };
      $('viewCodeBtn').style.display = 'none';
      $('galCodeBox').style.display = 'none';
      renderGalleryCurrent();
    });
  });
}

async function loadOnlineGallery() {
  const fam = $('onlineFamilyFilter').value || '';
  const q = $('onlineSearchInput').value || '';
  const res = await api(`/api/gallery?family=${encodeURIComponent(fam)}&q=${encodeURIComponent(q)}`);
  if (!res.ok) return;
  state.onlineItems = res.items;
  const famSel = $('onlineFamilyFilter');
  if (famSel.options.length <= 1 && res.families) {
    res.families.forEach((f) => {
      const o = document.createElement('option'); o.value = f; o.textContent = f; famSel.appendChild(o);
    });
  }
  const box = $('onlineList');
  if (!res.items.length) {
    box.innerHTML = '<div class="muted-tip">画廊补充示例正在整理加载中，稍候即可在此浏览 r-graph-gallery 与 python-graph-gallery 的补充代码。</div>';
    return;
  }
  box.innerHTML = res.items.map((it, idx) => `
    <div class="book-item" data-idx="${idx}" style="display:flex;gap:9px;align-items:center">
      ${it.cover_url ? `<img src="${it.cover_url}" style="width:56px;height:50px;object-fit:contain;background:#f8fafc;border-radius:5px;flex-shrink:0" />` : ''}
      <div style="flex:1;min-width:0">
        <div class="book-item-title" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${escapeHtml(it.title || it.slug)}</div>
        <div class="book-item-sub">${escapeHtml(it.engine)} · ${escapeHtml(it.chartType || it.family || '')}</div>
      </div>
    </div>
  `).join('');
  box.querySelectorAll('.book-item').forEach((el) => {
    el.addEventListener('click', () => {
      box.querySelectorAll('.book-item').forEach((x) => x.classList.remove('active'));
      el.classList.add('active');
      const it = state.onlineItems[parseInt(el.dataset.idx, 10)];
      if (!it) return;
      state.galCurrent = { name: it.title || it.slug, source: it.source, code: it.code || '', original_cover: it.cover_url };
      $('viewCodeBtn').style.display = 'inline-flex';
      $('galCodeBox').textContent = it.code || '';
      $('galCodeBox').style.display = 'none';
      renderGalleryCurrent(true);
    });
  });
}

let galReqSeq = 0;
async function renderGalleryCurrent(useCoverFirst = false) {
  if (!state.galCurrent) return;
  const seq = ++galReqSeq;
  $('galError').style.display = 'none';
  const codeSource = state.galCurrent.source.type.endsWith('_code');
  if (codeSource) {
    // For gallery code snippets, Python gallery runs via py_code (fast & deterministic); palette/font override supported on matplotlib figures
    if (state.galCurrent.source.type === 'py_code') {
      $('galLoading').style.display = 'flex';
      $('galLoadingText').textContent = '正在运行画廊 Python 绘图代码并应用您的尺寸与字号…';
    } else {
      // R gallery code
      $('galLoading').style.display = 'flex';
      $('galLoadingText').textContent = '正在用本机 R 运行画廊 R 代码…';
    }
  } else {
    $('galLoading').style.display = $('galHeroImg').style.display === 'none' ? 'flex' : 'none';
    $('galHeroImg').classList.add('updating');
  }

  const res = await api('/api/render_one', 'POST', {
    source: state.galCurrent.source, palette: state.galPalette, font_size: state.galFont,
    width: state.galW, height: state.galH, engine: codeSource ? 'python' : state.engine,
  });
  if (seq !== galReqSeq) return;
  $('galLoading').style.display = 'none';
  $('galHeroImg').classList.remove('updating');
  if (res.ok) {
    $('galHeroImg').style.display = 'block';
    $('galEmptyHint').style.display = 'none';
    $('galHeroImg').src = res.preview_url + `?t=${Date.now()}`;
    $('galHeroName').textContent = state.galCurrent.key ? `${state.galCurrent.name}（图 ${state.galCurrent.key}）` : state.galCurrent.name;
    $('galHeroEngine').textContent = res.engine_used;
    $('galHeroEngine').className = 'engine-badge' + (res.engine_used === 'Python' ? ' py' : '');
    $('galPdfLink').style.display = 'inline-flex';
    $('galPdfLink').href = res.pdf_url;
    state.galPdfPath = res.pdf;
    state.galPngPath = res.png;
    if (state.galCurrent) state.galCurrent.is_cover_mode = false;
  } else {
    // If online R gallery failed with color override (some base R graphics can't override palette), retry without injection
    if (codeSource && state.galCurrent.source.type === 'r_code') {
      const fallback = await api('/api/render_one', 'POST', {
        source: { ...state.galCurrent.source }, palette: '', font_size: null,
        width: state.galW, height: state.galH, engine: 'r',
      });
      if (seq !== galReqSeq) return;
      if (fallback.ok) {
        $('galHeroImg').style.display = 'block';
        $('galEmptyHint').style.display = 'none';
        $('galHeroImg').src = fallback.preview_url + `?t=${Date.now()}`;
        $('galHeroName').textContent = state.galCurrent.name + '（原版配色）';
        $('galPdfLink').style.display = 'inline-flex';
        $('galPdfLink').href = fallback.pdf_url;
        state.galPdfPath = fallback.pdf; state.galPngPath = fallback.png;
        return;
      }
    }
    $('galError').style.display = 'block';
    $('galError').textContent = `绘制未完成：${(res.error || '').slice(0, 500)}`;
  }
}

init();
