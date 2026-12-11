/* Responsive Canvas crowd map filling the panel with generous hit area and hover ring. */

window.SwarmCrowd = (() => {
  let currentStances = [];
  let targetStances = [];
  let animHandle = null;
  let personasRef = [];
  let selectedPersonaId = null;
  let hoveredPersonaId = null;
  let maxDots = 500;
  let onClickPersona = null;
  let onHoverPersona = null;
  let bounds = { minX: -1.1, maxX: 1.1, minY: -1.1, maxY: 1.1 };
  let resizeObserver = null;
  let canvasRef = null;

  function stanceToRgb(s) {
    if (s > 0.2) return [22, 163, 74]; // green: supportive
    if (s < -0.4) return [220, 38, 38]; // red: churning
    return [217, 119, 6]; // orange: undecided
  }

  function lerpColor(s) {
    const [r, g, b] = stanceToRgb(s);
    return `rgb(${r},${g},${b})`;
  }

  function computeBounds(personas) {
    if (!personas || !personas.length) return;
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const p of personas) {
      const xy = p.xy || [0, 0];
      if (xy[0] < minX) minX = xy[0];
      if (xy[0] > maxX) maxX = xy[0];
      if (xy[1] < minY) minY = xy[1];
      if (xy[1] > maxY) maxY = xy[1];
    }
    if (!Number.isFinite(minX) || maxX - minX < 1e-4) {
      minX = -1;
      maxX = 1;
    }
    if (!Number.isFinite(minY) || maxY - minY < 1e-4) {
      minY = -1;
      maxY = 1;
    }
    bounds = { minX, maxX, minY, maxY };
  }

  function mapCoords(cssWidth, cssHeight, xy) {
    const padX = 24;
    const padY = 22;
    const nx = (xy[0] - bounds.minX) / (bounds.maxX - bounds.minX);
    const ny = (xy[1] - bounds.minY) / (bounds.maxY - bounds.minY);
    return [
      padX + Math.max(0, Math.min(1, nx)) * Math.max(10, cssWidth - padX * 2),
      padY + Math.max(0, Math.min(1, ny)) * Math.max(10, cssHeight - padY * 2),
    ];
  }

  function syncCanvasSize(canvas) {
    const parent = canvas.parentElement;
    if (!parent) return { w: 500, h: 360 };
    const rect = parent.getBoundingClientRect();
    const cssW = Math.max(240, Math.floor(rect.width || 500));
    const cssH = Math.max(240, Math.floor(rect.height || 360));
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    if (canvas.width !== cssW * dpr || canvas.height !== cssH * dpr) {
      canvas.width = cssW * dpr;
      canvas.height = cssH * dpr;
    }
    return { w: cssW, h: cssH, dpr };
  }

  function drawFrame(canvas, stances, ripplePhase = 0) {
    if (!canvas) return;
    const { w, h, dpr } = syncCanvasSize(canvas);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const limit = Math.min(maxDots, personasRef.length);
    for (let i = 0; i < limit; i++) {
      const p = personasRef[i];
      const [cx, cy] = mapCoords(w, h, p.xy || [0, 0]);
      const s = stances[i] !== undefined ? stances[i] : p.initial_stance || 0;

      if (p.is_influencer && s < -0.2 && ripplePhase > 0 && ripplePhase < 1) {
        ctx.beginPath();
        ctx.arc(cx, cy, 6 + ripplePhase * 15, 0, Math.PI * 2);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = `rgba(220, 38, 38, ${(1 - ripplePhase) * 0.65})`;
        ctx.stroke();
      }

      const radius = p.is_influencer ? 5.2 : 3.8;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fillStyle = lerpColor(s);
      ctx.fill();

      if (p.is_influencer) {
        ctx.lineWidth = 1.4;
        ctx.strokeStyle = "#B45309";
        ctx.stroke();
      }

      if (p.id === hoveredPersonaId && p.id !== selectedPersonaId) {
        ctx.beginPath();
        ctx.arc(cx, cy, radius + 3.5, 0, Math.PI * 2);
        ctx.lineWidth = 2;
        ctx.strokeStyle = "#EDA398";
        ctx.stroke();
      }

      if (p.id === selectedPersonaId) {
        ctx.beginPath();
        ctx.arc(cx, cy, radius + 4.5, 0, Math.PI * 2);
        ctx.lineWidth = 2.5;
        ctx.strokeStyle = "#1B339C";
        ctx.stroke();
      }
    }
  }

  function findNearest(canvas, clientX, clientY, maxRadiusPx) {
    if (!personasRef.length) return null;
    const rect = canvas.getBoundingClientRect();
    const mx = clientX - rect.left;
    const my = clientY - rect.top;
    let bestId = null;
    let bestD2 = maxRadiusPx * maxRadiusPx;
    const limit = Math.min(maxDots, personasRef.length);
    for (let i = 0; i < limit; i++) {
      const [cx, cy] = mapCoords(rect.width, rect.height, personasRef[i].xy || [0, 0]);
      const d2 = (mx - cx) ** 2 + (my - cy) ** 2;
      if (d2 < bestD2) {
        bestD2 = d2;
        bestId = personasRef[i].id;
      }
    }
    return bestId;
  }

  function init(canvas, personas, clickCb, hoverCb = null) {
    canvasRef = canvas;
    personasRef = personas || [];
    onClickPersona = clickCb;
    onHoverPersona = hoverCb;
    computeBounds(personasRef);
    hoveredPersonaId = null;
    syncCanvasSize(canvas);

    canvas.onclick = (evt) => {
      const bestId = findNearest(canvas, evt.clientX, evt.clientY, 26);
      if (bestId !== null && onClickPersona) {
        selectedPersonaId = bestId;
        drawFrame(canvas, targetStances.length ? targetStances : currentStances);
        onClickPersona(bestId);
      }
    };

    canvas.onmousemove = (evt) => {
      const hit = findNearest(canvas, evt.clientX, evt.clientY, 22);
      canvas.style.cursor = hit !== null ? "pointer" : "default";
      if (hit !== hoveredPersonaId) {
        hoveredPersonaId = hit;
        drawFrame(canvas, targetStances.length ? targetStances : currentStances);
        if (onHoverPersona) onHoverPersona(hit);
      }
    };

    canvas.onmouseleave = () => {
      if (hoveredPersonaId !== null) {
        hoveredPersonaId = null;
        canvas.style.cursor = "default";
        drawFrame(canvas, targetStances.length ? targetStances : currentStances);
        if (onHoverPersona) onHoverPersona(null);
      }
    };

    if (resizeObserver) resizeObserver.disconnect();
    if (typeof ResizeObserver !== "undefined" && canvas.parentElement) {
      resizeObserver = new ResizeObserver(() => {
        drawFrame(canvasRef, targetStances.length ? targetStances : currentStances);
      });
      resizeObserver.observe(canvas.parentElement);
    }
  }

  function setState(canvas, newStances, instant = false) {
    targetStances = Array.from(newStances || []);
    if (!currentStances.length || currentStances.length !== targetStances.length || instant) {
      currentStances = targetStances.slice();
      drawFrame(canvas, currentStances);
      return;
    }

    if (animHandle) cancelAnimationFrame(animHandle);
    const startStances = currentStances.slice();
    const startTime = performance.now();
    const duration = 280;

    function step(now) {
      const t = Math.min(1, (now - startTime) / duration);
      const interp = startStances.map((v, i) => v + (targetStances[i] - v) * t);
      currentStances = interp;
      drawFrame(canvas, interp, t);
      if (t < 1) {
        animHandle = requestAnimationFrame(step);
      }
    }
    animHandle = requestAnimationFrame(step);
  }

  function setMaxDots(canvas, n) {
    maxDots = n;
    drawFrame(canvas, targetStances.length ? targetStances : currentStances);
  }

  function setSelectedPersona(canvas, pid) {
    selectedPersonaId = pid;
    drawFrame(canvas, targetStances.length ? targetStances : currentStances);
  }

  return { init, setState, setMaxDots, setSelectedPersona };
})();
