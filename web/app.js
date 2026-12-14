const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const state = { result: null, pdfUrl: null, busy: false, drafts: [], reviewScope: 'ALL' };
let lang = localStorage.getItem('tolerance-language') === 'zh' ? 'zh' : 'en';

const TEXT = {
  environment: ['<i></i> LOCAL REVIEW ENVIRONMENT', '<i></i> 本地审核环境'],
  policy: ['POLICY / V1', '定价政策 / V1'],
  eyebrow: ['<span>RFQ–2026–118</span> / PRECISION CNC / MYR', '<span>RFQ–2026–118</span> / 精密数控加工 / 马来西亚林吉特'],
  hero: ['Price the part.<br><em>Expose the doubt.</em>', '为零件定价。<br><em>让疑点显形。</em>'],
  lede: ['Four document formats. One canonical RFQ. Every price traces to a rule; every uncertainty reaches a human.', '四种文件格式，归一为一份询价。每个价格可追溯至规则，每处疑义都交由人工判断。'],
  releaseGate: ['RELEASE GATE', '放行关口'], draftOnly: ['DRAFT ONLY', '仅限草稿'],
  releaseNote: ['No email sent. No offer approved.', '不发送邮件，不自动批准报价。'],
  inputEvidence: ['INPUT EVIDENCE', '输入证据'], chooseRecord: ['Choose the record set', '选择证据组合'],
  emailOnly: ['Email only', '仅邮件'], emailHint: ['Free text · commercial requests', '自由文本 · 商务请求'],
  structuredSet: ['Structured set', '结构化文件'], structuredHint: ['Workbook · specification slides', '工作簿 · 规格幻灯片'],
  completeRfq: ['Complete RFQ', '完整询价'], completeHint: ['All evidence · quantity conflict', '全部证据 · 数量冲突'],
  drawingOnly: ['Drawing only', '仅图纸'], drawingHint: ['Missing cycle · fail closed', '缺少工时 · 安全阻断'],
  cleanEmail: ['Clean email', '干净邮件'], cleanEmailHint: ['One repeat order · priced', '单件复购 · 可定价'],
  completeDrawing: ['Complete drawing', '完整图纸'], completeDrawingHint: ['All fields present · priced', '字段齐全 · 可定价'],
  inference: ['02 / INFERENCE', '02 / 模型推理'],
  offline: ['Offline<small>0 model calls</small>', '离线<small>0 次模型调用</small>'],
  run: ['Analyze RFQ & draft quote', '分析询价并生成草稿'], running: ['RUNNING PIPELINE', '正在运行流程'],
  core: ['<strong>Deterministic core</strong><br>Decimal arithmetic · rule trace · no model pricing', '<strong>确定性定价内核</strong><br>高精度运算 · 规则追踪 · 模型不参与定价'],
  extract: ['<span>01</span>Extract', '<span>01</span>解析'], reconcile: ['<span>02</span>Reconcile', '<span>02</span>归一'],
  price: ['<span>03</span>Price', '<span>03</span>定价'], review: ['<span>04</span>Review', '<span>04</span>审核'], render: ['<span>05</span>Render', '<span>05</span>生成'],
  loading: ['RECONCILING EVIDENCE', '正在归一证据'], loadingHint: ['Nothing is priced until the record is coherent.', '记录未达成一致前，不进行定价。'],
  blockedTitle: ['Fail closed, not fabricated.', '宁可阻断，绝不编造。'], returnEvidence: ['Return to evidence', '返回证据选择'],
  pricedSubtotal: ['PRICED SUBTOTAL', '已定价小计'], heldExcluded: ['MYR · held lines excluded', '单位 MYR · 不含挂起行'],
  approval: ['APPROVAL', '审批状态'], managerGate: ['Human decision required', '需要人工决策'], noManagerGate: ['No manager gate triggered', '未触发经理审批'],
  pricedLines: ['PRICED LINES', '已定价行'], heldLines: ['HELD LINES', '挂起行'], reviewItems: ['REVIEW ITEMS', '审核事项'], modelCalls: ['MODEL CALLS', '模型调用'], elapsed: ['ELAPSED / MS', '耗时 / 毫秒'],
  canonicalBom: ['03 / CANONICAL BOM', '03 / 标准零件清单'], quotationLines: ['Quotation lines', '报价明细'], inspectHint: ['Select a line to inspect its cost and evidence.', '点击零件行，查看成本构成与来源证据。'],
  linePart: ['LINE / PART', '行号 / 零件号'], specification: ['SPECIFICATION', '规格'], qty: ['QTY', '数量'], unitCost: ['UNIT COST', '单位成本'], netUnit: ['NET UNIT', '净单价'], totalMyr: ['TOTAL / MYR', '合计 / MYR'],
  tabReview: ['Review queue ', '审核队列 '], tabReply: ['Reply draft ', '客户回信 '], tabPdf: ['Quote PDF ', '报价 PDF '], tabTrace: ['Model trace ', '模型追踪 '],
  replyArtifact: ['TXT / CUSTOMER-READY DRAFT', 'TXT / 英文客户邮件原件'], pdfArtifact: ['PDF / GENERATED THIS RUN', 'PDF / 本次运行生成'],
  copyDraft: ['Copy draft', '复制草稿'], downloadPdf: ['Download PDF', '下载 PDF'],
  footer1: ['TOLERANCE / EVIDENCE BEFORE ESTIMATES', 'TOLERANCE / 证据先于估算'], footer3: ['FOR REVIEW ONLY — NOT AN APPROVED OFFER', '仅供审核 — 并非已批准报价'],
  notDetermined: ['Not determined', '尚未确定'], pending: ['PENDING', '待处理'], notTriggered: ['NOT TRIGGERED', '未触发'],
  volumeDiscount: ['volume discount', '数量折扣'], incomplete: ['Incomplete or conflicting evidence', '证据不完整或存在冲突'], priced: ['PRICED', '已定价'], onHold: ['ON HOLD', '已挂起'], tbc: ['TBC', '待定'],
  costBuild: ['DETERMINISTIC COST BUILD / MYR', '确定性成本构成 / MYR'], sourceEvidence: ['SOURCE EVIDENCE', '来源证据'], records: ['RECORDS', '条记录'],
  material: ['Material', '材料'], machining: ['Machining', '机加工'], finish: ['Finish', '表面处理'], setup: ['Setup', '开机准备'],
  unitCostLabel: ['Unit cost', '单位成本'], marginDiscount: ['25% gross margin', '25% 毛利率'], net: ['Net', '净单价'],
  whyHeld: ['WHY THIS LINE IS NOT PRICED', '该行未定价的原因'], noEstimate: ['Held lines are excluded from the subtotal. No estimated value is substituted.', '挂起行不计入小计，不以估算值代替。'],
  noExceptions: ['No exceptions raised', '未发现异常'], noExceptionsHint: ['Every canonical line passed the deterministic review rules.', '所有归一记录均通过确定性审核规则。'],
  zeroInference: ['Zero inference calls', '零次模型调用'],
  offlineTrace: ['Offline mode uses the local sample grammar. Structured files and all pricing are deterministic.', '离线模式使用本地样例语法。结构化文件与全部定价均为确定性处理。'],
  noModelNeeded: ['This evidence set needed no model call. Structured files and pricing stayed deterministic.', '该证据组合无需模型调用。结构化文件与定价均保持确定性。'],
  realResponse: ['REAL RESPONSE', '真实模型响应'], blocked: ['BLOCKED', '已阻断'], requestId: ['REQUEST ID', '请求 ID'], endpoint: ['ENDPOINT / REGION', '端点 / 区域'], elapsedTrace: ['ELAPSED', '耗时'],
  inputTokens: ['INPUT TOKENS', '输入 TOKEN'], outputTokens: ['OUTPUT TOKENS', '输出 TOKEN'], verification: ['VERIFICATION', '核验方式'], crossChecked: ['Cross-checked with source', '已与原始文本交叉核验'],
  keyRequired: ['API key required', '需要 API 密钥'], ready: ['ready', '就绪'], statusUnavailable: ['Status unavailable', '状态不可用'],
  qwenTitle: ['Real DashScope inference. The deterministic parser cross-checks the result.', '真实 DashScope 推理，结果由确定性解析器交叉核验。'],
  qwenMissingTitle: ['Set DASHSCOPE_API_KEY in .env to enable real inference.', '在 .env 中配置 DASHSCOPE_API_KEY 后可启用真实推理。'],
  offlineNote: ['The local grammar reads the sample email. Pricing never uses a model.', '本地语法读取样例邮件，模型绝不参与定价。'],
  qwenNote: ['Real Qwen extraction, cross-checked against the local grammar. Pricing never uses a model.', '真实 Qwen 抽取结果会与本地语法交叉核验，模型绝不参与定价。'],
  modeToast: ['The model may extract and explain. It never calculates a price.', '模型只负责抽取和解释，绝不计算价格。'],
  copied: ['Reply draft copied', '回信草稿已复制'], copyManual: ['Select the draft text to copy', '请选择草稿文本手动复制'],
  aboutMode: ['About inference modes', '关于推理模式'], switchLanguage: ['Switch to Chinese', '切换为英文'],
  details: ['Details', '详情'], originalRequest: ['Original request', '原始需求'], supplementalEvidence: ['Supplemental evidence', '补充证据'],
  addEvidence: ['Add to batch', '加入批量补充'], selectedForBatch: ['Added to batch', '已加入待提交'], readOnly: ['Read-only version', '只读版本'],
  editorHelp: ['Complete each selected item, then continue analysis once.', '逐项填写补充证据，全部完成后点击一次继续分析。'],
  confirmReanalyze: ['Continue analysis', '继续分析'], cancel: ['Cancel', '取消'], remove: ['Remove', '移除'],
  batchEvidence: ['Batch supplemental evidence', '批量补充证据'], completedItems: ['Completed', '已完成'],
  completedIn: ['Completed in', '完成于'], noPending: ['no review items remain', '没有遗留审核项'], pendingRemain: ['review items remain', '项仍需处理'],
  allReviews: ['← All reviews', '← 全部审核'], rfqReviews: ['RFQ-wide reviews', '整份询价审核'],
  noRfqReviews: ['No RFQ-wide reviews', '无整份询价级审核'], noPartReviews: ['No reviews for this part', '该零件暂无审核事项'],
  noPartReviewsHint: ['Other parts or RFQ-wide items may still need attention.', '其他零件或整份询价仍可能有待处理事项。'],
  visibleReviews: ['{visible} of {total} shown', '显示 {visible}/{total} 项']
};

const STATIC = [
  ['.environment', 'environment'], ['.revision', 'policy'], 
  ['.release-lock span', 'releaseGate'], ['.release-lock strong', 'draftOnly'], ['.release-lock small', 'releaseNote'],
  ['.panel-heading p', 'inputEvidence'], ['.panel-heading h2', 'chooseRecord'],
  ['[data-example="A"] .case-copy strong', 'emailOnly'], ['[data-example="A"] .case-copy small', 'emailHint'],
  ['[data-example="B"] .case-copy strong', 'structuredSet'], ['[data-example="B"] .case-copy small', 'structuredHint'],
  ['[data-example="C"] .case-copy strong', 'completeRfq'], ['[data-example="C"] .case-copy small', 'completeHint'],
  ['[data-example="D"] .case-copy strong', 'drawingOnly'], ['[data-example="D"] .case-copy small', 'drawingHint'],
  ['[data-example="E"] .case-copy strong', 'cleanEmail'], ['[data-example="E"] .case-copy small', 'cleanEmailHint'],
  ['[data-example="F"] .case-copy strong', 'completeDrawing'], ['[data-example="F"] .case-copy small', 'completeDrawingHint'],
  ['.field-label span', 'inference'], ['input[value="offline"] + span', 'offline'], ['#run-button span', 'run'], ['.core-note p', 'core'],
  ['.loading-state p', 'loading'], ['.loading-state small', 'loadingHint'], ['.error-state h2', 'blockedTitle'], ['#error-dismiss', 'returnEvidence'],
  ['.quote-amount > span', 'pricedSubtotal'], ['.quote-amount small', 'heldExcluded'], ['.approval-stamp > span', 'approval'],
  ['.metrics > div:nth-child(1) small', 'pricedLines'], ['.metrics > div:nth-child(2) small', 'heldLines'], ['.metrics > div:nth-child(3) small', 'reviewItems'], ['.metrics > div:nth-child(4) small', 'modelCalls'], ['.metrics > div:nth-child(5) small', 'elapsed'],
  ['.section-heading span', 'canonicalBom'], ['.section-heading h2', 'quotationLines'], ['.section-heading p', 'inspectHint'],
  ['.line-head span:nth-child(1)', 'linePart'], ['.line-head span:nth-child(2)', 'specification'], ['.line-head span:nth-child(3)', 'qty'], ['.line-head span:nth-child(4)', 'unitCost'], ['.line-head span:nth-child(5)', 'netUnit'], ['.line-head span:nth-child(6)', 'totalMyr'],
  ['#panel-reply .artifact-toolbar span', 'replyArtifact'], ['#panel-pdf .artifact-toolbar span', 'pdfArtifact'], ['#copy-reply', 'copyDraft'], ['#download-pdf', 'downloadPdf'],
  ['#revision-details', 'details'], ['#supplement-submit', 'confirmReanalyze'], ['#supplement-cancel', 'cancel'], ['#completed-items h3', 'completedItems'],
  ['main > footer > span:nth-child(1)', 'footer1'], ['main > footer > span:nth-child(3)', 'footer3']
];
const t = (key) => TEXT[key]?.[lang === 'zh' ? 1 : 0] ?? key;

function applyLanguage() {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  STATIC.forEach(([selector, key]) => $$(selector).forEach((el) => { el.innerHTML = t(key); }));
  ['review', 'reply', 'pdf', 'trace'].forEach((name) => {
    const button = $(`[data-tab="${name}"]`);
    if (button?.firstChild) button.firstChild.nodeValue = t(`tab${name[0].toUpperCase()}${name.slice(1)}`);
  });
  $('[data-lang-en]').classList.toggle('active', lang === 'en');
  $('[data-lang-zh]').classList.toggle('active', lang === 'zh');
  $('#language-toggle').setAttribute('aria-label', t('switchLanguage'));

  $('#mode-note').textContent = t(selected('mode') === 'qwen' ? 'qwenNote' : 'offlineNote');
  $('#supplement-editor').title = t('editorHelp');
  setBusy(state.busy);
  checkStatus();
  showInputs();
  if (state.result) render(state.result);
}

const esc = (value) => String(value ?? '').replace(/[&<>'"]/g, (char) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
}[char]));
const fixed = (value, digits = 2) => value === null || value === undefined || value === ''
  ? '—' : Number(value).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
const integer = (value) => Number(value).toLocaleString('en-US', { maximumFractionDigits: 0 });

function toast(message) {
  const el = $('#toast');
  el.textContent = message;
  el.classList.add('visible');
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.classList.remove('visible'), 2200);
}

async function checkStatus() {
  try { state.available = await (await fetch('/api/status')).json(); }
  catch { state.available = {offline:true}; }
  setBusy(state.busy);
}

function selected(name) {
  const options = $$(`input[name="${name}"]`);
  const checked = options.find(input => input.checked);
  if (checked) return checked.value;
  const fallback = options.find(input => !input.disabled) || options[0];
  if (!fallback) throw new Error(`Missing ${name} selection`);
  fallback.checked = true;
  return fallback.value;
}

function setBusy(busy) {
  state.busy = busy;
  $$('.control-panel input,.control-panel textarea,.control-panel button').forEach(input => { input.disabled = busy || (input.name === 'mode' && input.value !== 'offline' && !state.available?.[input.value]); });
  $('#run-button').disabled = busy;
  $('#run-button').classList.toggle('running', busy);
  $('#run-button span').textContent = busy ? t('running') : $('#review-only').checked ? copy('Check documents','核对资料') : t('run');
  $('#results-panel').setAttribute('aria-busy', String(busy));
  $('#loading-state').hidden = !busy;
  if (busy) {
    $('#quote-content').hidden = true;
    $('#error-state').hidden = true;
  }
  if (state.result) {
    $('#revision-prev').disabled = busy || state.result.revision <= 1;
    $('#revision-next').disabled = busy || state.result.revision >= state.result.revision_count;
  }
}

function applyResult(data) {
  state.result = data;
  state.source = data.review.intent;
  state.part = null;
  state.reviewScope = 'ALL';
  state.dirty = false;
  state.drafts = [];
  $('#supplement-editor').hidden = true;
  $('#supplement-error').textContent = '';
  render(data);
  $('#start').hidden = true;
  $('#error-state').hidden = true;
  $('#quote-content').hidden = false;
}

async function runQuote() {
  if (state.busy) return;
  const previous = state.result;
  $('#start').hidden = true;
  $('#error-state').hidden = true;
  setBusy(true);
  if (previous) {
    $('#quote-content').hidden = false;
    $('#loading-state').hidden = true;
  }
  try {
    const response = await fetch('/api/quote', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({message: $('#message').value, files: state.files, mode: selected('mode'), review_only: $('#review-only').checked})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    if (!data.review) {
      if (previous) {
        toast(data.message);
      } else {
        $('#start').hidden = false;
        $('#start-title').textContent = data.intent;
        $('#start-note').textContent = data.message;
      }
      return;
    }
    applyResult(data);
  } catch (error) {
    $('#error-message').textContent = error.message;
    $('#error-state').hidden = false;
  } finally {
    setBusy(false);
    $('#loading-state').hidden = true;
  }
}

function render(data = state.result) {
  const report = data.review;
  const revision = data.revision || 1;
  const revisionCount = data.revision_count || revision;
  $('#revision-label').textContent = `R${revision} / R${revisionCount}`;
  $('#revision-prev').disabled = state.busy || revision <= 1;
  $('#revision-next').disabled = state.busy || revision >= revisionCount;
  const priced = report.lines.filter((line) => line.price);
  const held = report.lines.filter(line => line.holds.length);
  const reviewOnly = report.intent === 'REVIEW_RFQ';
  $('#quote-content').classList.toggle('review-only',reviewOnly);
  for (const selector of ['.quote-amount','#tab-pdf','#tab-reply','.approval-stamp','#metric-priced']) {
    const el = $(selector);
    (selector === '#metric-priced' ? el.parentElement : el).hidden = reviewOnly;
  }
  $('#quote-rfq').textContent = `${report.rfq}   /   ${state.source} · ${report.mode.toUpperCase()}`;
  $('#quote-customer').textContent = report.customer;
  $('#quote-number').textContent = reviewOnly ? copy('Review only · no pricing or drafts','仅检查 · 未定价或生成草稿') : `${report.quote} / ${report.date} / ${lang === 'zh' ? '有效期至' : 'Valid to'} ${report.valid_until}`;
  $('#quote-subtotal').textContent = report.subtotal === null ? t('notDetermined') : fixed(report.subtotal);
  $('#approval-value').textContent = t(report.approval === 'NOT_TRIGGERED' ? 'notTriggered' : 'pending');
  $('#approval-stamp').classList.toggle('not-triggered', report.approval === 'NOT_TRIGGERED');
  $('#approval-stamp small').textContent = t(report.approval === 'NOT_TRIGGERED' ? 'noManagerGate' : 'managerGate');
  $('#metric-priced').textContent = priced.length;
  $('#metric-held').textContent = held.length;
  $('#metric-issues').textContent = report.issues.length;
  $('#metric-calls').textContent = report.usage.length;
  $('#metric-elapsed').textContent = integer(data.elapsed_ms || 0);
  $('#review-count').textContent = report.issues.length;
  $('#trace-count').textContent = report.usage.length;
  $('#line-rows').innerHTML = report.lines.map(lineTemplate).join('');
  const conflict = report.issues.find(i => i.code === 'SPEC_CONFLICT');
  inspect(report.lines.find(l => l.part === (state.part || conflict?.scope)) || report.lines[0]);
  renderSummary(report, priced.length, held.length);
  renderReviewQueue(data);
  $('#reply-draft').textContent = data.reply;
  renderTrace(report.usage, report.mode);
  if (state.pdfUrl) URL.revokeObjectURL(state.pdfUrl);
  if (data.pdf) { state.pdfUrl = URL.createObjectURL(base64Blob(data.pdf, 'application/pdf')); $('#pdf-preview').src = state.pdfUrl; } else { state.pdfUrl = null; $('#pdf-preview').removeAttribute('src'); }
  selectTab('review');
}

function reviewGroups(data = state.result) {
  const empty = { pending: { parts: {}, rfq: [] }, completed: { parts: {}, rfq: [] } };
  const groups = data && data.review_groups;
  if (!groups) return empty;
  return {
    pending: groups.pending || empty.pending,
    completed: groups.completed || empty.completed,
  };
}

function renderReviewQueue(data = state.result) {
  if (!data || !data.review) return;
  const report = data.review;
  const issues = report.issues || [];
  const completed = data.completed_issues || [];
  const groups = reviewGroups(data);
  const scope = state.reviewScope;
  const partView = scope !== 'ALL' && scope != null;

  const fmtVisible = (visible) => t('visibleReviews')
    .replace('{visible}', String(visible))
    .replace('{total}', String(issues.length));

  const allBtn = $('#review-all');
  const scopeLabel = $('#review-scope-label');
  const visibleCount = $('#review-visible-count');
  const rfqSection = $('#rfq-reviews');
  const rfqSummary = $('#rfq-summary');

  if (partView) {
    allBtn.hidden = false;
    allBtn.textContent = t('allReviews');
    scopeLabel.hidden = false;
    scopeLabel.textContent = scope;

    const partPending = groups.pending.parts[scope] || [];
    $('#review-list').innerHTML = partPending.length
      ? partPending.map((index) => issueTemplate(issues[index], index)).join('')
      : emptyTemplate(t('noPartReviews'), t('noPartReviewsHint'));

    const partCompleted = groups.completed.parts[scope] || [];
    $('#completed-items').hidden = !partCompleted.length;
    $('#completed-count').textContent = partCompleted.length;
    $('#completed-list').innerHTML = partCompleted
      .map((index) => completedTemplate(completed[index]))
      .join('');

    visibleCount.textContent = fmtVisible(partPending.length);

    const rfqPending = groups.pending.rfq || [];
    const rfqCompleted = groups.completed.rfq || [];
    const rfqTotal = rfqPending.length + rfqCompleted.length;
    rfqSection.hidden = false;
    rfqSummary.textContent = `${t('rfqReviews')} (${rfqTotal})`;
    $('#rfq-pending').hidden = !rfqPending.length;
    $('#rfq-pending-list').innerHTML = rfqPending
      .map((index) => issueTemplate(issues[index], index)).join('');
    $('#rfq-completed').hidden = !rfqCompleted.length;
    $('#rfq-completed-list').innerHTML = rfqCompleted
      .map((index) => completedTemplate(completed[index]))
      .join('');
    $('#rfq-empty').hidden = rfqTotal > 0;
    if (rfqTotal === 0) $('#rfq-empty').textContent = t('noRfqReviews');
  } else {
    allBtn.hidden = true;
    scopeLabel.hidden = true;
    visibleCount.textContent = fmtVisible(issues.length);
    $('#review-list').innerHTML = issues.length
      ? issues.map(issueTemplate).join('')
      : emptyTemplate(t('noExceptions'), t('noExceptionsHint'));
    $('#completed-items').hidden = !completed.length;
    $('#completed-count').textContent = completed.length;
    $('#completed-list').innerHTML = completed.map(completedTemplate).join('');
    rfqSection.hidden = true;
  }
  renderSupplementEditor();
}

function lineTemplate(line) {
  const p = line.price;
  const f = line.facts;
  const id = `line-${line.number}-${esc(line.part)}`;
  const specs = [f.material, f.tol ? `±${f.tol} mm` : null, f.mass ? `${f.mass} kg` : null, f.cycle ? `${f.cycle} min` : null]
    .filter(Boolean).map(esc);
  return `<article class="line-item" id="${id}">
    <button class="line-row" type="button" aria-controls="inspector" aria-pressed="false" data-line="${esc(line.part)}">
      <span class="part-cell"><span class="line-number">${String(line.number).padStart(2, '0')}</span><span><strong>${esc(line.part)}</strong><small>${p ? `${esc(f.finish)} / ${p.discount}% ${t('volumeDiscount')}` : line.holds.length ? t('incomplete') : ''}</small><span class="row-state ${line.holds.length ? 'hold' : ''}">${p ? t('priced') : line.holds.length ? t('onHold') : copy('Checked','已核对')}</span></span></span>
      <span class="spec-cell">${specs.map((spec) => `<span>${spec}</span>`).join('')}</span>
      <span class="numeric">${quantityLabel(line)}</span>
      <span class="numeric cost-cell">${p ? fixed(p.cost) : '—'}</span>
      <span class="numeric net-cell">${p ? fixed(p.net) : '—'}</span>
      <span class="numeric total-cell">${p ? fixed(p.total) : '—'}</span>
      <span class="chevron" aria-hidden="true"></span>
    </button>

  </article>`;
}

function pricedDetail(line) {
  const p = line.price;
  const f = line.facts;
  const items = [
    [`${t('material')} / ${f.mass} kg × ${p.kg_rate}`, Number(f.mass) * Number(p.kg_rate)],
    [`${t('machining')} / ${f.cycle} min × ${p.machine_rate}`, Number(f.cycle) * Number(p.machine_rate)],
    [`${t('finish')} / ${f.finish}`, Number(p.finish)],
    [`${t('setup')} / 250 ÷ ${f.qty}`, Number(p.setup)]
  ];
  return `<div class="detail-grid"><div class="detail-block"><h3>${t('costBuild')}</h3><div class="cost-formula">
    ${items.map(([label, value]) => `<div class="cost-item"><span>${esc(label)}</span><span>${fixed(value, 4)}</span></div>`).join('')}
    <div class="cost-total"><span>${t('unitCostLabel')}</span><span>${fixed(p.cost, 4)}</span></div>
    <div class="cost-item"><span>${t('marginDiscount')} + ${p.discount}% ${t('volumeDiscount')}</span><span>${t('net')} ${fixed(p.net)}</span></div>
    </div><div class="rule-chips">${p.rules.map((rule) => `<span>${esc(rule)}</span>`).join('')}</div></div>
    <div class="detail-block"><h3>${t('sourceEvidence')} / ${line.evidence.length} ${t('records')}</h3>${evidenceTemplate(line)}</div></div>`;
}

function heldDetail(line) {
  return `<div class="detail-grid"><div class="detail-block"><h3>${t('whyHeld')}</h3><div class="hold-reason">${line.holds.map((hold) => esc(translateAction(hold))).join('<br>')}</div><p class="mode-note">${t('noEstimate')}</p></div><div class="detail-block"><h3>${t('sourceEvidence')} / ${line.evidence.length} ${t('records')}</h3>${evidenceTemplate(line)}</div></div>`;
}

const FIELD_NAMES = {
  part: ['Part', '零件号'], material: ['Material', '材料'], qty: ['Quantity', '数量'], tol: ['Tolerance', '公差'],
  mass: ['Mass', '重量'], cycle: ['Cycle time', '加工周期'], finish: ['Finish', '表面处理']
};
const fieldName = (key) => FIELD_NAMES[key]?.[lang === 'zh' ? 1 : 0] || key;

function translateAction(action) {
  if (lang === 'en') return action;
  const exact = {
    'Material requires a custom quote': '该材料需要单独询价',
    'Tolerance requires engineering review': '该公差需要工程复核',
    'Review finish': '复核表面处理要求',
    'Obtain referenced lines 4-5': '获取引用中的第 4–5 行',
    'Approve priced scope and amount': '审批已定价范围与金额',
    'Confirm qty': '确认数量'
  };
  if (exact[action]) return exact[action];
  let match = action.match(/^Confirm (\w+): (.+)$/);
  if (match) return `确认${fieldName(match[1])}：${match[2]}`;
  match = action.match(/^Confirm (\w+)$/);
  if (match) return `确认${fieldName(match[1])}`;
  match = action.match(/^Correct (\w+)$/);
  if (match) return `更正${fieldName(match[1])}`;
  match = action.match(/^Review separate (.+)% request; not applied$/);
  if (match) return `审核另行提出的 ${match[1]}% 折扣请求；尚未应用`;
  if (action.startsWith('Confirm drawing revision:')) return `确认图纸版本：${action.split(': ')[1]}`;
  if (action.startsWith('Delivery needed')) return `确认客户交期要求：${action}`;
  if (action.startsWith('Notes:')) return `工程复核：${action}`;
  return action;
}

function evidenceTemplate(line) {
  return line.evidence.map((row) => {
    const facts = Object.entries(row.facts).map(([key, value]) => `${fieldName(key)}=${value}`).join(' · ');
    return `<div class="evidence-item"><strong>${esc(row.source)}</strong><p>${esc(facts)}</p></div>`;
  }).join('');
}

function issueKey(issue) {
  return JSON.stringify([issue.code, issue.scope, issue.next_action]);
}

function issueTemplate(issue, index) {
  const owners = { Customer: '客户', Engineering: '工程', Procurement: '采购', Estimator: '估价员', 'Sales manager': '销售经理', 'Production planning': '生产计划' };
  const owner = lang === 'zh' ? (owners[issue.owner] || issue.owner) : issue.owner;
  const editable = state.result?.revision === state.result?.revision_count;
  const selected = state.drafts.some(draft => draft.key === issueKey(issue));
  return `<article class="review-card ${issue.owner === 'Customer' ? 'customer' : ''} ${editable ? 'editable' : ''} ${selected ? 'selected' : ''}" ${editable ? `role="button" tabindex="0" aria-pressed="${selected}" data-issue-index="${index}"` : ''}><header><code>${esc(issue.code)}</code><span class="pending">● ${t('pending')}</span></header><p>${esc(translateAction(issue.next_action))}</p><footer><span>${lang === 'zh' ? '负责人' : 'OWNER'} / ${esc(owner)} · ${esc(issue.scope)}</span><span class="issue-action">${t(selected ? 'selectedForBatch' : editable ? 'addEvidence' : 'readOnly')}${editable && !selected ? ' →' : ''}</span></footer></article>`;
}

function completedTemplate(issue) {
  return `<article class="review-card completed"><header><code>${esc(issue.code)}</code><span class="completed-badge">${t('completedItems')} · R${esc(issue.resolved_revision)}</span></header><p>${esc(translateAction(issue.next_action))}</p><footer><span>${esc(issue.scope)}</span><span>${t('completedIn')} R${esc(issue.resolved_revision)}</span></footer></article>`;
}

function emptyTemplate(title, copy) {
  return `<div class="trace-empty"><div><strong>${esc(title)}</strong><p>${esc(copy)}</p></div></div>`;
}

function renderTrace(usage, mode) {
  if (!usage.length) {
    $('#trace-list').innerHTML = emptyTemplate(t('zeroInference'), t(mode === 'offline' ? 'offlineTrace' : 'noModelNeeded'));
    return;
  }
  $('#trace-list').innerHTML = usage.map((call) => {
    const tokens = call.tokens || {};
    const input = tokens.input_tokens ?? tokens.inputTokens ?? '—';
    const output = tokens.output_tokens ?? tokens.outputTokens ?? '—';
    return `<article class="trace-card"><header><strong>${esc(call.provider || mode)} / ${esc(call.model)}</strong><span class="trace-success">● ${t(call.success === false ? 'blocked' : 'realResponse')}</span></header><div class="trace-grid">
      <div><span>${t('requestId')}</span><code title="${esc(call.request_id)}">${esc(call.request_id || '—')}</code></div>
      <div><span>${t('endpoint')}</span><code>${esc(call.endpoint || call.region || '—')}</code></div>
      <div><span>${t('elapsedTrace')}</span><code>${esc(call.elapsed_ms)} ms</code></div>
      <div><span>${t('inputTokens')}</span><code>${esc(input)}</code></div>
      <div><span>${t('outputTokens')}</span><code>${esc(output)}</code></div>
      <div><span>${t('verification')}</span><code>${t('crossChecked')}</code></div>
    </div></article>`;
  }).join('');
}

function base64Blob(base64, type) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return new Blob([bytes], { type });
}

function selectTab(name) {
  $$('[data-tab]').forEach((button) => button.setAttribute('aria-selected', String(button.dataset.tab === name)));
  ['review', 'reply', 'pdf', 'trace'].forEach((tab) => $(`#panel-${tab}`).hidden = tab !== name);
}

async function loadRevision(revision) {
  if (state.busy || !state.result?.session_id) return;
  setBusy(true);
  $('#quote-content').hidden = false;
  $('#loading-state').hidden = true;
  try {
    const response = await fetch(`/api/sessions/${state.result.session_id}/${revision}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Revision unavailable');
    applyResult(data);
  } catch (error) {
    toast(error.message);
  } finally {
    setBusy(false);
  }
}

function showRevisionDetails() {
  const data = state.result;
  if (!data) return;
  $('#revision-dialog-title').textContent = `${data.review.quote} · ${data.review.rfq}`;
  $('#conversation-history').innerHTML = data.history.map((event) => {
    if (event.role === 'user') {
      return `<li class="turn user-turn"><strong>${esc(t(event.kind === 'request' ? 'originalRequest' : 'supplementalEvidence'))}</strong><pre>${esc(event.text)}</pre></li>`;
    }
    const summary = lang === 'zh'
      ? `分析完成：${event.pending ? `${event.pending} 项仍需处理` : '没有遗留审核项'}${event.completed ? `；${event.completed} 项已完成` : ''}${event.subtotal ? `；小计 MYR ${fixed(event.subtotal)}` : ''}`
      : `Analysis complete: ${event.pending ? `${event.pending} review items remain` : 'no review items remain'}${event.completed ? `; ${event.completed} completed` : ''}${event.subtotal ? `; subtotal MYR ${fixed(event.subtotal)}` : ''}`;
    return `<li class="turn agent-turn"><strong>Agent · R${event.revision}</strong><p>${esc(summary)}</p></li>`;
  }).join('');
  $('#revision-dialog').showModal();
}

function supplementSeed(issue) {
  const line = state.result.review.lines.find(item => item.part === issue.scope);
  if (!line) return '';
  const match = issue.code === 'SPEC_CONFLICT'
    ? issue.next_action.match(/^Confirm (\w+):/)
    : issue.code.match(/^MISSING_(.+)/);
  const field = match?.[1]?.toLowerCase();
  if (!field) return `${line.part}\n`;
  const candidates = line.evidence.filter(row => row.facts[field] != null);
  const value = issue.code === 'SPEC_CONFLICT' && candidates.length ? candidates.at(-1).facts[field] : '';
  return `${line.part}\n${field}: ${value}`;
}

function renderSupplementEditor() {
  const visible = state.result?.revision === state.result?.revision_count && state.drafts.length;
  $('#supplement-editor').hidden = !visible;
  if (!visible) return;
  $('#supplement-title').textContent = `${t('batchEvidence')} (${state.drafts.length})`;
  $('#supplement-fields').innerHTML = state.drafts.map((draft, index) => `
    <div class="supplement-field">
      <div class="supplement-field-heading"><strong>${esc(draft.issue.code)} · ${esc(draft.issue.scope)}</strong><button type="button" class="draft-remove" data-remove-draft="${index}">${t('remove')}</button></div>
      <textarea rows="3" data-draft-text="${index}" aria-label="${esc(draft.issue.code)} · ${esc(draft.issue.scope)}">${esc(draft.text)}</textarea>
    </div>`).join('');
}

function openSupplement(index) {
  if (state.busy || state.result.revision !== state.result.revision_count) return;
  const issue = state.result.review.issues[index];
  if (!issue) return;
  const key = issueKey(issue);
  const existing = state.drafts.findIndex(draft => draft.key === key);
  if (existing < 0) state.drafts.push({key, issue, text: supplementSeed(issue)});
  $('#supplement-error').textContent = '';
  render();
  selectTab('review');
  const target = $(`[data-draft-text="${existing < 0 ? state.drafts.length - 1 : existing}"]`);
  target?.focus();
  $('#supplement-editor').scrollIntoView({block:'nearest'});
}

function removeDraft(index) {
  if (state.busy || !state.drafts[index]) return;
  state.drafts.splice(index, 1);
  $('#supplement-error').textContent = '';
  render();
}

async function submitSupplement() {
  const supplements = state.drafts.map(draft => draft.text.trim());
  if (!supplements.length || supplements.some(text => !text)) {
    $('#supplement-error').textContent = t('editorHelp');
    return;
  }
  if (state.busy || !state.result?.session_id || state.result.revision !== state.result.revision_count) return;
  setBusy(true);
  $('#quote-content').hidden = false;
  $('#loading-state').hidden = true;
  $('#supplement-submit').disabled = true;
  $('#supplement-error').textContent = '';
  try {
    const response = await fetch('/api/quote', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        mode: state.result.review.mode.toLowerCase(),
        session_id: state.result.session_id,
        supplements
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    applyResult(data);
    toast(copy(
      `R${data.revision} updated · ${data.completed_issues.length} completed · ${data.review.issues.length} pending`,
      `R${data.revision} 已更新 · ${data.completed_issues.length} 项已完成 · ${data.review.issues.length} 项待处理`
    ));
    $('#review-list').scrollIntoView({block:'nearest'});
  } catch (error) {
    $('#supplement-error').textContent = error.message;
  } finally {
    setBusy(false);
    $('#supplement-submit').disabled = false;
  }
}

$('#revision-prev').addEventListener('click', () => loadRevision(state.result.revision - 1));
$('#revision-next').addEventListener('click', () => loadRevision(state.result.revision + 1));
$('#revision-details').addEventListener('click', showRevisionDetails);
$('#revision-close').addEventListener('click', () => $('#revision-dialog').close());
$('#supplement-cancel').addEventListener('click', () => {
  if (state.busy) return;
  state.drafts = [];
  $('#supplement-error').textContent = '';
  render();
});
$('#supplement-submit').addEventListener('click', submitSupplement);
$('#supplement-fields').addEventListener('input', (event) => {
  const input = event.target.closest('[data-draft-text]');
  if (input) state.drafts[Number(input.dataset.draftText)].text = input.value;
});
$('#supplement-fields').addEventListener('click', (event) => {
  const button = event.target.closest('[data-remove-draft]');
  if (button) removeDraft(Number(button.dataset.removeDraft));
});
$('#review-all').addEventListener('click', () => {
  state.reviewScope = 'ALL';
  renderReviewQueue();
});
$('#panel-review').addEventListener('click', (event) => {
  const card = event.target.closest('[data-issue-index]');
  if (card) openSupplement(Number(card.dataset.issueIndex));
});
$('#panel-review').addEventListener('keydown', (event) => {
  const card = event.target.closest('[data-issue-index]');
  if (card && (event.key === 'Enter' || event.key === ' ')) {
    event.preventDefault();
    openSupplement(Number(card.dataset.issueIndex));
  }
});

$('#run-button').addEventListener('click', runQuote);
$('#error-dismiss').addEventListener('click', () => {
  $('#error-state').hidden = true;
  if (!state.result) $('#start').hidden = false;
});
$('#line-rows').addEventListener('click', (event) => {
  const button = event.target.closest('.line-row');
  if (!button) return;
  const line = state.result.review.lines.find(l => l.part === button.dataset.line);
  if (!line) return;
  inspect(line);
  state.reviewScope = line.part;
  renderReviewQueue();
  selectTab('review');
  if (matchMedia('(max-width: 60rem)').matches) $('#inspector').scrollIntoView({block:'nearest'});
});

function quantities(line) {
  const confirmed = line.evidence.filter(row => row.supplement && row.facts.qty != null);
  return confirmed.length ? confirmed.slice(-1) : line.evidence.filter(row => row.facts.qty != null);
}

function quantityLabel(line) {
  const values = [...new Set(quantities(line).map(row => Number(row.facts.qty)))];
  return values.length > 1 ? values.sort((a,b) => a-b).map(integer).join(' / ') :
    line.facts.qty != null ? integer(line.facts.qty) : t('tbc');
}

function inspect(line) {
  if (!line) { $('#inspector').replaceChildren(); return; }
  state.part = line.part;
  $$('.line-row').forEach(el => el.setAttribute('aria-pressed', String(el.dataset.line === line.part)));
  const conflict = new Set(quantities(line).map(row => Number(row.facts.qty))).size > 1;
  const title = conflict ? (lang === 'zh' ? '数量冲突' : 'Quantity conflict') : line.price ? t('priced') : line.holds.length ? t('onHold') : copy('Checked','已核对');
  const comparison = conflict ? quantities(line).map(row => `<div class="source-qty"><span>${esc(row.source)}</span><b>${integer(row.facts.qty)}</b></div>`).join('') : '';
  const detail = line.price ? pricedDetail(line) : heldDetail(line);
  $('#inspector').innerHTML = `<div class="inspector-heading"><strong>${esc(line.part)}</strong><span class="row-state ${line.holds.length ? 'hold' : ''}">${title}</span></div>${comparison}${detail}`;
  if (!line.holds.length && !line.price) $('#inspector .detail-block:first-child').remove();
  const evidence = $('#inspector .detail-block:last-child');
  const details = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = evidence.querySelector('h3').textContent;
  evidence.querySelector('h3').remove();
  evidence.replaceWith(details);
  details.append(summary,evidence);
}

state.files = [];
const copy = (en, zh) => lang === 'zh' ? zh : en;

function showInputs() {
  const remote = selected('mode') !== 'offline';
  const labels = {
    'h1': ['CNC Quotation Agent','CNC 报价助手'],
    '#guide': ['Paste a request, attach specifications, or edit an example. No email is sent.', '输入需求、粘贴询价邮件或添加附件。也可以载入示例并修改。系统不会发送邮件。'],
    '#choose-title': ['Submit an RFQ','提交询价'], '#message-label':['Request or email','需求或邮件正文'],
    '#attachment-label':['Attachments','附件'], '#example-label':['Load an editable example','载入可编辑示例'],
    '#review-label':['Review only · skip pricing','仅检查，不报价'], '#reset':['Reset','清空'],
    '#activity-title':['What I checked','助手完成了什么'], '#action-title':['Next steps','下一步'],
    '#start-title':['What would you like to check?','你想核对什么？'],
    '#start-note':['Submit a part specification, or load C to investigate conflicting quantities.','提供零件规格，或载入示例 C 检查数量冲突。'],
    '#mode-note':remote ? ['Text and email content may be sent to the selected provider. Only submit authorized data.','文字和邮件内容可能发送给所选模型服务，请仅提交已获授权的数据。'] : ['Local rules only. Use explicit part IDs and units. Up to 6 files, 8 MiB total.','本地规则解析，请明确零件号和单位。最多 6 份文件，共 8 MiB。']
  };
  for (const [selector,values] of Object.entries(labels)) $(selector).textContent = copy(...values);
  $('#message').placeholder='Please quote 600 pcs BRK-200, AL6061, 0.40 kg, 6 min, ±0.10 mm, anodised.';
  $('#mode-note').classList.toggle('remote',remote);
  $('#files').replaceChildren(...state.files.map((file,i)=>{
    const btn=document.createElement('button');btn.type='button';btn.textContent=file.name+' ×';
    btn.onclick=()=>{ state.files.splice(i,1);markDirty();showInputs(); };return btn;
  }));
}

function readUpload(file) {
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve({name:file.name,data:reader.result.split(',')[1]});
    reader.onerror=()=>reject(new Error('Cannot read file'));
    reader.readAsDataURL(file);
  });
}
async function editFiles(load) {
  markDirty();setBusy(true);
  try {await load();} catch(error) {toast(error.message);}
  finally {$('#attachments').value='';showInputs();setBusy(false);}
}
$('#attachments').onchange=()=>editFiles(async()=>{
  const list=[...$('#attachments').files];
  const uploads=await Promise.all(list.map(readUpload));
  const merged=new Map([...state.files,...uploads].map(file=>[file.name,file]));
  if(merged.size>6 || [...merged.values()].reduce((n,f)=>n+f.data.length*.75,0)>8388608) throw Error('Max 6 files / 8 MiB');
  state.files=[...merged.values()];
});
$$('[data-example]').forEach(btn=>btn.onclick=()=>editFiles(async()=>{
  const response=await fetch('/api/examples/'+btn.dataset.example);
  if(!response.ok) throw Error('Example unavailable');
  const sample=await response.json();state.files=sample.files;$('#message').value=sample.message;
}));
$('#reset').onclick=()=>{state.files=[];$('#message').value='';$('#review-only').checked=false;clearRun();setBusy(false);};
$('#message').oninput=markDirty;
$('#review-only').onchange=()=>{markDirty();setBusy(false);};
function markDirty() {
  state.dirty = true;
  $('#error-state').hidden = true;
  if (!state.result) $('#start').hidden = false;
}
function clearRun() {
  state.result = null;
  state.part = null;
  state.reviewScope = 'ALL';
  if (state.pdfUrl) URL.revokeObjectURL(state.pdfUrl);
  state.pdfUrl = null;
  $('#pdf-preview').removeAttribute('src');
  $('#quote-content').hidden = true;
  $('#error-state').hidden = true;
  state.drafts = [];
  $('#supplement-editor').hidden = true;
  $('#supplement-error').textContent = '';
  $('#completed-items').hidden = true;
  if ($('#revision-dialog').open) $('#revision-dialog').close();
  $('#start').hidden = false;
  showInputs();
}

function renderSummary(report, priced, held) {
  const count = report.manifest.length;
  $('#manifest').replaceChildren(...report.manifest.map(doc=>{const li=document.createElement('li');li.textContent=`${doc.name} · ${doc.kind} · ${doc.status}`;return li;}));
  const n = report.lines.length;
  const steps = [copy(`Checked ${count} document${count === 1 ? '' : 's'} · ${n} unique part${n === 1 ? '' : 's'}`, `核对 ${count} 份资料，识别 ${n} 个零件`),
    priced ? copy(`Priced ${priced} by rule · ${held} on hold`, `按规则定价 ${priced} 项，暂缓 ${held} 项`) : copy('Skipped pricing: no eligible lines','没有符合条件的零件，已跳过定价'),
    copy('Prepared the review list, reply and PDF', '已生成复核清单、邮件草稿和 PDF')];
  if(report.intent==='REVIEW_RFQ') steps.splice(1,2,copy('Review only: no pricing, PDF or email.', '仅检查，未定价、生成 PDF 或邮件。'));
  $('#activity').innerHTML = steps.map(step => `<li>${step}</li>`).join('');
  const priority = report.issues.find(i => i.code === 'SPEC_CONFLICT') || report.issues.find(i => i.effect === 'BLOCK_PRICING') || report.issues[0];
  const owners = {Customer:'客户', Engineering:'工程', Procurement:'采购', Estimator:'估价员', 'Sales manager':'销售经理','Production planning':'生产计划'};
  const roles = [...new Set(report.issues.map(i => copy(i.owner,owners[i.owner] || i.owner)))];
  $('#actions').innerHTML = priority ? `<button class="next-action" type="button"><strong>${esc(priority.scope)} · ${esc(translateAction(priority.next_action))}</strong><span>${priority.scope === 'RFQ' ? t('tabReview') : t('sourceEvidence')} →</span></button>
    <button class="review-link" type="button">${esc(roles.join(' · '))}　/　${t('tabReview')} (${report.issues.length}) →</button>` : esc(t('noExceptions'));
  $('#actions').onclick = event => {
    const line = report.lines.find(item => item.part === priority?.scope);
    if (line && event.target.closest('.next-action')) {
      inspect(line);
      $('#inspector').scrollIntoView({block:'center'});
    } else if (event.target.closest('button')) {
      selectTab('review');
      $('#tab-review').focus();
      $('#tab-review').scrollIntoView({block:'start'});
    }
  };
}
$$('input[name="mode"]').forEach(input => input.addEventListener('change',()=>{markDirty();showInputs();}));
$$('[data-tab]').forEach(button=>button.addEventListener('click',()=>selectTab(button.dataset.tab)));
$('#language-toggle').addEventListener('click', () => {
  const activeTab = $('[data-tab][aria-selected="true"]')?.dataset.tab || 'review';
  lang = lang === 'en' ? 'zh' : 'en';
  localStorage.setItem('tolerance-language', lang);
  applyLanguage();
  if (state.result) selectTab(activeTab);
});
$('#copy-reply').addEventListener('click', async () => {
  if (!state.result) return;
  try { await navigator.clipboard.writeText(state.result.reply); toast(t('copied')); }
  catch { toast(t('copyManual')); }
});
$('#download-pdf').addEventListener('click', () => {
  if (!state.result) return;
  const link = document.createElement('a');
  link.href = state.pdfUrl;
  link.download = `${state.result.review.quote}.pdf`;
  link.click();
});

applyLanguage();
