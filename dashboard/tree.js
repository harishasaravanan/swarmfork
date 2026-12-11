/* Interactive scenario tree renderer (vendored D3 with indented text fallback). */

window.SwarmTree = (() => {
  function nodeColor(node) {
    if (node.metrics && node.metrics.disaster) return "#ef4444";
    const r = node.metrics ? node.metrics.value_r : 0;
    if (r >= 0.25) return "#10b981";
    if (r >= 0.0) return "#f59e0b";
    return "#ef4444";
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
        `[${node.id}] ${title} | A:${Math.round((m.approval || 0) * 100)}% ` +
        `C:${Math.round((m.churn || 0) * 100)}% P:${(m.polarization || 0).toFixed(2)} ` +
        `R:${(m.value_r || 0).toFixed(2)}`;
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

  function render(container, nodes, selectedId, onSelect, forceTextFallback = false) {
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
    const width = Math.max(660, container.clientWidth || 680);
    const height = Math.max(430, Math.min(760, nodes.length * 16 + 80));
    const margin = { top: 20, right: 160, bottom: 20, left: 48 };

    const d3 = window.d3;
    const root = d3.hierarchy(rootData);
    const treeLayout = d3.tree().size([height - margin.top - margin.bottom, width - margin.left - margin.right]);
    treeLayout(root);

    const svg = d3
      .select(container)
      .append("svg")
      .attr("width", width)
      .attr("height", height);

    const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

    g.selectAll("path.link")
      .data(root.links())
      .join("path")
      .attr("fill", "none")
      .attr("stroke", "#475569")
      .attr("stroke-width", 1.5)
      .attr(
        "d",
        d3
          .linkHorizontal()
          .x((d) => d.y)
          .y((d) => d.x)
      );

    const nodeG = g
      .selectAll("g.node")
      .data(root.descendants())
      .join("g")
      .attr("transform", (d) => `translate(${d.y},${d.x})`)
      .style("cursor", "pointer")
      .on("click", (_, d) => onSelect(d.data.id));

    nodeG
      .append("circle")
      .attr("r", (d) => (d.data.id === selectedId ? 8 : 6))
      .attr("fill", (d) => nodeColor(d.data))
      .attr("stroke", (d) => (d.data.id === selectedId ? "#38bdf8" : "#0f172a"))
      .attr("stroke-width", (d) => (d.data.id === selectedId ? 3 : 1.5));

    nodeG
      .append("text")
      .attr("dy", "0.31em")
      .attr("x", (d) => (d.children ? -10 : 10))
      .attr("text-anchor", (d) => (d.children ? "end" : "start"))
      .attr("fill", "#e2e8f0")
      .attr("font-size", "10px")
      .text((d) => {
        const m = d.data.metrics || {};
        const name = (d.data.event && d.data.event.name) || d.data.id;
        const shortName = name.length > 22 ? name.slice(0, 21) + "…" : name;
        const a = Math.round((m.approval || 0) * 100);
        const c = Math.round((m.churn || 0) * 100);
        const p = (m.polarization || 0).toFixed(2);
        return `${shortName} (${a}%/${c}%/${p})`;
      });
  }

  return { render };
})();
