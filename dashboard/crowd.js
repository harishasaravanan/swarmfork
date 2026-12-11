/* 500-dot Canvas crowd map with smooth color tween and 200-dot fallback (SAD §7.13). */

window.SwarmCrowd = (() => {
  let currentStances = [];
  let targetStances = [];
  let animHandle = null;
  let personasRef = [];
  let selectedPersonaId = null;
  let maxDots = 500;
  let onClickPersona = null;

  function stanceToRgb(s) {
    if (s > 0.2) return [16, 185, 129]; // emerald: approves
    if (s < -0.4) return [239, 68, 68]; // crimson: churns
    return [148, 163, 184]; // grey: neutral
  }

  function lerpColor(s) {
    const [r, g, b] = stanceToRgb(s);
    return `rgb(${r},${g},${b})`;
  }

  function mapCoords(canvas, xy) {
    const pad = 24;
    const w = canvas.width;
    const h = canvas.height;
    const nx = (xy[0] + 1.2) / 2.4;
    const ny = (xy[1] + 1.2) / 2.4;
    return [
      pad + Math.max(0, Math.min(1, nx)) * (w - pad * 2),
      pad + Math.max(0, Math.min(1, ny)) * (h - pad * 2),
    ];
  }

  function drawFrame(canvas, stances, ripplePhase = 0) {
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const limit = Math.min(maxDots, personasRef.length);
    for (let i = 0; i < limit; i++) {
      const p = personasRef[i];
      const [cx, cy] = mapCoords(canvas, p.xy || [0, 0]);
      const s = stances[i] !== undefined ? stances[i] : p.initial_stance || 0;

      // Tier-3 viral ripple ring when a top-5% influencer flips negative during transition.
      if (p.is_influencer && s < -0.2 && ripplePhase > 0 && ripplePhase < 1) {
        ctx.beginPath();
        ctx.arc(cx, cy, 6 + ripplePhase * 14, 0, Math.PI * 2);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = `rgba(239, 68, 68, ${(1 - ripplePhase) * 0.7})`;
        ctx.stroke();
      }

      ctx.beginPath();
      const radius = p.is_influencer ? 5.2 : 3.5;
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fillStyle = lerpColor(s);
      ctx.fill();

      if (p.is_influencer) {
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = "#facc15";
        ctx.stroke();
      }
      if (p.id === selectedPersonaId) {
        ctx.beginPath();
        ctx.arc(cx, cy, radius + 3.5, 0, Math.PI * 2);
        ctx.lineWidth = 2;
        ctx.strokeStyle = "#38bdf8";
        ctx.stroke();
      }
    }
  }

  function init(canvas, personas, clickCb) {
    personasRef = personas || [];
    onClickPersona = clickCb;
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(480, Math.floor(rect.width || 560));
    canvas.height = 360;

    canvas.onclick = (evt) => {
      if (!personasRef.length) return;
      const r = canvas.getBoundingClientRect();
      const mx = ((evt.clientX - r.left) / r.width) * canvas.width;
      const my = ((evt.clientY - r.top) / r.height) * canvas.height;
      let bestId = null;
      let bestDist = 18 * 18;
      const limit = Math.min(maxDots, personasRef.length);
      for (let i = 0; i < limit; i++) {
        const [cx, cy] = mapCoords(canvas, personasRef[i].xy || [0, 0]);
        const d2 = (mx - cx) ** 2 + (my - cy) ** 2;
        if (d2 < bestDist) {
          bestDist = d2;
          bestId = personasRef[i].id;
        }
      }
      if (bestId !== null && onClickPersona) {
        selectedPersonaId = bestId;
        drawFrame(canvas, targetStances.length ? targetStances : currentStances);
        onClickPersona(bestId);
      }
    };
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
