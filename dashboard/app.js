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

  let currentBundle = null;
  let selectedNodeId = "n0";
  let selectedPersonaId = 0;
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
    treeToggleBtn: document.getElementById("toggle-tree-btn"),
    crowdCanvas: document.getElementById("crowd-canvas"),
    dotsToggleBtn: document.getElementById("toggle-dots-btn"),
    variantToggleBtn: document.getElementById("toggle-variant-btn"),
    nodeSummary: document.getElementById("node-summary"),
    personaCard: document.getElementById("persona-card"),
    metricsBody: document.getElementById("metrics-body"),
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

  function formatReason(persona, stance, node) {
    const traits = persona.traits || {};
    const top = Object.entries(traits).sort((a, b) => b[1] - a[1])[0];
    const traitLabel = top ? top[0].replace("_", " ") : "traits";
    const seg = (persona.segment || "user").replace(/_/g, " ");
    const evName = node && node.event && node.event.name ? ` after '${node.event.name}'` : "";
    if (stance < -0.4) return `Churns (${stance.toFixed(2)}): ${seg} driven by ${traitLabel}${evName}.`;
    if (stance > 0.2) return `Approves (${stance.toFixed(2)}): ${seg} reassured by ${traitLabel}${evName}.`;
    return `Neutral (${stance.toFixed(2)}): ${seg} weighing ${traitLabel}${evName}.`;
  }

  function traceTrajectory(nodes, nodeId, pid) {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const chain = [];
    let cur = nodeId;
    const seen = new Set();
    while (cur && byId.has(cur) && !seen.has(cur)) {
      seen.add(cur);
      const n = byId.get(cur);
      const st = n.state && n.state[pid] !== undefined ? n.state[pid] : 0;
      chain.push(`${n.id}: ${Number(st).toFixed(2)}`);
      cur = n.parent_id;
    }
    return chain.reverse().join(" -> ");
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

  function renderMetricsPanel(bundle) {
    const orig = bundle.plan_metrics || {};
    const aw = bundle.autowin || null;
    const awPm = aw ? aw.plan_metrics || {} : null;

    const rows = [
      ["Expected Value (R)", orig.expected_value, awPm ? awPm.expected_value : null],
      ["Worst Case (R)", orig.worst_case, awPm ? awPm.worst_case : null],
      ["P(Disaster)", orig.p_disaster, awPm ? awPm.p_disaster : null],
    ];

    els.metricsBody.innerHTML = rows
      .map(([label, v1, v2]) => {
        const s1 = v1 !== undefined && v1 !== null ? Number(v1).toFixed(4) : "—";
        const s2 = v2 !== undefined && v2 !== null ? Number(v2).toFixed(4) : "—";
        const delta =
          v2 !== null && v1 !== null
            ? `${Number(v2) - Number(v1) >= 0 ? "+" : ""}${(Number(v2) - Number(v1)).toFixed(4)}`
            : "—";
        return `<tr><td>${label}</td><td>${s1}</td><td>${s2}</td><td>${delta}</td></tr>`;
      })
      .join("");

    if (aw) {
      els.autowinNote.textContent =
        `Auto-Win (${aw.mode || "scripted"}): dampening=${Number(aw.shock_dampening || 0).toFixed(2)} ` +
        `— mitigation effects are estimates; see sensitivity band.`;
      els.variantToggleBtn.disabled = false;
    } else {
      els.autowinNote.textContent = "Run Auto-Win to compare a clamped mitigation variant.";
      els.variantToggleBtn.disabled = true;
    }

    const objs = orig.top_objections || [];
    els.objectionsList.innerHTML = objs.length
      ? objs
          .slice(0, 4)
          .map(
            (o) =>
              `<li><strong>${o.segment}</strong> (${o.count} churning, top trait: ${o.top_trait}): ` +
              `${o.sample_reason}</li>`
          )
          .join("")
      : "<li>No churning personas in worst leaf.</li>";
  }

  async function renderPersonaCard(pid) {
    selectedPersonaId = pid;
    if (!currentBundle || !currentBundle.personas || !currentBundle.personas[pid]) return;
    const persona = currentBundle.personas[pid];
    const nodes = activeNodes();
    const node = nodes.find((n) => n.id === selectedNodeId) || nodes[0];
    const stance =
      node && node.state && node.state[pid] !== undefined
        ? Number(node.state[pid])
        : Number(persona.initial_stance || 0);

    let voiceText = formatReason(persona, stance, node);
    let voiceMode = "template";

    // Try API voice endpoint if running behind FastAPI; silently keep template offline.
    if (currentBundle.run_id && window.location.port) {
      try {
        const resp = await fetch("/api/persona/voice", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            run: currentBundle.run_id,
            node: node ? node.id : "n0",
            persona_id: pid,
          }),
        });
        if (resp.ok) {
          const data = await resp.json();
          voiceText = data.text || voiceText;
          voiceMode = data.mode || voiceMode;
        }
      } catch (_) {
        // Offline static mode keeps template voice.
      }
    }

    const bars = Object.entries(persona.traits || {})
      .map(
        ([k, v]) => `
        <div class="trait-bar-row">
          <span>${k}</span>
          <div class="trait-bar-bg"><div class="trait-bar-fill" style="width:${Math.round(v * 100)}%"></div></div>
          <span>${Number(v).toFixed(2)}</span>
        </div>`
      )
      .join("");

    els.personaCard.innerHTML = `
      <div><strong>Persona #${persona.id}</strong> (${persona.segment})
        ${persona.is_influencer ? '<span class="badge mode-scripted">Influencer</span>' : ""}
        <span class="badge mode-${voiceMode}">${voiceMode}</span>
      </div>
      <p class="small-note">${persona.bio}</p>
      <p><strong>Stance:</strong> ${stance.toFixed(3)} — ${voiceText}</p>
      <p class="small-note"><strong>Trajectory:</strong> ${traceTrajectory(nodes, node.id, pid)}</p>
      ${bars}
    `;
  }

  function selectNode(nodeId) {
    selectedNodeId = nodeId;
    const nodes = activeNodes();
    const node = nodes.find((n) => n.id === nodeId) || nodes[0];
    if (!node) return;

    window.SwarmTree.render(els.treeContainer, nodes, selectedNodeId, selectNode, forceTextTree);
    window.SwarmCrowd.setState(els.crowdCanvas, node.state || []);

    const m = node.metrics || {};
    const ev = node.event || {};
    els.nodeSummary.textContent =
      `Node ${node.id} (depth ${node.depth}): ${ev.name || ""} | ` +
      `approval=${Math.round((m.approval || 0) * 100)}% ` +
      `churn=${Math.round((m.churn || 0) * 100)}% ` +
      `R=${Number(m.value_r || 0).toFixed(3)} ` +
      `p=${Number(node.path_probability || 0).toFixed(3)}`;

    renderPersonaCard(selectedPersonaId);
  }

  function loadBundleObject(bundle, sourceLabel = "bundle") {
    currentBundle = bundle;
    showingVariant = false;
    els.variantToggleBtn.textContent = "Show Auto-Win Map";
    if (bundle.move) els.moveInput.value = bundle.move;
    if (bundle.preset) els.presetSelect.value = bundle.preset;

    renderBadges(bundle);
    renderMetricsPanel(bundle);

    window.SwarmCrowd.init(els.crowdCanvas, bundle.personas || [], (pid) => {
      renderPersonaCard(pid);
    });
    selectedNodeId = (bundle.nodes && bundle.nodes[0] && bundle.nodes[0].id) || "n0";
    selectedPersonaId = 0;
    window.SwarmCrowd.setSelectedPersona(els.crowdCanvas, 0);
    selectNode(selectedNodeId);
    setStatus(`Loaded ${sourceLabel} (${bundle.nodes ? bundle.nodes.length : 0} nodes, mode=${bundle.mode}).`);
  }

  async function loadBundleUrl(url, label) {
    try {
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      loadBundleObject(data, label || url);
    } catch (err) {
      setStatus(`Could not load ${url}: ${err.message}. Use "Choose File" to load any local bundle JSON.`);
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
    } catch (_) {
      // Static server fallback
    }
    els.bundleSelect.innerHTML = items
      .map((b) => `<option value="${b.url}">${b.name}</option>`)
      .join("");
    if (items.length) {
      await loadBundleUrl(items[0].url, items[0].name);
    }
  }

  async function refreshValidationReports() {
    try {
      const r1 = await fetch("../results/backtest.md");
      if (r1.ok) {
        els.backtestBox.textContent = await r1.text();
      }
    } catch (_) {}
    try {
      const r2 = await fetch("../results/sensitivity.json");
      if (r2.ok) {
        els.sensitivityBox.textContent = JSON.stringify(await r2.json(), null, 2);
      }
    } catch (_) {}
  }

  // Controls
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
      const bundle = await bResp.json();
      loadBundleObject(bundle, run_id);
    } catch (_) {
      setStatus("API unavailable (static mode); displaying loaded bundle.");
    }
  };

  els.autowinBtn.onclick = async () => {
    if (!currentBundle) return;
    if (!currentBundle.run_id) return;
    try {
      const resp = await fetch("/api/autowin", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ run: currentBundle.run_id }),
      });
      if (resp.ok) {
        const updated = await resp.json();
        loadBundleObject(updated, currentBundle.run_id);
        return;
      }
    } catch (_) {}
    if (currentBundle.autowin) {
      showingVariant = true;
      selectNode(selectedNodeId);
    } else {
      setStatus("Auto-Win API unavailable in static mode (or pending P4).");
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

  els.treeToggleBtn.onclick = () => {
    forceTextTree = !forceTextTree;
    els.treeToggleBtn.textContent = forceTextTree ? "D3 Tree View" : "Text Tree Fallback";
    selectNode(selectedNodeId);
  };

  let dots200 = false;
  els.dotsToggleBtn.onclick = () => {
    dots200 = !dots200;
    els.dotsToggleBtn.textContent = dots200 ? "500 Dots" : "200-Dot Fallback";
    window.SwarmCrowd.setMaxDots(els.crowdCanvas, dots200 ? 200 : 500);
  };

  els.variantToggleBtn.onclick = () => {
    if (!currentBundle || !currentBundle.autowin) return;
    showingVariant = !showingVariant;
    els.variantToggleBtn.textContent = showingVariant ? "Show Original Map" : "Show Auto-Win Map";
    selectNode(selectedNodeId);
  };

  // Tabs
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
