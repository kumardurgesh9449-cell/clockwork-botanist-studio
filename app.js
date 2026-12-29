(() => {
  /* =========================================================
     1. Accessible Studio Tabs (Arrow roving focus + hidden)
     ========================================================= */
  const tabs = Array.from(document.querySelectorAll('.studio-tablist [role="tab"]'));
  const panels = new Map(
    tabs.map((tab) => [tab, document.querySelector(`[aria-labelledby="${tab.id}"]`)])
  );

  function selectTab(nextTab, moveFocus = false) {
    for (const tab of tabs) {
      const active = tab === nextTab;
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
      const panel = panels.get(tab);
      if (panel) panel.hidden = !active;
    }
    nextTab.scrollIntoView({ block: "nearest", inline: "nearest" });
    if (moveFocus) {
      nextTab.focus();
    }
  }

  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectTab(tab, false));
    tab.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        selectTab(tabs[(idx + 1) % tabs.length], true);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        selectTab(tabs[(idx - 1 + tabs.length) % tabs.length], true);
      } else if (e.key === "Home") {
        e.preventDefault();
        selectTab(tabs[0], true);
      } else if (e.key === "End") {
        e.preventDefault();
        selectTab(tabs[tabs.length - 1], true);
      }
    });
  });

  /* Shared Web Audio context & range progress helper */
  let sharedAudioCtx = null;
  function getAudioContext() {
    if (!sharedAudioCtx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      sharedAudioCtx = new AudioCtx();
    }
    if (sharedAudioCtx.state === "suspended") {
      sharedAudioCtx.resume();
    }
    return sharedAudioCtx;
  }

  function syncRangeProgress(input) {
    if (!CSS.supports("accent-color", "auto")) {
      const min = Number(input.min || 0);
      const max = Number(input.max || 100);
      const pct = ((Number(input.value) - min) / (max - min)) * 100;
      input.style.setProperty("--progress", `${pct}%`);
    }
  }

  function wireCopyButton(btnId, textId, feedbackId) {
    const btn = document.getElementById(btnId);
    const box = document.getElementById(textId);
    const msg = document.getElementById(feedbackId);
    if (!btn || !box || !msg) return;
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(box.value);
        msg.textContent = "Copied post to clipboard.";
      } catch {
        box.select();
        msg.textContent = "Selected text—press Ctrl+C to copy.";
      }
    });
  }

  /* =========================================================
     2. Issue #02: JANKO-CRETE Isomorphic Synth & Trefoil Scope
     ========================================================= */
  const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
  const MODE_INTERVALS = {
    dorian: [0, 2, 3, 5, 7, 9, 10, 12],
    lydian: [0, 2, 4, 6, 7, 9, 11, 12],
    minorPent: [0, 3, 5, 7, 10, 12, 15, 17]
  };

  // Janko-inspired isomorphic layout: whole-tone steps (+2 semitones) across columns,
  // +1 semitone offset on middle staggered row, +12 semitones octave step across rows.
  const JANKO_ROWS = [
    { keys: ["1", "2", "3", "4", "5", "6", "7", "8"], baseMidi: 60, offset: false },
    { keys: ["Q", "W", "E", "R", "T", "Y", "U", "I"], baseMidi: 53, offset: true },
    { keys: ["A", "S", "D", "F", "G", "H", "J", "K"], baseMidi: 48, offset: false }
  ];

  const jankoGrid = document.getElementById("janko-grid");
  const jankoScale = document.getElementById("janko-scale");
  const jankoCutoff = document.getElementById("janko-cutoff");
  const jankoCutoffVal = document.getElementById("janko-cutoff-val");
  const jankoEcho = document.getElementById("janko-echo");
  const jankoEchoVal = document.getElementById("janko-echo-val");
  const jankoVol = document.getElementById("janko-vol");
  const jankoVolVal = document.getElementById("janko-vol-val");
  const jankoDriftBtn = document.getElementById("janko-drift-btn");
  const jankoScopeBtn = document.getElementById("janko-scope-btn");
  const jankoStatus = document.getElementById("janko-status");
  const trefoilCanvas = document.getElementById("trefoil-canvas");

  const padByKey = new Map();
  const allPads = [];
  let jankoMaster = null;
  let jankoFilter = null;
  let jankoDelay = null;
  let jankoFeedback = null;
  let driftTimer = null;
  let driftIndex = 0;
  let scopePaused = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let scopeAngle = 0.4;
  let lastFreqHz = 261.63;
  let scopeEnergy = 0.25;
  let scopeRaf = null;

  function midiToFreq(midi) {
    return 440 * Math.pow(2, (midi - 69) / 12);
  }

  function midiToLabel(midi) {
    const note = NOTE_NAMES[midi % 12];
    const octave = Math.floor(midi / 12) - 1;
    return `${note}${octave}`;
  }

  function ensureJankoBus(ctx) {
    if (jankoMaster) return;
    jankoFilter = ctx.createBiquadFilter();
    jankoFilter.type = "lowpass";
    jankoFilter.frequency.value = Number(jankoCutoff.value);
    jankoFilter.Q.value = 3.2;

    jankoDelay = ctx.createDelay(1.0);
    jankoDelay.delayTime.value = 0.28;

    jankoFeedback = ctx.createGain();
    jankoFeedback.gain.value = Number(jankoEcho.value) / 100;

    jankoMaster = ctx.createGain();
    jankoMaster.gain.value = Number(jankoVol.value) / 100;

    jankoFilter.connect(jankoMaster);
    jankoFilter.connect(jankoDelay);
    jankoDelay.connect(jankoFeedback);
    jankoFeedback.connect(jankoDelay);
    jankoDelay.connect(jankoMaster);
    jankoMaster.connect(ctx.destination);
  }

  function triggerJankoNote(midi, label, padEl) {
    const ctx = getAudioContext();
    ensureJankoBus(ctx);

    const freq = midiToFreq(midi);
    const now = ctx.currentTime;
    const oscA = ctx.createOscillator();
    const oscB = ctx.createOscillator();
    const voiceEnv = ctx.createGain();

    oscA.type = "sine";
    oscB.type = "triangle";
    oscA.frequency.setValueAtTime(freq, now);
    oscB.frequency.setValueAtTime(freq * 1.004, now);

    voiceEnv.gain.setValueAtTime(0.0001, now);
    voiceEnv.gain.linearRampToValueAtTime(0.45, now + 0.025);
    voiceEnv.gain.exponentialRampToValueAtTime(0.0008, now + 0.72);

    oscA.connect(voiceEnv);
    oscB.connect(voiceEnv);
    voiceEnv.connect(jankoFilter);

    oscA.start(now);
    oscB.start(now);
    oscA.stop(now + 0.75);
    oscB.stop(now + 0.75);

    lastFreqHz = freq;
    scopeEnergy = 1.0;

    if (padEl) {
      padEl.classList.add("is-active");
      window.setTimeout(() => padEl.classList.remove("is-active"), 240);
    }

    jankoStatus.textContent = `Sounded ${label} (${freq.toFixed(1)} Hz) · Lowpass ${jankoCutoff.value} Hz · Web Audio DSP`;
    drawTrefoilFrame();
  }

  if (jankoGrid) {
    JANKO_ROWS.forEach((row) => {
      const rowEl = document.createElement("div");
      rowEl.className = row.offset ? "janko-row is-offset" : "janko-row";
      row.keys.forEach((keyLabel, colIdx) => {
        const midi = row.baseMidi + colIdx * 2 + (row.offset ? 1 : 0);
        const label = midiToLabel(midi);
        const pad = document.createElement("button");
        pad.type = "button";
        pad.className = label.includes("#") ? "janko-pad is-accidental" : "janko-pad";
        pad.setAttribute("aria-label", `Play note ${label}, key ${keyLabel}`);

        const noteSpan = document.createElement("span");
        noteSpan.className = "pad-note";
        noteSpan.textContent = label;

        const keySpan = document.createElement("span");
        keySpan.className = "pad-key";
        keySpan.textContent = keyLabel;

        pad.append(noteSpan, keySpan);
        pad.addEventListener("pointerdown", () => triggerJankoNote(midi, label, pad));
        pad.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            triggerJankoNote(midi, label, pad);
          }
        });

        rowEl.appendChild(pad);
        padByKey.set(keyLabel.toLowerCase(), { midi, label, pad });
        allPads.push({ midi, label, pad });
      });
      jankoGrid.appendChild(rowEl);
    });
  }

  document.addEventListener("keydown", (e) => {
    const activePanel = document.getElementById("panel-issue-02");
    if (!activePanel || activePanel.hidden) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.repeat || e.metaKey || e.ctrlKey || e.altKey) return;
    const hit = padByKey.get(e.key.toLowerCase());
    if (hit) {
      triggerJankoNote(hit.midi, hit.label, hit.pad);
    }
  });

  function stopDrift() {
    if (driftTimer !== null) {
      window.clearInterval(driftTimer);
      driftTimer = null;
    }
    if (jankoDriftBtn) {
      jankoDriftBtn.textContent = "Start Botanical Drift";
      jankoDriftBtn.classList.remove("is-running");
    }
  }

  function startDrift() {
    stopDrift();
    if (jankoDriftBtn) {
      jankoDriftBtn.textContent = "Stop Botanical Drift";
      jankoDriftBtn.classList.add("is-running");
    }
    const tick = () => {
      const intervals = MODE_INTERVALS[jankoScale.value] || MODE_INTERVALS.dorian;
      const step = intervals[driftIndex % intervals.length];
      const midi = 60 + step;
      const label = midiToLabel(midi);
      const matchingPad = allPads.find((p) => p.midi === midi)?.pad || allPads[driftIndex % allPads.length]?.pad;
      triggerJankoNote(midi, label, matchingPad);
      driftIndex += (driftIndex % 3 === 0 ? 2 : 1);
    };
    tick();
    driftTimer = window.setInterval(tick, 680);
  }

  if (jankoDriftBtn) {
    jankoDriftBtn.addEventListener("click", () => {
      if (driftTimer !== null) {
        stopDrift();
        jankoStatus.textContent = "Botanical Drift stopped.";
      } else {
        startDrift();
      }
    });
  }

  function drawTrefoilFrame() {
    if (!trefoilCanvas) return;
    const ctx2d = trefoilCanvas.getContext("2d");
    if (!ctx2d) return;
    const w = trefoilCanvas.width;
    const h = trefoilCanvas.height;

    ctx2d.fillStyle = "#080a0d";
    ctx2d.fillRect(0, 0, w, h);

    // Subtle grid lines
    ctx2d.strokeStyle = "#19212a";
    ctx2d.lineWidth = 1;
    ctx2d.beginPath();
    ctx2d.moveTo(0, h / 2);
    ctx2d.lineTo(w, h / 2);
    ctx2d.moveTo(w / 2, 0);
    ctx2d.lineTo(w / 2, h);
    ctx2d.stroke();

    const cutoffNorm = Number(jankoCutoff.value) / 4200;
    const pitchTwist = (lastFreqHz / 440) * 0.65;
    const scale = Math.min(w, h) * (0.145 + scopeEnergy * 0.025);
    const steps = 220;

    ctx2d.lineWidth = 2.2;
    for (let pass = 0; pass < 2; pass += 1) {
      ctx2d.beginPath();
      ctx2d.strokeStyle = pass === 0 ? "#52e5b2" : "#e69d45";
      const phaseOffset = pass * 0.14;
      for (let i = 0; i <= steps; i += 1) {
        const t = (i / steps) * Math.PI * 2;
        const x3 = Math.sin(t) + 2 * Math.sin(2 * t);
        const y3 = Math.cos(t) - 2 * Math.cos(2 * t);
        const z3 = -Math.sin(3 * t) * (0.85 + cutoffNorm * 0.65);

        const rot = scopeAngle + phaseOffset + pitchTwist * 0.2;
        const xr = x3 * Math.cos(rot) - z3 * Math.sin(rot);
        const zr = x3 * Math.sin(rot) + z3 * Math.cos(rot);
        const perspective = 1 / (1 - zr * 0.08);

        const px = w / 2 + xr * scale * perspective;
        const py = h / 2 + y3 * scale * perspective;
        if (i === 0) ctx2d.moveTo(px, py);
        else ctx2d.lineTo(px, py);
      }
      ctx2d.stroke();
    }
  }

  function animateScope() {
    if (scopePaused) {
      scopeRaf = null;
      return;
    }
    scopeAngle += 0.008;
    scopeEnergy = Math.max(0.25, scopeEnergy * 0.96);
    drawTrefoilFrame();
    scopeRaf = window.requestAnimationFrame(animateScope);
  }

  if (jankoScopeBtn) {
    jankoScopeBtn.textContent = scopePaused ? "Resume Scope" : "Pause Scope";
    jankoScopeBtn.addEventListener("click", () => {
      scopePaused = !scopePaused;
      jankoScopeBtn.textContent = scopePaused ? "Resume Scope" : "Pause Scope";
      if (!scopePaused && !scopeRaf) {
        animateScope();
      }
    });
  }

  if (jankoCutoff) {
    syncRangeProgress(jankoCutoff);
    jankoCutoff.addEventListener("input", () => {
      jankoCutoffVal.textContent = jankoCutoff.value;
      syncRangeProgress(jankoCutoff);
      if (jankoFilter && sharedAudioCtx) {
        jankoFilter.frequency.setValueAtTime(Number(jankoCutoff.value), sharedAudioCtx.currentTime);
      }
      drawTrefoilFrame();
    });
  }

  if (jankoEcho) {
    syncRangeProgress(jankoEcho);
    jankoEcho.addEventListener("input", () => {
      jankoEchoVal.textContent = jankoEcho.value;
      syncRangeProgress(jankoEcho);
      if (jankoFeedback && sharedAudioCtx) {
        jankoFeedback.gain.setValueAtTime(Number(jankoEcho.value) / 100, sharedAudioCtx.currentTime);
      }
    });
  }

  if (jankoVol) {
    syncRangeProgress(jankoVol);
    jankoVol.addEventListener("input", () => {
      jankoVolVal.textContent = jankoVol.value;
      syncRangeProgress(jankoVol);
      if (jankoMaster && sharedAudioCtx) {
        jankoMaster.gain.setValueAtTime(Number(jankoVol.value) / 100, sharedAudioCtx.currentTime);
      }
    });
  }

  wireCopyButton("copy-draft-02-btn", "social-draft-02", "copy-feedback-02");
  drawTrefoilFrame();
  if (!scopePaused) animateScope();

  /* =========================================================
     3. Issue #01: CHROMATONE-84 Typographic Chiptune Synth
     ========================================================= */
  const PRESETS = {
    carol: `const carol = [1984, "chimes", "phosphor"];\nfor (let step of carol) {\n  emit(step, "mint"); // magic inside the brick\n}`,
    shell: `function shellvetica(glyph) {\n  if (glyph === 84) return "copper";\n  return glyph + 12;\n}`,
    lattice: `let pulse = 0;\nwhile (pulse < 16) {\n  yield "botany" + pulse;\n  pulse = pulse + 1;\n}`
  };

  const SCALE_HZ = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0];
  const KEYWORDS = new Set(["const", "let", "var", "for", "of", "in", "if", "else", "return", "function", "while", "yield"]);

  const codeInput = document.getElementById("code-input");
  const chromaStage = document.getElementById("chroma-stage");
  const stepStrip = document.getElementById("step-strip");
  const presetSelect = document.getElementById("preset-select");
  const waveSelect = document.getElementById("wave-select");
  const tempoRange = document.getElementById("tempo-range");
  const tempoVal = document.getElementById("tempo-val");
  const volRange = document.getElementById("vol-range");
  const volVal = document.getElementById("vol-val");
  const playBtn = document.getElementById("play-btn");
  const stepBtn = document.getElementById("step-btn");
  const synthStatus = document.getElementById("synth-status");

  let timerId = null;
  let isPlaying = false;
  let currentStep = 0;
  let tokens = [];

  function tokenize(source) {
    const regex = /("[^"]*"|'[^']*'|\b\d+\b|\b[A-Za-z_]\w*\b|[{}()[\].,;=+\-*/<>]+|\s+|.)/g;
    const result = [];
    let match;
    while ((match = regex.exec(source)) !== null) {
      const value = match[0];
      let cls = "tok-plain";
      if (/^["']/.test(value)) cls = "tok-str";
      else if (/^\d+$/.test(value)) cls = "tok-num";
      else if (KEYWORDS.has(value)) cls = "tok-kw";
      else if (/^[{}()[\].,;=+\-*/<>]+$/.test(value)) cls = "tok-sym";
      result.push({ value, cls, playable: !/^\s+$/.test(value) });
    }
    return result;
  }

  function getPlayableTokens() {
    return tokens.filter((t) => t.playable);
  }

  function renderStepStrip() {
    if (!stepStrip) return;
    const playable = getPlayableTokens();
    const cells = [];
    for (let i = 0; i < 16; i += 1) {
      const cell = document.createElement("div");
      cell.className = "step-cell";
      const tok = playable.length ? playable[i % playable.length] : null;
      cell.textContent = tok ? tok.value.slice(0, 3) : "--";
      cells.push(cell);
    }
    stepStrip.replaceChildren(...cells);
  }

  function renderTokens() {
    if (!codeInput || !chromaStage) return;
    tokens = tokenize(codeInput.value);
    const codeEl = document.createElement("code");
    let playIdx = 0;
    tokens.forEach((tok) => {
      const span = document.createElement("span");
      span.className = tok.cls;
      span.textContent = tok.value;
      if (tok.playable) {
        span.dataset.playIdx = String(playIdx);
        playIdx += 1;
      }
      codeEl.appendChild(span);
    });
    chromaStage.replaceChildren(codeEl);
    renderStepStrip();
  }

  function tokenToFreq(tok) {
    let hash = 0;
    for (let i = 0; i < tok.value.length; i += 1) {
      hash = (hash * 31 + tok.value.charCodeAt(i)) >>> 0;
    }
    const base = SCALE_HZ[hash % SCALE_HZ.length];
    if (tok.cls === "tok-kw") return base * 0.5;
    if (tok.cls === "tok-num") return base * 1.5;
    return base;
  }

  function playNote(tok) {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    const vol = Number(volRange.value) / 100;
    const freq = tokenToFreq(tok);

    osc.type = waveSelect.value;
    osc.frequency.setValueAtTime(freq, now);

    gain.gain.setValueAtTime(Math.max(0.001, vol * 0.35), now);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.16);

    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.17);
    return freq;
  }

  function advanceStep() {
    const playable = getPlayableTokens();
    if (!playable.length) return;
    const idx = currentStep % playable.length;
    const tok = playable[idx];
    const freq = playNote(tok);

    chromaStage.querySelectorAll(".tok-active").forEach((el) => el.classList.remove("tok-active"));
    const activeEl = chromaStage.querySelector(`[data-play-idx="${idx}"]`);
    if (activeEl) activeEl.classList.add("tok-active");

    const stripCells = stepStrip.querySelectorAll(".step-cell");
    stripCells.forEach((c, i) => {
      c.classList.toggle("is-current", i === currentStep % 16);
    });

    synthStatus.textContent = `Step ${(currentStep % 16) + 1}: token "${tok.value}" -> ${freq.toFixed(1)} Hz (${waveSelect.value})`;
    currentStep += 1;
  }

  function startPlayback() {
    if (isPlaying) return;
    isPlaying = true;
    playBtn.classList.add("is-running");
    playBtn.textContent = "Stop Chip";
    const intervalMs = Math.round((60 / Number(tempoRange.value)) * 500);
    advanceStep();
    timerId = window.setInterval(advanceStep, intervalMs);
  }

  function stopPlayback() {
    isPlaying = false;
    if (playBtn) {
      playBtn.classList.remove("is-running");
      playBtn.textContent = "Play Chip";
    }
    if (timerId !== null) {
      window.clearInterval(timerId);
      timerId = null;
    }
    if (synthStatus) synthStatus.textContent = "Stopped.";
  }

  if (playBtn) {
    playBtn.addEventListener("click", () => {
      if (isPlaying) stopPlayback();
      else startPlayback();
    });
  }

  if (stepBtn) {
    stepBtn.addEventListener("click", () => {
      stopPlayback();
      advanceStep();
    });
  }

  if (codeInput) {
    codeInput.addEventListener("input", () => {
      currentStep = 0;
      renderTokens();
    });
  }

  if (presetSelect) {
    presetSelect.addEventListener("change", () => {
      stopPlayback();
      codeInput.value = PRESETS[presetSelect.value] || PRESETS.carol;
      currentStep = 0;
      renderTokens();
      const label = presetSelect.options[presetSelect.selectedIndex]?.text || presetSelect.value;
      synthStatus.textContent = `Loaded preset "${label}". Press Play Chip or Step One Note.`;
    });
  }

  if (tempoRange) {
    syncRangeProgress(tempoRange);
    tempoRange.addEventListener("input", () => {
      tempoVal.textContent = tempoRange.value;
      syncRangeProgress(tempoRange);
      if (isPlaying) {
        stopPlayback();
        startPlayback();
      }
    });
  }

  if (volRange) {
    syncRangeProgress(volRange);
    volRange.addEventListener("input", () => {
      volVal.textContent = volRange.value;
      syncRangeProgress(volRange);
    });
  }

  wireCopyButton("copy-draft-btn", "social-draft", "copy-feedback");
  renderTokens();

  /* =========================================================
     4. Issue #03: CASSETTE-86 Call-Tree Color-Wheel Synth
     ========================================================= */
  const c86Rule = document.getElementById("c86-rule");
  const c86Alpha = document.getElementById("c86-alpha");
  const c86AlphaVal = document.getElementById("c86-alpha-val");
  const c86Warmth = document.getElementById("c86-warmth");
  const c86WarmthVal = document.getElementById("c86-warmth-val");
  const c86Flutter = document.getElementById("c86-flutter");
  const c86FlutterVal = document.getElementById("c86-flutter-val");
  const c86PlayBtn = document.getElementById("c86-play-btn");
  const c86ShareBtn = document.getElementById("c86-share-btn");
  const c86Canvas = document.getElementById("c86-canvas");
  const c86Status = document.getElementById("c86-status");

  const TREE_RULES = {
    arpeggio: [0, 3, 7, 10, 12, 7, 3, 5],
    polyrhythm: [0, 7, 5, 12, 3, 10, 7, 15],
    flutter: [0, 2, 7, 9, 11, 7, 4, 2]
  };

  let c86Timer = null;
  let c86Step = 0;

  function drawCallTree(activeIdx = -1) {
    if (!c86Canvas) return;
    const ctx2d = c86Canvas.getContext("2d");
    if (!ctx2d) return;
    const w = c86Canvas.width;
    const h = c86Canvas.height;

    ctx2d.fillStyle = "#080a0d";
    ctx2d.fillRect(0, 0, w, h);

    const alpha = Number(c86Alpha?.value || 62) / 100;
    const nodes = [];
    const intervals = TREE_RULES[c86Rule?.value || "arpeggio"] || TREE_RULES.arpeggio;

    function buildBranch(x, y, depth, hueStart, hueSpan, idxOffset) {
      if (depth > 3) return;
      const nodeIdx = nodes.length;
      const isLit = nodeIdx % intervals.length === activeIdx;
      nodes.push({ x, y, hue: hueStart, isLit, depth });
      if (depth === 3) return;

      const spread = (w * 0.23) / Math.pow(1.75, depth);
      const nextY = y + 66;
      const leftHue = hueStart;
      const rightHue = (hueStart + hueSpan * alpha) % 360;

      ctx2d.strokeStyle = `hsla(${hueStart}, 75%, ${isLit ? 68 : 42}%, ${isLit ? 0.95 : 0.45})`;
      ctx2d.lineWidth = isLit ? 2.6 : 1.5;
      ctx2d.beginPath();
      ctx2d.moveTo(x, y);
      ctx2d.lineTo(x - spread, nextY);
      ctx2d.moveTo(x, y);
      ctx2d.lineTo(x + spread, nextY);
      ctx2d.stroke();

      buildBranch(x - spread, nextY, depth + 1, leftHue, hueSpan * 0.55, idxOffset + 1);
      buildBranch(x + spread, nextY, depth + 1, rightHue, hueSpan * 0.55, idxOffset + 2);
    }

    buildBranch(w / 2, 34, 0, 155, 220, 0);

    nodes.forEach((n) => {
      ctx2d.beginPath();
      ctx2d.arc(n.x, n.y, n.isLit ? 8 : 5, 0, Math.PI * 2);
      ctx2d.fillStyle = `hsl(${n.hue}, 82%, ${n.isLit ? 72 : 48}%)`;
      ctx2d.fill();
    });
  }

  function playCassetteStep() {
    const intervals = TREE_RULES[c86Rule.value] || TREE_RULES.arpeggio;
    const semitone = intervals[c86Step % intervals.length];
    const midi = 55 + semitone;
    const freq = midiToFreq(midi);
    const ctx = getAudioContext();
    const now = ctx.currentTime;

    const osc = ctx.createOscillator();
    const lfo = ctx.createOscillator();
    const lfoGain = ctx.createGain();
    const filter = ctx.createBiquadFilter();
    const gain = ctx.createGain();

    osc.type = "triangle";
    osc.frequency.setValueAtTime(freq, now);

    lfo.type = "sine";
    lfo.frequency.setValueAtTime(4.2, now);
    lfoGain.gain.setValueAtTime((Number(c86Flutter.value) / 100) * 14, now);
    lfo.connect(lfoGain);
    lfoGain.connect(osc.frequency);

    filter.type = "lowpass";
    filter.frequency.setValueAtTime(Number(c86Warmth.value), now);

    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(0.24, now + 0.03);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.42);

    osc.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);

    osc.start(now);
    lfo.start(now);
    osc.stop(now + 0.44);
    lfo.stop(now + 0.44);

    const activeIdx = c86Step % intervals.length;
    drawCallTree(activeIdx);
    c86Status.textContent = `Branch ${activeIdx + 1}/${intervals.length}: ${midiToLabel(midi)} (${freq.toFixed(1)} Hz) · α=${(Number(c86Alpha.value) / 100).toFixed(2)}`;
    c86Step += 1;
  }

  function stopCassetteTree() {
    if (c86Timer !== null) {
      window.clearInterval(c86Timer);
      c86Timer = null;
    }
    if (c86PlayBtn) {
      c86PlayBtn.textContent = "Play Tree";
      c86PlayBtn.classList.remove("is-running");
    }
  }

  if (c86PlayBtn) {
    c86PlayBtn.addEventListener("click", () => {
      if (c86Timer !== null) {
        stopCassetteTree();
        c86Status.textContent = "Cassette tree stopped.";
      } else {
        c86PlayBtn.textContent = "Stop Tree";
        c86PlayBtn.classList.add("is-running");
        playCassetteStep();
        c86Timer = window.setInterval(playCassetteStep, 420);
      }
    });
  }

  if (c86ShareBtn) {
    c86ShareBtn.addEventListener("click", async () => {
      const hash = `#issue03=${encodeURIComponent(c86Rule.value)}:${c86Alpha.value}:${c86Warmth.value}:${c86Flutter.value}`;
      window.history.replaceState(null, "", hash);
      try {
        await navigator.clipboard.writeText(window.location.href);
        c86Status.textContent = `Patch URL copied (${hash}).`;
      } catch {
        c86Status.textContent = `Patch encoded in URL (${hash}).`;
      }
    });
  }

  if (window.location.hash.startsWith("#issue03=")) {
    const parts = decodeURIComponent(window.location.hash.slice(9)).split(":");
    if (parts.length === 4 && c86Rule && c86Alpha && c86Warmth && c86Flutter) {
      if (TREE_RULES[parts[0]]) c86Rule.value = parts[0];
      c86Alpha.value = parts[1];
      c86Warmth.value = parts[2];
      c86Flutter.value = parts[3];
    }
  }

  if (c86Alpha) {
    c86AlphaVal.textContent = (Number(c86Alpha.value) / 100).toFixed(2);
    syncRangeProgress(c86Alpha);
    c86Alpha.addEventListener("input", () => {
      c86AlphaVal.textContent = (Number(c86Alpha.value) / 100).toFixed(2);
      syncRangeProgress(c86Alpha);
      drawCallTree();
    });
  }

  if (c86Warmth) {
    c86WarmthVal.textContent = c86Warmth.value;
    syncRangeProgress(c86Warmth);
    c86Warmth.addEventListener("input", () => {
      c86WarmthVal.textContent = c86Warmth.value;
      syncRangeProgress(c86Warmth);
    });
  }

  if (c86Flutter) {
    c86FlutterVal.textContent = c86Flutter.value;
    syncRangeProgress(c86Flutter);
    c86Flutter.addEventListener("input", () => {
      c86FlutterVal.textContent = c86Flutter.value;
      syncRangeProgress(c86Flutter);
    });
  }

  wireCopyButton("copy-draft-03-btn", "social-draft-03", "copy-feedback-03");
  drawCallTree();

  /* =========================================================
     5. Issue #05: GRAIN-GLYPH Granular XY-Pad Synth
     ========================================================= */
  const ggCanvas = document.getElementById("gg-xy-canvas");
  const ggToggleBtn = document.getElementById("gg-toggle-btn");
  const ggSize = document.getElementById("gg-size");
  const ggSizeVal = document.getElementById("gg-size-val");
  const ggStatus = document.getElementById("gg-status");
  const vowelPills = Array.from(document.querySelectorAll(".vowel-pill"));

  const VOWELS = [
    { name: "OO", baseHz: 196, formantHz: 340 },
    { name: "OH", baseHz: 220, formantHz: 520 },
    { name: "AH", baseHz: 261.63, formantHz: 780 },
    { name: "EH", baseHz: 329.63, formantHz: 1450 },
    { name: "EE", baseHz: 392, formantHz: 2250 }
  ];

  let ggX = 0.5;
  let ggY = 0.5;
  let ggTimer = null;
  let ggDragging = false;
  const ggParticles = [];

  function drawGrainPad() {
    if (!ggCanvas) return;
    const ctx2d = ggCanvas.getContext("2d");
    if (!ctx2d) return;
    const w = ggCanvas.width;
    const h = ggCanvas.height;

    ctx2d.fillStyle = "#080a0d";
    ctx2d.fillRect(0, 0, w, h);

    // Subtle Minibrot-inspired concentric guide rings
    ctx2d.strokeStyle = "#19262d";
    ctx2d.lineWidth = 1;
    for (let r = 1; r <= 4; r += 1) {
      ctx2d.beginPath();
      ctx2d.arc(ggX * w, ggY * h, r * 28, 0, Math.PI * 2);
      ctx2d.stroke();
    }

    // Active crosshair
    ctx2d.strokeStyle = "#314652";
    ctx2d.beginPath();
    ctx2d.moveTo(ggX * w, 0);
    ctx2d.lineTo(ggX * w, h);
    ctx2d.moveTo(0, ggY * h);
    ctx2d.lineTo(w, ggY * h);
    ctx2d.stroke();

    // Render recent grains
    for (let i = ggParticles.length - 1; i >= 0; i -= 1) {
      const p = ggParticles[i];
      ctx2d.beginPath();
      ctx2d.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx2d.fillStyle = p.color;
      ctx2d.fill();
      p.life -= 0.05;
      if (p.life <= 0) ggParticles.splice(i, 1);
    }

    // Cursor node
    ctx2d.beginPath();
    ctx2d.arc(ggX * w, ggY * h, 8, 0, Math.PI * 2);
    ctx2d.fillStyle = "#52e5b2";
    ctx2d.fill();
  }

  function emitGrain() {
    const vIdx = Math.min(VOWELS.length - 1, Math.floor(ggX * VOWELS.length));
    const vowel = VOWELS[vIdx];
    vowelPills.forEach((el, idx) => el.classList.toggle("is-active", idx === vIdx));

    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const scatter = (1 - ggY) * 0.14;
    const pitchJitter = 1 + (Math.random() - 0.5) * scatter;
    const durSec = Number(ggSize?.value || 140) / 1000;

    const osc = ctx.createOscillator();
    const filter = ctx.createBiquadFilter();
    const gain = ctx.createGain();

    osc.type = "triangle";
    osc.frequency.setValueAtTime(vowel.baseHz * pitchJitter, now);

    filter.type = "bandpass";
    filter.frequency.setValueAtTime(vowel.formantHz * (0.9 + Math.random() * 0.2), now);
    filter.Q.value = 3.5;

    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(0.28, now + durSec * 0.35);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + durSec);

    osc.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + durSec + 0.02);

    if (ggCanvas) {
      ggParticles.push({
        x: Math.max(8, Math.min(ggCanvas.width - 8, ggX * ggCanvas.width + (Math.random() - 0.5) * 90)),
        y: Math.max(8, Math.min(ggCanvas.height - 8, ggY * ggCanvas.height + (Math.random() - 0.5) * 70)),
        r: 3 + Math.random() * 5,
        color: Math.random() > 0.5 ? "#52e5b2" : "#e69d45",
        life: 1.0
      });
      if (ggParticles.length > 28) ggParticles.shift();
      drawGrainPad();
    }

    if (ggStatus) {
      ggStatus.textContent = `Grain [${vowel.name}] ${(vowel.baseHz * pitchJitter).toFixed(1)} Hz · Formant ${vowel.formantHz} Hz · ${Math.round(durSec * 1000)} ms`;
    }
  }

  function updatePadFromPointer(e) {
    if (!ggCanvas) return;
    const rect = ggCanvas.getBoundingClientRect();
    ggX = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    ggY = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    emitGrain();
  }

  if (ggCanvas) {
    ggCanvas.addEventListener("pointerdown", (e) => {
      ggDragging = true;
      updatePadFromPointer(e);
    });
    ggCanvas.addEventListener("pointermove", (e) => {
      if (ggDragging) updatePadFromPointer(e);
    });
    window.addEventListener("pointerup", () => {
      ggDragging = false;
    });
  }

  function stopGrainCloud() {
    if (ggTimer !== null) {
      window.clearInterval(ggTimer);
      ggTimer = null;
    }
    if (ggToggleBtn) {
      ggToggleBtn.textContent = "Start Grain Cloud";
      ggToggleBtn.classList.remove("is-running");
    }
  }

  if (ggToggleBtn) {
    ggToggleBtn.addEventListener("click", () => {
      if (ggTimer !== null) {
        stopGrainCloud();
        if (ggStatus) ggStatus.textContent = "Grain cloud stopped.";
      } else {
        ggToggleBtn.textContent = "Stop Grain Cloud";
        ggToggleBtn.classList.add("is-running");
        emitGrain();
        ggTimer = window.setInterval(emitGrain, 165);
      }
    });
  }

  if (ggSize) {
    syncRangeProgress(ggSize);
    ggSize.addEventListener("input", () => {
      ggSizeVal.textContent = ggSize.value;
      syncRangeProgress(ggSize);
    });
  }

  wireCopyButton("copy-draft-05-btn", "social-draft-05", "copy-feedback-05");
  drawGrainPad();

  /* =========================================================
     6. Issue #06: AETHER-LOOM 3-Ring Harmonic Orrery Synth
     ========================================================= */
  const loomCanvas = document.getElementById("loom-canvas");
  const loomToggleBtn = document.getElementById("loom-toggle-btn");
  const loomSpeed = document.getElementById("loom-speed");
  const loomSpeedVal = document.getElementById("loom-speed-val");
  const loomRoot = document.getElementById("loom-root");
  const loomRootVal = document.getElementById("loom-root-val");
  const loomStatus = document.getElementById("loom-status");

  const LOOM_RINGS = [
    { name: "Brass", r: 118, ratio: 1.0, rate: 0.013, angle: 0.3, color: "#e69d45", lastRev: 0 },
    { name: "Mint", r: 84, ratio: 1.5, rate: -0.021, angle: 1.4, color: "#52e5b2", lastRev: 0 },
    { name: "Amber", r: 52, ratio: 2.0, rate: 0.032, angle: 2.8, color: "#ffd166", lastRev: 0 }
  ];

  let loomRunning = false;
  let loomRaf = null;

  function triggerLoomChime(ring) {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const base = Number(loomRoot?.value || 130.81);
    const freq = base * ring.ratio;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = ring.name === "Brass" ? "triangle" : "sine";
    osc.frequency.setValueAtTime(freq, now);
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(0.22, now + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.95);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.98);
    if (loomStatus) {
      loomStatus.textContent = `${ring.name} ring crossed zenith -> ${freq.toFixed(1)} Hz`;
    }
  }

  function drawLoom() {
    if (!loomCanvas) return;
    const c = loomCanvas.getContext("2d");
    if (!c) return;
    const w = loomCanvas.width;
    const h = loomCanvas.height;
    const cx = w / 2;
    const cy = h / 2;

    c.fillStyle = "#080a0d";
    c.fillRect(0, 0, w, h);

    // Zenith marker
    c.strokeStyle = "#2b3847";
    c.lineWidth = 1.5;
    c.beginPath();
    c.moveTo(cx, 12);
    c.lineTo(cx, cy);
    c.stroke();

    LOOM_RINGS.forEach((ring) => {
      c.beginPath();
      c.arc(cx, cy, ring.r, 0, Math.PI * 2);
      c.strokeStyle = ring.color;
      c.lineWidth = 2;
      c.stroke();

      const bx = cx + Math.cos(ring.angle - Math.PI / 2) * ring.r;
      const by = cy + Math.sin(ring.angle - Math.PI / 2) * ring.r;
      c.beginPath();
      c.arc(bx, by, 7, 0, Math.PI * 2);
      c.fillStyle = ring.color;
      c.fill();
    });

    // Crystal core
    c.beginPath();
    c.arc(cx, cy, 14, 0, Math.PI * 2);
    c.fillStyle = "#52e5b2";
    c.fill();
  }

  function stepLoom() {
    if (!loomRunning) {
      loomRaf = null;
      return;
    }
    const mult = Number(loomSpeed?.value || 10) / 10;
    LOOM_RINGS.forEach((ring) => {
      ring.angle += ring.rate * mult;
      const rev = Math.floor(Math.abs(ring.angle) / (Math.PI * 2));
      if (rev !== ring.lastRev) {
        ring.lastRev = rev;
        triggerLoomChime(ring);
      }
    });
    drawLoom();
    loomRaf = window.requestAnimationFrame(stepLoom);
  }

  if (loomToggleBtn) {
    loomToggleBtn.addEventListener("click", () => {
      loomRunning = !loomRunning;
      loomToggleBtn.textContent = loomRunning ? "Stop Orrery" : "Start Orrery";
      loomToggleBtn.classList.toggle("is-running", loomRunning);
      if (loomRunning && !loomRaf) {
        stepLoom();
      } else if (!loomRunning && loomStatus) {
        loomStatus.textContent = "Orrery stopped.";
      }
    });
  }

  if (loomSpeed) {
    syncRangeProgress(loomSpeed);
    loomSpeed.addEventListener("input", () => {
      loomSpeedVal.textContent = (Number(loomSpeed.value) / 10).toFixed(1);
      syncRangeProgress(loomSpeed);
    });
  }

  if (loomRoot) {
    loomRoot.addEventListener("change", () => {
      if (loomRootVal) loomRootVal.textContent = loomRoot.options[loomRoot.selectedIndex]?.text.split(" ")[0] || "C3";
    });
  }

  wireCopyButton("copy-draft-06-btn", "social-draft-06", "copy-feedback-06");
  drawLoom();

  /* =========================================================
     7. Issue #07: KARPLUS-LAB Plucked-String Synth & Palette
     ========================================================= */
  const kpCanvas = document.getElementById("kp-canvas");
  const kpStrumBtn = document.getElementById("kp-strum-btn");
  const kpFreezeBtn = document.getElementById("kp-freeze-btn");
  const kpDamp = document.getElementById("kp-damp");
  const kpDampVal = document.getElementById("kp-damp-val");
  const kpSwatches = document.getElementById("kp-swatches");
  const kpCopyPalBtn = document.getElementById("kp-copy-pal-btn");
  const kpStatus = document.getElementById("kp-status");

  const KP_STRINGS = [
    { key: "z", note: "C3", freq: 130.81, amp: 0 },
    { key: "x", note: "D3", freq: 146.83, amp: 0 },
    { key: "c", note: "E3", freq: 164.81, amp: 0 },
    { key: "v", note: "G3", freq: 196.00, amp: 0 },
    { key: "b", note: "A3", freq: 220.00, amp: 0 },
    { key: "n", note: "C4", freq: 261.63, amp: 0 },
    { key: "m", note: "D4", freq: 293.66, amp: 0 },
    { key: ",", note: "E4", freq: 329.63, amp: 0 }
  ];

  let kpFreeze = false;
  let kpBaseHue = 158;
  let kpLastCssPalette = "";

  function renderKpPalette(baseHue) {
    if (!kpSwatches) return;
    const chips = [];
    const lines = [":root {"];
    for (let i = 0; i < 8; i += 1) {
      const hue = (baseHue + i * 18) % 360;
      const light = 30 + i * 7;
      const color = `hsl(${Math.round(hue)} 68% ${light}%)`;
      const chip = document.createElement("div");
      chip.className = "swatch-chip";
      chip.style.backgroundColor = color;
      chip.title = color;
      chips.push(chip);
      lines.push(`  --kp-tone-${i + 1}: ${color};`);
    }
    lines.push("}");
    kpLastCssPalette = lines.join("\n");
    kpSwatches.replaceChildren(...chips);
  }

  function synthKarplusBuffer(ctx, freq, durSec, damp) {
    const sr = ctx.sampleRate;
    const n = Math.floor(sr * durSec);
    const buf = ctx.createBuffer(1, n, sr);
    const out = buf.getChannelData(0);
    const delayLen = Math.max(2, Math.round(sr / freq));
    const ring = new Float32Array(delayLen);
    for (let i = 0; i < delayLen; i += 1) {
      ring[i] = (Math.random() * 2 - 1) * 0.85;
    }
    const feedback = kpFreeze ? 0.999 : (0.992 - damp * 0.012);
    let idx = 0;
    for (let i = 0; i < n; i += 1) {
      const a = ring[idx];
      const b = ring[(idx + 1) % delayLen];
      const filtered = (a + b) * 0.5 * feedback;
      out[i] = a;
      ring[idx] = filtered;
      idx = (idx + 1) % delayLen;
    }
    return buf;
  }

  function pluckKpString(i) {
    const s = KP_STRINGS[i];
    if (!s) return;
    const ctx = getAudioContext();
    const damp = Number(kpDamp?.value || 48) / 100;
    const dur = kpFreeze ? 3.2 : 1.8;
    const src = ctx.createBufferSource();
    src.buffer = synthKarplusBuffer(ctx, s.freq, dur, damp);
    const g = ctx.createGain();
    g.gain.value = 0.55;
    src.connect(g);
    g.connect(ctx.destination);
    src.start();

    s.amp = 1.0;
    kpBaseHue = 140 + i * 24;
    renderKpPalette(kpBaseHue);
    drawKpStrings();
    if (kpStatus) {
      kpStatus.textContent = `Plucked ${s.note} (${s.freq.toFixed(1)} Hz) · Karplus-Strong · Damping ${damp.toFixed(2)}${kpFreeze ? " · FREEZE" : ""}`;
    }
  }

  function drawKpStrings() {
    if (!kpCanvas) return;
    const c = kpCanvas.getContext("2d");
    if (!c) return;
    const w = kpCanvas.width;
    const h = kpCanvas.height;

    c.fillStyle = "#080a0d";
    c.fillRect(0, 0, w, h);

    // Soundhole glow
    c.beginPath();
    c.arc(w / 2, h / 2, 54, 0, Math.PI * 2);
    c.fillStyle = "#122b24";
    c.fill();
    c.strokeStyle = "#52e5b2";
    c.lineWidth = 2;
    c.stroke();

    KP_STRINGS.forEach((s, i) => {
      const y = 32 + i * ((h - 64) / 7);
      const wave = s.amp * 12;
      c.beginPath();
      c.strokeStyle = s.amp > 0.2 ? "#52e5b2" : (i % 2 === 0 ? "#e69d45" : "#9ba6b2");
      c.lineWidth = 2 + (1 - i / 10);
      c.moveTo(28, y);
      c.quadraticCurveTo(w / 2, y + (Math.random() > 0.5 ? wave : -wave), w - 28, y);
      c.stroke();
      c.fillStyle = "#b0b8c2";
      c.font = "11px monospace";
      c.fillText(`${s.note} (${s.key.toUpperCase()})`, 8, y + 4);
      s.amp = Math.max(0, s.amp * 0.85);
    });
  }

  if (kpCanvas) {
    kpCanvas.addEventListener("pointerdown", (e) => {
      const rect = kpCanvas.getBoundingClientRect();
      const ny = (e.clientY - rect.top) / rect.height;
      const idx = Math.max(0, Math.min(KP_STRINGS.length - 1, Math.floor(ny * KP_STRINGS.length)));
      pluckKpString(idx);
    });
  }

  document.addEventListener("keydown", (e) => {
    const p = document.getElementById("panel-issue-07");
    if (!p || p.hidden || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    const idx = KP_STRINGS.findIndex((s) => s.key === e.key.toLowerCase());
    if (idx !== -1) pluckKpString(idx);
  });

  if (kpStrumBtn) {
    kpStrumBtn.addEventListener("click", () => {
      KP_STRINGS.forEach((_, i) => {
        window.setTimeout(() => pluckKpString(i), i * 75);
      });
    });
  }

  if (kpFreezeBtn) {
    kpFreezeBtn.addEventListener("click", () => {
      kpFreeze = !kpFreeze;
      kpFreezeBtn.setAttribute("aria-pressed", String(kpFreeze));
      kpFreezeBtn.classList.toggle("is-running", kpFreeze);
      if (kpStatus) kpStatus.textContent = kpFreeze ? "Freeze Sustain enabled." : "Freeze Sustain off.";
    });
  }

  if (kpDamp) {
    syncRangeProgress(kpDamp);
    kpDamp.addEventListener("input", () => {
      kpDampVal.textContent = (Number(kpDamp.value) / 100).toFixed(2);
      syncRangeProgress(kpDamp);
    });
  }

  if (kpCopyPalBtn) {
    kpCopyPalBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(kpLastCssPalette);
        if (kpStatus) kpStatus.textContent = "Copied 8-step perceptual CSS palette.";
      } catch {
        if (kpStatus) kpStatus.textContent = "Palette ready in memory.";
      }
    });
  }

  wireCopyButton("copy-draft-07-btn", "social-draft-07", "copy-feedback-07");
  renderKpPalette(kpBaseHue);
  drawKpStrings();

  /* =========================================================
     8. Issue #08: PATCHBOARD-08 Master Cross-Issue Mixer
     ========================================================= */
  const pbCanvas = document.getElementById("pb-canvas");
  const pbPlayBtn = document.getElementById("pb-play-btn");
  const pbCutoff = document.getElementById("pb-cutoff");
  const pbCutoffVal = document.getElementById("pb-cutoff-val");
  const pbStatus = document.getElementById("pb-status");

  const pbCables = [
    { id: "pb-cable-cassette", label: "Cassette", x: 96, color: "#52e5b2", active: true, freq: 196.0 },
    { id: "pb-cable-janko", label: "Janko", x: 270, color: "#e69d45", active: true, freq: 261.63 },
    { id: "pb-cable-karplus", label: "Karplus", x: 444, color: "#ffd166", active: false, freq: 329.63 }
  ];

  let pbTimer = null;
  let pbStep = 0;

  function drawPatchboard() {
    if (!pbCanvas) return;
    const c = pbCanvas.getContext("2d");
    if (!c) return;
    const w = pbCanvas.width;
    const h = pbCanvas.height;

    c.fillStyle = "#080a0d";
    c.fillRect(0, 0, w, h);

    // Master bus jack at bottom center
    const mx = w / 2;
    const my = h - 46;

    // Draw cables
    pbCables.forEach((cab, idx) => {
      const sy = 56;
      if (cab.active) {
        c.beginPath();
        c.moveTo(cab.x, sy);
        c.bezierCurveTo(cab.x, sy + 95, mx, my - 95, mx, my);
        c.strokeStyle = cab.color;
        c.lineWidth = 5;
        c.stroke();
      }
      // Source jack
      c.beginPath();
      c.arc(cab.x, sy, 14, 0, Math.PI * 2);
      c.fillStyle = cab.active ? cab.color : "#232a33";
      c.fill();
      c.strokeStyle = "#d9a252";
      c.lineWidth = 2;
      c.stroke();

      c.fillStyle = "#f2efe9";
      c.font = "12px monospace";
      c.textAlign = "center";
      c.fillText(cab.label, cab.x, sy - 22);
    });

    // Master jack
    c.beginPath();
    c.arc(mx, my, 18, 0, Math.PI * 2);
    c.fillStyle = "#1a212a";
    c.fill();
    c.strokeStyle = "#52e5b2";
    c.lineWidth = 3;
    c.stroke();
    c.fillStyle = "#52e5b2";
    c.font = "12px monospace";
    c.textAlign = "center";
    c.fillText("MASTER BUS", mx, my + 32);
  }

  function tickPatchboard() {
    const active = pbCables.filter((cab) => cab.active);
    if (!active.length) {
      if (pbStatus) pbStatus.textContent = "No patch cables active—toggle a source to hear output.";
      return;
    }
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = Number(pbCutoff?.value || 1800);
    filter.connect(ctx.destination);

    const ratios = [1, 1.25, 1.5, 1.125];
    const r = ratios[pbStep % ratios.length];
    active.forEach((cab) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = cab.label === "Cassette" ? "triangle" : (cab.label === "Janko" ? "sine" : "sawtooth");
      osc.frequency.setValueAtTime(cab.freq * r, now);
      g.gain.setValueAtTime(0.0001, now);
      g.gain.linearRampToValueAtTime(0.14 / active.length, now + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0008, now + 0.42);
      osc.connect(g);
      g.connect(filter);
      osc.start(now);
      osc.stop(now + 0.44);
    });

    if (pbStatus) {
      pbStatus.textContent = `Master step ${pbStep + 1}: routed [${active.map((a) => a.label).join(" + ")}] @ ${pbCutoff.value} Hz`;
    }
    pbStep += 1;
  }

  pbCables.forEach((cab) => {
    const btn = document.getElementById(cab.id);
    if (!btn) return;
    btn.classList.toggle("is-running", cab.active);
    btn.addEventListener("click", () => {
      cab.active = !cab.active;
      btn.setAttribute("aria-pressed", String(cab.active));
      btn.classList.toggle("is-running", cab.active);
      drawPatchboard();
    });
  });

  if (pbPlayBtn) {
    pbPlayBtn.addEventListener("click", () => {
      if (pbTimer !== null) {
        window.clearInterval(pbTimer);
        pbTimer = null;
        pbPlayBtn.textContent = "Start Master Loop";
        pbPlayBtn.classList.remove("is-running");
        if (pbStatus) pbStatus.textContent = "Master loop stopped.";
      } else {
        pbPlayBtn.textContent = "Stop Master Loop";
        pbPlayBtn.classList.add("is-running");
        tickPatchboard();
        pbTimer = window.setInterval(tickPatchboard, 480);
      }
    });
  }

  if (pbCutoff) {
    syncRangeProgress(pbCutoff);
    pbCutoff.addEventListener("input", () => {
      pbCutoffVal.textContent = pbCutoff.value;
      syncRangeProgress(pbCutoff);
    });
  }

  wireCopyButton("copy-draft-08-btn", "social-draft-08", "copy-feedback-08");
  drawPatchboard();

  /* =========================================================
     9. Issue #09: XRONO-GLYPH Euclidean Polygon Polyrhythm
     ========================================================= */
  const xgCanvas = document.getElementById("xg-canvas");
  const xgPlayBtn = document.getElementById("xg-play-btn");
  const xgA = document.getElementById("xg-a");
  const xgB = document.getElementById("xg-b");
  const xgC = document.getElementById("xg-c");
  const xgAVal = document.getElementById("xg-a-val");
  const xgBVal = document.getElementById("xg-b-val");
  const xgCVal = document.getElementById("xg-c-val");
  const xgStatus = document.getElementById("xg-status");

  const XG_RINGS = [
    { name: "Mint", r: 122, sidesEl: xgA, valEl: xgAVal, freq: 196.0, color: "#52e5b2", lastIdx: -1 },
    { name: "Amber", r: 88, sidesEl: xgB, valEl: xgBVal, freq: 293.66, color: "#e69d45", lastIdx: -1 },
    { name: "Sky", r: 54, sidesEl: xgC, valEl: xgCVal, freq: 392.0, color: "#7cc4ff", lastIdx: -1 }
  ];

  let xgRunning = false;
  let xgPhase = 0;
  let xgRaf = null;

  function triggerXgChime(ring) {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(ring.freq, now);
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.22, now + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0008, now + 0.45);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.47);
    if (xgStatus) {
      xgStatus.textContent = `${ring.name} (${ring.sidesEl.value}-gon) vertex struck -> ${ring.freq.toFixed(1)} Hz`;
    }
  }

  function drawXg() {
    if (!xgCanvas) return;
    const c = xgCanvas.getContext("2d");
    if (!c) return;
    const w = xgCanvas.width;
    const h = xgCanvas.height;
    const cx = w / 2;
    const cy = h / 2;

    c.fillStyle = "#080a0d";
    c.fillRect(0, 0, w, h);

    // 12 o'clock strike line
    c.strokeStyle = "#314154";
    c.lineWidth = 2;
    c.beginPath();
    c.moveTo(cx, 12);
    c.lineTo(cx, cy);
    c.stroke();

    XG_RINGS.forEach((ring, ri) => {
      const sides = Number(ring.sidesEl?.value || (3 + ri * 2));
      const rot = ri === 1 ? -xgPhase : xgPhase;

      // Circle guide
      c.beginPath();
      c.arc(cx, cy, ring.r, 0, Math.PI * 2);
      c.strokeStyle = "#1d2630";
      c.lineWidth = 1.5;
      c.stroke();

      // Polygon
      c.beginPath();
      for (let i = 0; i <= sides; i += 1) {
        const a = (i / sides) * Math.PI * 2 + rot - Math.PI / 2;
        const px = cx + Math.cos(a) * ring.r;
        const py = cy + Math.sin(a) * ring.r;
        if (i === 0) c.moveTo(px, py);
        else c.lineTo(px, py);
      }
      c.strokeStyle = ring.color;
      c.lineWidth = 2.4;
      c.stroke();

      for (let i = 0; i < sides; i += 1) {
        const a = (i / sides) * Math.PI * 2 + rot - Math.PI / 2;
        c.beginPath();
        c.arc(cx + Math.cos(a) * ring.r, cy + Math.sin(a) * ring.r, 4.5, 0, Math.PI * 2);
        c.fillStyle = ring.color;
        c.fill();
      }
    });
  }

  function stepXg() {
    if (!xgRunning) {
      xgRaf = null;
      return;
    }
    xgPhase += 0.022;
    XG_RINGS.forEach((ring) => {
      const sides = Number(ring.sidesEl?.value || 3);
      const idx = Math.floor((xgPhase / (Math.PI * 2)) * sides);
      if (idx !== ring.lastIdx) {
        ring.lastIdx = idx;
        triggerXgChime(ring);
      }
    });
    drawXg();
    xgRaf = window.requestAnimationFrame(stepXg);
  }

  XG_RINGS.forEach((ring) => {
    if (!ring.sidesEl) return;
    syncRangeProgress(ring.sidesEl);
    ring.sidesEl.addEventListener("input", () => {
      if (ring.valEl) ring.valEl.textContent = ring.sidesEl.value;
      syncRangeProgress(ring.sidesEl);
      ring.lastIdx = -1;
      drawXg();
    });
  });

  if (xgPlayBtn) {
    xgPlayBtn.addEventListener("click", () => {
      xgRunning = !xgRunning;
      xgPlayBtn.textContent = xgRunning ? "Stop Polyrhythm" : "Start Polyrhythm";
      xgPlayBtn.classList.toggle("is-running", xgRunning);
      if (xgRunning && !xgRaf) {
        stepXg();
      } else if (!xgRunning && xgStatus) {
        xgStatus.textContent = "Polyrhythm stopped.";
      }
    });
  }

  wireCopyButton("copy-draft-09-btn", "social-draft-09", "copy-feedback-09");
  drawXg();

  /* =========================================================
     10. Issue #10: FM-FOIL 10 WebGL Thin-Film Shader & FM Synth
     ========================================================= */
  const fmCanvas = document.getElementById("fm10-canvas");
  const fmStrikeBtn = document.getElementById("fm10-strike-btn");
  const fmDroneBtn = document.getElementById("fm10-drone-btn");
  const fmCarrier = document.getElementById("fm10-carrier");
  const fmCarrierVal = document.getElementById("fm10-carrier-val");
  const fmStatus = document.getElementById("fm10-status");

  let fmX = 0.42;
  let fmY = 0.55;
  let fmTime = 0;
  let fmDroneNodes = null;

  // Try real WebGL single-pass cosine-palette thin-film interference shader
  let fmGl = null;
  let fmUniforms = null;
  if (fmCanvas) {
    try {
      fmGl = fmCanvas.getContext("webgl") || fmCanvas.getContext("experimental-webgl");
      if (fmGl) {
        const vSrc = `attribute vec2 a_pos; varying vec2 v_uv; void main(){ v_uv = a_pos * 0.5 + 0.5; gl_Position = vec4(a_pos, 0.0, 1.0); }`;
        const fSrc = `
          precision mediump float;
          varying vec2 v_uv;
          uniform vec2 u_ptr;
          uniform float u_time;
          void main(){
            vec2 p = v_uv - u_ptr;
            float dist = length(p);
            float wrinkle = 0.14 * sin(v_uv.x * 16.0 + u_time * 0.8) * cos(v_uv.y * 12.0 - u_time * 0.6);
            float phase = dist * 2.2 + v_uv.x * 0.7 + v_uv.y * 0.4 + wrinkle;
            vec3 foil = 0.5 + 0.5 * cos(6.28318 * (phase + vec3(0.0, 0.33, 0.67)));
            float fresnel = smoothstep(0.1, 0.9, dist + 0.25);
            vec3 base = vec3(0.05, 0.065, 0.08);
            vec3 col = mix(base, foil, 0.45 + 0.45 * fresnel);
            gl_FragColor = vec4(col, 1.0);
          }
        `;
        const compile = (type, src) => {
          const sh = fmGl.createShader(type);
          fmGl.shaderSource(sh, src);
          fmGl.compileShader(sh);
          return sh;
        };
        const prog = fmGl.createProgram();
        fmGl.attachShader(prog, compile(fmGl.VERTEX_SHADER, vSrc));
        fmGl.attachShader(prog, compile(fmGl.FRAGMENT_SHADER, fSrc));
        fmGl.linkProgram(prog);
        fmGl.useProgram(prog);
        const buf = fmGl.createBuffer();
        fmGl.bindBuffer(fmGl.ARRAY_BUFFER, buf);
        fmGl.bufferData(fmGl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), fmGl.STATIC_DRAW);
        const loc = fmGl.getAttribLocation(prog, "a_pos");
        fmGl.enableVertexAttribArray(loc);
        fmGl.vertexAttribPointer(loc, 2, fmGl.FLOAT, false, 0, 0);
        fmUniforms = {
          ptr: fmGl.getUniformLocation(prog, "u_ptr"),
          time: fmGl.getUniformLocation(prog, "u_time")
        };
      }
    } catch {
      fmGl = null;
    }
  }

  function renderFmFoil() {
    if (!fmCanvas) return;
    if (fmGl && fmUniforms) {
      fmGl.uniform2f(fmUniforms.ptr, fmX, 1.0 - fmY);
      fmGl.uniform1f(fmUniforms.time, fmTime);
      fmGl.drawArrays(fmGl.TRIANGLE_STRIP, 0, 4);
      return;
    }
    const c = fmCanvas.getContext("2d");
    if (!c) return;
    const grad = c.createRadialGradient(fmX * fmCanvas.width, fmY * fmCanvas.height, 12, fmCanvas.width / 2, fmCanvas.height / 2, fmCanvas.width * 0.7);
    grad.addColorStop(0, "#52e5b2");
    grad.addColorStop(0.5, "#e69d45");
    grad.addColorStop(1, "#13181e");
    c.fillStyle = grad;
    c.fillRect(0, 0, fmCanvas.width, fmCanvas.height);
  }

  function getFmParams() {
    const carrierHz = Number(fmCarrier?.value || 262);
    const ratio = +(0.5 + fmX * 5.5).toFixed(2);
    const index = +(0.5 + (1 - fmY) * 10.5).toFixed(2);
    return { carrierHz, ratio, modHz: carrierHz * ratio, index };
  }

  function strikeFmBell() {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const { carrierHz, ratio, modHz, index } = getFmParams();
    const carrier = ctx.createOscillator();
    const mod = ctx.createOscillator();
    const modGain = ctx.createGain();
    const outGain = ctx.createGain();

    carrier.frequency.setValueAtTime(carrierHz, now);
    mod.frequency.setValueAtTime(modHz, now);
    modGain.gain.setValueAtTime(modHz * index * 0.35, now);
    modGain.gain.exponentialRampToValueAtTime(1.0, now + 1.15);

    outGain.gain.setValueAtTime(0.0001, now);
    outGain.gain.linearRampToValueAtTime(0.28, now + 0.015);
    outGain.gain.exponentialRampToValueAtTime(0.0008, now + 1.25);

    mod.connect(modGain);
    modGain.connect(carrier.frequency);
    carrier.connect(outGain);
    outGain.connect(ctx.destination);

    carrier.start(now);
    mod.start(now);
    carrier.stop(now + 1.28);
    mod.stop(now + 1.28);

    if (fmStatus) {
      fmStatus.textContent = `FM Bell: Carrier ${carrierHz} Hz · Ratio ${ratio} · Index ${index} (${fmGl ? "WebGL" : "2D"} foil)`;
    }
  }

  function stopFmDrone() {
    if (!fmDroneNodes) return;
    fmDroneNodes.carrier.stop();
    fmDroneNodes.mod.stop();
    fmDroneNodes = null;
    if (fmDroneBtn) {
      fmDroneBtn.setAttribute("aria-pressed", "false");
      fmDroneBtn.classList.remove("is-running");
    }
  }

  function toggleFmDrone() {
    if (fmDroneNodes) {
      stopFmDrone();
      if (fmStatus) fmStatus.textContent = "FM drone stopped.";
      return;
    }
    const ctx = getAudioContext();
    const { carrierHz, ratio, modHz, index } = getFmParams();
    const carrier = ctx.createOscillator();
    const mod = ctx.createOscillator();
    const modGain = ctx.createGain();
    const outGain = ctx.createGain();

    carrier.frequency.value = carrierHz;
    mod.frequency.value = modHz;
    modGain.gain.value = modHz * index * 0.25;
    outGain.gain.value = 0.14;

    mod.connect(modGain);
    modGain.connect(carrier.frequency);
    carrier.connect(outGain);
    outGain.connect(ctx.destination);
    carrier.start();
    mod.start();

    fmDroneNodes = { carrier, mod, modGain };
    if (fmDroneBtn) {
      fmDroneBtn.setAttribute("aria-pressed", "true");
      fmDroneBtn.classList.add("is-running");
    }
    if (fmStatus) {
      fmStatus.textContent = `FM Drone active: Carrier ${carrierHz} Hz · Ratio ${ratio} · Index ${index}`;
    }
  }

  if (fmCanvas) {
    const updateFromPtr = (e) => {
      const rect = fmCanvas.getBoundingClientRect();
      fmX = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
      fmY = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
      fmTime += 0.12;
      renderFmFoil();
      if (fmDroneNodes && sharedAudioCtx) {
        const { carrierHz, ratio, modHz, index } = getFmParams();
        fmDroneNodes.carrier.frequency.setValueAtTime(carrierHz, sharedAudioCtx.currentTime);
        fmDroneNodes.mod.frequency.setValueAtTime(modHz, sharedAudioCtx.currentTime);
        fmDroneNodes.modGain.gain.setValueAtTime(modHz * index * 0.25, sharedAudioCtx.currentTime);
        if (fmStatus) fmStatus.textContent = `FM Drone: Carrier ${carrierHz} Hz · Ratio ${ratio} · Index ${index}`;
      }
    };
    fmCanvas.addEventListener("pointermove", updateFromPtr);
    fmCanvas.addEventListener("pointerdown", (e) => {
      updateFromPtr(e);
      strikeFmBell();
    });
  }

  if (fmStrikeBtn) fmStrikeBtn.addEventListener("click", strikeFmBell);
  if (fmDroneBtn) fmDroneBtn.addEventListener("click", toggleFmDrone);
  if (fmCarrier) {
    syncRangeProgress(fmCarrier);
    fmCarrier.addEventListener("input", () => {
      if (fmCarrierVal) fmCarrierVal.textContent = fmCarrier.value;
      syncRangeProgress(fmCarrier);
    });
  }

  wireCopyButton("copy-draft-10-btn", "social-draft-10", "copy-feedback-10");
  renderFmFoil();

  /* =========================================================
     11. Issue #11: OPTIC-IRIS 11 Mechanical Aperture Synth
     ========================================================= */
  const irisCanvas = document.getElementById("iris-canvas");
  const irisDroneBtn = document.getElementById("iris-drone-btn");
  const irisBreathBtn = document.getElementById("iris-breath-btn");
  const irisOpen = document.getElementById("iris-open");
  const irisFstop = document.getElementById("iris-fstop");
  const irisStatus = document.getElementById("iris-status");

  let irisNodes = null;
  let irisBreath = false;
  let irisPhase = 0;
  let irisRaf = null;

  function drawIris(openVal) {
    if (!irisCanvas) return;
    const c = irisCanvas.getContext("2d");
    if (!c) return;
    const w = irisCanvas.width;
    const h = irisCanvas.height;
    const cx = w / 2;
    const cy = h / 2;
    const outerR = 132;
    const holeR = 16 + openVal * 82;

    c.fillStyle = "#080a0d";
    c.fillRect(0, 0, w, h);

    // Glowing mint lens crystal underneath
    const grad = c.createRadialGradient(cx, cy, 4, cx, cy, outerR);
    grad.addColorStop(0, "#75ffcf");
    grad.addColorStop(0.55, "#1f6b55");
    grad.addColorStop(1, "#080a0d");
    c.beginPath();
    c.arc(cx, cy, outerR, 0, Math.PI * 2);
    c.fillStyle = grad;
    c.fill();

    // 12 overlapping diaphragm blades
    const blades = 12;
    for (let i = 0; i < blades; i += 1) {
      const a = (i / blades) * Math.PI * 2;
      c.save();
      c.translate(cx, cy);
      c.rotate(a);
      c.beginPath();
      c.moveTo(holeR, -12);
      c.lineTo(outerR, -68);
      c.lineTo(outerR, 68);
      c.lineTo(holeR, 28);
      c.closePath();
      c.fillStyle = i % 4 === 0 ? "#8a622a" : "#242930";
      c.fill();
      c.strokeStyle = "#4b5563";
      c.lineWidth = 1.2;
      c.stroke();
      c.restore();
    }

    // Outer brass bezel
    c.beginPath();
    c.arc(cx, cy, outerR, 0, Math.PI * 2);
    c.strokeStyle = "#e69d45";
    c.lineWidth = 5;
    c.stroke();
  }

  function applyIrisAudio(openVal) {
    const fstop = (16 / Math.pow(openVal * 1.15 + 0.12, 1.0)).toFixed(1);
    const cutoff = Math.round(180 + openVal * 3400);
    if (irisFstop) irisFstop.textContent = `f/${Math.min(16, Math.max(1.4, Number(fstop))).toFixed(1)}`;
    if (irisNodes && sharedAudioCtx) {
      irisNodes.filter.frequency.setValueAtTime(cutoff, sharedAudioCtx.currentTime);
      if (irisStatus) {
        irisStatus.textContent = `Aperture f/${Math.min(16, Math.max(1.4, Number(fstop))).toFixed(1)} · Filter ${cutoff} Hz`;
      }
    }
    drawIris(openVal);
  }

  function stepIrisBreath() {
    if (!irisBreath) {
      irisRaf = null;
      return;
    }
    irisPhase += 0.03;
    const val = 0.5 + 0.44 * Math.sin(irisPhase);
    if (irisOpen) irisOpen.value = String(Math.round(val * 100));
    applyIrisAudio(val);
    irisRaf = window.requestAnimationFrame(stepIrisBreath);
  }

  if (irisOpen) {
    syncRangeProgress(irisOpen);
    irisOpen.addEventListener("input", () => {
      syncRangeProgress(irisOpen);
      applyIrisAudio(Number(irisOpen.value) / 100);
    });
  }

  if (irisDroneBtn) {
    irisDroneBtn.addEventListener("click", () => {
      if (irisNodes) {
        irisNodes.oscs.forEach((o) => o.stop());
        irisNodes = null;
        irisDroneBtn.textContent = "Start Iris Drone";
        irisDroneBtn.classList.remove("is-running");
        if (irisStatus) irisStatus.textContent = "Iris drone stopped.";
        return;
      }
      const ctx = getAudioContext();
      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.Q.value = 3.0;
      const gain = ctx.createGain();
      gain.gain.value = 0.14;
      filter.connect(gain);
      gain.connect(ctx.destination);

      const oscs = [110, 165, 220].map((hz, i) => {
        const o = ctx.createOscillator();
        o.type = i === 0 ? "sawtooth" : "triangle";
        o.frequency.value = hz;
        o.connect(filter);
        o.start();
        return o;
      });
      irisNodes = { oscs, filter };
      irisDroneBtn.textContent = "Stop Iris Drone";
      irisDroneBtn.classList.add("is-running");
      applyIrisAudio(Number(irisOpen?.value || 62) / 100);
    });
  }

  if (irisBreathBtn) {
    irisBreathBtn.addEventListener("click", () => {
      irisBreath = !irisBreath;
      irisBreathBtn.setAttribute("aria-pressed", String(irisBreath));
      irisBreathBtn.classList.toggle("is-running", irisBreath);
      if (irisBreath && !irisRaf) stepIrisBreath();
    });
  }

  wireCopyButton("copy-draft-11-btn", "social-draft-11", "copy-feedback-11");
  applyIrisAudio(Number(irisOpen?.value || 62) / 100);

  /* =========================================================
     12. Issue #12: WEASEL-FOLD 12 Wavefolder + Polygon Billiard
     ========================================================= */
  const wfCanvas = document.getElementById("wf-canvas");
  const wfPlayBtn = document.getElementById("wf-play-btn");
  const wfSides = document.getElementById("wf-sides");
  const wfSidesVal = document.getElementById("wf-sides-val");
  const wfFold = document.getElementById("wf-fold");
  const wfFoldVal = document.getElementById("wf-fold-val");
  const wfStatus = document.getElementById("wf-status");

  const WF_NOTES = [146.83, 196.0, 220.0, 261.63, 293.66, 329.63, 392.0, 440.0];
  let wfRunning = false;
  let wfRaf = null;
  let wfPos = { x: 0, y: 0 };
  let wfVel = { x: 2.8, y: 1.9 };
  const wfTrail = [];

  function makeSineFoldCurve(drive) {
    const samples = 256;
    const curve = new Float32Array(samples);
    for (let i = 0; i < samples; i += 1) {
      const x = (i * 2) / (samples - 1) - 1;
      curve[i] = Math.sin(drive * x);
    }
    return curve;
  }

  function strikeWeaselLpg(wallIdx) {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const freq = WF_NOTES[wallIdx % WF_NOTES.length];
    const drive = Number(wfFold?.value || 38) / 10;

    const osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, now);

    const shaper = ctx.createWaveShaper();
    shaper.curve = makeSineFoldCurve(drive);

    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(2800, now);
    filter.frequency.exponentialRampToValueAtTime(240, now + 0.42);

    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(0.28, now + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.46);

    osc.connect(shaper);
    shaper.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.48);

    if (wfStatus) {
      wfStatus.textContent = `Wall ${wallIdx + 1} impact -> ${freq.toFixed(1)} Hz · Fold ${drive.toFixed(1)}x`;
    }
  }

  function drawWf() {
    if (!wfCanvas) return;
    const c = wfCanvas.getContext("2d");
    if (!c) return;
    const w = wfCanvas.width;
    const h = wfCanvas.height;
    const cx = w / 2;
    const cy = h / 2;
    const r = 126;
    const sides = Number(wfSides?.value || 6);

    c.fillStyle = "#080a0d";
    c.fillRect(0, 0, w, h);

    // Polygon boundary
    c.beginPath();
    for (let i = 0; i <= sides; i += 1) {
      const a = (i / sides) * Math.PI * 2 - Math.PI / 2;
      const px = cx + Math.cos(a) * r;
      const py = cy + Math.sin(a) * r;
      if (i === 0) c.moveTo(px, py);
      else c.lineTo(px, py);
    }
    c.strokeStyle = "#52e5b2";
    c.lineWidth = 2.5;
    c.stroke();

    // Amber trail
    if (wfTrail.length > 1) {
      c.beginPath();
      wfTrail.forEach((p, i) => {
        if (i === 0) c.moveTo(cx + p.x, cy + p.y);
        else c.lineTo(cx + p.x, cy + p.y);
      });
      c.strokeStyle = "#e69d45";
      c.lineWidth = 1.8;
      c.stroke();
    }

    // Active ball
    c.beginPath();
    c.arc(cx + wfPos.x, cy + wfPos.y, 6.5, 0, Math.PI * 2);
    c.fillStyle = "#ffd166";
    c.fill();
  }

  function stepWf() {
    if (!wfRunning) {
      wfRaf = null;
      return;
    }
    const sides = Number(wfSides?.value || 6);
    const apothem = 122 * Math.cos(Math.PI / sides);

    wfPos.x += wfVel.x;
    wfPos.y += wfVel.y;

    for (let i = 0; i < sides; i += 1) {
      const a = ((i + 0.5) / sides) * Math.PI * 2 - Math.PI / 2;
      const nx = Math.cos(a);
      const ny = Math.sin(a);
      const dist = wfPos.x * nx + wfPos.y * ny;
      if (dist > apothem) {
        const dot = wfVel.x * nx + wfVel.y * ny;
        wfVel.x -= 2 * dot * nx;
        wfVel.y -= 2 * dot * ny;
        wfPos.x -= (dist - apothem) * nx;
        wfPos.y -= (dist - apothem) * ny;
        strikeWeaselLpg(i);
        break;
      }
    }

    wfTrail.push({ x: wfPos.x, y: wfPos.y });
    if (wfTrail.length > 90) wfTrail.shift();
    drawWf();
    wfRaf = window.requestAnimationFrame(stepWf);
  }

  if (wfPlayBtn) {
    wfPlayBtn.addEventListener("click", () => {
      wfRunning = !wfRunning;
      wfPlayBtn.textContent = wfRunning ? "Stop Billiard" : "Start Billiard";
      wfPlayBtn.classList.toggle("is-running", wfRunning);
      if (wfRunning && !wfRaf) stepWf();
      else if (!wfRunning && wfStatus) wfStatus.textContent = "Billiard stopped.";
    });
  }

  if (wfSides) {
    syncRangeProgress(wfSides);
    wfSides.addEventListener("input", () => {
      if (wfSidesVal) wfSidesVal.textContent = wfSides.value;
      syncRangeProgress(wfSides);
      wfTrail.length = 0;
      wfPos = { x: 0, y: 0 };
      drawWf();
    });
  }

  if (wfFold) {
    syncRangeProgress(wfFold);
    wfFold.addEventListener("input", () => {
      if (wfFoldVal) wfFoldVal.textContent = (Number(wfFold.value) / 10).toFixed(1);
      syncRangeProgress(wfFold);
    });
  }

  wireCopyButton("copy-draft-12-btn", "social-draft-12", "copy-feedback-12");
  drawWf();

  /* =========================================================
     13. Issue #13: HALATION-800T Optical Film-Gate Light Table
     ========================================================= */
  const hlCanvas = document.getElementById("hl-canvas");
  const hlPlayBtn = document.getElementById("hl-play-btn");
  const hlResetBtn = document.getElementById("hl-reset-btn");
  const hlBleed = document.getElementById("hl-bleed");
  const hlBleedVal = document.getElementById("hl-bleed-val");
  const hlTemp = document.getElementById("hl-temp");
  const hlTempVal = document.getElementById("hl-temp-val");
  const hlStatus = document.getElementById("hl-status");

  const HL_SCALE = [164.81, 196.0, 220.0, 246.94, 277.18, 329.63, 392.0, 440.0, 493.88, 554.37];
  const DEFAULT_HL_PINS = [
    { x: 0.16, y: 0.62, r: 1.0, lastHit: -1 },
    { x: 0.38, y: 0.34, r: 0.9, lastHit: -1 },
    { x: 0.61, y: 0.50, r: 1.15, lastHit: -1 },
    { x: 0.84, y: 0.28, r: 0.95, lastHit: -1 }
  ];

  let hlPins = DEFAULT_HL_PINS.map((p) => ({ ...p }));
  let hlRunning = false;
  let hlRaf = null;
  let hlHead = 0.0;
  let hlLastTick = -1;
  let hlCycle = 0;

  // Deterministic offscreen-style grain specks so the frame breathes without strobing
  const HL_GRAIN = Array.from({ length: 160 }, (_, i) => ({
    x: ((i * 73) % 540),
    y: ((i * 137) % 320),
    a: 0.04 + ((i * 19) % 10) * 0.008
  }));

  function makeWarmSatCurve(drive) {
    const n = 256;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i += 1) {
      const x = (i * 2) / (n - 1) - 1;
      curve[i] = Math.tanh(drive * x);
    }
    return curve;
  }

  function triggerHalationPin(pin, bleed, tempNorm) {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const noteIdx = Math.min(HL_SCALE.length - 1, Math.floor((1 - pin.y) * HL_SCALE.length));
    const hz = HL_SCALE[noteIdx];

    const osc = ctx.createOscillator();
    osc.type = tempNorm > 0.6 ? "triangle" : "sine";
    osc.frequency.setValueAtTime(hz, now);

    const shaper = ctx.createWaveShaper();
    shaper.curve = makeWarmSatCurve(1.1 + bleed * 2.1);

    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(650 + tempNorm * 2400, now);

    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(0.24, now + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.55 + bleed * 0.45);

    osc.connect(shaper);
    shaper.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 1.05);

    if (hlStatus) {
      const k = Math.round(2800 + tempNorm * 2800);
      hlStatus.textContent = `Gate read pin @ ${Math.round(pin.x * 100)}% -> ${hz.toFixed(1)} Hz · Bleed ${Math.round(bleed * 100)}% · ${k}K`;
    }
  }

  function triggerGateClick() {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(145, now);
    osc.frequency.exponentialRampToValueAtTime(52, now + 0.03);
    gain.gain.setValueAtTime(0.06, now);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.035);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.04);
  }

  function drawHalation() {
    if (!hlCanvas) return;
    const c = hlCanvas.getContext("2d");
    if (!c) return;
    const w = hlCanvas.width;
    const h = hlCanvas.height;
    const bleed = Number(hlBleed?.value || 72) / 100;
    const temp = Number(hlTemp?.value || 3200);
    const tempNorm = (temp - 2800) / (5600 - 2800);

    // CineStill 800T deep tungsten-vs-cyan night shadow base
    const bg = c.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, tempNorm > 0.55 ? "#0b1721" : "#120c10");
    bg.addColorStop(1, "#06090d");
    c.fillStyle = bg;
    c.fillRect(0, 0, w, h);

    // Top & bottom 35mm sprocket holes framing the gate
    c.fillStyle = "#1d242e";
    for (let sx = 14; sx < w; sx += 34) {
      c.fillRect(sx, 8, 18, 12);
      c.fillRect(sx, h - 20, 18, 12);
    }

    // Subtle film emulsion grain
    HL_GRAIN.forEach((g) => {
      c.fillStyle = `rgba(255, 224, 190, ${g.a})`;
      c.fillRect(g.x, g.y, 1.5, 1.5);
    });

    // Draw remjet-free red/orange halation bleed behind each tungsten pin
    c.globalCompositeOperation = "lighter";
    hlPins.forEach((p) => {
      const px = p.x * w;
      const py = p.y * h;
      const haloR = (42 + bleed * 84) * p.r;
      const coreR = 9 + p.r * 5;

      // Outer crimson-red anti-halation scatter
      const redGrad = c.createRadialGradient(px, py, coreR * 0.4, px, py, haloR);
      redGrad.addColorStop(0, `rgba(255, ${Math.round(70 + tempNorm * 90)}, ${Math.round(28 + tempNorm * 140)}, ${0.42 + bleed * 0.32})`);
      redGrad.addColorStop(0.42, `rgba(215, ${Math.round(38 + tempNorm * 75)}, ${Math.round(18 + tempNorm * 120)}, ${0.20 + bleed * 0.22})`);
      redGrad.addColorStop(1, "rgba(180, 12, 8, 0)");
      c.fillStyle = redGrad;
      c.beginPath();
      c.arc(px, py, haloR, 0, Math.PI * 2);
      c.fill();

      // Hot filament core (tungsten warm -> daylight crisp white-cyan)
      const coreGrad = c.createRadialGradient(px, py, 1, px, py, coreR * 1.9);
      coreGrad.addColorStop(0, "#fff8e8");
      coreGrad.addColorStop(0.5, tempNorm > 0.5 ? "rgba(140, 232, 255, 0.9)" : "rgba(255, 196, 108, 0.92)");
      coreGrad.addColorStop(1, "rgba(255, 110, 48, 0)");
      c.fillStyle = coreGrad;
      c.beginPath();
      c.arc(px, py, coreR * 1.9, 0, Math.PI * 2);
      c.fill();
    });
    c.globalCompositeOperation = "source-over";

    // Optical sound-strip playhead line
    const hx = hlHead * w;
    c.strokeStyle = "rgba(82, 229, 178, 0.85)";
    c.lineWidth = 2;
    c.beginPath();
    c.moveTo(hx, 24);
    c.lineTo(hx, h - 24);
    c.stroke();
  }

  function stepHalation() {
    if (!hlRunning) {
      hlRaf = null;
      return;
    }
    const prev = hlHead;
    hlHead += 0.0055;
    if (hlHead >= 1.0) {
      hlHead = 0.0;
      hlCycle += 1;
      hlLastTick = -1;
    }

    const tick = Math.floor(hlHead * 12);
    if (tick !== hlLastTick) {
      hlLastTick = tick;
      triggerGateClick();
    }

    const bleed = Number(hlBleed?.value || 72) / 100;
    const tempNorm = (Number(hlTemp?.value || 3200) - 2800) / (5600 - 2800);
    hlPins.forEach((p) => {
      if (p.x >= prev && p.x < hlHead && p.lastHit !== hlCycle) {
        p.lastHit = hlCycle;
        triggerHalationPin(p, bleed, tempNorm);
      }
    });

    drawHalation();
    hlRaf = window.requestAnimationFrame(stepHalation);
  }

  if (hlCanvas) {
    hlCanvas.addEventListener("pointerdown", (e) => {
      const rect = hlCanvas.getBoundingClientRect();
      const x = Math.max(0.05, Math.min(0.95, (e.clientX - rect.left) / rect.width));
      const y = Math.max(0.12, Math.min(0.88, (e.clientY - rect.top) / rect.height));
      if (hlPins.length >= 8) hlPins.shift();
      const pin = { x, y, r: 0.9 + Math.random() * 0.35, lastHit: -1 };
      hlPins.push(pin);
      const bleed = Number(hlBleed?.value || 72) / 100;
      const tempNorm = (Number(hlTemp?.value || 3200) - 2800) / (5600 - 2800);
      triggerHalationPin(pin, bleed, tempNorm);
      drawHalation();
    });
  }

  if (hlPlayBtn) {
    hlPlayBtn.addEventListener("click", () => {
      hlRunning = !hlRunning;
      hlPlayBtn.textContent = hlRunning ? "Stop Optical Gate" : "Start Optical Gate";
      hlPlayBtn.classList.toggle("is-running", hlRunning);
      if (hlRunning && !hlRaf) stepHalation();
      else if (!hlRunning && hlStatus) hlStatus.textContent = "Optical gate paused.";
    });
  }

  if (hlResetBtn) {
    hlResetBtn.addEventListener("click", () => {
      hlPins = DEFAULT_HL_PINS.map((p) => ({ ...p }));
      drawHalation();
      if (hlStatus) hlStatus.textContent = "Reset to 4 default tungsten pins.";
    });
  }

  if (hlBleed) {
    syncRangeProgress(hlBleed);
    hlBleed.addEventListener("input", () => {
      if (hlBleedVal) hlBleedVal.textContent = hlBleed.value;
      syncRangeProgress(hlBleed);
      drawHalation();
    });
  }

  if (hlTemp) {
    syncRangeProgress(hlTemp);
    hlTemp.addEventListener("input", () => {
      if (hlTempVal) hlTempVal.textContent = hlTemp.value;
      syncRangeProgress(hlTemp);
      drawHalation();
    });
  }

  wireCopyButton("copy-draft-13-btn", "social-draft-13", "copy-feedback-13");
  drawHalation();
})();
