/* Interactive D3 scenario tree with zoom/pan, short labels, and hover metrics. */

window.SwarmTree = (() => {
  let zoomBehavior = null;
  let svgSelection = null;
  let lastTransform = null;
  let lastTreeKey = "";

  function nodeColor(node) {
    if (node.metrics && node.metrics.disaster) return "#DC2626";
    const r = node.metrics ? node.metrics.value_r : 0;
    if (r >= 0.25) return "#16A34A";
    if (r >= 0.0) return "#D97706";
    return "#DC2626";
  }

  function shortLabel(text, maxLen = 18) {
    const clean = (text || "").trim();
    if (clean.length <= maxLen) return clean;
    return clean.slice(0, maxLen - 1) + "…";
  }

  function buildHierarchy(nodes) {
    const byId = new Map();
    for (const n of nodes) {
      byId.set(n.id, { ...n, children: [] });
    }
    let root = null;
    for (const item of byId.values()) {
      if (!item.parent_id) {
        root = item;
      } else if (byId.has(item.parent_id)) {
        byId.get(item.parent_id).children.push(item);
      }
    }
    return root;
  }

  function showTooltip(tooltipEl, evt, data) {
    if (!tooltipEl) return;
    const m = data.metrics || {};
    const ev = data.event || {};
    const title = ev.name || data.id;
    const prob = Math.round((data.path_probability || 0) * 100);
    const app = Math.round((m.approval || 0) * 100);
    const ch = Math.round((m.churn || 0) * 100);
    const pol = Number(m.polarization || 0).toFixed(2);
    const valR = Number(m.value_r || 0).toFixed(3);
    const dis = m.disaster ? ' <span style="color:#DC2626;font-weight:600;">(Disaster)</span>' : "";

    tooltipEl.innerHTML =
      `<strong>${title}${dis}</strong>` +
      `<div>Approval: <span style="color:#16A34A;font-weight:600;">${app}%</span> &middot; ` +
      `Churn: <span style="color:#DC2626;font-weight:600;">${ch}%</span></div>` +
      `<div>Value R: <b>${valR}</b> &middot; Spread: ${pol} &middot; Path prob: ${prob}%</div>`;

    tooltipEl.classList.remove("hidden");
    const pad = 14;
    const left = Math.min(window.innerWidth - 275, evt.clientX + pad);
    const top = Math.min(window.innerHeight - 110, evt.clientY + pad);
    tooltipEl.style.left = `${Math.max(8, left)}px`;
    tooltipEl.style.top = `${Math.max(8, top)}px`;
  }

  function hideTooltip(tooltipEl) {
    if (tooltipEl) tooltipEl.classList.add("hidden");
  }

  function renderTextTree(container, nodes, selectedId, onSelect) {
    container.innerHTML = "";
    const wrap = document.createElement("div");
    wrap.className = "text-tree";
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const children = new Map();
    for (const n of nodes) {
      const pid = n.parent_id || "__root__";
      if (!children.has(pid)) children.set(pid, []);
      children.get(pid).push(n);
    }

    function walk(node, indent) {
      const div = document.createElement("div");
      div.className = "text-tree-item" + (node.id === selectedId ? " selected" : "");
      div.style.paddingLeft = `${indent * 16 + 6}px`;
      const m = node.metrics || {};
      const title = (node.event && node.event.name) || node.id;
      div.textContent =
        `[${node.id}] ${shortLabel(title, 34)} | A:${Math.round((m.approval || 0) * 100)}% ` +
        `C:${Math.round((m.churn || 0) * 100)}% R:${(m.value_r || 0).toFixed(2)}`;
      div.style.color = nodeColor(node);
      div.onclick = () => onSelect(node.id);
      wrap.appendChild(div);
      for (const ch of children.get(node.id) || []) {
        walk(ch, indent + 1);
      }
    }

    const roots = children.get("__root__") || (nodes.length ? [byId.get(nodes[0].id)] : []);
    for (const r of roots) walk(r, 0);
    container.appendChild(wrap);
  }

  function fitTransform(root, width, height) {
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const d of root.descendants()) {
      if (d.x < minX) minX = d.x;
      if (d.x > maxX) maxX = d.x;
      if (d.y < minY) minY = d.y;
      if (d.y > maxY) maxY = d.y;
    }
    const padX = 140;
    const padY = 40;
    const spanY = Math.max(120, maxX - minX + padY * 2);
    const spanX = Math.max(240, maxY - minY + padX * 2);
    const scale = Math.min(1.1, Math.max(0.42, Math.min(width / spanX, height / spanY)));
    const tx = 105 - minY * scale;
    const ty = height / 2 - ((minX + maxX) / 2) * scale;
    return window.d3.zoomIdentity.translate(tx, ty).scale(scale);
  }

  function render(container, nodes, selectedId, onSelect, forceTextFallback = false, tooltipEl = null) {
    hideTooltip(tooltipEl);
    if (!nodes || !nodes.length) {
      container.innerHTML = '<div class="text-tree">No nodes in bundle.</div>';
      return;
    }

    if (forceTextFallback || typeof window.d3 === "undefined") {
      renderTextTree(container, nodes, selectedId, onSelect);
      return;
    }

    const rootData = buildHierarchy(nodes);
    if (!rootData) {
      renderTextTree(container, nodes, selectedId, onSelect);
      return;
    }

    container.innerHTML = "";
    const width = Math.max(460, container.clientWidth || 560);
    const height = Math.max(320, container.clientHeight || 420);

    const d3 = window.d3;
    const root = d3.hierarchy(rootData);
    const treeLayout = d3.tree().nodeSize([32, 165]);
    treeLayout(root);

    const svg = d3
      .select(container)
      .append("svg")
      .attr("width", width)
      .attr("height", height)
      .style("display", "block")
      .style("cursor", "grab");

    const zoomLayer = svg.append("g");

    zoomBehavior = d3
      .zoom()
      .scaleExtent([0.35, 2.5])
      .on("zoom", (event) => {
        lastTransform = event.transform;
        zoomLayer.attr("transform", event.transform);
      });

    svg.call(zoomBehavior);
    svgSelection = svg;

    const treeKey = `${nodes.length}:${nodes[0].id}:${(nodes[0].event && nodes[0].event.name) || ""}`;
    if (!lastTransform || treeKey !== lastTreeKey) {
      lastTransform = fitTransform(root, width, height);
      lastTreeKey = treeKey;
    }
    svg.call(zoomBehavior.transform, lastTransform);

    zoomLayer
      .selectAll("path.link")
      .data(root.links())
      .join("path")
      .attr("fill", "none")
      .attr("stroke", "#D7CEC4")
      .attr("stroke-width", 1.6)
      .attr(
        "d",
        d3
          .linkHorizontal()
          .x((d) => d.y)
          .y((d) => d.x)
      );

    const nodeG = zoomLayer
      .selectAll("g.node")
      .data(root.descendants())
      .join("g")
      .attr("transform", (d) => `translate(${d.y},${d.x})`)
      .style("cursor", "pointer")
      .on("click", (evt, d) => {
        evt.stopPropagation();
        onSelect(d.data.id);
      })
      .on("mouseenter", (evt, d) => showTooltip(tooltipEl, evt, d.data))
      .on("mousemove", (evt, d) => showTooltip(tooltipEl, evt, d.data))
      .on("mouseleave", () => hideTooltip(tooltipEl));

    nodeG
      .append("circle")
      .attr("r", (d) => (d.data.id === selectedId ? 8.5 : 6))
      .attr("fill", (d) => nodeColor(d.data))
      .attr("stroke", (d) => (d.data.id === selectedId ? "#1B339C" : "#FFFFFF"))
      .attr("stroke-width", (d) => (d.data.id === selectedId ? 3 : 1.5));

    nodeG
      .append("text")
      .attr("dy", (d) => (d.depth > 0 && d.children ? "-0.85em" : "0.32em"))
      .attr("x", (d) => (d.depth === 0 ? -11 : d.children ? 0 : 11))
      .attr("text-anchor", (d) => (d.depth === 0 ? "end" : d.children ? "middle" : "start"))
      .attr("fill", "#222222")
      .attr("font-family", "Inter, system-ui, sans-serif")
      .attr("font-size", "10.5px")
      .attr("font-weight", (d) => (d.data.id === selectedId ? "600" : "500"))
      .text((d) => shortLabel(d.data.event && d.data.event.name ? d.data.event.name : d.data.id, 18));
  }

  function resetView() {
    lastTransform = null;
  }

  return { render, resetView };
})();
