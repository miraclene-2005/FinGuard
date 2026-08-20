/**
 * FinGuard — Unified Multi-Agent Fraud Defense Web Application
 * Consolidated from: FinGuard (main), Agent 1 (Sentinel Ledger), Agent 2, code_craze
 * Features: Chart.js visuals, live typing analysis, Safety Guide, Agent Studio live test, 
 *           merged investment patterns from Agent 1, full offline fallback
 */

'use strict';

/* ==========================================================================
   GLOBAL STATE
   ========================================================================== */

let activeModality = 'message';
let activeView = 'console';
let activeChannel = 'message';   // sub-channel within msg modality (from Agent 1)
let isRecording = false;
let mediaRecorder = null;
let audioChunks = [];
let presetsCache = {};
let currentScanResult = null;
let scanHistory = JSON.parse(localStorage.getItem('finguard_scan_history') || '[]');

let radarChartInstance = null;
let trendChartInstance = null;
let doughnutChartInstance = null;

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);
const RING_CIRC = 94.25; // 2 * PI * 15 (radius)

/* ==========================================================================
   BOOT
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  initNavTabs();
  initModalityTabs();
  initChannelTabs();
  initPresets();
  initAudioRecorder();
  initRecentTxBuilder();
  initActionButtons();
  initLiveTypingAnalysis();
  initSampleButton();
  initVoiceAlert();
  initWhatIfSim();
  initReportGen();
  initChatbot();
  renderHistory();
  updateStatBadge();
  initCharts();
  updateDashboard();
});

/* ==========================================================================
   NAVIGATION & TABS
   ========================================================================== */

function initNavTabs() {
  $$('.nav-tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      $$('.nav-tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const viewId = btn.dataset.view;
      activeView = viewId;
      $$('.view-section').forEach(sec => sec.classList.remove('active-view'));
      const target = $(`#view-${viewId}`);
      if (target) target.classList.add('active-view');
      if (viewId === 'history') renderHistory();
      if (viewId === 'dashboard') updateDashboard();
    });
  });
}

function initModalityTabs() {
  $$('.modality-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      $$('.modality-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const modality = btn.dataset.modality;
      activeModality = modality;
      $$('.modality-input-block').forEach(block => {
        if (modality === 'multivector') {
          block.style.display = 'block';
        } else {
          block.style.display = block.dataset.for === modality ? 'block' : 'none';
        }
      });
      const sourceSub = $('#pipeline-source-sub');
      if (sourceSub) {
        if (modality === 'message') sourceSub.textContent = '1. Msg / Investment';
        else if (modality === 'call_audio') sourceSub.textContent = '2. Call Text / Audio';
        else if (modality === 'transaction') sourceSub.textContent = '3. Transaction Data';
        else sourceSub.textContent = 'Multi-Vector Combined';
      }
    });
  });
}

function initChannelTabs() {
  $$('.channel-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      $$('.channel-tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeChannel = btn.dataset.channel;
      // Update textarea placeholder
      const ta = $('#input-message');
      const placeholders = {
        message: 'Paste the suspicious SMS, WhatsApp message, or Telegram pitch here...',
        email: 'Paste the email subject and body content here...',
        website: 'Paste the website URL and any suspicious page text here...',
        app: 'Paste app name, permissions list, or support conversation text here...'
      };
      if (ta) ta.placeholder = placeholders[activeChannel] || ta.placeholder;
    });
  });
}

/* ==========================================================================
   SAMPLE / PRESET SCENARIOS LOADER
   ========================================================================== */

function initSampleButton() {
  const sampleBtn = $('#sampleBtn');
  if (!sampleBtn) return;
  sampleBtn.addEventListener('click', () => {
    const samplesByChannel = {
      message: 'Congratulations! You have been selected for our risk-free crypto investment. Guaranteed 300% profit in 24 hours. Act now and message our manager on WhatsApp. A small withdrawal fee is required to release your earnings.',
      email: 'Subject: Exclusive opportunity\n\nDear investor, your account has been selected for guaranteed returns. This confidential offer expires today. Click here to verify your account and pay the withdrawal tax before funds can be released.',
      website: 'https://global-wealth-vip.xyz\n\n100% guaranteed profit. Connect wallet to claim your bonus. Countdown ends tonight. Withdrawal requires a small unlock fee.',
      app: 'App name: Fast Wealth Pro\n\nThe support agent requested my recovery phrase and asked me to install AnyDesk so they could help unlock a withdrawal. The app promises daily profit.'
    };
    const ta = $('#input-message');
    if (ta) {
      ta.value = samplesByChannel[activeChannel] || samplesByChannel.message;
      updateCharCounts();
      runLiveAnalysis();
    }
  });
}

async function initPresets() {
  const presetSelect = $('#preset-scenario-select');
  if (!presetSelect) return;
  try {
    const res = await fetch('/api/presets');
    if (res.ok) presetsCache = await res.json();
    else presetsCache = getFallbackPresets();
  } catch (e) {
    presetsCache = getFallbackPresets();
  }

  presetSelect.addEventListener('change', (e) => {
    const key = e.target.value;
    if (!key || !presetsCache[key]) return;
    const payload = presetsCache[key].payload;
    if ($('#input-message')) $('#input-message').value = payload.message || '';
    if ($('#input-call-text')) $('#input-call-text').value = payload.call_text || '';
    if (payload.transaction) {
      if ($('#input-tx-amount')) $('#input-tx-amount').value = payload.transaction.amount || '';
      if ($('#input-tx-merchant')) $('#input-tx-merchant').value = payload.transaction.merchant || '';
      if ($('#input-tx-category')) $('#input-tx-category').value = payload.transaction.category || 'general';
    } else {
      if ($('#input-tx-amount')) $('#input-tx-amount').value = '';
      if ($('#input-tx-merchant')) $('#input-tx-merchant').value = '';
    }
    renderRecentTxList(payload.recent_transactions || []);
    if (payload.message && payload.call_text && payload.transaction) {
      setModalityActive('multivector');
    } else if (payload.call_text) {
      setModalityActive('call_audio');
    } else if (payload.transaction && !payload.message) {
      setModalityActive('transaction');
    } else {
      setModalityActive('message');
    }
    updateCharCounts();
    runLiveAnalysis();
  });
}

function setModalityActive(modality) {
  const btn = $(`[data-modality="${modality}"]`);
  if (btn) btn.click();
}

function updateCharCounts() {
  const msgInput = $('#input-message');
  const callInput = $('#input-call-text');
  if (msgInput && $('#msg-char-count')) $('#msg-char-count').textContent = `${msgInput.value.length} chars`;
  if (callInput && $('#call-char-count')) $('#call-char-count').textContent = `${callInput.value.length} chars`;
}

/* ==========================================================================
   LIVE TYPING ANALYSIS (real-time risk preview as user types)
   ========================================================================== */

function initLiveTypingAnalysis() {
  const inputs = ['#input-message', '#input-call-text', '#input-tx-amount'];
  inputs.forEach(sel => {
    const el = $(sel);
    if (el) {
      el.addEventListener('input', () => {
        updateCharCounts();
        runLiveAnalysis();
      });
    }
  });
}

function runLiveAnalysis() {
  const text = [
    ($('#input-message') ? $('#input-message').value : ''),
    ($('#input-call-text') ? $('#input-call-text').value : '')
  ].join(' ').toLowerCase();

  if (!text.trim()) {
    updateLivePreview(0);
    return;
  }

  // Quick lightweight pattern scan for live preview
  let liveScore = 0;
  const urgencyPats = /urgent|immediately|act now|today only|last chance|expires|blocked|suspended/;
  const otpPats = /otp|pin|cvv|password|verification code|seed phrase|recovery phrase/;
  const authorityPats = /sebi|rbi|cbi|police|bank officer|cyber cell|government/;
  const greedPats = /guaranteed|100% profit|risk.free|double your|no risk|high return/;
  const fearPats = /arrest|legal action|court notice|blocked|penalty|frozen/;
  const cryptoPats = /crypto|bitcoin|usdt|wallet address|withdraw fee|processing fee/;

  if (urgencyPats.test(text)) liveScore += 18;
  if (otpPats.test(text)) liveScore += 25;
  if (authorityPats.test(text)) liveScore += 20;
  if (greedPats.test(text)) liveScore += 22;
  if (fearPats.test(text)) liveScore += 20;
  if (cryptoPats.test(text)) liveScore += 15;

  const txAmount = $('#input-tx-amount') ? Number($('#input-tx-amount').value) : 0;
  if (txAmount >= 50000) liveScore += 20;

  updateLivePreview(Math.min(100, liveScore));
}

function updateLivePreview(score) {
  const fill = $('#live-preview-fill');
  const scoreEl = $('#live-preview-score');
  if (!fill || !scoreEl) return;
  fill.style.width = `${score}%`;
  fill.className = `live-preview-fill${score > 45 ? ' fill-danger' : ''}`;
  if (score === 0) {
    scoreEl.textContent = '—';
  } else {
    const level = score >= 70 ? '🔴 HIGH' : score >= 35 ? '🟡 MEDIUM' : '🟢 LOW';
    scoreEl.textContent = `${score} — ${level}`;
  }
}

/* ==========================================================================
   AUDIO RECORDING & TRANSCRIPTION SIMULATOR
   ========================================================================== */

function initAudioRecorder() {
  const recordBtn = $('#record-audio-btn');
  const simulateAudioBtn = $('#simulate-audio-btn');
  const waveform = $('#audio-waveform');
  let recognition = null;

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (recordBtn) {
    recordBtn.addEventListener('click', async () => {
      if (!isRecording) {
        isRecording = true;
        recordBtn.classList.add('recording');
        recordBtn.innerHTML = '<span>⏹️</span> Listening... (Click to Stop)';
        startWaveformAnimation(waveform);

        if (SpeechRecognition) {
          try {
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-US';

            recognition.onresult = (event) => {
              let transcript = '';
              for (let i = event.resultIndex; i < event.results.length; ++i) {
                transcript += event.results[i][0].transcript;
              }
              const callInput = $('#input-call-text');
              if (callInput && transcript.trim()) {
                callInput.value = `[Live Voice Transcript]: "${transcript.trim()}"`;
                updateCharCounts();
                runLiveAnalysis();
              }
            };

            recognition.onerror = (err) => {
              console.warn('Speech recognition error/fallback:', err);
            };

            recognition.start();
          } catch (e) {
            console.warn('Speech recognition start failed, using audio recorder fallback');
          }
        } else {
          try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];
            mediaRecorder.ondataavailable = (event) => audioChunks.push(event.data);
            mediaRecorder.onstop = () => simulateAudioTranscription();
            mediaRecorder.start();
          } catch (err) {
            simulateAudioTranscription();
          }
        }
      } else {
        isRecording = false;
        recordBtn.classList.remove('recording');
        recordBtn.innerHTML = '<span>🎙️</span> Record Voice Call';
        stopWaveformAnimation(waveform);
        if (recognition) {
          try { recognition.stop(); } catch (e) {}
        }
        if (mediaRecorder && mediaRecorder.state !== 'inactive') {
          try { mediaRecorder.stop(); } catch (e) {}
        }
      }
    });
  }

  if (simulateAudioBtn) {
    simulateAudioBtn.addEventListener('click', () => {
      startWaveformAnimation(waveform);
      setTimeout(() => {
        simulateAudioTranscription();
        stopWaveformAnimation(waveform);
      }, 1200);
    });
  }

  const callInput = $('#input-call-text');
  if (callInput) callInput.addEventListener('input', updateCharCounts);
  const msgInput = $('#input-message');
  if (msgInput) msgInput.addEventListener('input', updateCharCounts);
}

let waveInterval = null;
function startWaveformAnimation(waveformEl) {
  if (!waveformEl) return;
  const bars = waveformEl.querySelectorAll('.wave-bar');
  waveInterval = setInterval(() => {
    bars.forEach(bar => {
      bar.style.height = `${Math.floor(Math.random() * 26) + 6}px`;
    });
  }, 100);
}

function stopWaveformAnimation(waveformEl) {
  if (waveInterval) clearInterval(waveInterval);
  if (!waveformEl) return;
  waveformEl.querySelectorAll('.wave-bar').forEach(bar => bar.style.height = '8px');
}

function simulateAudioTranscription() {
  const callInput = $('#input-call-text');
  if (!callInput) return;
  if (!callInput.value.trim()) {
    callInput.value = "Caller: 'Senior Officer from Mumbai Cyber Cell. A digital arrest warrant is in effect for account 9912. Transfer verification deposit of ₹75,000 rupees within 15 minutes or your account will be frozen.'";
    updateCharCounts();
    runLiveAnalysis();
  }
}

/* ==========================================================================
   RECENT TRANSACTIONS TABLE BUILDER
   ========================================================================== */

let recentTxData = [];

function initRecentTxBuilder() {
  const addBtn = $('#add-tx-row-btn');
  if (!addBtn) return;
  addBtn.addEventListener('click', () => {
    const amount = prompt('Enter transaction amount (₹):', '25000');
    if (!amount || isNaN(Number(amount))) return;
    const merchant = prompt('Enter merchant/beneficiary name:', 'P2P Transfer') || 'Merchant';
    const category = prompt('Enter category (crypto / general / investment / p2p):', 'crypto') || 'general';
    recentTxData.push({
      amount: Number(amount),
      merchant,
      category,
      timestamp: new Date().toISOString()
    });
    renderRecentTxTable();
    runLiveAnalysis();
  });
}

function renderRecentTxList(txList) {
  recentTxData = [...txList];
  renderRecentTxTable();
}

function renderRecentTxTable() {
  const tbody = $('#recent-tx-tbody');
  if (!tbody) return;
  if (recentTxData.length === 0) {
    tbody.innerHTML = `<tr><td colspan="4" style="text-align:center; color:var(--text-dim); padding:12px;">No historical transactions in window.</td></tr>`;
    return;
  }
  tbody.innerHTML = recentTxData.map((tx, idx) => `
    <tr>
      <td><strong>₹${Number(tx.amount || 0).toLocaleString()}</strong></td>
      <td>${escapeHtml(tx.merchant || 'Unknown')}</td>
      <td><span class="pill pill-cyan" style="font-size:0.68rem; padding:2px 8px;">${escapeHtml(tx.category || 'general')}</span></td>
      <td><button onclick="removeRecentTx(${idx})" style="background:transparent; border:none; color:var(--rose-400); cursor:pointer; font-size:0.8rem;">✕</button></td>
    </tr>
  `).join('');
}

window.removeRecentTx = function(idx) {
  recentTxData.splice(idx, 1);
  renderRecentTxTable();
};

/* ==========================================================================
   PIPELINE ASSESSMENT & ANIMATED EXECUTION
   ========================================================================== */

function initActionButtons() {
  const assessBtn = $('#btn-run-assessment');
  if (assessBtn) assessBtn.addEventListener('click', runFullAssessment);
  const exportBtn = $('#btn-export-json');
  if (exportBtn) exportBtn.addEventListener('click', exportScanReport);
  const printBtn = $('#btn-print-report');
  if (printBtn) printBtn.addEventListener('click', () => window.print());
  const clearBtn = $('#btn-clear-history');
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      if (confirm('Clear all audit scan history?')) {
        scanHistory = [];
        localStorage.removeItem('finguard_scan_history');
        renderHistory();
        updateStatBadge();
        updateDashboard();
      }
    });
  }
}

async function runFullAssessment() {
  const assessBtn = $('#btn-run-assessment');
  if (assessBtn) {
    assessBtn.disabled = true;
    assessBtn.innerHTML = `<span>⏳</span> Analyzing Multi-Agent Vectors...`;
  }

  const msgVal = $('#input-message') ? $('#input-message').value.trim() : '';
  const callVal = $('#input-call-text') ? $('#input-call-text').value.trim() : '';
  const amountVal = $('#input-tx-amount') ? $('#input-tx-amount').value.trim() : '';
  const merchantVal = $('#input-tx-merchant') ? $('#input-tx-merchant').value.trim() : '';
  const categoryVal = $('#input-tx-category') ? $('#input-tx-category').value : 'general';

  const transactionObj = amountVal ? {
    amount: Number(amountVal),
    merchant: merchantVal || 'Unknown Beneficiary',
    category: categoryVal,
    account_id: 'ACC-USER-DEMO'
  } : null;

  const payload = {
    message: msgVal,
    call_text: callVal,
    transaction: transactionObj,
    recent_transactions: recentTxData
  };

  await animateFlowchartPipeline(payload);

  try {
    const response = await fetch('/api/assess', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    let result;
    if (response.ok) {
      result = await response.json();
    } else {
      result = runLocalHeuristicAssessment(payload);
    }
    renderAssessmentResults(result);
    saveToHistory(payload, result);
  } catch (err) {
    const fallbackResult = runLocalHeuristicAssessment(payload);
    renderAssessmentResults(fallbackResult);
    saveToHistory(payload, fallbackResult);
  } finally {
    if (assessBtn) {
      assessBtn.disabled = false;
      assessBtn.innerHTML = `<span>🛡️</span> Run FinGuard Defense Scan`;
    }
    updateDashboard();
  }
}

/* ==========================================================================
   ANIMATED FLOWCHART STEPPER
   ========================================================================== */

async function animateFlowchartPipeline(payload) {
  const nodeUser = $('#node-user');
  const nodeInputProc = $('#node-input-proc');
  const nodeAgent1 = $('#mini-agent-1');
  const nodeAgent2 = $('#mini-agent-2');
  const nodeAgent3 = $('#mini-agent-3');
  const nodeScore = $('#node-score-findings');
  const nodeOrchestrator = $('#node-orchestrator');
  const nodeFinal = $('#node-final-output'); // now exists in HTML

  const arrows = $$('.pipeline-arrow');

  $$('.pipeline-node').forEach(n => n.classList.remove('active-stage', 'completed-stage'));
  $$('.agent-mini-card').forEach(n => n.classList.remove('active-stage', 'completed-stage'));
  arrows.forEach(a => a.classList.remove('active-flow'));

  if (nodeUser) nodeUser.classList.add('active-stage');
  await sleep(150);
  if (arrows[0]) arrows[0].classList.add('active-flow');

  if (nodeUser) { nodeUser.classList.remove('active-stage'); nodeUser.classList.add('completed-stage'); }
  if (nodeInputProc) nodeInputProc.classList.add('active-stage');
  await sleep(250);
  if (arrows[1]) arrows[1].classList.add('active-flow');

  if (nodeInputProc) { nodeInputProc.classList.remove('active-stage'); nodeInputProc.classList.add('completed-stage'); }
  const hasText = payload.message || payload.call_text;
  if (hasText && nodeAgent1) nodeAgent1.classList.add('active-stage');
  if (hasText && nodeAgent2) nodeAgent2.classList.add('active-stage');
  if ((payload.transaction || payload.recent_transactions?.length) && nodeAgent3) nodeAgent3.classList.add('active-stage');
  if (!hasText && !payload.transaction) {
    [nodeAgent1, nodeAgent2, nodeAgent3].forEach(n => { if (n) n.classList.add('active-stage'); });
  }
  await sleep(400);
  if (arrows[2]) arrows[2].classList.add('active-flow');

  $$('.agent-mini-card').forEach(n => { n.classList.remove('active-stage'); n.classList.add('completed-stage'); });
  if (nodeScore) nodeScore.classList.add('active-stage');
  await sleep(250);
  if (arrows[3]) arrows[3].classList.add('active-flow');

  if (nodeScore) { nodeScore.classList.remove('active-stage'); nodeScore.classList.add('completed-stage'); }
  if (nodeOrchestrator) nodeOrchestrator.classList.add('active-stage');
  await sleep(300);
  if (arrows[4]) arrows[4].classList.add('active-flow');

  if (nodeOrchestrator) { nodeOrchestrator.classList.remove('active-stage'); nodeOrchestrator.classList.add('completed-stage'); }
  if (nodeFinal) { nodeFinal.classList.add('active-stage'); }
  await sleep(200);
  if (nodeFinal) { nodeFinal.classList.remove('active-stage'); nodeFinal.classList.add('completed-stage'); }
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/* ==========================================================================
   RENDER RESULTS
   ========================================================================== */

function renderAssessmentResults(data) {
  currentScanResult = data;
  const riskLevel = (data.final_risk_level || 'LOW').toUpperCase();
  const finalScore = data.final_score || 0;

  // 1. Hero Risk Banner
  const banner = $('#risk-hero-banner');
  const badge = $('#risk-badge-display');
  const meterFill = $('#risk-meter-fill');
  const scoreNum = $('#risk-score-num');

  if (banner && badge && meterFill && scoreNum) {
    banner.className = `risk-banner risk-${riskLevel.toLowerCase()}`;
    badge.className = `risk-level-badge badge-${riskLevel.toLowerCase()}`;
    const icons = { CRITICAL: '🚨', HIGH: '⚠️', MEDIUM: '🟡', LOW: '🛡️', SAFE: '✅' };
    badge.innerHTML = `<span>${icons[riskLevel] || '🛡️'}</span> ${riskLevel} RISK LEVEL`;
    scoreNum.textContent = finalScore;
    meterFill.className = `risk-meter-fill fill-${riskLevel.toLowerCase()}`;
    meterFill.style.width = `${Math.max(5, finalScore)}%`;
  }

  // 2. Agent Sub-Scores + SVG rings
  const commScore = data.agent_scores?.communication_intelligence ?? 0;
  const manipScore = data.agent_scores?.manipulation_and_intent ?? 0;
  const txScore = data.agent_scores?.transaction_risk ?? 0;

  if ($('#score-agent-1')) $('#score-agent-1').textContent = `${commScore}/100`;
  if ($('#score-agent-2')) $('#score-agent-2').textContent = `${manipScore}/100`;
  if ($('#score-agent-3')) $('#score-agent-3').textContent = `${txScore}/100`;

  animateRing('ring-1', commScore);
  animateRing('ring-2', manipScore);
  animateRing('ring-3', txScore);

  // 3. Radar chart update
  updateRadarChart(commScore, manipScore, txScore);

  // 4. Explanation
  const explanationEl = $('#orchestrator-explanation-text');
  if (explanationEl) explanationEl.textContent = data.explanation || 'Assessment completed.';

  // 5. Findings List
  const findingsList = $('#findings-container');
  if (findingsList) {
    const findings = data.all_findings || [];
    if (findings.length > 0) {
      findingsList.innerHTML = findings.map(f => `
        <li class="finding-item">
          <span>⚠️</span>
          <span>${escapeHtml(f)}</span>
        </li>
      `).join('');
    } else {
      findingsList.innerHTML = `
        <li class="finding-item safe-item">
          <span>✅</span>
          <span>No malicious or anomalous threat markers flagged across specialist agents.</span>
        </li>`;
    }
  }

  // 6. Recommendations
  const recList = $('#recommendations-container');
  if (recList) {
    const recs = data.recommendations || [];
    recList.innerHTML = recs.length > 0
      ? recs.map(r => `<li class="rec-item">${escapeHtml(r)}</li>`).join('')
      : `<li class="rec-item">Maintain standard financial vigilance.</li>`;
  }

  if (window.innerWidth < 900) {
    banner?.scrollIntoView({ behavior: 'smooth' });
  }
}

function animateRing(ringId, score) {
  const ring = $(`#${ringId}`);
  if (!ring) return;
  const filled = (score / 100) * RING_CIRC;
  ring.style.strokeDasharray = `${filled} ${RING_CIRC - filled}`;
}

/* ==========================================================================
   CHART.JS VISUALIZATIONS
   ========================================================================== */

function initCharts() {
  Chart.defaults.color = '#94a3b8';
  Chart.defaults.borderColor = 'rgba(148,163,184,0.1)';
  Chart.defaults.font.family = "'Inter', sans-serif";

  initRadarChart();
  initTrendChart();
  initDoughnutChart();
}

function initRadarChart() {
  const canvas = $('#radarChart');
  if (!canvas) return;
  radarChartInstance = new Chart(canvas, {
    type: 'radar',
    data: {
      labels: ['Comm Intel', 'Manipulation', 'Tx Risk'],
      datasets: [{
        label: 'Agent Scores',
        data: [0, 0, 0],
        backgroundColor: 'rgba(56,189,248,0.15)',
        borderColor: 'rgba(56,189,248,0.7)',
        pointBackgroundColor: ['#34d399', '#fbbf24', '#818cf8'],
        pointBorderColor: '#fff',
        pointRadius: 5,
        borderWidth: 2,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          min: 0, max: 100,
          ticks: { stepSize: 25, color: '#64748b', backdropColor: 'transparent', font: { size: 10 } },
          grid: { color: 'rgba(148,163,184,0.1)' },
          pointLabels: { color: '#94a3b8', font: { size: 11 } }
        }
      },
      plugins: { legend: { display: false } }
    }
  });
}

function updateRadarChart(comm, manip, tx) {
  if (!radarChartInstance) return;
  radarChartInstance.data.datasets[0].data = [comm, manip, tx];
  radarChartInstance.update();
}

function initTrendChart() {
  const canvas = $('#trendChart');
  if (!canvas) return;
  const labels = scanHistory.slice(0, 10).reverse().map(s => s.id || '');
  const scores = scanHistory.slice(0, 10).reverse().map(s => s.final_score || 0);
  trendChartInstance = new Chart(canvas, {
    type: 'line',
    data: {
      labels: labels.length ? labels : ['—'],
      datasets: [{
        label: 'Risk Score',
        data: scores.length ? scores : [0],
        borderColor: 'rgba(56,189,248,0.8)',
        backgroundColor: 'rgba(56,189,248,0.08)',
        tension: 0.4,
        fill: true,
        pointBackgroundColor: scores.map(s => s >= 70 ? '#fb7185' : s >= 45 ? '#fbbf24' : '#34d399'),
        pointRadius: 5,
        borderWidth: 2,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { min: 0, max: 100, grid: { color: 'rgba(148,163,184,0.08)' } },
        x: { grid: { display: false }, ticks: { maxRotation: 30, font: { size: 10 } } }
      },
      plugins: { legend: { display: false } }
    }
  });
}

function initDoughnutChart() {
  const canvas = $('#doughnutChart');
  if (!canvas) return;
  const { critical, high, medium, low } = calcRiskCounts();
  doughnutChartInstance = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: ['Critical', 'High', 'Medium', 'Low/Safe'],
      datasets: [{
        data: [critical, high, medium, low],
        backgroundColor: ['rgba(244,63,94,0.7)', 'rgba(245,158,11,0.7)', 'rgba(251,191,36,0.55)', 'rgba(52,211,153,0.7)'],
        borderColor: ['#f43f5e', '#f59e0b', '#fbbf24', '#34d399'],
        borderWidth: 1.5,
        hoverOffset: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '65%',
      plugins: {
        legend: { display: false }
      }
    }
  });

  // Render custom legend
  updateDoughnutLegend(critical, high, medium, low);
}

function calcRiskCounts() {
  const counts = { critical: 0, high: 0, medium: 0, low: 0 };
  scanHistory.forEach(s => {
    const lv = (s.risk_level || 'LOW').toUpperCase();
    if (lv === 'CRITICAL') counts.critical++;
    else if (lv === 'HIGH') counts.high++;
    else if (lv === 'MEDIUM') counts.medium++;
    else counts.low++;
  });
  return counts;
}

function updateDoughnutLegend(critical, high, medium, low) {
  const legendEl = $('#doughnut-legend');
  if (!legendEl) return;
  const items = [
    { label: 'Critical', count: critical, color: '#f43f5e' },
    { label: 'High', count: high, color: '#f59e0b' },
    { label: 'Medium', count: medium, color: '#fbbf24' },
    { label: 'Low/Safe', count: low, color: '#34d399' }
  ];
  legendEl.innerHTML = items.map(i => `
    <div class="legend-item">
      <div class="legend-dot" style="background:${i.color};"></div>
      ${i.label}: <strong style="color:#fff; margin-left:2px;">${i.count}</strong>
    </div>
  `).join('');
}

async function updateDashboard() {
  let total = scanHistory.length;
  let counts = calcRiskCounts();
  let critical = counts.critical;
  let high = counts.high;
  let medium = counts.medium;
  let low = counts.low;
  let avgScore = total > 0
    ? Math.round(scanHistory.reduce((s, h) => s + (h.final_score || 0), 0) / total)
    : 0;

  try {
    const res = await fetch('/api/stats');
    if (res.ok) {
      const stats = await res.json();
      if (stats.total_scans > 0) {
        total = stats.total_scans;
        const rd = stats.risk_distribution || {};
        critical = rd.CRITICAL || 0;
        high = rd.HIGH || 0;
        medium = rd.MEDIUM || 0;
        low = (rd.LOW || 0) + (rd.SAFE || 0);
        avgScore = stats.average_risk_score || avgScore;
      }
    }
  } catch (e) {
    // Fall back to local scanHistory stats
  }

  animateCounter('stat-total-scans', total);
  animateCounter('stat-critical', critical);
  animateCounter('stat-high', high);
  animateCounter('stat-safe', low);

  const avgEl = $('#stat-avg-score');
  if (avgEl) avgEl.textContent = total > 0 ? `${avgScore}/100` : '—';

  // Update trend chart
  if (trendChartInstance) {
    const labels = scanHistory.slice(0, 10).reverse().map(s => s.id || '');
    const scores = scanHistory.slice(0, 10).reverse().map(s => s.final_score || 0);
    trendChartInstance.data.labels = labels.length ? labels : ['—'];
    trendChartInstance.data.datasets[0].data = scores.length ? scores : [0];
    trendChartInstance.data.datasets[0].pointBackgroundColor = scores.map(s => s >= 70 ? '#fb7185' : s >= 45 ? '#fbbf24' : '#34d399');
    trendChartInstance.update();
  }

  // Update doughnut chart
  if (doughnutChartInstance) {
    doughnutChartInstance.data.datasets[0].data = [critical, high, medium, low];
    doughnutChartInstance.update();
    updateDoughnutLegend(critical, high, medium, low);
  }
}

function animateCounter(id, target) {
  const el = $(`#${id}`);
  if (!el) return;
  const start = parseInt(el.textContent) || 0;
  if (start === target) return;
  const step = target > start ? 1 : -1;
  const steps = Math.abs(target - start);
  let current = start;
  const delay = Math.max(20, Math.min(80, 500 / steps));
  const timer = setInterval(() => {
    current += step;
    el.textContent = current;
    if (current === target) clearInterval(timer);
  }, delay);
}

/* ==========================================================================
   AGENT STUDIO LIVE TESTS
   ========================================================================== */

window.testAgent = async function(agentNum) {
  let payload, text;

  if (agentNum === 1 || agentNum === 2) {
    text = ($(`#agent${agentNum}-test-input`) ? $(`#agent${agentNum}-test-input`).value.trim() : '');
    if (!text) {
      const resultEl = $(`#agent${agentNum}-result`);
      if (resultEl) resultEl.textContent = 'Please enter text to test.';
      return;
    }
    payload = { message: text, call_text: '' };
  } else {
    const amount = Number($('#agent3-amount') ? $('#agent3-amount').value : 0);
    const merchant = $('#agent3-merchant') ? $('#agent3-merchant').value.trim() : '';
    payload = { message: '', call_text: '', transaction: { amount, merchant, category: 'general' }, recent_transactions: [] };
  }

  const resultEl = $(`#agent${agentNum}-result`);
  if (resultEl) resultEl.innerHTML = `<em>Scanning agent rules...</em>`;

  let result;
  try {
    const res = await fetch('/api/assess', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) result = await res.json();
    else result = runLocalHeuristicAssessment(payload);
  } catch (e) {
    result = runLocalHeuristicAssessment(payload);
  }

  const agentScores = result.agent_scores || {};
  const scoreMap = { 1: agentScores.communication_intelligence, 2: agentScores.manipulation_and_intent, 3: agentScores.transaction_risk };
  const score = scoreMap[agentNum] || 0;
  const findings = (result.all_findings || []).slice(0, 3);
  const level = score >= 70 ? '🔴 HIGH RISK' : score >= 35 ? '🟡 MEDIUM' : '🟢 LOW RISK';

  if (resultEl) {
    resultEl.innerHTML = `<strong>${level} — Score: ${score}/100</strong><br>${findings.length > 0 ? findings.map(f => `• ${escapeHtml(f)}`).join('<br>') : '• No threat markers detected.'}`;
  }
};

/* ==========================================================================
   FALLBACK LOCAL HEURISTIC ASSESSMENT
   Merged patterns from: FinGuard backend + Agent 1 (Sentinel Ledger) + Agent 2 detector
   ========================================================================== */

function runLocalHeuristicAssessment(payload) {
  const text = ((payload.message || '') + ' ' + (payload.call_text || '')).toLowerCase();
  const tx = payload.transaction;
  const history = payload.recent_transactions || [];

  let commScore = 0;
  let manipScore = 0;
  let txScore = 0;
  let findings = [];

  // === AGENT 1: COMMUNICATION INTELLIGENCE ===
  // OTP & Credential theft (from FinGuard + Agent 1)
  if (/otp|pin|cvv|password|verification code|seed phrase|recovery phrase|private key/.test(text)) {
    commScore += 35;
    findings.push('Request for OTP, PIN, seed phrase, or sensitive authentication credentials.');
  }
  // Authority impersonation
  if (/sebi|rbi|cbi|police|bank officer|cyber cell|income tax|government officer/.test(text)) {
    commScore += 25;
    findings.push('Regulatory or judicial authority impersonation detected (SEBI/RBI/CBI/Police).');
  }
  // Guaranteed/unrealistic returns (merged from Agent 1 patterns)
  if (/guaranteed|100% profit|risk.free|double your money|high return|daily profit|400% profit|exclusive opportunity/.test(text)) {
    commScore += 30;
    findings.push('Unrealistic guaranteed investment return promises detected.');
  }
  // Advance/withdrawal fees (merged from Agent 1)
  if (/withdrawal fee|processing fee|clearance fee|unlock|tax fee|release fee|pay to withdraw/.test(text)) {
    commScore += 28;
    findings.push('Pay-to-withdraw demand detected — advance fee fraud pattern.');
  }
  // Private chat funnel (Agent 1)
  if (/whatsapp|telegram|dm me|signal app|contact admin|chat privately/.test(text)) {
    commScore += 10;
    findings.push('Suspicious private chat funnel detected (WhatsApp/Telegram redirect).');
  }
  // Phishing URLs
  if (/\.xyz|\.top|\.vip|https?:\/\/[^\s]+\.(xyz|top|vip|club|icu)/.test(text)) {
    commScore += 20;
    findings.push('Low-trust domain or suspicious URL pattern detected.');
  }
  // Remote access (Agent 1)
  if (/anydesk|teamviewer|remote access|screen share|remote desktop/.test(text)) {
    commScore += 30;
    findings.push('Remote device access request detected — critical security risk.');
  }
  // Crypto payment language (Agent 1)
  if (/crypto|bitcoin|usdt|wallet|btc|eth|invest crypto/.test(text)) {
    commScore += 12;
    findings.push('Crypto / irreversible payment language detected.');
  }

  // === AGENT 2: MANIPULATION & INTENT (from Agent 2 detector.py + FinGuard) ===
  if (/arrest|blocked|suspended|legal action|penalty|frozen|court notice|non.bailable/.test(text)) {
    manipScore += 35;
    findings.push('Psychological manipulation: Fear and intimidation coercion detected.');
  }
  if (/urgent|immediately|today only|act now|last chance|expires|within \d+ minutes?/.test(text)) {
    manipScore += 20;
    findings.push('High-pressure urgency demand to prevent victim deliberation.');
  }
  if (/don'?t tell anyone|do not tell|keep this secret|confidential|don'?t inform your family|stay on the line/.test(text)) {
    manipScore += 20;
    findings.push('Secrecy and isolation tactic detected — prevents external verification.');
  }
  if (/exclusive|vip|selected for|chosen|special member|limited offer|secret wealth/.test(text)) {
    manipScore += 15;
    findings.push('Greed and exclusivity manipulation: VIP/exclusive selection tactic.');
  }
  if (/send money|transfer|deposit|invest ₹|invest rs|add funds|fund your account|minimum investment/.test(text)) {
    manipScore += 20;
    findings.push('Direct money transfer instruction detected from unverified contact.');
  }

  // === AGENT 3: TRANSACTION RISK (from code_craze velocity_agent + FinGuard) ===
  if (tx) {
    const amount = Number(tx.amount || 0);
    if (amount >= 100000) {
      txScore += 45;
      findings.push(`Very high transaction amount (₹${amount.toLocaleString()}) — exceeds critical threshold.`);
    } else if (amount >= 50000) {
      txScore += 30;
      findings.push(`High transaction amount (₹${amount.toLocaleString()}) flagged.`);
    }
    const merchant = String(tx.merchant || '').toLowerCase();
    if (/crypto|p2p|unknown|offshore|unverified|gateway|pool/.test(merchant)) {
      txScore += 30;
      findings.push(`High-risk merchant destination: ${tx.merchant}.`);
    }
    if (tx.category === 'crypto' || tx.category === 'p2p') {
      txScore += 15;
      findings.push(`High-risk transaction category: ${tx.category} — irreversible transfer type.`);
    }
  }

  // Velocity analysis (from code_craze velocity_agent.py logic)
  if (history.length >= 4) {
    txScore += 40;
    findings.push(`Critical velocity burst: ${history.length + 1} rapid transactions in the monitoring window.`);
  } else if (history.length >= 2) {
    txScore += 20;
    findings.push(`Transaction velocity anomaly: ${history.length + 1} transactions detected in window.`);
  }
  // Repetitive amount detection
  const amounts = history.map(t => Number(t.amount));
  const uniqueAmounts = new Set(amounts);
  if (amounts.length >= 3 && uniqueAmounts.size === 1) {
    txScore += 25;
    findings.push('Repetitive identical transaction amounts — potential automated drain attack.');
  }

  commScore = Math.min(100, commScore);
  manipScore = Math.min(100, manipScore);
  txScore = Math.min(100, txScore);

  const activeCount = [commScore, manipScore, txScore].filter(s => s > 0).length || 1;
  const maxScore = Math.max(commScore, manipScore, txScore);
  const avgScore = (commScore + manipScore + txScore) / 3;

  // Compound threat detection
  let multiplier = 1.0;
  if (manipScore >= 40 && txScore >= 40) {
    multiplier = 1.25;
    findings.push('⚡ Compound threat: Psychological coercion paired with anomalous financial activity.');
  }
  if (commScore >= 50 && txScore >= 30) {
    multiplier = Math.max(multiplier, 1.2);
    findings.push('⚡ Compound threat: Impersonation/OTP communication correlated with payment execution.');
  }

  const rawComposite = (maxScore * 0.7) + (avgScore * 0.3);
  const finalScore = Math.min(100, Math.round(rawComposite * multiplier));

  let finalLevel, explanation, recommendations;

  if (finalScore === 0) {
    finalLevel = 'LOW';
    explanation = 'No input data provided for analysis. Submit a message, call transcript, or transaction to begin scanning.';
    recommendations = ['Submit input data to begin your threat assessment.'];
  } else if (finalScore >= 70) {
    finalLevel = 'CRITICAL';
    explanation = `CRITICAL RISK (${finalScore}/100). High-confidence indicators of aggressive financial fraud across ${activeCount} vectors. Clear traits of social engineering, credential theft, or account draining detected.`;
    recommendations = [
      '⛔ DO NOT send money, approve OTPs, or click any provided links.',
      '📞 Call the National Cyber Crime Helpline: 1930 immediately.',
      '💳 Freeze your debit/credit card and block netbanking via official banking app.',
      '🚫 Block and report the sender/caller on all platforms.',
      '🔒 If you shared credentials, immediately reset all banking and email passwords.'
    ];
  } else if (finalScore >= 45) {
    finalLevel = 'HIGH';
    explanation = `HIGH RISK (${finalScore}/100). Multiple suspicious markers identified. The communication or transaction exhibits deceptive urgency, authority claims, or abnormal patterns.`;
    recommendations = [
      '⚠️ Pause all actions immediately. Do not transfer funds or share verification codes.',
      '🔍 Contact the institution directly using verified numbers from their official website.',
      '👥 Discuss the request with a trusted family member or bank branch executive.',
      '🛡️ Request an independent in-branch verification of any alleged legal or tax notice.'
    ];
  } else if (finalScore >= 20) {
    finalLevel = 'MEDIUM';
    explanation = `MEDIUM RISK (${finalScore}/100). Unverified patterns or moderate pressure detected. Requires secondary confirmation before any financial action.`;
    recommendations = [
      '🔍 Cross-check sender identity and website domain carefully before responding.',
      '❌ Never share OTPs or one-time tokens with anyone over call or chat.',
      '🏦 Verify transaction details with your bank branch directly.'
    ];
  } else {
    finalLevel = 'LOW';
    explanation = `LOW RISK (${finalScore}/100). No significant fraud markers detected. Input parameters conform to normal behavioral baselines.`;
    recommendations = [
      '✅ Proceed with standard operational caution.',
      '🔐 Ensure Two-Factor Authentication is active on your banking accounts.'
    ];
  }

  return {
    final_risk_level: finalLevel,
    final_score: finalScore,
    explanation,
    recommendations,
    all_findings: [...new Set(findings)],
    agent_scores: {
      communication_intelligence: commScore,
      manipulation_and_intent: manipScore,
      transaction_risk: txScore
    }
  };
}

/* ==========================================================================
   COMPLETE FALLBACK PRESETS (all 5 scenarios)
   ========================================================================== */

function getFallbackPresets() {
  return {
    digital_arrest_call: {
      title: 'Digital Arrest / Fake Police Coercion Call',
      payload: {
        message: '',
        call_text: "This is Senior Officer Sharma from the Cyber Crime and CBI Department. An arrest warrant has been issued against your Aadhaar number for illegal financial money laundering. Your bank account will be blocked and frozen within 30 minutes. You must immediately stay on this line and do not tell anyone or inform your family. To avoid non-bailable arrest, remit a refundable clearance fee of ₹75,000 to the government verification account immediately.",
        transaction: { amount: 75000, merchant: 'Govt Clearance Portal Verification', category: 'investment', account_id: 'ACC-8921' },
        recent_transactions: []
      }
    },
    crypto_vip_pitch: {
      title: 'Crypto VIP Guaranteed Yield SMS Pitch',
      payload: {
        message: "URGENT OFFER: Exclusive SEBI verified VIP Wealth Opportunity! Guaranteed 400% profit in 24 hours with zero risk. Double your money today only. Click here: https://vip-wealth-gain.xyz/invest to activate. Small withdrawal fee of ₹15,000 required. DM admin on Telegram now!",
        call_text: '',
        transaction: { amount: 15000, merchant: 'VIP Crypto Mining Pool', category: 'crypto', account_id: 'ACC-3312' },
        recent_transactions: []
      }
    },
    rapid_drain_burst: {
      title: 'Rapid Account Drain Velocity Attack',
      payload: {
        message: 'Your card was used online. If not you, approve the verification code.',
        call_text: '',
        transaction: { amount: 50000, merchant: 'Offshore P2P Gateway', category: 'p2p', account_id: 'ACC-7741' },
        recent_transactions: [
          { amount: 50000, merchant: 'Offshore P2P Gateway', category: 'p2p', timestamp: '2026-08-20T19:15:00' },
          { amount: 50000, merchant: 'Offshore P2P Gateway', category: 'p2p', timestamp: '2026-08-20T19:16:30' },
          { amount: 45000, merchant: 'Crypto Exchange P2P', category: 'crypto', timestamp: '2026-08-20T19:18:00' },
          { amount: 50000, merchant: 'Offshore P2P Gateway', category: 'p2p', timestamp: '2026-08-20T19:19:15' }
        ]
      }
    },
    otp_phishing_sms: {
      title: 'Urgent Bank KYC & OTP Harvest SMS',
      payload: {
        message: "Dear Customer, your State Bank account will be suspended today due to pending KYC. Click http://sbi-kyc-update-portal.top and share the 6-digit OTP code sent to your mobile within 10 minutes to verify your PAN card.",
        call_text: '',
        transaction: null,
        recent_transactions: []
      }
    },
    safe_legitimate_payment: {
      title: 'Legitimate Merchant Payment (Safe)',
      payload: {
        message: "Your monthly electricity bill of INR 1,450 for Consumer No 881290 is due on 28th Aug. Pay via official portal or electricity board app.",
        call_text: '',
        transaction: { amount: 1450, merchant: 'City Power Distribution Ltd', category: 'utilities', account_id: 'ACC-0012' },
        recent_transactions: [
          { amount: 350, merchant: 'Local Supermarket', category: 'groceries' },
          { amount: 120, merchant: 'Metro Rail Transit', category: 'travel' }
        ]
      }
    }
  };
}

/* ==========================================================================
   HISTORY & EXPORT
   ========================================================================== */

function saveToHistory(payload, result) {
  const item = {
    id: 'SCAN-' + Date.now().toString().slice(-6),
    timestamp: new Date().toLocaleString(),
    risk_level: result.final_risk_level || 'LOW',
    final_score: result.final_score || 0,
    findings_count: result.all_findings?.length || 0,
    summary: result.explanation || '',
    payload_summary: payload.message || payload.call_text || (payload.transaction ? `₹${payload.transaction.amount} to ${payload.transaction.merchant}` : 'Multi-modal test')
  };
  scanHistory.unshift(item);
  scanHistory = scanHistory.slice(0, 20);
  localStorage.setItem('finguard_scan_history', JSON.stringify(scanHistory));
  updateStatBadge();
}

function updateStatBadge() {
  const badge = $('#history-count-badge');
  if (badge) badge.textContent = scanHistory.length;
}

function renderHistory() {
  const container = $('#history-list-container');
  updateStatBadge();
  if (!container) return;

  if (scanHistory.length === 0) {
    container.innerHTML = `<div style="text-align:center; padding:32px; color:var(--text-dim);">No previous scan records found. Run an assessment to generate audit history.</div>`;
    return;
  }

  container.innerHTML = scanHistory.map(item => {
    const icons = { CRITICAL: '🚨', HIGH: '⚠️', MEDIUM: '🟡', LOW: '🛡️', SAFE: '✅' };
    const icon = icons[(item.risk_level || 'LOW').toUpperCase()] || '🛡️';
    const summary = (item.payload_summary || '').slice(0, 80);
    return `
      <div class="history-card">
        <div>
          <span class="risk-level-badge badge-${item.risk_level.toLowerCase()}" style="font-size:0.72rem; padding:4px 10px;">${icon} ${item.risk_level}</span>
          <strong style="margin-left:10px; font-size:0.9rem;">${escapeHtml(summary)}...</strong>
          <p style="font-size:0.72rem; color:var(--text-dim); margin-top:4px;">${item.id} • ${item.timestamp} • ${item.findings_count} signals</p>
        </div>
        <div style="font-size:1.5rem; font-family:var(--font-display); font-weight:800; color:#fff; white-space:nowrap;">
          ${item.final_score}<span style="font-size:0.75rem; color:var(--text-dim);">/100</span>
        </div>
      </div>`;
  }).join('');
}

function exportScanReport() {
  if (!currentScanResult) {
    alert('Please run a defense scan first before exporting.');
    return;
  }
  const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(currentScanResult, null, 2));
  const a = document.createElement('a');
  a.setAttribute('href', dataStr);
  a.setAttribute('download', `FinGuard_Security_Report_${Date.now()}.json`);
  document.body.appendChild(a);
  a.click();
  a.remove();
}

/* ==========================================================================
   VOICE ALERTS (TEXT-TO-SPEECH)
   ========================================================================== */

function initVoiceAlert() {
  const btn = $('#btn-voice-alert');
  if (!btn) return;
  btn.addEventListener('click', () => {
    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      btn.classList.remove('speaking');
      btn.innerHTML = '<span>🔊</span> Voice Alert';
    } else {
      speakVerdict();
    }
  });
}

function speakVerdict() {
  if (!('speechSynthesis' in window)) return;
  const btn = $('#btn-voice-alert');
  if (!currentScanResult) {
    const u = new SpeechSynthesisUtterance("System ready. Please run a defense scan first.");
    window.speechSynthesis.speak(u);
    return;
  }

  window.speechSynthesis.cancel();
  const risk = currentScanResult.final_risk_level || 'LOW';
  const score = currentScanResult.final_score || 0;
  const recs = (currentScanResult.recommendations || []).slice(0, 2).join('. ');

  const textToSay = `Warning. ${risk} risk detected with score ${score} out of 100. ${recs}`;
  const utterance = new SpeechSynthesisUtterance(textToSay);
  utterance.rate = 0.95;

  if (btn) {
    btn.classList.add('speaking');
    btn.innerHTML = '<span>⏹️</span> Speaking...';
  }

  utterance.onend = () => {
    if (btn) {
      btn.classList.remove('speaking');
      btn.innerHTML = '<span>🔊</span> Voice Alert';
    }
  };

  window.speechSynthesis.speak(utterance);
}

/* ==========================================================================
   WHAT-IF RISK SIMULATOR
   ========================================================================== */

function initWhatIfSim() {
  const slider = $('#whatif-amount-slider');
  const label = $('#whatif-amount-label');
  const btn = $('#btn-run-whatif');

  if (slider && label) {
    slider.addEventListener('input', () => {
      label.textContent = `₹ ${Number(slider.value).toLocaleString()}`;
    });
  }

  if (btn) {
    btn.addEventListener('click', async () => {
      const amount = Number(slider ? slider.value : 50000);
      const merchant = $('#input-tx-merchant') ? $('#input-tx-merchant').value.trim() : 'Simulated Gate';
      const category = $('#input-tx-category') ? $('#input-tx-category').value : 'crypto';

      const payload = {
        message: $('#input-message') ? $('#input-message').value.trim() : '',
        call_text: $('#input-call-text') ? $('#input-call-text').value.trim() : '',
        transaction: { amount, merchant: merchant || 'Simulated Merchant', category },
        recent_transactions: recentTxData
      };

      btn.disabled = true;
      btn.innerHTML = '<span>⏳</span> Simulating Scenario...';

      try {
        const res = await fetch('/api/assess', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const result = res.ok ? await res.json() : runLocalHeuristicAssessment(payload);
        renderAssessmentResults(result);
      } catch (e) {
        renderAssessmentResults(runLocalHeuristicAssessment(payload));
      } finally {
        btn.disabled = false;
        btn.innerHTML = '<span>🔄</span> Recalculate Risk Scenario';
      }
    });
  }
}

/* ==========================================================================
   CYBERCRIME INCIDENT REPORT GENERATOR
   ========================================================================== */

function initReportGen() {
  const btn = $('#btn-generate-report');
  const outputBox = $('#report-output-box');

  if (!btn) return;
  btn.addEventListener('click', async () => {
    if (!currentScanResult) {
      alert('Please run a defense scan first before generating a report.');
      return;
    }

    const victimName = $('#report-victim-name') ? $('#report-victim-name').value.trim() || '[Your Name]' : '[Your Name]';
    const channel = $('#report-channel-name') ? $('#report-channel-name').value.trim() || 'Suspicious Call/SMS' : 'Suspicious Call/SMS';

    btn.disabled = true;
    btn.innerHTML = '<span>⏳</span> Generating Report...';

    try {
      const res = await fetch('/api/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scan_result: currentScanResult,
          victim_name: victimName,
          incident_channel: channel
        })
      });
      if (res.ok) {
        const data = await res.json();
        if (outputBox) {
          outputBox.style.display = 'block';
          outputBox.textContent = data.report;
        }
      }
    } catch (e) {
      alert('Failed to generate report from server.');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span>📄</span> Generate Formal Cybercrime Report';
    }
  });
}

/* ==========================================================================
   FLOATING AI CHATBOT WIDGET
   ========================================================================== */

function initChatbot() {
  const toggleBtn = $('#chatbot-toggle-btn');
  const closeBtn = $('#chatbot-close-btn');
  const windowEl = $('#chatbot-window');
  const sendBtn = $('#chatbot-send-btn');
  const inputEl = $('#chatbot-input');
  const messagesEl = $('#chatbot-messages');

  if (!toggleBtn || !windowEl) return;

  toggleBtn.addEventListener('click', () => {
    windowEl.classList.toggle('open');
    if (windowEl.classList.contains('open') && inputEl) {
      inputEl.focus();
    }
  });

  if (closeBtn) {
    closeBtn.addEventListener('click', () => {
      windowEl.classList.remove('open');
    });
  }

  const sendMessage = async () => {
    if (!inputEl) return;
    const text = inputEl.value.trim();
    if (!text) return;

    // Append user message bubble
    appendChatBubble(text, 'user');
    inputEl.value = '';

    // Append bot loading bubble
    const loadingId = 'bot-loading-' + Date.now();
    appendChatBubble('Scanning multi-agent fraud knowledge...', 'bot', loadingId);

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text })
      });
      let replyText = '';
      if (res.ok) {
        const data = await res.json();
        replyText = data.reply;
      } else {
        replyText = "FinGuard AI: I'm currently unable to reach the server. Please try asking again.";
      }
      removeChatBubble(loadingId);
      appendChatBubble(replyText, 'bot');
    } catch (e) {
      removeChatBubble(loadingId);
      appendChatBubble("FinGuard AI: Network error. Please check your connection.", 'bot');
    }
  };

  if (sendBtn) sendBtn.addEventListener('click', sendMessage);
  if (inputEl) {
    inputEl.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') sendMessage();
    });
  }
}

function appendChatBubble(text, sender, id = null) {
  const container = $('#chatbot-messages');
  if (!container) return;
  const bubble = document.createElement('div');
  bubble.className = `chat-bubble chat-bubble-${sender}`;
  if (id) bubble.id = id;

  // Simple Markdown bold / bullet formatting
  let formatted = escapeHtml(text)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');

  bubble.innerHTML = formatted;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

function removeChatBubble(id) {
  const el = $(`#${id}`);
  if (el) el.remove();
}

/* ==========================================================================
   UTILITIES
   ========================================================================== */

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
