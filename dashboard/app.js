/* SwarmFork Dashboard Controller (works with FastAPI OR offline static bundles). */

(() => {
  const DEFAULT_STATIC_BUNDLES = [
    {
      name: "golden_upi_99.json (replay + Auto-Win)",
      url: "../results/bundles/golden_upi_99.json",
    },
    {
      name: "tech_charge_rs_99_month_for_upi_transfers.json",
      url: "../results/bundles/tech_charge_rs_99_month_for_upi_transfers.json",
    },
    {
      name: "campus_hostel_wifi_curfew.json",
      url: "../results/bundles/campus_hostel_wifi_curfew.json",
    },
    {
      name: "enterprise_seat_price_hike.json",
      url: "../results/bundles/enterprise_seat_price_hike.json",
    },
    {
      name: "tech_free_tier_student_waiver.json",
      url: "../results/bundles/tech_free_tier_student_waiver.json",
    },
  ];

  const TRAIT_TEXT = {
    price_sens: "price sensitivity",
    tech_savvy: "tech comfort",
    risk_tol: "risk appetite",
    loyalty: "brand loyalty",
    influence: "social influence",
    media_exposure: "media attention",
  };

  const TRAIT_ADJ = {
    price_sens: "price-sensitive",
    tech_savvy: "tech-savvy",
    risk_tol: "risk-tolerant",
    loyalty: "brand-loyal",
    influence: "socially influential",
    media_exposure: "media-exposed",
  };

  let currentBundle = null;
  let selectedNodeId = "n0";
  let selectedPersonaId = null;
  let forceTextTree = false;
  let showingVariant = false;

  const els = {
    moveInput: document.getElementById("move-input"),
    presetSelect: document.getElementById("preset-select"),
    runBtn: document.getElementById("run-btn"),
    autowinBtn: document.getElementById("autowin-btn"),
    bundleSelect: document.getElementById("bundle-select"),
    bundleFile: document.getElementById("bundle-file"),
    modeBadge: document.getElementById("mode-badge"),
    degradedBadge: document.getElementById("degraded-badge"),
    treeContainer: document.getElementById("tree-container"),
    treeTooltip: document.getElementById("tree-tooltip"),
    resetZoomBtn: document.getElementById("reset-zoom-btn"),
    treeToggleBtn: document.getElementById("toggle-tree-btn"),
    crowdCanvas: document.getElementById("crowd-canvas"),
    hoverPill: document.getElementById("hover-pill"),
    dotsToggleBtn: document.getElementById("toggle-dots-btn"),
    variantToggleBtn: document.getElementById("toggle-variant-btn"),
    nodeSummary: document.getElementById("node-summary"),
    personaCard: document.getElementById("persona-card"),
    closePersonaBtn: document.getElementById("close-persona-btn"),
    pTitle: document.getElementById("p-title"),
    pMeta: document.getElementById("p-meta"),
    pMood: document.getElementById("p-mood"),
    pThought: document.getElementById("p-thought"),
    pWhy: document.getElementById("p-why"),
    pTraits: document.getElementById("p-traits"),
    pTrajectory: document.getElementById("p-trajectory"),
    metricAvg: document.getElementById("metric-avg"),
    metricAvgDelta: document.getElementById("metric-avg-delta"),
    metricWorst: document.getElementById("metric-worst"),
    metricWorstDelta: document.getElementById("metric-worst-delta"),
    metricRisk: document.getElementById("metric-risk"),
    metricRiskDelta: document.getElementById("metric-risk-delta"),
    whyQuitSummary: document.getElementById("why-quit-summary"),
    autowinNote: document.getElementById("autowin-note"),
    objectionsList: document.getElementById("objections-list"),
    backtestBox: document.getElementById("backtest-report"),
    sensitivityBox: document.getElementById("sensitivity-report"),
    statusLine: document.getElementById("status-line"),
  };

  function setStatus(msg) {
    if (els.statusLine) els.statusLine.textContent = msg;
  }

  function activeNodes() {
    if (!currentBundle) return [];
    if (showingVariant && currentBundle.autowin && currentBundle.autowin.nodes) {
      return currentBundle.autowin.nodes;
    }
    return currentBundle.nodes || [];
  }

  function activePathNodes(nodes, nodeId) {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const chain = [];
    let cur = nodeId;
    const seen = new Set();
    while (cur && byId.has(cur) && !seen.has(cur)) {
      seen.add(cur);
      const n = byId.get(cur);
      chain.push(n);
      cur = n.parent_id;
    }
    return chain.reverse();
  }

  function computeSignedContributions(persona, pathNodes) {
    const traits = persona.traits || {};
    const totals = {};
    for (const k of Object.keys(TRAIT_TEXT)) totals[k] = 0;

    for (const n of pathNodes) {
      const ev = n.event;
      if (!ev || !ev.impact) continue;
      const mag = Number(ev.magnitude !== undefined ? ev.magnitude : 0.5);
      for (const k of Object.keys(TRAIT_TEXT)) {
        const tVal = Number(traits[k] !== undefined ? traits[k] : 0.5);
        const w = Number(ev.impact[k] || 0);
        // Matches engine.py: v_k * (2 * t_k - 1) scaled by event magnitude.
        totals[k] += mag * w * (2 * tVal - 1);
      }
    }
    return totals;
  }

  function describeTraitFactor(key, tVal, contrib) {
    const label = TRAIT_TEXT[key] || key;
    const adj = TRAIT_ADJ[key] || label;
    const cmp =
      Math.abs(tVal - 0.5) < 0.005
        ? `near-average ${label}`
        : tVal > 0.5
          ? `more ${adj} than average`
          : `less ${adj} than average`;
    const verb =
      contrib >= 0
        ? tVal < 0.5
          ? "softened the hit"
          : "helped"
        : tVal >= 0.5
          ? "made it worse"
          : "pushed against";
    return `${cmp} (${tVal.toFixed(2)}) ${verb} (${contrib >= 0 ? "+" : ""}${contrib.toFixed(2)})`;
  }

  function shortTraitPhrase(entry) {
    const dir = entry.tVal >= 0.5 ? "higher" : "lower";
    return `my ${dir} ${entry.label}`;
  }

  function buildPersonaExplanation(persona, stance, pathNodes) {
    const traits = persona.traits || {};
    const contribs = computeSignedContributions(persona, pathNodes);
    const entries = Object.keys(TRAIT_TEXT).map((k) => ({
      key: k,
      label: TRAIT_TEXT[k],
      tVal: Number(traits[k] !== undefined ? traits[k] : 0.5),
      contrib: contribs[k] || 0,
    }));

    const positives = entries.filter((e) => e.contrib > 0.01).sort((a, b) => b.contrib - a.contrib);
    const negatives = entries.filter((e) => e.contrib < -0.01).sort((a, b) => a.contrib - b.contrib);
    const lastEv = pathNodes.length ? pathNodes[pathNodes.length - 1].event : null;
    const evName = lastEv && lastEv.name ? `'${lastEv.name}'` : "the rollout";

    let mood = "Undecided";
    let moodClass = "mood-shaky";
    let thought = "";
    const why = [];

    if (stance > 0.2) {
      mood = "Supportive";
      moodClass = "mood-good";
      if (positives.length >= 2) {
        thought = `"I'm staying on board — ${shortTraitPhrase(positives[0])} and ${shortTraitPhrase(positives[1])} make ${evName} easier to accept."`;
      } else if (positives.length === 1) {
        thought = `"Overall this works for me, mainly because ${shortTraitPhrase(positives[0])} helps on ${evName}."`;
      } else {
        thought = `"I started out positive (${Number(persona.initial_stance || 0).toFixed(2)}) and haven't seen enough downside to leave."`;
      }
      for (const p of positives.slice(0, 3)) why.push(describeTraitFactor(p.key, p.tVal, p.contrib));
    } else if (stance < -0.4) {
      mood = "Churning";
      moodClass = "mood-bad";
      if (negatives.length >= 2) {
        thought = `"I'm ready to quit — ${evName} hits ${shortTraitPhrase(negatives[0])} and ${shortTraitPhrase(negatives[1])} too hard."`;
      } else if (negatives.length === 1) {
        thought = `"I'm leaning toward leaving because ${shortTraitPhrase(negatives[0])} clashes with ${evName}."`;
      } else {
        thought = `"Peer reactions and my starting skepticism pushed me past my churn point."`;
      }
      for (const n of negatives.slice(0, 3)) why.push(describeTraitFactor(n.key, n.tVal, n.contrib));
    } else {
      mood = "Undecided";
      moodClass = "mood-shaky";
      if (positives.length && negatives.length) {
        thought = `"I'm torn on ${evName}: ${shortTraitPhrase(positives[0])} helps, while ${shortTraitPhrase(negatives[0])} pulls me back."`;
      } else if (negatives.length) {
        thought = `"I'm cautious about ${evName} because of ${shortTraitPhrase(negatives[0])}, though not ready to quit yet."`;
      } else if (positives.length) {
        thought = `"I lean slightly positive on ${evName} thanks to ${shortTraitPhrase(positives[0])}, though I'm still watching."`;
      } else {
        thought = `"I'm watching how others react to ${evName} before making up my mind."`;
      }
      if (stance < 0) {
        if (negatives.length) why.push(describeTraitFactor(negatives[0].key, negatives[0].tVal, negatives[0].contrib));
        if (positives.length) why.push(describeTraitFactor(positives[0].key, positives[0].tVal, positives[0].contrib));
      } else {
        if (positives.length) why.push(describeTraitFactor(positives[0].key, positives[0].tVal, positives[0].contrib));
        if (negatives.length) why.push(describeTraitFactor(negatives[0].key, negatives[0].tVal, negatives[0].contrib));
      }
    }

    if (!why.length) {
      why.push(`Starting stance ${Number(persona.initial_stance || 0).toFixed(2)} + small-world neighbor pull.`);
    }

    return { mood, moodClass, thought, why, contribs };
  }

  function renderBadges(bundle) {
    const mode = bundle.mode || "template";
    els.modeBadge.textContent = `mode: ${mode}`;
    els.modeBadge.className = `badge mode-${mode}`;
    if (bundle.degraded) {
      els.degradedBadge.classList.remove("hidden");
      els.degradedBadge.textContent = `degraded: ${bundle.degraded_reason || "fallback"}`;
    } else {
      els.degradedBadge.classList.add("hidden");
    }
  }

  function formatMetricCard(valEl, deltaEl, origVal, awVal, isPct = false, lowerIsBetter = false) {
    const fmt = (v) => (isPct ? `${(Number(v) * 100).toFixed(1)}%` : `${Number(v) >= 0 ? "+" : ""}${Number(v).toFixed(3)}`);
    if (origVal === undefined || origVal === null) {
      valEl.textContent = "—";
      deltaEl.textContent = "—";
      deltaEl.className = "delta-pill delta-flat";
      return;
    }

    if (awVal === undefined || awVal === null) {
      valEl.textContent = fmt(origVal);
      deltaEl.textContent = "base";
      deltaEl.className = "delta-pill delta-flat";
      return;
    }

    valEl.innerHTML = `${fmt(origVal)}<span class="metric-arrow">→</span>${fmt(awVal)}`;
    const diff = Number(awVal) - Number(origVal);
    const diffText = isPct
      ? `${diff >= 0 ? "+" : ""}${(diff * 100).toFixed(1)} pp`
      : `${diff >= 0 ? "+" : ""}${diff.toFixed(3)}`;
    const improved = lowerIsBetter ? diff < -1e-6 : diff > 1e-6;
    const worsened = lowerIsBetter ? diff > 1e-6 : diff < -1e-6;
    deltaEl.textContent = diffText;
    deltaEl.className = `delta-pill ${improved ? "delta-good" : worsened ? "delta-bad" : "delta-flat"}`;
  }

  function renderMetricsPanel(bundle) {
    const orig = bundle.plan_metrics || {};
    const aw = bundle.autowin || null;
    const awPm = aw ? aw.plan_metrics || {} : null;

    formatMetricCard(els.metricAvg, els.metricAvgDelta, orig.expected_value, awPm ? awPm.expected_value : null, false, false);
    formatMetricCard(els.metricWorst, els.metricWorstDelta, orig.worst_case, awPm ? awPm.worst_case : null, false, false);
    formatMetricCard(els.metricRisk, els.metricRiskDelta, orig.p_disaster, awPm ? awPm.p_disaster : null, true, true);

    if (aw) {
      els.autowinNote.textContent = `Auto-Win (${aw.mode || "scripted"}, damp=${Number(aw.shock_dampening || 0).toFixed(2)})`;
      els.variantToggleBtn.disabled = false;
    } else {
      els.autowinNote.textContent = "Click Auto-Win to compare mitigation";
      els.variantToggleBtn.disabled = true;
    }

    const objs = orig.top_objections || [];
    const totalChurners = objs.reduce((acc, o) => acc + Number(o.count || 0), 0);
    els.whyQuitSummary.textContent = objs.length
      ? `Why people quit (${totalChurners} churning in worst leaf — click to expand)`
      : "Why people quit (no churners in worst leaf)";

    els.objectionsList.innerHTML = objs.length
      ? objs
          .slice(0, 5)
          .map(
            (o) =>
              `<li><strong>${o.segment.replace(/_/g, " ")}</strong> (${o.count} users, key trait: ${TRAIT_TEXT[o.top_trait] || o.top_trait}): ${o.sample_reason}</li>`
          )
          .join("")
      : "<li>No churning personas in worst leaf.</li>";
  }

  function renderPersonaCard(pid, openCard = true) {
    if (pid === null || pid === undefined) return;
    selectedPersonaId = pid;
    if (!currentBundle || !currentBundle.personas || !currentBundle.personas[pid]) return;
    const persona = currentBundle.personas[pid];
    const nodes = activeNodes();
    const node = nodes.find((n) => n.id === selectedNodeId) || nodes[0];
    const pathNodes = activePathNodes(nodes, node ? node.id : "n0");
    const stance =
      node && node.state && node.state[pid] !== undefined
        ? Number(node.state[pid])
        : Number(persona.initial_stance || 0);

    const exp = buildPersonaExplanation(persona, stance, pathNodes);
    els.pTitle.textContent = `Persona #${persona.id}`;
    els.pMeta.textContent = `${persona.segment.replace(/_/g, " ")}${persona.is_influencer ? " · Influencer" : ""} · stance ${stance >= 0 ? "+" : ""}${stance.toFixed(2)}`;
    els.pMood.textContent = exp.mood;
    els.pMood.className = `mood-pill ${exp.moodClass}`;
    els.pThought.textContent = exp.thought;
    els.pWhy.innerHTML = exp.why.map((line) => `<li>${line}</li>`).join("");

    els.pTraits.innerHTML = Object.entries(persona.traits || {})
      .map(([k, v]) => {
        const c = exp.contribs[k] || 0;
        const cClass = c > 0.01 ? "contrib-pos" : c < -0.01 ? "contrib-neg" : "contrib-zero";
        const cText = `${c >= 0 ? "+" : ""}${c.toFixed(2)}`;
        return `
          <div class="trait-bar-row">
            <span>${TRAIT_TEXT[k] || k}</span>
            <div class="trait-bar-bg"><div class="trait-bar-fill" style="width:${Math.round(v * 100)}%"></div></div>
            <span class="${cClass}">${cText}</span>
          </div>`;
      })
      .join("");

    const traj = pathNodes
      .map((n) => {
        const st = n.state && n.state[pid] !== undefined ? Number(n.state[pid]) : 0;
        return `${n.id}: ${st >= 0 ? "+" : ""}${st.toFixed(2)}`;
      })
      .join(" → ");
    els.pTrajectory.textContent = `Path: ${traj}`;

    if (openCard) {
      els.personaCard.classList.remove("hidden");
    }
  }

  function selectNode(nodeId) {
    selectedNodeId = nodeId;
    const nodes = activeNodes();
    const node = nodes.find((n) => n.id === nodeId) || nodes[0];
    if (!node) return;

    window.SwarmTree.render(
      els.treeContainer,
      nodes,
      selectedNodeId,
      selectNode,
      forceTextTree,
      els.treeTooltip
    );
    window.SwarmCrowd.setState(els.crowdCanvas, node.state || []);

    const m = node.metrics || {};
    const ev = node.event || {};
    els.nodeSummary.textContent =
      `${node.id}: ${(ev.name || "").slice(0, 28)} · A:${Math.round((m.approval || 0) * 100)}% ` +
      `C:${Math.round((m.churn || 0) * 100)}% R:${Number(m.value_r || 0).toFixed(2)}`;

    if (selectedPersonaId !== null && !els.personaCard.classList.contains("hidden")) {
      renderPersonaCard(selectedPersonaId, true);
    }
  }

  function loadBundleObject(bundle, sourceLabel = "bundle") {
    currentBundle = bundle;
    showingVariant = false;
    els.variantToggleBtn.textContent = "Show Auto-Win Map";
    if (bundle.move) els.moveInput.value = bundle.move;
    if (bundle.preset) els.presetSelect.value = bundle.preset;

    renderBadges(bundle);
    renderMetricsPanel(bundle);
    window.SwarmTree.resetView();

    selectedPersonaId = null;
    els.personaCard.classList.add("hidden");

    window.SwarmCrowd.init(
      els.crowdCanvas,
      bundle.personas || [],
      (pid) => renderPersonaCard(pid, true),
      (hid) => {
        if (hid === null || !bundle.personas[hid]) {
          els.hoverPill.classList.add("hidden");
        } else {
          const p = bundle.personas[hid];
          els.hoverPill.textContent = `#${p.id} · ${p.segment.replace(/_/g, " ")}${p.is_influencer ? " (Influencer)" : ""}`;
          els.hoverPill.classList.remove("hidden");
        }
      }
    );

    selectedNodeId = (bundle.nodes && bundle.nodes[0] && bundle.nodes[0].id) || "n0";
    selectNode(selectedNodeId);
    setStatus(`Loaded ${sourceLabel} (${bundle.nodes ? bundle.nodes.length : 0} nodes)`);
  }

  async function loadBundleUrl(url, label) {
    try {
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      loadBundleObject(await resp.json(), label || url);
    } catch (err) {
      setStatus(`Offline fallback: click Load JSON (${err.message})`);
    }
  }

  async function refreshBundleList() {
    let items = DEFAULT_STATIC_BUNDLES;
    try {
      const resp = await fetch("/api/bundles");
      if (resp.ok) {
        const data = await resp.json();
        if (data.bundles && data.bundles.length) items = data.bundles;
      }
    } catch (_) {}
    els.bundleSelect.innerHTML = items
      .map((b) => `<option value="${b.url}">${b.name}</option>`)
      .join("");
    if (items.length) await loadBundleUrl(items[0].url, items[0].name);
  }

  async function refreshValidationReports() {
    try {
      const r1 = await fetch("../results/backtest.md");
      if (r1.ok) els.backtestBox.textContent = await r1.text();
    } catch (_) {}
    try {
      const r2 = await fetch("../results/sensitivity.json");
      if (r2.ok) els.sensitivityBox.textContent = JSON.stringify(await r2.json(), null, 2);
    } catch (_) {}
  }

  els.runBtn.onclick = async () => {
    const move = els.moveInput.value.trim();
    const preset = els.presetSelect.value;
    if (!move) return;
    setStatus("Running simulation via API...");
    try {
      const resp = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ move, preset, mode: "off" }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const { run_id } = await resp.json();
      const bResp = await fetch(`/api/run/${run_id}`);
      loadBundleObject(await bResp.json(), run_id);
    } catch (_) {
      setStatus("API unavailable (static mode); showing loaded bundle.");
    }
  };

  els.autowinBtn.onclick = async () => {
    if (!currentBundle) return;
    try {
      if (currentBundle.run_id) {
        const resp = await fetch("/api/autowin", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ run: currentBundle.run_id }),
        });
        if (resp.ok) {
          loadBundleObject(await resp.json(), currentBundle.run_id);
          return;
        }
      }
    } catch (_) {}
    if (currentBundle.autowin) {
      showingVariant = true;
      els.variantToggleBtn.textContent = "Show Original Map";
      selectNode(selectedNodeId);
    } else {
      setStatus("Auto-Win API unavailable in static mode.");
    }
  };

  els.bundleSelect.onchange = () => {
    const opt = els.bundleSelect.options[els.bundleSelect.selectedIndex];
    if (opt) loadBundleUrl(opt.value, opt.textContent);
  };

  els.bundleFile.onchange = (evt) => {
    const file = evt.target.files && evt.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        loadBundleObject(JSON.parse(reader.result), file.name);
      } catch (e) {
        setStatus(`Invalid JSON bundle: ${e.message}`);
      }
    };
    reader.readAsText(file);
  };

  els.resetZoomBtn.onclick = () => {
    window.SwarmTree.resetView();
    selectNode(selectedNodeId);
  };

  els.treeToggleBtn.onclick = () => {
    forceTextTree = !forceTextTree;
    els.treeToggleBtn.textContent = forceTextTree ? "Tree View" : "Text Tree";
    selectNode(selectedNodeId);
  };

  let dots200 = false;
  els.dotsToggleBtn.onclick = () => {
    dots200 = !dots200;
    els.dotsToggleBtn.textContent = dots200 ? "500 Dots" : "200 Dots";
    window.SwarmCrowd.setMaxDots(els.crowdCanvas, dots200 ? 200 : 500);
  };

  els.variantToggleBtn.onclick = () => {
    if (!currentBundle || !currentBundle.autowin) return;
    showingVariant = !showingVariant;
    els.variantToggleBtn.textContent = showingVariant ? "Show Original Map" : "Show Auto-Win Map";
    selectNode(selectedNodeId);
  };

  els.closePersonaBtn.onclick = () => {
    els.personaCard.classList.add("hidden");
  };

  for (const btn of document.querySelectorAll(".tab-btn")) {
    btn.onclick = () => {
      for (const b of document.querySelectorAll(".tab-btn")) b.classList.remove("active");
      btn.classList.add("active");
      const target = btn.dataset.tab;
      document.getElementById("tab-explorer").classList.toggle("hidden", target !== "explorer");
      document.getElementById("tab-validation").classList.toggle("hidden", target !== "validation");
    };
  }

  refreshBundleList();
  refreshValidationReports();
})();
