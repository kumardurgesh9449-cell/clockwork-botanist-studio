(() => {
  const PRESETS = {
    carol: `const carol = [1984, "chimes", "phosphor"];\nfor (let step of carol) {\n  emit(step, "mint"); // magic inside the brick\n}`,
    shell: `function shellvetica(glyph) {\n  if (glyph === 84) return "copper";\n  return glyph + 12;\n}`,
    lattice: `let pulse = 0;\nwhile (pulse < 16) {\n  yield "botany" + pulse;\n  pulse = pulse + 1;\n}`
  };

  const SCALE_HZ = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00
  ];

  const KEYWORDS = new Set([
    "const", "let", "var", "for", "of", "in", "if",
    "else", "return", "function", "while", "yield"
  ]);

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
  const copyDraftBtn = document.getElementById("copy-draft-btn");
  const socialDraft = document.getElementById("social-draft");
  const copyFeedback = document.getElementById("copy-feedback");

  let audioCtx = null;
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

  function renderTokens() {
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

  function getPlayableTokens() {
    return tokens.filter((t) => t.playable);
  }

  function renderStepStrip() {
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
    if (!audioCtx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AudioCtx();
    }
    if (audioCtx.state === "suspended") {
      audioCtx.resume();
    }
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    const vol = Number(volRange.value) / 100;
    const freq = tokenToFreq(tok);

    osc.type = waveSelect.value;
    osc.frequency.setValueAtTime(freq, now);

    gain.gain.setValueAtTime(Math.max(0.001, vol * 0.35), now);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + 0.16);

    osc.connect(gain);
    gain.connect(audioCtx.destination);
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
      c.classList.toggle("is-current", i === (currentStep % 16));
    });

    synthStatus.textContent = `Step ${(currentStep % 16) + 1}: token "${tok.value}" -> ${freq.toFixed(1)} Hz (${waveSelect.value})`;
    currentStep += 1;
  }

  function startPlayback() {
    if (isPlaying) return;
    isPlaying = true;
    playBtn.setAttribute("aria-pressed", "true");
    playBtn.textContent = "Stop Chip";
    const intervalMs = Math.round((60 / Number(tempoRange.value)) * 500);
    advanceStep();
    timerId = window.setInterval(advanceStep, intervalMs);
  }

  function stopPlayback() {
    isPlaying = false;
    playBtn.setAttribute("aria-pressed", "false");
    playBtn.textContent = "Play Chip";
    if (timerId !== null) {
      window.clearInterval(timerId);
      timerId = null;
    }
    synthStatus.textContent = "Stopped.";
  }

  function syncRangeProgress(input) {
    if (!CSS.supports("accent-color", "auto")) {
      const min = Number(input.min || 0);
      const max = Number(input.max || 100);
      const pct = ((Number(input.value) - min) / (max - min)) * 100;
      input.style.setProperty("--progress", `${pct}%`);
    }
  }

  playBtn.addEventListener("click", () => {
    if (isPlaying) stopPlayback();
    else startPlayback();
  });

  stepBtn.addEventListener("click", () => {
    stopPlayback();
    advanceStep();
  });

  codeInput.addEventListener("input", () => {
    currentStep = 0;
    renderTokens();
  });

  presetSelect.addEventListener("change", () => {
    stopPlayback();
    codeInput.value = PRESETS[presetSelect.value] || PRESETS.carol;
    currentStep = 0;
    renderTokens();
    const label = presetSelect.options[presetSelect.selectedIndex]?.text || presetSelect.value;
    synthStatus.textContent = `Loaded preset "${label}". Press Play Chip or Step One Note.`;
  });

  tempoRange.addEventListener("input", () => {
    tempoVal.textContent = tempoRange.value;
    syncRangeProgress(tempoRange);
    if (isPlaying) {
      stopPlayback();
      startPlayback();
    }
  });

  volRange.addEventListener("input", () => {
    volVal.textContent = volRange.value;
    syncRangeProgress(volRange);
  });

  copyDraftBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(socialDraft.value);
      copyFeedback.textContent = "Copied post to clipboard.";
    } catch {
      socialDraft.select();
      copyFeedback.textContent = "Selected text—press Ctrl+C to copy.";
    }
  });

  syncRangeProgress(tempoRange);
  syncRangeProgress(volRange);
  renderTokens();
})();
