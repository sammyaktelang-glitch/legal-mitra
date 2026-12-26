/* Legal Mitra accessible voice-first client */

const state = {
  lang: localStorage.getItem("legal_mitra_lang") || localStorage.getItem("nyayasetu_lang") || "",
  autoReadAloud: localStorage.getItem("legal_mitra_read_aloud") !== "false",
  languages: [],
  ui: {},
  recognition: null,
  isListening: false,
  currentAudio: null,
  activeListenBtn: null,
  deferredInstallPrompt: null,
  selectedLawLetter: "",
};

const els = {
  languageGate: document.getElementById("language-gate"),
  languageGrid: document.getElementById("language-grid"),
  appShell: document.getElementById("app-shell"),
  offlineBadge: document.getElementById("offline-badge"),
  installAppBtn: document.getElementById("install-app-btn"),
  phoneGuideBtn: document.getElementById("phone-guide-btn"),
  phoneModal: document.getElementById("phone-modal"),
  closePhoneModal: document.getElementById("close-phone-modal"),
  phoneLanUrl: document.getElementById("phone-lan-url"),
  openLangBtn: document.getElementById("open-lang-btn"),
  toggleReadAloud: document.getElementById("toggle-read-aloud"),
  uiReadAloudLabel: document.getElementById("ui-read-aloud-label"),
  uiCurrentLang: document.getElementById("ui-current-lang"),
  micBtn: document.getElementById("mic-btn"),
  micBtnLabel: document.getElementById("mic-btn-label"),
  voiceStatus: document.getElementById("voice-status"),
  askForm: document.getElementById("ask-form"),
  questionInput: document.getElementById("question-input"),
  answerContainer: document.getElementById("answer-container"),
  topicsGrid: document.getElementById("topics-grid"),
  lawsSearch: document.getElementById("laws-search"),
  lawsAlphaBar: document.getElementById("laws-alpha-bar"),
  lawsGrid: document.getElementById("laws-grid"),
  jargonForm: document.getElementById("jargon-form"),
  jargonInput: document.getElementById("jargon-input"),
  jargonResult: document.getElementById("jargon-result"),
  glossarySearch: document.getElementById("glossary-search"),
  glossaryGrid: document.getElementById("glossary-grid"),
  proceduresList: document.getElementById("procedures-list"),
  aidSearch: document.getElementById("aid-search"),
  aidGrid: document.getElementById("aid-grid"),
  uiDisclaimer: document.getElementById("ui-disclaimer"),
};

function updateConnectivityBadge() {
  if (!els.offlineBadge) return;
  const offlineReady = window.OfflineLegalEngine && window.OfflineLegalEngine.isReady();
  if (navigator.onLine) {
    els.offlineBadge.textContent = offlineReady ? "🟢 Offline Ready" : "🟢 Online";
  } else {
    els.offlineBadge.textContent = offlineReady ? "🟡 Offline Mode" : "🔴 Offline";
  }
}

async function apiJson(url, options, offlineFallback) {
  try {
    const resp = await fetch(url, options);
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "Request failed");
    return data;
  } catch (err) {
    if (offlineFallback && window.OfflineLegalEngine && window.OfflineLegalEngine.isReady()) {
      return offlineFallback();
    }
    throw err;
  }
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

function getLangMeta(code) {
  return state.languages.find((l) => l.code === code) || {
    code: "en",
    native_name: "English",
    speech_locale: "en-IN",
    greeting: "Tap the mic and ask your legal question in simple words.",
  };
}

function stopAllAudio() {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
  if (state.currentAudio) {
    state.currentAudio.pause();
    state.currentAudio.currentTime = 0;
    state.currentAudio = null;
  }
  if (state.activeListenBtn) {
    state.activeListenBtn.classList.remove("playing");
    state.activeListenBtn.innerHTML = `🔊 ${escapeHtml(state.ui.listen_answer || "Listen")}`;
    state.activeListenBtn = null;
  }
}

function findMatchingBrowserVoice(speechLocale) {
  if (!("speechSynthesis" in window)) return null;
  const voices = window.speechSynthesis.getVoices();
  const prefix = speechLocale.split("-")[0].toLowerCase();
  return (
    voices.find((v) => v.lang.toLowerCase() === speechLocale.toLowerCase()) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(prefix)) ||
    null
  );
}

async function speakText(text, btnEl = null) {
  const clean = (text || "").trim();
  if (!clean) return;

  // Clicking the currently playing button toggles playback off.
  if (btnEl && state.activeListenBtn === btnEl) {
    stopAllAudio();
    return;
  }

  stopAllAudio();
  if (btnEl) {
    state.activeListenBtn = btnEl;
    btnEl.classList.add("playing");
    btnEl.innerHTML = `⏹️ ${escapeHtml(state.ui.stop_audio || "Stop Audio")}`;
  }

  const meta = getLangMeta(state.lang);
  const localVoice = findMatchingBrowserVoice(meta.speech_locale);

  // Prefer backend gTTS for regional Indian scripts unless a native browser voice exists.
  if (!localVoice || state.lang !== "en") {
    try {
      const resp = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: clean, lang: state.lang }),
      });
      if (resp.ok) {
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        state.currentAudio = audio;
        audio.onended = () => {
          URL.revokeObjectURL(url);
          if (state.activeListenBtn === btnEl) stopAllAudio();
        };
        audio.onerror = () => {
          URL.revokeObjectURL(url);
          if (state.activeListenBtn === btnEl) stopAllAudio();
        };
        await audio.play();
        return;
      }
    } catch (_) {
      // Fall through to browser Web Speech API offline.
    }
  }

  if ("speechSynthesis" in window) {
    const utter = new SpeechSynthesisUtterance(clean);
    utter.lang = meta.speech_locale;
    if (localVoice) utter.voice = localVoice;
    utter.rate = 0.95;
    utter.onend = () => {
      if (state.activeListenBtn === btnEl) stopAllAudio();
    };
    utter.onerror = () => {
      if (state.activeListenBtn === btnEl) stopAllAudio();
    };
    window.speechSynthesis.speak(utter);
  }
}

function updateReadAloudButton() {
  els.toggleReadAloud.classList.toggle("active", state.autoReadAloud);
  els.toggleReadAloud.setAttribute("aria-pressed", String(state.autoReadAloud));
  els.uiReadAloudLabel.textContent = state.autoReadAloud
    ? state.ui.read_aloud_on || "Auto Read Aloud: ON"
    : state.ui.read_aloud_off || "Auto Read Aloud: OFF";
}

function applyUIText(payload) {
  state.ui = payload.strings;
  const s = payload.strings;
  document.documentElement.lang = payload.lang;
  document.getElementById("ui-app-title").textContent = s.app_title;
  document.getElementById("ui-app-tagline").textContent = s.app_tagline;
  els.uiCurrentLang.textContent = payload.language_meta.native_name;
  document.getElementById("ui-tab-ask").textContent = s.tab_ask;
  document.getElementById("ui-tab-laws").textContent = s.tab_laws || "All Laws";
  document.getElementById("ui-tab-terms").textContent = s.tab_terms;
  document.getElementById("ui-tab-steps").textContent = s.tab_steps;
  document.getElementById("ui-tab-aid").textContent = s.tab_aid;
  document.getElementById("ui-greeting").textContent = payload.language_meta.greeting;
  els.micBtnLabel.textContent = s.tap_to_speak;
  els.questionInput.placeholder = s.ask_placeholder;
  document.getElementById("ui-ask-button").textContent = s.ask_button;
  document.getElementById("ui-quick-topics").textContent = s.quick_topics;
  document.getElementById("ui-laws-title").textContent = s.laws_title || "Citizen's A–Z Law Dictionary";
  if (s.laws_search_placeholder) els.lawsSearch.placeholder = s.laws_search_placeholder;
  document.getElementById("ui-jargon-title").textContent = s.jargon_title;
  els.jargonInput.placeholder = s.jargon_placeholder;
  document.getElementById("ui-jargon-button").textContent = s.jargon_button;
  document.getElementById("ui-steps-title").textContent = s.steps_title;
  document.getElementById("ui-aid-title").textContent = s.aid_title;
  els.uiDisclaimer.textContent = `⚠️ ${payload.disclaimer}`;
  updateReadAloudButton();
}

async function selectLanguage(code, speakGreeting = true) {
  state.lang = code;
  localStorage.setItem("legal_mitra_lang", code);
  els.languageGate.classList.add("hidden");
  els.appShell.classList.remove("hidden");
  stopAllAudio();

  const uiData = await apiJson(
    `/api/ui?lang=${encodeURIComponent(code)}`,
    undefined,
    () => window.OfflineLegalEngine.getUi(code)
  );
  applyUIText(uiData);

  await Promise.all([loadTopics(), loadLaws(), loadGlossary(), loadProcedures(), loadLegalAid()]);

  if (speakGreeting && state.autoReadAloud) {
    speakText(uiData.language_meta.greeting);
  }
}

async function loadTopics() {
  const data = await apiJson(
    `/api/topics?lang=${encodeURIComponent(state.lang)}`,
    undefined,
    () => ({ lang: state.lang, topics: window.OfflineLegalEngine.getTopics(state.lang) })
  );
  els.topicsGrid.innerHTML = "";

  data.topics.forEach((topic) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "topic-card";
    btn.innerHTML = `
      <div class="topic-top">
        <span class="topic-icon" aria-hidden="true">${escapeHtml(topic.icon)}</span>
        ${topic.helpline ? `<span class="helpline-chip">📞 ${escapeHtml(topic.helpline)}</span>` : ""}
      </div>
      <h3 class="topic-title">${escapeHtml(topic.title)}</h3>
      <p class="topic-question">${escapeHtml(topic.sample_question)}</p>
    `;
    btn.addEventListener("click", () => {
      els.questionInput.value = topic.sample_question;
      submitQuestion(topic.sample_question);
    });
    els.topicsGrid.appendChild(btn);
  });
}

function renderAnswerCard(data) {
  const s = state.ui;
  const fullSpeech = [
    data.title,
    data.summary,
    data.simple_explanation,
    ...(data.action_steps || []),
  ].join(". ");

  const stepsHtml = (data.action_steps || [])
    .map((step) => `<li>${escapeHtml(step)}</li>`)
    .join("");

  const termsHtml = (data.matched_terms || []).length
    ? `
      <h4 class="sub-heading">📖 ${escapeHtml(s.tab_terms || "Simple Words")}</h4>
      <div class="term-pills">
        ${data.matched_terms
          .map(
            (t) => `
            <div class="term-pill-card">
              <strong>${escapeHtml(t.term)}:</strong> ${escapeHtml(t.simple_meaning)}
            </div>`
          )
          .join("")}
      </div>`
    : "";

  const servicesHtml = (data.related_services || []).length
    ? `
      <h4 class="sub-heading">🏛️ ${escapeHtml(s.helpful_services || "Official Legal Aid Services")}</h4>
      <div class="cards-grid">
        ${data.related_services
          .map(
            (svc) => `
            <div class="info-card">
              <strong>${escapeHtml(svc.name)}</strong>
              <p>${escapeHtml(svc.description)}</p>
              <div class="card-actions">
                ${
                  /^\d/.test(svc.helpline)
                    ? `<a class="call-btn" href="tel:${escapeHtml(svc.helpline.split("/")[0].trim())}">📞 ${escapeHtml(svc.helpline)}</a>`
                    : `<span class="helpline-chip">${escapeHtml(svc.helpline)}</span>`
                }
                <a class="portal-link" href="${escapeHtml(svc.url)}" target="_blank" rel="noopener noreferrer">🔗 ${escapeHtml(s.visit_portal || "Portal")}</a>
              </div>
            </div>`
          )
          .join("")}
      </div>`
    : "";

  els.answerContainer.innerHTML = `
    <div class="answer-header">
      <h3 class="answer-title">${escapeHtml(data.icon)} ${escapeHtml(data.title)}</h3>
      <button id="answer-listen-btn" class="listen-btn" type="button">
        🔊 ${escapeHtml(s.listen_answer || "Listen")}
      </button>
    </div>
    <p class="answer-summary">${escapeHtml(data.summary)}</p>
    <p class="answer-explanation">${escapeHtml(data.simple_explanation)}</p>
    <h4 class="sub-heading">✅ ${escapeHtml(s.what_to_do || "What You Can Do Next")}</h4>
    <ol class="steps-ol">${stepsHtml}</ol>
    ${termsHtml}
    <div class="source-box">
      <strong>📚 ${escapeHtml(s.official_source || "Verified Official Source")}:</strong>
      ${escapeHtml(data.source.title)} —
      <a href="${escapeHtml(data.source.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(data.source.url)}</a>
      ${data.source.helpline ? ` | 📞 <strong>${escapeHtml(data.source.helpline)}</strong>` : ""}
    </div>
    ${servicesHtml}
  `;

  els.answerContainer.classList.remove("hidden");
  els.answerContainer.scrollIntoView({ behavior: "smooth", block: "nearest" });

  const listenBtn = document.getElementById("answer-listen-btn");
  listenBtn.addEventListener("click", () => speakText(fullSpeech, listenBtn));

  if (state.autoReadAloud) {
    speakText(fullSpeech, listenBtn);
  }
}

async function submitQuestion(questionText) {
  const clean = (questionText || "").trim();
  if (!clean) return;

  const submitBtn = document.getElementById("ask-submit-btn");
  submitBtn.disabled = true;
  try {
    const data = await apiJson(
      "/api/ask",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: clean, lang: state.lang }),
      },
      () => window.OfflineLegalEngine.ask(clean, state.lang)
    );
    renderAnswerCard(data);
  } catch (err) {
    els.voiceStatus.textContent = err.message;
  } finally {
    submitBtn.disabled = false;
  }
}

async function loadLaws(query = els.lawsSearch ? els.lawsSearch.value : "", letter = state.selectedLawLetter) {
  const data = await apiJson(
    `/api/laws?lang=${encodeURIComponent(state.lang)}&q=${encodeURIComponent(query)}&letter=${encodeURIComponent(letter)}`,
    undefined,
    () => ({ lang: state.lang, laws: window.OfflineLegalEngine.getLaws(state.lang, query, letter) })
  );

  // Build A-Z filter bar from full list when unfiltered by letter
  if (!letter && !query) {
    const letters = Array.from(new Set(data.laws.map((l) => l.letter))).sort();
    els.lawsAlphaBar.innerHTML = "";
    const allBtn = document.createElement("button");
    allBtn.type = "button";
    allBtn.className = `alpha-btn ${state.selectedLawLetter === "" ? "active" : ""}`;
    allBtn.textContent = state.ui.laws_all_letters || "All A–Z";
    allBtn.addEventListener("click", () => {
      state.selectedLawLetter = "";
      loadLaws(els.lawsSearch.value, "");
      updateAlphaButtons();
    });
    els.lawsAlphaBar.appendChild(allBtn);

    letters.forEach((ltr) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `alpha-btn ${state.selectedLawLetter === ltr ? "active" : ""}`;
      btn.dataset.letter = ltr;
      btn.textContent = ltr;
      btn.addEventListener("click", () => {
        state.selectedLawLetter = state.selectedLawLetter === ltr ? "" : ltr;
        loadLaws(els.lawsSearch.value, state.selectedLawLetter);
        updateAlphaButtons();
      });
      els.lawsAlphaBar.appendChild(btn);
    });
  }

  els.lawsGrid.innerHTML = "";
  const s = state.ui;
  if (!data.laws.length) {
    els.lawsGrid.innerHTML = `<div class="info-card"><p>No matching law found. Try clearing the search box or tapping <strong>${escapeHtml(s.laws_all_letters || "All A–Z")}</strong>.</p></div>`;
    return;
  }

  data.laws.forEach((law) => {
    const card = document.createElement("article");
    card.className = "info-card";
    const rightsList = (law.key_rights || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("");
    const speakPayload = [law.title, law.simple_meaning, ...(law.key_rights || [])].join(". ");
    const hasDialable = /^\d/.test(law.helpline || "");
    card.innerHTML = `
      <div class="info-card-header">
        <div class="law-meta-row">
          <span class="law-letter-badge">${escapeHtml(law.letter)}</span>
          <span class="category-tag">${escapeHtml(law.category)} • ${escapeHtml(law.year)}</span>
        </div>
        <button class="listen-btn" type="button">🔊 ${escapeHtml(s.listen_answer || "Listen")}</button>
      </div>
      <h3 class="topic-title">${escapeHtml(law.title)}</h3>
      <p>${escapeHtml(law.simple_meaning)}</p>
      <ul class="law-rights-ul">${rightsList}</ul>
      <div class="card-actions">
        ${
          hasDialable
            ? `<a class="call-btn" href="tel:${escapeHtml(law.helpline)}">📞 ${escapeHtml(law.helpline)}</a>`
            : ""
        }
        <a class="portal-link" href="${escapeHtml(law.official_url)}" target="_blank" rel="noopener noreferrer">🔗 ${escapeHtml(s.visit_portal || "Open Official Portal")}</a>
      </div>
    `;
    const btn = card.querySelector(".listen-btn");
    btn.addEventListener("click", () => speakText(speakPayload, btn));
    els.lawsGrid.appendChild(card);
  });
}

function updateAlphaButtons() {
  els.lawsAlphaBar.querySelectorAll(".alpha-btn").forEach((b) => {
    const ltr = b.dataset.letter || "";
    b.classList.toggle("active", ltr === state.selectedLawLetter);
  });
}

async function loadGlossary(query = "") {
  const data = await apiJson(
    `/api/glossary?lang=${encodeURIComponent(state.lang)}&q=${encodeURIComponent(query)}`,
    undefined,
    () => ({ lang: state.lang, terms: window.OfflineLegalEngine.getGlossary(state.lang, query) })
  );
  els.glossaryGrid.innerHTML = "";

  data.terms.forEach((item) => {
    const card = document.createElement("article");
    card.className = "info-card";
    const speakPayload = `${item.term}. ${item.simple_meaning}. ${item.example}`;
    card.innerHTML = `
      <div class="info-card-header">
        <span class="category-tag">${escapeHtml(item.category)}</span>
        <button class="listen-btn" type="button">🔊 ${escapeHtml(state.ui.listen_answer || "Listen")}</button>
      </div>
      <h3 class="topic-title">${escapeHtml(item.term)}</h3>
      <p>${escapeHtml(item.simple_meaning)}</p>
      <p class="topic-question">💡 ${escapeHtml(item.example)}</p>
    `;
    const btn = card.querySelector(".listen-btn");
    btn.addEventListener("click", () => speakText(speakPayload, btn));
    els.glossaryGrid.appendChild(card);
  });
}

async function loadProcedures() {
  const data = await apiJson(
    `/api/procedures?lang=${encodeURIComponent(state.lang)}`,
    undefined,
    () => ({ lang: state.lang, procedures: window.OfflineLegalEngine.getProcedures(state.lang) })
  );
  els.proceduresList.innerHTML = "";
  const s = state.ui;

  data.procedures.forEach((proc) => {
    const card = document.createElement("article");
    card.className = "procedure-card";
    const speakPayload = [proc.title, proc.who_can_use, ...(proc.steps || [])].join(". ");
    card.innerHTML = `
      <div class="answer-header">
        <div>
          <h3 class="answer-title">${escapeHtml(proc.icon)} ${escapeHtml(proc.title)}</h3>
          <p class="topic-question">${escapeHtml(proc.subtitle)}</p>
        </div>
        <button class="listen-btn" type="button">🔊 ${escapeHtml(s.listen_answer || "Listen")}</button>
      </div>
      <p><strong>${escapeHtml(proc.who_can_use)}</strong></p>
      <div class="docs-box">
        <strong>📋 ${escapeHtml(s.docs_needed || "Documents Helpful to Keep")}:</strong>
        <ul>
          ${(proc.documents_needed || []).map((d) => `<li>${escapeHtml(d)}</li>`).join("")}
        </ul>
      </div>
      <ol class="steps-ol">
        ${(proc.steps || []).map((st) => `<li>${escapeHtml(st)}</li>`).join("")}
      </ol>
      <div class="card-actions">
        <a class="call-btn" href="tel:${escapeHtml(proc.helpline)}">📞 ${escapeHtml(s.call_helpline || "Helpline")}: ${escapeHtml(proc.helpline)}</a>
        <a class="portal-link" href="${escapeHtml(proc.official_portal)}" target="_blank" rel="noopener noreferrer">🔗 ${escapeHtml(s.visit_portal || "Open Official Portal")}</a>
      </div>
    `;
    const btn = card.querySelector(".listen-btn");
    btn.addEventListener("click", () => speakText(speakPayload, btn));
    els.proceduresList.appendChild(card);
  });
}

async function loadLegalAid(query = "") {
  const data = await apiJson(
    `/api/legal-aid?lang=${encodeURIComponent(state.lang)}&q=${encodeURIComponent(query)}`,
    undefined,
    () => ({ lang: state.lang, services: window.OfflineLegalEngine.getLegalAid(state.lang, query) })
  );
  els.aidGrid.innerHTML = "";
  const s = state.ui;

  data.services.forEach((svc) => {
    const card = document.createElement("article");
    card.className = "info-card";
    const speakPayload = `${svc.name}. ${svc.description}. ${svc.when_to_contact}`;
    const hasDialable = /^\d/.test(svc.helpline);
    card.innerHTML = `
      <div class="info-card-header">
        <span class="category-tag">${escapeHtml(svc.category)}</span>
        <button class="listen-btn" type="button">🔊 ${escapeHtml(s.listen_answer || "Listen")}</button>
      </div>
      <h3 class="topic-title">${escapeHtml(svc.name)}</h3>
      <p>${escapeHtml(svc.description)}</p>
      <p class="topic-question">👉 ${escapeHtml(svc.when_to_contact)}</p>
      <div class="card-actions">
        ${
          hasDialable
            ? `<a class="call-btn" href="tel:${escapeHtml(svc.helpline.split("/")[0].trim())}">📞 ${escapeHtml(svc.helpline)}</a>`
            : `<span class="helpline-chip">${escapeHtml(svc.helpline)}</span>`
        }
        <a class="portal-link" href="${escapeHtml(svc.url)}" target="_blank" rel="noopener noreferrer">🔗 ${escapeHtml(s.visit_portal || "Open Official Portal")}</a>
      </div>
    `;
    const btn = card.querySelector(".listen-btn");
    btn.addEventListener("click", () => speakText(speakPayload, btn));
    els.aidGrid.appendChild(card);
  });
}

function toggleVoiceInput() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    els.voiceStatus.textContent =
      "Voice input works best in Chrome or Edge. You can also type or tap any question card below.";
    return;
  }

  if (state.isListening && state.recognition) {
    state.recognition.stop();
    return;
  }

  stopAllAudio();
  const recognition = new SpeechRecognition();
  state.recognition = recognition;
  recognition.lang = getLangMeta(state.lang).speech_locale;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.onstart = () => {
    state.isListening = true;
    els.micBtn.classList.add("listening");
    els.micBtnLabel.textContent = state.ui.stop_listening || "Tap to Stop";
    els.voiceStatus.textContent = state.ui.listening || "Listening... Speak clearly now";
  };

  recognition.onresult = (event) => {
    const transcript = Array.from(event.results)
      .map((r) => r[0].transcript)
      .join(" ");
    els.questionInput.value = transcript;
    if (event.results[0].isFinal) {
      submitQuestion(transcript);
    }
  };

  recognition.onerror = (event) => {
    els.voiceStatus.textContent =
      event.error === "not-allowed"
        ? "Microphone permission was blocked. Please allow mic access or tap a question below."
        : "Could not hear clearly. Please try speaking again or type your question.";
  };

  recognition.onend = () => {
    state.isListening = false;
    els.micBtn.classList.remove("listening");
    els.micBtnLabel.textContent = state.ui.tap_to_speak || "Tap to Speak Your Question";
  };

  recognition.start();
}

async function syncOfflineBundle() {
  try {
    const resp = await fetch("/api/offline-bundle");
    if (resp.ok) {
      const bundleData = await resp.json();
      if (window.OfflineLegalEngine) {
        window.OfflineLegalEngine.saveBundle(bundleData);
      }
    }
  } catch (_) {
    // Already offline; use cached bundle if available.
  }
  updateConnectivityBadge();
}

function registerServiceWorker() {
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }
}

async function initApp() {
  registerServiceWorker();
  window.addEventListener("online", updateConnectivityBadge);
  window.addEventListener("offline", updateConnectivityBadge);

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    state.deferredInstallPrompt = e;
    if (els.installAppBtn) els.installAppBtn.classList.remove("hidden");
  });

  if (els.installAppBtn) {
    els.installAppBtn.addEventListener("click", async () => {
      if (!state.deferredInstallPrompt) return;
      state.deferredInstallPrompt.prompt();
      await state.deferredInstallPrompt.userChoice;
      state.deferredInstallPrompt = null;
      els.installAppBtn.classList.add("hidden");
    });
  }

  if (els.phoneGuideBtn && els.phoneModal) {
    els.phoneGuideBtn.addEventListener("click", async () => {
      els.phoneModal.classList.remove("hidden");
      try {
        const res = await fetch("/api/network-info");
        if (res.ok) {
          const info = await res.json();
          els.phoneLanUrl.textContent = info.lan_url;
        }
      } catch (_) {
        els.phoneLanUrl.textContent = window.location.origin;
      }
    });
    els.closePhoneModal.addEventListener("click", () => {
      els.phoneModal.classList.add("hidden");
    });
    els.phoneModal.addEventListener("click", (e) => {
      if (e.target === els.phoneModal) els.phoneModal.classList.add("hidden");
    });
  }

  // Warm offline bundle in parallel so even offline language selection works.
  await syncOfflineBundle();

  const data = await apiJson(
    "/api/languages",
    undefined,
    () => ({ languages: window.OfflineLegalEngine.getLanguages() })
  );
  state.languages = data.languages;

  els.languageGrid.innerHTML = "";
  state.languages.forEach((lang) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "lang-card-btn";
    btn.innerHTML = `
      <span class="lang-badge">${escapeHtml(lang.badge)}</span>
      <span>
        <span class="lang-native">${escapeHtml(lang.native_name)}</span>
        <span class="lang-english">${escapeHtml(lang.name)}</span>
      </span>
    `;
    btn.addEventListener("click", () => selectLanguage(lang.code, true));
    els.languageGrid.appendChild(btn);
  });

  // Wire navigation tabs
  document.querySelectorAll(".nav-tab").forEach((tabBtn) => {
    tabBtn.addEventListener("click", () => {
      const target = tabBtn.dataset.tab;
      document.querySelectorAll(".nav-tab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      tabBtn.classList.add("active");
      document.getElementById(`panel-${target}`).classList.add("active");
    });
  });

  els.openLangBtn.addEventListener("click", () => {
    stopAllAudio();
    els.appShell.classList.add("hidden");
    els.languageGate.classList.remove("hidden");
  });

  els.toggleReadAloud.addEventListener("click", () => {
    state.autoReadAloud = !state.autoReadAloud;
    localStorage.setItem("legal_mitra_read_aloud", String(state.autoReadAloud));
    if (!state.autoReadAloud) stopAllAudio();
    updateReadAloudButton();
  });

  els.micBtn.addEventListener("click", toggleVoiceInput);

  els.askForm.addEventListener("submit", (e) => {
    e.preventDefault();
    submitQuestion(els.questionInput.value);
  });

  els.jargonForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = els.jargonInput.value.trim();
    if (!text) return;
    const out = await apiJson(
      "/api/simplify",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, lang: state.lang }),
      },
      () => window.OfflineLegalEngine.simplify(text, state.lang)
    );

    const termsMarkup = (out.matched_terms || []).length
      ? out.matched_terms
          .map(
            (t) => `
          <div class="term-pill-card">
            <strong>${escapeHtml(t.term)}:</strong> ${escapeHtml(t.simple_meaning)}
            <div><small>💡 ${escapeHtml(t.example)}</small></div>
          </div>`
          )
          .join("")
      : "";

    els.jargonResult.innerHTML = `
      <div class="answer-header" style="margin-top:16px">
        <h3 class="topic-title">${escapeHtml(out.related_guide.title)}</h3>
        <button id="jargon-listen-btn" class="listen-btn" type="button">🔊 ${escapeHtml(state.ui.listen_answer || "Listen")}</button>
      </div>
      ${termsMarkup}
      <p class="answer-summary">${escapeHtml(out.related_guide.summary)}</p>
      <p>${escapeHtml(out.related_guide.simple_explanation)}</p>
    `;
    els.jargonResult.classList.remove("hidden");
    const jBtn = document.getElementById("jargon-listen-btn");
    const speech = `${out.related_guide.title}. ${out.related_guide.summary}. ${out.related_guide.simple_explanation}`;
    jBtn.addEventListener("click", () => speakText(speech, jBtn));
    if (state.autoReadAloud) speakText(speech, jBtn);
  });

  els.lawsSearch.addEventListener("input", (e) => loadLaws(e.target.value, state.selectedLawLetter));
  els.glossarySearch.addEventListener("input", (e) => loadGlossary(e.target.value));
  els.aidSearch.addEventListener("input", (e) => loadLegalAid(e.target.value));

  if ("speechSynthesis" in window) {
    window.speechSynthesis.getVoices();
  }

  // Show language gate on first visit; restore automatically if already selected.
  if (state.lang) {
    await selectLanguage(state.lang, false);
  }
}

initApp();
