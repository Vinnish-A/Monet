import { MONET_DATA } from './generated/story.js';

const svgNS = 'http://www.w3.org/2000/svg';
function svgEl(tag, attrs = {}) {
  const n = document.createElementNS(svgNS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    n.setAttribute(k, String(v));
  }
  return n;
}

const CHANNEL_ZH = {
  public: '公屏弹幕',
  dm: '私聊常驻',
  qbox: '提问箱',
  composer: '输入框候选灰字',
  physical_ui: '页面与窗口操作',
  vod_dm: '历史回放私聊',
  nickname_gate: '起名审查门',
  silence_timeout: '沉默/挂机超时',
};

const CAT_INFO = {
  omega_pure: { zh: 'Ω 纯净主干', badge: 'badge-omega', colorVar: 'var(--cat-omega)' },
  c_gambit: { zh: 'C 线调查与捷径', badge: 'badge-gambit', colorVar: 'var(--cat-gambit)' },
  diegetic_fallback: { zh: '日常自然接话', badge: 'badge-fallback', colorVar: 'var(--cat-fallback)' },
  curse_trap: { zh: '犯忌与危险分支', badge: 'badge-trap', colorVar: 'var(--cat-trap)' },
};

const ACT_TITLES = [
  'Act 0 · 入场宿命与人设底卡',
  'Act 1 · 温暖立规与首次落笔',
  'Act 2 · 裂痕失步与秘密攻防',
  'Act 3 · 专注惊吓与叩指抢手',
  'Act 4 · 空椅溯源与活人博弈',
  'Act 5 · 同桌重连与五大结局',
];

const LANE_TITLES = [
  '真值与 Ω 纯净锁',
  '隐藏回放与回放私聊',
  '主线流程 A',
  '主线流程 B',
  '27 / 小满角色弧',
  '芝士 / 夜航角色弧',
  '画面动静与玩笑应验',
];

const state = {
  mode: 'studio', // 'studio' | 'omega' | 'debugger'
  railTab: 'nodes', // 'nodes' | 'personas' | 'secrets' | 'assets'
  search: '',
  selectedNodeId: 'act2_qbox_secret_defense',
  selectedChoiceId: 'act2.secret.ask_1f_cipher_casual',
  focusedPersonaId: null,
  focusedSecretId: null,
  focusedAssetKey: null,
  // Omega state
  activeTraceId: 'trace_omega',
  bloomAllChoices: true,
  omegaBrightSurface: true,
  zoom: { x: 0, y: 0, k: 1 },
};

const nodesById = new Map(MONET_DATA.supernodes.map((n) => [n.node_id, n]));
const choicesIndex = new Map();
for (const sn of MONET_DATA.supernodes) {
  for (const ch of sn.choices) {
    choicesIndex.set(ch.choice_id, { node: sn, choice: ch });
  }
}

function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function renderMetrics() {
  const s = MONET_DATA.stats;
  document.getElementById('metrics-bar').innerHTML = [
    `<span class="metric-chip"><strong>${s.supernode_count}</strong> 剧情节点</span>`,
    `<span class="metric-chip"><strong>${s.choice_branch_count}</strong> 玩家操作分支</span>`,
    `<span class="metric-chip"><strong>${s.persona_count}</strong> 角色底卡</span>`,
    `<span class="metric-chip"><strong>${s.secret_count}</strong> 秘密倾向</span>`,
    `<span class="metric-chip"><strong>${s.motion_count}</strong> 3D动作</span>`,
    `<span class="metric-chip"><strong>${s.visage_count}</strong> 眼神鬼脸</span>`,
    `<span class="metric-chip"><strong>${s.effector_count}</strong> 房间/UI异象</span>`,
  ].join(' · ');
}

function matchesQuery(sn, ch, q) {
  if (!q) return true;
  const hay = [
    sn.title,
    sn.subtitle,
    ch.choice_id,
    ch.player_input.label,
    ch.player_input.examples.join(' '),
    ch.momo.sample_line,
    ch.momo.speech_contract,
    ch.momo.visage_id,
    ch.momo.motion_code,
    ch.momo.effectors.join(' '),
    ch.cast_reactions.map((c) => `${c.actor_id} ${c.line_guide} ${c.choice}`).join(' '),
  ]
    .join(' ')
    .toLowerCase();
  return hay.includes(q);
}

// ==================== MODE 1: STUDIO RENDERING ====================

function renderRail() {
  const listEl = document.getElementById('rail-list');
  const q = state.search.trim().toLowerCase();

  if (state.railTab === 'nodes') {
    const groups = new Map();
    for (const sn of MONET_DATA.supernodes) {
      const matchingChoices = sn.choices.filter((ch) => matchesQuery(sn, ch, q));
      if (q && matchingChoices.length === 0) continue;
      if (!groups.has(sn.act)) groups.set(sn.act, []);
      groups.get(sn.act).push({ sn, hitCount: matchingChoices.length });
    }
    let html = '';
    for (let act = 0; act <= 5; act++) {
      const items = groups.get(act);
      if (!items || !items.length) continue;
      html += `<div class="act-group-label">${escapeHtml(ACT_TITLES[act])}</div>`;
      for (const { sn, hitCount } of items) {
        const sel = !state.focusedPersonaId && !state.focusedSecretId && !state.focusedAssetKey && sn.node_id === state.selectedNodeId;
        html += `
          <button type="button" class="rail-item ${sel ? 'is-selected' : ''}" data-pick-node="${escapeHtml(sn.node_id)}">
            <div class="ri-top">
              <span class="ri-title">${escapeHtml(sn.title)}</span>
              <span class="ri-badge">${hitCount} 输入</span>
            </div>
            <span class="ri-sub">${escapeHtml(sn.subtitle)}</span>
          </button>
        `;
      }
    }
    listEl.innerHTML = html || '<div class="act-group-label">无匹配节点</div>';
  } else if (state.railTab === 'personas') {
    listEl.innerHTML = Object.values(MONET_DATA.personas)
      .map((p) => {
        const sel = state.focusedPersonaId === p.actor_id;
        return `
          <button type="button" class="rail-item ${sel ? 'is-selected' : ''}" data-pick-persona="${escapeHtml(p.actor_id)}">
            <div class="ri-top">
              <span class="ri-title">${escapeHtml(p.actor_id)}</span>
              <span class="ri-badge">${p.dispositions.length} 秘密倾向</span>
            </div>
            <span class="ri-sub">${escapeHtml(p.display_name)}</span>
          </button>
        `;
      })
      .join('');
  } else if (state.railTab === 'secrets') {
    listEl.innerHTML = Object.values(MONET_DATA.secrets)
      .map((sec) => {
        const sel = state.focusedSecretId === sec.secret_id;
        return `
          <button type="button" class="rail-item ${sel ? 'is-selected' : ''}" data-pick-secret="${escapeHtml(sec.secret_id)}">
            <div class="ri-top">
              <span class="ri-title">${escapeHtml(sec.zh)}</span>
              <span class="ri-badge">${sec.taints_omega_on_direct_solution_ask ? '问解破Ω' : '剧情锁'}</span>
            </div>
            <span class="ri-sub">${escapeHtml(sec.description.slice(0, 38))}...</span>
          </button>
        `;
      })
      .join('');
  } else if (state.railTab === 'assets') {
    let html = '<div class="act-group-label">眼神与鬼脸原语 (Visage)</div>';
    for (const v of Object.values(MONET_DATA.visages)) {
      const key = `visage:${v.visage_id}`;
      html += `
        <button type="button" class="rail-item ${state.focusedAssetKey === key ? 'is-selected' : ''}" data-pick-asset="${escapeHtml(key)}">
          <div class="ri-top">
            <span class="ri-title">${escapeHtml(v.zh)}</span>
            <span class="ri-badge">${escapeHtml(v.sfx_id)}</span>
          </div>
          <span class="ri-sub">${escapeHtml(v.visage_id)} · eye=${escapeHtml(v.eye_state)}</span>
        </button>
      `;
    }
    html += '<div class="act-group-label">房间与浏览器异象 (Effectors)</div>';
    for (const ef of Object.values(MONET_DATA.effectors)) {
      const key = `effector:${ef.effector_id}`;
      html += `
        <button type="button" class="rail-item ${state.focusedAssetKey === key ? 'is-selected' : ''}" data-pick-asset="${escapeHtml(key)}">
          <div class="ri-top">
            <span class="ri-title">${escapeHtml(ef.zh)}</span>
            <span class="ri-badge">${escapeHtml(ef.layer)}</span>
          </div>
          <span class="ri-sub">${escapeHtml(ef.effector_id)} · sfx=${escapeHtml(ef.sfx_id)}</span>
        </button>
      `;
    }
    html += `<div class="act-group-label">Motions ${MONET_DATA.stats.motion_count} 项 3D 动作库</div>`;
    for (const m of Object.values(MONET_DATA.motions)) {
      if (q && !`${m.code} ${m.zh} ${m.plan_id}`.toLowerCase().includes(q)) continue;
      const key = `motion:${m.code}`;
      html += `
        <button type="button" class="rail-item ${state.focusedAssetKey === key ? 'is-selected' : ''}" data-pick-asset="${escapeHtml(key)}">
          <div class="ri-top">
            <span class="ri-title">${escapeHtml(m.code)} · ${escapeHtml(m.zh)}</span>
            <span class="ri-badge">${escapeHtml(m.category)}</span>
          </div>
          <span class="ri-sub">${escapeHtml(m.plan_id)}</span>
        </button>
      `;
    }
    listEl.innerHTML = html;
  }

  listEl.querySelectorAll('[data-pick-node]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.focusedPersonaId = null;
      state.focusedSecretId = null;
      state.focusedAssetKey = null;
      selectSupernode(btn.dataset.pickNode);
    });
  });
  listEl.querySelectorAll('[data-pick-persona]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.focusedPersonaId = btn.dataset.pickPersona;
      state.focusedSecretId = null;
      state.focusedAssetKey = null;
      renderStudio();
    });
  });
  listEl.querySelectorAll('[data-pick-secret]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.focusedSecretId = btn.dataset.pickSecret;
      state.focusedPersonaId = null;
      state.focusedAssetKey = null;
      renderStudio();
    });
  });
  listEl.querySelectorAll('[data-pick-asset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.focusedAssetKey = btn.dataset.pickAsset;
      state.focusedPersonaId = null;
      state.focusedSecretId = null;
      renderStudio();
    });
  });
}

function selectSupernode(nodeId, choiceId = null) {
  const sn = nodesById.get(nodeId);
  if (!sn) return;
  state.selectedNodeId = sn.node_id;
  state.selectedChoiceId = choiceId && sn.choices.some((c) => c.choice_id === choiceId)
    ? choiceId
    : sn.choices[0].choice_id;
  renderStudio();
}

function renderEntityFocus() {
  const focusCard = document.getElementById('entity-focus-card');
  const canvasWrap = document.getElementById('studio-canvas-wrap');

  if (!state.focusedPersonaId && !state.focusedSecretId && !state.focusedAssetKey) {
    focusCard.hidden = true;
    canvasWrap.hidden = false;
    return false;
  }

  canvasWrap.hidden = true;
  focusCard.hidden = false;

  if (state.focusedPersonaId) {
    const p = MONET_DATA.personas[state.focusedPersonaId];
    const related = [];
    for (const sn of MONET_DATA.supernodes) {
      for (const ch of sn.choices) {
        if (
          ch.player_input.target_actor === p.actor_id ||
          (p.actor_id === '寞寞' && ch.momo.sample_line) ||
          ch.cast_reactions.some((cr) => cr.actor_id === p.actor_id)
        ) {
          related.push({ sn, ch });
        }
      }
    }
    document.getElementById('studio-stage-head').innerHTML = `
      <div>
        <h2 class="sh-title">人物注册底卡 · ${escapeHtml(p.display_name)}</h2>
        <div class="sh-sub">${escapeHtml(p.public_identity)}</div>
      </div>
      <span class="port-pill">关联玩家输入分支: ${related.length} 条</span>
    `;
    focusCard.innerHTML = `
      <div class="ef-grid">
        <div class="ef-box"><div class="ef-label">核心执念与恐惧驱动 (Core Drive)</div><div class="ef-val">${escapeHtml(p.core_drive)}</div></div>
        <div class="ef-box"><div class="ef-label">真实隐瞒秘密 (Hidden Truth)</div><div class="ef-val">${escapeHtml(p.hidden_truth)}</div></div>
        <div class="ef-box"><div class="ef-label">撬动条件与破防软肋 (Leverage)</div><div class="ef-val">${escapeHtml(p.leverage_point)}</div></div>
        <div class="ef-box"><div class="ef-label">口癖与句法检查规则</div><div class="ef-val">上限 ≤${p.voice.max_chars}字 · 禁标点 [${escapeHtml(p.voice.forbidden_chars.join(' '))}] · 特征词 [${escapeHtml(p.voice.signature_tokens.join(' / '))}]<br>${escapeHtml(p.voice.stress_shift_rule)}</div></div>
      </div>
      <div class="ef-label">已注册秘密话题回答倾向 (Secret Dispositions)</div>
      <div class="hit-list">
        ${p.dispositions.map((d) => {
          const sec = MONET_DATA.secrets[d.secret_id];
          return `<div class="ef-box">
            <div class="ri-top"><strong>${escapeHtml(sec ? sec.zh : d.secret_id)}</strong><span class="ri-badge">倾向: ${escapeHtml(d.stance)}</span></div>
            <div class="ef-val" style="margin-top:4px">${escapeHtml(d.rationale)}</div>
            <div class="quote-sample">${escapeHtml(d.response_pattern)}</div>
          </div>`;
        }).join('')}
      </div>
      <div class="ef-label">点击跳转到该角色参与的玩家操作分支 (${related.length})</div>
      <div class="hit-list">
        ${related.map(({ sn, ch }) => `
          <div class="hit-card" data-jump-node="${escapeHtml(sn.node_id)}" data-jump-choice="${escapeHtml(ch.choice_id)}">
            <div>
              <strong>[Act ${sn.act} · ${escapeHtml(sn.title)}]</strong> ${escapeHtml(ch.player_input.label)}
            </div>
            <span class="ri-badge">${escapeHtml(CHANNEL_ZH[ch.player_input.channel])}</span>
          </div>
        `).join('')}
      </div>
    `;
  } else if (state.focusedSecretId) {
    const sec = MONET_DATA.secrets[state.focusedSecretId];
    const personaRules = [];
    for (const p of Object.values(MONET_DATA.personas)) {
      for (const d of p.dispositions) {
        if (d.secret_id === sec.secret_id) personaRules.push({ p, d });
      }
    }
    const related = [];
    for (const sn of MONET_DATA.supernodes) {
      for (const ch of sn.choices) {
        if (ch.player_input.touched_secret === sec.secret_id) related.push({ sn, ch });
      }
    }
    document.getElementById('studio-stage-head').innerHTML = `
      <div>
        <h2 class="sh-title">秘密攻防注册切片 · ${escapeHtml(sec.zh)}</h2>
        <div class="sh-sub">真值来源：${escapeHtml(sec.ground_truth_source)}</div>
      </div>
      <span class="port-pill">${sec.taints_omega_on_direct_solution_ask ? '直问谜底永久失去本局 Ω 资格' : '常规世界观秘密'}</span>
    `;
    focusCard.innerHTML = `
      <div class="ef-box"><div class="ef-label">秘密机制说明</div><div class="ef-val">${escapeHtml(sec.description)}</div></div>
      <div class="ef-label">各角色对此秘密的注册回答倾向 (${personaRules.length})</div>
      <div class="ef-grid">
        ${personaRules.map(({ p, d }) => `
          <div class="ef-box">
            <div class="ri-top"><strong>${escapeHtml(p.actor_id)}</strong><span class="ri-badge">${escapeHtml(d.stance)}</span></div>
            <div class="ef-val" style="margin-top:4px">${escapeHtml(d.rationale)}</div>
            <div class="quote-sample">${escapeHtml(d.response_pattern)}</div>
          </div>
        `).join('')}
      </div>
      <div class="ef-label">触碰该秘密的全部玩家操作分支 (${related.length}，点击查看完整演出详情)</div>
      <div class="hit-list">
        ${related.map(({ sn, ch }) => `
          <div class="hit-card" data-jump-node="${escapeHtml(sn.node_id)}" data-jump-choice="${escapeHtml(ch.choice_id)}">
            <div><strong>[Act ${sn.act} · ${escapeHtml(sn.title)}]</strong> ${escapeHtml(ch.player_input.label)}</div>
            <span class="ri-badge">${escapeHtml(ch.momo.visage_id)} · ${escapeHtml(ch.momo.motion_code)}</span>
          </div>
        `).join('')}
      </div>
    `;
  } else if (state.focusedAssetKey) {
    const [kind, id] = state.focusedAssetKey.split(':');
    const related = [];
    for (const sn of MONET_DATA.supernodes) {
      for (const ch of sn.choices) {
        if (
          (kind === 'visage' && ch.momo.visage_id === id) ||
          (kind === 'motion' && ch.momo.motion_code === id) ||
          (kind === 'effector' && ch.momo.effectors.includes(id))
        ) {
          related.push({ sn, ch });
        }
      }
    }
    const obj = kind === 'visage' ? MONET_DATA.visages[id] : kind === 'motion' ? MONET_DATA.motions[id] : MONET_DATA.effectors[id];
    document.getElementById('studio-stage-head').innerHTML = `
      <div>
        <h2 class="sh-title">表现原语注册卡 · ${escapeHtml(obj.zh)}</h2>
        <div class="sh-sub">唯一注册键: ${escapeHtml(id)}</div>
      </div>
      <span class="port-pill">全剧编排调用点: ${related.length} 处</span>
    `;
    focusCard.innerHTML = `
      <div class="ef-box"><div class="ef-label">原语注册参数</div><div class="ef-val"><pre style="margin:0;white-space:pre-wrap;font-size:12px">${escapeHtml(JSON.stringify(obj, null, 2))}</pre></div></div>
      <div class="ef-label">调用该原语的玩家操作分支 (${related.length})</div>
      <div class="hit-list">
        ${related.length ? related.map(({ sn, ch }) => `
          <div class="hit-card" data-jump-node="${escapeHtml(sn.node_id)}" data-jump-choice="${escapeHtml(ch.choice_id)}">
            <div><strong>[Act ${sn.act} · ${escapeHtml(sn.title)}]</strong> ${escapeHtml(ch.player_input.label)}</div>
            <span class="ri-badge">${escapeHtml(ch.choice_id)}</span>
          </div>
        `).join('') : `<div class="ef-box">该目录动作为玩家在公屏自由点单时通过 ${MONET_DATA.stats.motion_count} 项动作库动态匹配调用。</div>`}
      </div>
    `;
  }

  focusCard.querySelectorAll('[data-jump-node]').forEach((card) => {
    card.addEventListener('click', () => {
      state.focusedPersonaId = null;
      state.focusedSecretId = null;
      state.focusedAssetKey = null;
      state.railTab = 'nodes';
      document.querySelectorAll('.rail-tab').forEach((t) => t.classList.toggle('is-active', t.dataset.tab === 'nodes'));
      selectSupernode(card.dataset.jumpNode, card.dataset.jumpChoice);
    });
  });

  return true;
}

function renderCausalSVG(sn) {
  const svg = document.getElementById('studio-svg');
  svg.replaceChildren();

  const rowGap = 68;
  const H = Math.max(240, sn.choices.length * rowGap + 36);
  svg.setAttribute('viewBox', `0 0 760 ${H}`);

  const defs = svgEl('defs');
  defs.innerHTML = `
    <marker id="st-arr-act" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M 2.5 1.5 L 8 5 L 2.5 8.5" fill="none" stroke="var(--accent)" stroke-width="1.6" stroke-linecap="round"/>
    </marker>
    <marker id="st-arr-dim" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M 2.5 1.5 L 8 5 L 2.5 8.5" fill="none" stroke="var(--ink-muted)" stroke-width="1.2" stroke-linecap="round"/>
    </marker>
  `;
  svg.appendChild(defs);

  // Left Anchor Card (Context & State Gate)
  const lx = 88, ly = H / 2, lw = 152, lh = 84;
  svg.appendChild(svgEl('rect', {
    x: lx - lw / 2, y: ly - lh / 2, width: lw, height: lh, rx: 16,
    fill: 'var(--bg-elevated)', stroke: 'var(--border-strong)', 'stroke-width': 1.3,
  }));
  const lt1 = svgEl('text', { x: lx, y: ly - 16, 'text-anchor': 'middle', fill: 'var(--ink-primary)', 'font-size': 13, 'font-weight': 600 });
  lt1.textContent = sn.title;
  const lt2 = svgEl('text', { x: lx, y: ly + 4, 'text-anchor': 'middle', fill: 'var(--ink-secondary)', 'font-size': 11.5 });
  lt2.textContent = LANE_TITLES[sn.lane];
  const lt3 = svgEl('text', { x: lx, y: ly + 23, 'text-anchor': 'middle', fill: 'var(--accent)', 'font-size': 11 });
  lt3.textContent = `出口锁: ${sn.exit_port_key}`;
  svg.append(lt1, lt2, lt3);

  sn.choices.forEach((ch, idx) => {
    const cy = 24 + rowGap * (idx + 0.5);
    const sel = ch.choice_id === state.selectedChoiceId;
    const cat = CAT_INFO[ch.category] || CAT_INFO.omega_pure;

    const mx = 342, mw = 244, mh = 52;
    const rx = 618, rw = 224, rh = 52;

    // Curve Left -> Choice
    svg.appendChild(svgEl('path', {
      d: `M ${lx + lw / 2} ${ly} C 192 ${ly}, 188 ${cy}, ${mx - mw / 2 - 4} ${cy}`,
      fill: 'none',
      stroke: sel ? 'var(--accent)' : 'var(--border-strong)',
      'stroke-width': sel ? 2 : 1.2,
      'marker-end': sel ? 'url(#st-arr-act)' : 'url(#st-arr-dim)',
    }));

    // Edge Choice -> Multi-Track Reaction
    svg.appendChild(svgEl('path', {
      d: `M ${mx + mw / 2} ${cy} L ${rx - rw / 2 - 4} ${cy}`,
      fill: 'none',
      stroke: sel ? 'var(--accent)' : 'var(--border-strong)',
      'stroke-width': sel ? 2 : 1.2,
      'stroke-dasharray': sel ? 'none' : '3 3',
      'marker-end': sel ? 'url(#st-arr-act)' : 'url(#st-arr-dim)',
    }));

    const g = svgEl('g', { style: 'cursor:pointer' });

    // Player Choice Box
    g.appendChild(svgEl('rect', {
      x: mx - mw / 2, y: cy - mh / 2, width: mw, height: mh, rx: 14,
      fill: sel ? 'var(--accent-soft)' : 'var(--bg-elevated)',
      stroke: sel ? 'var(--accent)' : 'var(--border-strong)',
      'stroke-width': sel ? 2 : 1.1,
    }));
    g.appendChild(svgEl('circle', {
      cx: mx - mw / 2 + 14, cy: cy - 10, r: 4.5, fill: cat.colorVar,
    }));
    const chTop = svgEl('text', { x: mx - mw / 2 + 25, y: cy - 6, fill: 'var(--ink-secondary)', 'font-size': 11 });
    chTop.textContent = `[${CHANNEL_ZH[ch.player_input.channel]}] ${cat.zh}${ch.is_default_absorption ? ' · 默认接话' : ''}`;
    const chMain = svgEl('text', { x: mx - mw / 2 + 14, y: cy + 13, fill: 'var(--ink-primary)', 'font-size': 12.2 });
    chMain.textContent = ch.player_input.label.length > 21 ? `${ch.player_input.label.slice(0, 21)}…` : ch.player_input.label;
    g.append(chTop, chMain);

    // Multi-Track Reaction Summary Box
    const vis = MONET_DATA.visages[ch.momo.visage_id];
    g.appendChild(svgEl('rect', {
      x: rx - rw / 2, y: cy - rh / 2, width: rw, height: rh, rx: 14,
      fill: sel ? 'var(--bg-elevated)' : 'var(--bg-canvas)',
      stroke: sel ? 'var(--accent)' : 'var(--border-subtle)',
      'stroke-width': sel ? 1.8 : 1,
    }));
    const rLine1 = svgEl('text', { x: rx - rw / 2 + 12, y: cy - 6, fill: 'var(--ink-primary)', 'font-size': 11.8 });
    const visText = `${vis ? vis.zh : ch.momo.visage_id}`;
    rLine1.textContent = `鬼脸: ${visText.length > 14 ? visText.slice(0, 14) + '…' : visText}`;
    const rLine2 = svgEl('text', { x: rx - rw / 2 + 12, y: cy + 13, fill: 'var(--ink-secondary)', 'font-size': 11.3 });
    rLine2.textContent = `动作: ${ch.momo.motion_code} · 群像: ${ch.cast_reactions.length}人响应 → ${ch.exit_port_value}`;
    g.append(rLine1, rLine2);

    g.addEventListener('click', () => {
      state.selectedChoiceId = ch.choice_id;
      renderStudio();
    });
    svg.appendChild(g);
  });
}

function buildChordInspectorHTML(sn, ch) {
  const cat = CAT_INFO[ch.category] || CAT_INFO.omega_pure;
  const vis = MONET_DATA.visages[ch.momo.visage_id];
  const mot = MONET_DATA.motions[ch.momo.motion_code];
  const secret = ch.player_input.touched_secret ? MONET_DATA.secrets[ch.player_input.touched_secret] : null;

  const effList = ch.momo.effectors.map((eid) => {
    const e = MONET_DATA.effectors[eid];
    return e ? `${e.zh} (${eid} / sfx:${e.sfx_id})` : eid;
  });

  const mutEntries = Object.entries(ch.mutations).map(([k, v]) => `${k} = ${v}`);

  return `
    <div class="insp-header">
      <div class="insp-cid">${escapeHtml(ch.choice_id)}</div>
      <div class="insp-title">${escapeHtml(ch.player_input.label)}</div>
      <div class="tag-row">
        <span class="badge ${cat.badge}">${escapeHtml(cat.zh)}</span>
        <span class="badge badge-omega">${escapeHtml(CHANNEL_ZH[ch.player_input.channel])} → ${escapeHtml(ch.player_input.target_actor)}</span>
        ${ch.is_default_absorption ? '<span class="badge badge-fallback">默认接话分支</span>' : ''}
      </div>
    </div>

    <div class="track-section">
      <div class="ts-head"><span>1. 玩家本位输入意图</span><span class="ts-code">${escapeHtml(ch.player_input.intent_id)}</span></div>
      <div class="ts-body">
        示例输入：${ch.player_input.examples.map((ex) => `「${escapeHtml(ex)}」`).join(' / ')}
        ${secret ? `<div style="margin-top:4px;color:var(--cat-gambit)">触碰注册秘密：${escapeHtml(secret.zh)}</div>` : ''}
      </div>
    </div>

    <div class="track-section">
      <div class="ts-head"><span>2. 寞寞设定倾向与台词说明</span><span class="ts-code">${escapeHtml(ch.momo.disposition)}</span></div>
      <div class="ts-body">${escapeHtml(ch.momo.speech_contract)}</div>
      ${ch.momo.sample_line ? `<div class="quote-sample">寞寞：「${escapeHtml(ch.momo.sample_line)}」</div>` : ''}
      ${ch.momo.ghost_pen_next ? `<div style="font-size:12px;color:var(--ink-secondary);margin-top:3px">输入框下一步灰字诱导：「${escapeHtml(ch.momo.ghost_pen_next)}」</div>` : ''}
    </div>

    <div class="track-section">
      <div class="ts-head"><span>3. 注册眼神与鬼脸通道 (Visage + 同帧SFX)</span><span class="ts-code">${escapeHtml(ch.momo.visage_id)}</span></div>
      <div class="ts-body">
        <strong>${escapeHtml(vis ? vis.zh : ch.momo.visage_id)}</strong> (eye=${escapeHtml(vis ? vis.eye_state : '')}, sfx=${escapeHtml(vis ? vis.sfx_id : 'none')})
        <div style="color:var(--ink-secondary);font-size:12px">${escapeHtml(vis ? vis.description : '')}</div>
      </div>
    </div>

    <div class="track-section">
      <div class="ts-head"><span>4. 注册 3D 动作与房间异象 (Motions)</span><span class="ts-code">${escapeHtml(ch.momo.motion_code)}</span></div>
      <div class="ts-body">
        动作：<strong>${escapeHtml(mot ? `${mot.code} · ${mot.zh}` : ch.momo.motion_code)}</strong> (${escapeHtml(mot ? mot.plan_id : '')}${mot && mot.leave_chair ? ' · 离座全身' : ' · 桌前'})
        ${effList.length ? `<div style="margin-top:4px;color:var(--cat-trap)">联动异象：${escapeHtml(effList.join('；'))}</div>` : ''}
      </div>
    </div>

    <div class="track-section">
      <div class="ts-head"><span>5. 在场常驻各自动机反应 (${ch.cast_reactions.length})</span><span class="ts-code">群像分化</span></div>
      <div class="ts-body" style="display:flex;flex-direction:column;gap:5px">
        ${ch.cast_reactions.length ? ch.cast_reactions.map((cr) => `
          <div class="cast-row">
            <div class="cast-row-head">
              <span>${escapeHtml(cr.actor_id)} · [${escapeHtml(cr.channel)}]</span>
              <span class="ts-code">${escapeHtml(cr.choice)}${cr.recall_immediately ? ' (秒撤回)' : ''}${cr.system_delete_ms ? ` (${cr.system_delete_ms}ms抹除)` : ''}</span>
            </div>
            <div style="font-size:12px;color:var(--ink-secondary)">${escapeHtml(cr.line_guide)}</div>
          </div>
        `).join('') : '<span style="color:var(--ink-secondary)">此分支为独立画面独处或纯界面异象，常驻无公屏发言。</span>'}
      </div>
    </div>

    <div class="track-section">
      <div class="ts-head"><span>6. 确定性有限状态变更</span><span class="ts-code">出口 → ${escapeHtml(ch.exit_port_value)}</span></div>
      <div class="ts-body" style="font-family:ui-monospace,Menlo,monospace;font-size:12px">
        ${escapeHtml(mutEntries.join(' ; '))}
      </div>
    </div>

    ${(() => {
      const ad = (MONET_DATA.agent_dispatch_summary || {})[ch.choice_id];
      if (!ad) return '';
      const actRows = ad.actor_actions.map((a) =>
        `<div class="cast-row"><div class="cast-row-head"><span>ActorSpeechAction → ${escapeHtml(a.actor_id)} [${escapeHtml(a.output_channel)}]</span><span class="ts-code">${escapeHtml(a.disposition_stance)} · ≤${a.max_chars}字${a.has_truth_payload ? ' · 本轮线索与保密底线' : ''}</span></div></div>`
      ).join('');
      return `
        <div class="track-section">
          <div class="ts-head"><span>7. 派发角色发言与具身动作 (AgentProtocol v1)</span><span class="ts-code">${ad.actor_actions.length} 发言任务</span></div>
          <div class="ts-body" style="display:flex;flex-direction:column;gap:5px">
            ${actRows || '<span style="color:var(--ink-secondary)">纯确定性动作/状态节点（零大模型台词调用）</span>'}
            <div style="font-size:12px;color:var(--ink-secondary)">EmbodiedActionSpec → ${escapeHtml(ad.embodied.motion_code)} (${escapeHtml(ad.embodied.motion_plan_id)}) + ${escapeHtml(ad.embodied.visage_id)} (sfx:${escapeHtml(ad.embodied.same_frame_sfx_id)})</div>
          </div>
        </div>
      `;
    })()}

    ${ch.omega_slice ? `
      <div class="track-section" style="border-color:var(--accent)">
        <div class="ts-head"><span>Ω 明亮空间诚实运行档案切片</span><span class="ts-code">五层因果与四屏对比</span></div>
        <div class="ts-body">
          ${Object.entries(ch.omega_slice.viewer_projections_1to1 || {}).map(([k, v]) => `<div><strong>${escapeHtml(k)}：</strong>${escapeHtml(v)}</div>`).join('')}
          ${(ch.omega_slice.attribution_5layer || []).map((line) => `<div>${escapeHtml(line)}</div>`).join('')}
          ${ch.omega_slice.seed_math_note ? `<div style="margin-top:4px;color:var(--accent)">${escapeHtml(ch.omega_slice.seed_math_note)}</div>` : ''}
        </div>
      </div>
    ` : ''}
  `;
}

function renderStudio() {
  renderRail();
  const sn = nodesById.get(state.selectedNodeId) || MONET_DATA.supernodes[0];
  const ch = sn.choices.find((c) => c.choice_id === state.selectedChoiceId) || sn.choices[0];

  if (!renderEntityFocus()) {
    document.getElementById('studio-stage-head').innerHTML = `
      <div>
        <h2 class="sh-title">[Act ${sn.act}] ${escapeHtml(sn.title)} — ${escapeHtml(sn.subtitle)}</h2>
        <div class="sh-sub">所属泳道：${escapeHtml(LANE_TITLES[sn.lane])} · 点击画布中任意「玩家操作分支」检视全员表情动作与群像反应</div>
      </div>
      <span class="port-pill">${escapeHtml(sn.exit_port_key)} (${sn.choices.length} 条玩家操作分支)</span>
    `;
    renderCausalSVG(sn);
  }

  document.getElementById('chord-inspector').innerHTML = buildChordInspectorHTML(sn, ch);
}

// ==================== MODE 2: ENDING OMEGA CONSTELLATION ====================

function renderTraceButtons() {
  const bar = document.getElementById('trace-bar');
  bar.innerHTML = Object.values(MONET_DATA.preset_traces)
    .map((tr) => `
      <button type="button" class="trace-chip ${state.activeTraceId === tr.trace_id ? 'is-active' : ''}" data-trace="${escapeHtml(tr.trace_id)}">
        ${escapeHtml(tr.title)}
      </button>
    `)
    .join('');

  bar.querySelectorAll('[data-trace]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.activeTraceId = btn.dataset.trace;
      const tr = MONET_DATA.preset_traces[state.activeTraceId];
      if (tr && tr.chosen_branch_ids.length) {
        const lastCid = tr.chosen_branch_ids[tr.chosen_branch_ids.length - 1];
        const hit = choicesIndex.get(lastCid);
        if (hit) {
          state.selectedNodeId = hit.node.node_id;
          state.selectedChoiceId = lastCid;
        }
      }
      renderOmega();
    });
  });
}

function computeSupernodeCoords() {
  // 7 collision-free columns: Acts 0..4, Act 5 non-terminal, and Column 6 Terminal Endings
  const colX = [165, 445, 725, 1005, 1285, 1565, 1865];
  const laneY = [120, 250, 380, 510, 640, 770, 900];
  const coords = new Map();

  for (const sn of MONET_DATA.supernodes) {
    const col = sn.is_terminal ? 6 : sn.act;
    const wave = Math.sin(col * 0.8 + sn.lane * 0.4) * 10;
    coords.set(sn.node_id, {
      x: colX[col],
      y: sn.ending_code === 'OMEGA' ? 125 : laneY[sn.lane] + wave,
    });
  }
  return { coords, colX, laneY };
}

function renderOmega() {
  renderTraceButtons();
  const svg = document.getElementById('omega-svg');
  svg.replaceChildren();
  svg.setAttribute('viewBox', '0 0 2060 1010');

  const trace = MONET_DATA.preset_traces[state.activeTraceId];
  const chosenSet = new Set(trace ? trace.chosen_branch_ids : []);
  const visitedNodeSet = new Set();
  for (const cid of chosenSet) {
    const hit = choicesIndex.get(cid);
    if (hit) visitedNodeSet.add(hit.node.node_id);
  }

  const { coords, colX, laneY } = computeSupernodeCoords();

  const world = svgEl('g', {
    id: 'omega-world',
    transform: `translate(${state.zoom.x}, ${state.zoom.y}) scale(${state.zoom.k})`,
  });

  // Swimlane & Act Grid Guides
  const COL7_TITLES = [...ACT_TITLES, '终局收束 · 五大结局'];
  colX.forEach((cx, colIdx) => {
    const t = svgEl('text', { x: cx, y: 42, 'text-anchor': 'middle', fill: 'var(--ink-secondary)', 'font-size': 14, 'font-weight': 600 });
    t.textContent = COL7_TITLES[colIdx];
    world.appendChild(t);
  });

  laneY.forEach((ly, lIdx) => {
    world.appendChild(svgEl('line', {
      x1: 45, y1: ly, x2: 2000, y2: ly,
      stroke: 'var(--border-subtle)', 'stroke-width': 1, 'stroke-dasharray': '4 6',
    }));
    const lt = svgEl('text', { x: 54, y: ly - 44, fill: 'var(--ink-muted)', 'font-size': 11.5 });
    lt.textContent = LANE_TITLES[lIdx];
    world.appendChild(lt);
  });

  // Macro Edges (Advance + Cross-Act Causal Latches)
  for (const edge of MONET_DATA.edges) {
    const p1 = coords.get(edge.from_node);
    const p2 = coords.get(edge.to_node);
    if (!p1 || !p2) continue;
    const active = visitedNodeSet.has(edge.from_node) && visitedNodeSet.has(edge.to_node);
    const isLatch = edge.kind === 'latch';
    const mx = (p1.x + p2.x) / 2;
    const d = isLatch && Math.abs(p2.x - p1.x) > 300
      ? `M ${p1.x + 58} ${p1.y} Q ${mx} ${Math.min(p1.y, p2.y) - 65} ${p2.x - 58} ${p2.y}`
      : `M ${p1.x + 58} ${p1.y} C ${mx} ${p1.y}, ${mx} ${p2.y}, ${p2.x - 58} ${p2.y}`;

    world.appendChild(svgEl('path', {
      d,
      fill: 'none',
      stroke: isLatch ? 'var(--latch-violet)' : (active ? 'var(--trace-glow)' : 'var(--border-strong)'),
      'stroke-width': active ? 2.6 : 1.15,
      'stroke-dasharray': isLatch ? '6 5' : 'none',
      'stroke-opacity': active ? 0.95 : 0.35,
    }));
  }

  // Supernodes + Blooming Choice Satellites (126 Fine Player-Input Branches!)
  for (const sn of MONET_DATA.supernodes) {
    const p = coords.get(sn.node_id);
    const onTrace = visitedNodeSet.has(sn.node_id);
    const isSelNode = sn.node_id === state.selectedNodeId;

    if (state.bloomAllChoices || isSelNode) {
      const nChoices = sn.choices.length;
      sn.choices.forEach((ch, idx) => {
        const angle = (-Math.PI * 0.44) + (nChoices > 1 ? (idx / (nChoices - 1)) * (Math.PI * 0.88) : 0);
        const radius = 78 + (idx % 2) * 14;
        const bx = p.x + Math.cos(angle) * radius;
        const by = p.y + Math.sin(angle) * 46 + (idx - (nChoices - 1) / 2) * 7;
        const picked = chosenSet.has(ch.choice_id);
        const selChoice = ch.choice_id === state.selectedChoiceId;
        const cat = CAT_INFO[ch.category] || CAT_INFO.omega_pure;

        world.appendChild(svgEl('line', {
          x1: p.x + 32, y1: p.y, x2: bx, y2: by,
          stroke: picked ? 'var(--trace-glow)' : cat.colorVar,
          'stroke-width': picked ? 2.1 : 0.95,
          'stroke-opacity': picked || selChoice ? 0.95 : 0.38,
        }));

        const sg = svgEl('g', { style: 'cursor:pointer' });
        sg.appendChild(svgEl('circle', {
          cx: bx, cy: by, r: picked ? 6.5 : (selChoice ? 6 : 4.2),
          fill: picked ? 'var(--trace-glow)' : cat.colorVar,
          stroke: selChoice ? 'var(--ink-primary)' : 'none',
          'stroke-width': 1.8,
          'fill-opacity': picked || selChoice ? 1 : 0.72,
        }));

        if (picked || selChoice) {
          const st = svgEl('text', {
            x: bx + 10, y: by + 3, fill: 'var(--ink-primary)', 'font-size': 10.5, 'font-weight': 500,
          });
          st.textContent = ch.player_input.label.slice(0, 14);
          sg.appendChild(st);
        }

        sg.addEventListener('click', (ev) => {
          ev.stopPropagation();
          state.selectedNodeId = sn.node_id;
          state.selectedChoiceId = ch.choice_id;
          renderOmega();
        });
        world.appendChild(sg);
      });
    }

    const ng = svgEl('g', { style: 'cursor:pointer' });
    ng.appendChild(svgEl('rect', {
      x: p.x - 74, y: p.y - 22, width: 148, height: 44, rx: 16,
      fill: isSelNode ? 'var(--accent-soft)' : 'var(--bg-panel)',
      stroke: onTrace ? 'var(--trace-glow)' : 'var(--border-strong)',
      'stroke-width': isSelNode ? 2.4 : (onTrace ? 1.9 : 1),
    }));
    const nt1 = svgEl('text', {
      x: p.x, y: p.y - 4, 'text-anchor': 'middle',
      fill: onTrace || isSelNode ? 'var(--ink-primary)' : 'var(--ink-secondary)',
      'font-size': 11.8, 'font-weight': onTrace ? 600 : 400,
    });
    nt1.textContent = sn.title.length > 13 ? sn.title.slice(0, 12) + '…' : sn.title;
    const nt2 = svgEl('text', {
      x: p.x, y: p.y + 12, 'text-anchor': 'middle',
      fill: 'var(--ink-muted)', 'font-size': 10.5,
    });
    nt2.textContent = `${sn.choices.length} 分支`;
    ng.append(nt1, nt2);

    ng.addEventListener('click', () => {
      state.selectedNodeId = sn.node_id;
      const traceChoice = sn.choices.find((c) => chosenSet.has(c.choice_id));
      state.selectedChoiceId = traceChoice ? traceChoice.choice_id : sn.choices[0].choice_id;
      renderOmega();
    });
    world.appendChild(ng);
  }

  svg.appendChild(world);

  const sn = nodesById.get(state.selectedNodeId) || MONET_DATA.supernodes[0];
  const ch = sn.choices.find((c) => c.choice_id === state.selectedChoiceId) || sn.choices[0];
  document.getElementById('omega-drawer').innerHTML = `
    <div class="ef-box">
      <div class="ef-label">当前回放轨迹 · ${escapeHtml(trace ? trace.ending_code : '')}</div>
      <div class="ef-val">${escapeHtml(trace ? trace.summary : '')}</div>
      <div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:5px">
        ${sn.choices.map((c) => `
          <button type="button" class="trace-chip ${c.choice_id === ch.choice_id ? 'is-active' : ''}" data-drawer-choice="${escapeHtml(c.choice_id)}">
            ${chosenSet.has(c.choice_id) ? '● ' : ''}${escapeHtml(c.player_input.label.slice(0, 13))}
          </button>
        `).join('')}
      </div>
    </div>
    ${buildChordInspectorHTML(sn, ch)}
  `;

  document.getElementById('omega-drawer').querySelectorAll('[data-drawer-choice]').forEach((b) => {
    b.addEventListener('click', () => {
      state.selectedChoiceId = b.dataset.drawerChoice;
      renderOmega();
    });
  });
}

// Pan & Zoom on Omega Viewport
function wirePanZoom() {
  const vp = document.getElementById('omega-viewport');
  let dragging = false;
  let sx = 0, sy = 0;

  vp.addEventListener('pointerdown', (e) => {
    if (e.target.closest('g[style*="cursor:pointer"]')) return;
    dragging = true;
    sx = e.clientX - state.zoom.x;
    sy = e.clientY - state.zoom.y;
  });
  window.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    state.zoom.x = e.clientX - sx;
    state.zoom.y = e.clientY - sy;
    const g = document.getElementById('omega-world');
    if (g) g.setAttribute('transform', `translate(${state.zoom.x}, ${state.zoom.y}) scale(${state.zoom.k})`);
  });
  window.addEventListener('pointerup', () => { dragging = false; });

  vp.addEventListener('wheel', (e) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.1 : 0.91;
    state.zoom.k = Math.max(0.55, Math.min(2.6, state.zoom.k * factor));
    const g = document.getElementById('omega-world');
    if (g) g.setAttribute('transform', `translate(${state.zoom.x}, ${state.zoom.y}) scale(${state.zoom.k})`);
  }, { passive: false });
}

async function dbgApi(path, body = null) {
  const res = await fetch(path, body ? {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  } : undefined);
  return res.json();
}

function renderDebuggerStatus(st) {
  const el = document.getElementById('dbg-state-inspector');
  if (!el || !st) return;
  const locks = st.omega_locks || {};
  el.innerHTML = `
    <div class="ef-box" style="margin-bottom:8px">
      <div class="ef-label">当前游标与阶段角色卡</div>
      <div class="ef-val"><strong>[Act ${st.act}] ${escapeHtml(st.node_title)}</strong> (<code>${escapeHtml(st.cursor_node_id)}</code>)</div>
      <div style="font-size:12px;margin-top:4px;color:var(--accent)">角色卡：${escapeHtml(st.active_stage_card?.title || '')} (${escapeHtml(st.active_stage_card?.action_compliance || '')})</div>
      <div style="font-size:12px;margin-top:2px">暂停状态：<strong>${st.paused ? '⏸ 断点已拦截(未提交)' : '▶ 就绪'}</strong> · 历史快照深：${st.history_depth}</div>
    </div>
    <div class="ef-box" style="margin-bottom:8px">
      <div class="ef-label">四项隐藏达成条件实时状态</div>
      <div style="font-size:12px;line-height:1.6">
        1. 未问真门房号：<strong>${escapeHtml(locks.qbox_solution_clean)}</strong><br>
        2. 0人断网牵制：<strong>${escapeHtml(locks.exited_allies_count)}</strong><br>
        3. 一楼首次盲开：<strong>${escapeHtml(locks.door_1f_entry)}</strong><br>
        4. 未进假门/314：<strong>${escapeHtml(locks.non_true_rooms)}</strong>
      </div>
    </div>
    <div class="ef-box">
      <div class="ef-label">本局真值 (Seed=${st.world_truth?.seed})</div>
      <div style="font-size:12px">1F密码：<code>${escapeHtml(st.world_truth?.door_1f_password)}</code> · 真门：<code>${escapeHtml(st.world_truth?.day0_duration_room)}</code></div>
    </div>
  `;
  const bpEl = document.getElementById('dbg-bp-list');
  if (bpEl) {
    bpEl.innerHTML = (st.breakpoints || []).map((b) =>
      `<div class="cast-row" style="display:flex;justify-content:space-between"><span>[${escapeHtml(b.bp_id)}] ${escapeHtml(b.kind)}:${escapeHtml(b.target)}</span></div>`
    ).join('') || '<span style="color:var(--ink-muted)">暂无断点</span>';
  }
}

function wireDebuggerOnce() {
  if (window.__monetDbgWired) return;
  const sel = document.getElementById('dbg-scene-select');
  if (!sel) return;
  window.__monetDbgWired = true;
  sel.innerHTML = MONET_DATA.supernodes.map((n) =>
    `<option value="${escapeHtml(n.node_id)}">[Act ${n.act}] ${escapeHtml(n.title)} (${escapeHtml(n.node_id)})</option>`
  ).join('');
  const actBox = document.getElementById('dbg-act-btns');
  actBox.innerHTML = [0, 1, 2, 3, 4, 5].map((a) =>
    `<button type="button" class="action-pill" data-dbg-act="${a}">Act ${a}</button>`
  ).join('');
  actBox.querySelectorAll('[data-dbg-act]').forEach((b) => {
    b.addEventListener('click', async () => {
      const r = await dbgApi('/api/debug/jump-stage', { act: Number(b.dataset.dbgAct) });
      if (r.debugger) { renderDebuggerStatus(r.debugger); sel.value = r.debugger.cursor_node_id; }
    });
  });
  document.getElementById('dbg-btn-jump-scene').addEventListener('click', async () => {
    const r = await dbgApi('/api/debug/jump-scene', { node_id: sel.value });
    if (r.debugger) renderDebuggerStatus(r.debugger);
  });
  document.getElementById('dbg-btn-add-bp').addEventListener('click', async () => {
    const kind = document.getElementById('dbg-bp-kind').value;
    const target = document.getElementById('dbg-bp-target').value.trim();
    const r = await dbgApi('/api/debug/breakpoints/add', { kind, target });
    if (r.debugger) renderDebuggerStatus(r.debugger);
  });
  const showStep = (r) => {
    if (r.debugger) renderDebuggerStatus(r.debugger);
    const out = document.getElementById('dbg-whitebox-out');
    if (out) out.innerHTML = `<pre style="margin:0;white-space:pre-wrap;font-size:12px">${escapeHtml(JSON.stringify({ status: r.status, hit_breakpoints: r.hit_breakpoints, phases: r.phases || r.trace }, null, 2))}</pre>`;
  };
  document.getElementById('dbg-btn-step').addEventListener('click', async () => {
    const channel = document.getElementById('dbg-channel').value;
    const window_tag = document.getElementById('dbg-window').value.trim() || null;
    const text = document.getElementById('dbg-text').value;
    const paid = document.getElementById('dbg-paid').checked;
    showStep(await dbgApi('/api/debug/step', { channel, text, window_tag, paid }));
  });
  document.getElementById('dbg-btn-resume').addEventListener('click', async () => showStep(await dbgApi('/api/debug/resume', {})));
  document.getElementById('dbg-btn-abort').addEventListener('click', async () => showStep(await dbgApi('/api/debug/abort', {})));
  document.getElementById('dbg-btn-back').addEventListener('click', async () => showStep(await dbgApi('/api/debug/step-back', {})));
}

function syncMode() {
  const isOmega = state.mode === 'omega';
  const isDbg = state.mode === 'debugger';
  document.getElementById('studio-view').hidden = isOmega || isDbg;
  document.getElementById('omega-view').hidden = !isOmega;
  const dbgView = document.getElementById('debugger-view');
  if (dbgView) dbgView.hidden = !isDbg;
  document.documentElement.setAttribute(
    'data-surface',
    isOmega && state.omegaBrightSurface ? 'omega-bright' : 'studio'
  );
  if (isOmega) renderOmega();
  else if (isDbg) {
    wireDebuggerOnce();
    dbgApi('/api/debug/status').then((r) => { if (r.ok) renderDebuggerStatus(r); }).catch(() => {});
  } else renderStudio();
}

// Wire Top-Level Events
document.querySelectorAll('.seg-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.seg-btn').forEach((b) => b.classList.remove('is-active'));
    btn.classList.add('is-active');
    state.mode = btn.dataset.mode;
    syncMode();
  });
});

document.querySelectorAll('.rail-tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.rail-tab').forEach((t) => t.classList.remove('is-active'));
    tab.classList.add('is-active');
    state.railTab = tab.dataset.tab;
    state.focusedPersonaId = null;
    state.focusedSecretId = null;
    state.focusedAssetKey = null;
    renderStudio();
  });
});

document.getElementById('studio-search').addEventListener('input', (e) => {
  state.search = e.target.value;
  renderRail();
});

document.getElementById('btn-bloom-all').addEventListener('click', (e) => {
  state.bloomAllChoices = !state.bloomAllChoices;
  e.currentTarget.classList.toggle('is-active', state.bloomAllChoices);
  renderOmega();
});

document.getElementById('btn-omega-theme').addEventListener('click', (e) => {
  state.omegaBrightSurface = !state.omegaBrightSurface;
  e.currentTarget.classList.toggle('is-active', !state.omegaBrightSurface);
  syncMode();
});

document.getElementById('btn-reset-zoom').addEventListener('click', () => {
  state.zoom = { x: 0, y: 0, k: 1 };
  renderOmega();
});

renderMetrics();
wirePanZoom();
syncMode();
