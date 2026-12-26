/* Client-side offline fallback engine using cached verified Indian legal datasets */

(function () {
  const STORAGE_KEY = "nyayasetu_offline_bundle_v1";

  const HINGLISH_HINTS = {
    muft: "free legal aid nalsa",
    kanooni: "legal aid",
    madad: "legal aid",
    sahayata: "legal aid",
    vakeel: "free lawyer legal aid",
    vakil: "free lawyer legal aid",
    mofat: "free legal aid",
    kaydeshir: "legal aid",
    shikayat: "complaint fir",
    takrar: "complaint fir",
    police: "fir complaint police",
    thana: "police station fir",
    grahak: "consumer rights",
    upbhokta: "consumer rights",
    dhoka: "fraud consumer cyber",
    thagi: "cyber fraud 1930",
    pagar: "wages salary worker",
    majduri: "wages worker",
    mahila: "women helpline domestic violence",
    buzurg: "senior citizen maintenance",
    jyeshtha: "senior citizen maintenance",
  };

  let bundle = null;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) bundle = JSON.parse(raw);
  } catch (_) {
    bundle = null;
  }

  function saveBundle(data) {
    if (!data || !Array.isArray(data.kb_docs)) return;
    bundle = data;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    } catch (_) {
      // Ignore storage quota errors
    }
  }

  function isReady() {
    return Boolean(bundle && Array.isArray(bundle.kb_docs));
  }

  function normalizeLang(lang) {
    const code = (lang || "en").toLowerCase().split("-")[0];
    const hasLang =
      bundle &&
      Array.isArray(bundle.languages) &&
      bundle.languages.some((l) => l.code === code);
    return hasLang ? code : "en";
  }

  function localizeMap(translations, lang) {
    const code = normalizeLang(lang);
    return translations[code] || translations.en || Object.values(translations)[0] || {};
  }

  function tokenize(text) {
    const expanded = (text || "")
      .toLowerCase()
      .split(/\s+/)
      .map((w) => (HINGLISH_HINTS[w] ? `${w} ${HINGLISH_HINTS[w]}` : w))
      .join(" ");
    return expanded.match(/[\p{L}\p{N}_]{2,}/gu) || [];
  }

  function findMatchingTerms(text, lang) {
    if (!isReady()) return [];
    const lower = (text || "").toLowerCase();
    const code = normalizeLang(lang);
    return bundle.glossary
      .filter((entry) => {
        const shortEn = entry.term.toLowerCase().split("(")[0].trim();
        const loc = localizeMap(entry.translations, code);
        const shortLoc = (loc.term || "").toLowerCase().split("(")[0].trim();
        const idPhrase = entry.id.replace(/-/g, " ");
        return [idPhrase, shortEn, shortLoc].some(
          (cand) => cand.length >= 3 && lower.includes(cand)
        );
      })
      .map((entry) => ({
        id: entry.id,
        category: entry.category,
        ...localizeMap(entry.translations, code),
      }));
  }

  function resolveServices(ids, lang) {
    const map = Object.fromEntries((bundle.directory || []).map((s) => [s.id, s]));
    return (ids || [])
      .map((id) => map[id])
      .filter(Boolean)
      .map((svc) => ({
        id: svc.id,
        name: svc.name,
        category: svc.category,
        helpline: svc.helpline,
        url: svc.url,
        is_toll_free: svc.is_toll_free,
        ...localizeMap(svc.translations, lang),
      }));
  }

  function getLanguages() {
    return isReady() ? bundle.languages : [];
  }

  function getUi(lang) {
    const code = normalizeLang(lang);
    const meta =
      bundle.languages.find((l) => l.code === code) || bundle.languages[0];
    return {
      lang: code,
      language_meta: meta,
      strings: bundle.ui_strings[code] || bundle.ui_strings.en,
      disclaimer: bundle.disclaimers[code] || bundle.disclaimers.en,
    };
  }

  function getTopics(lang) {
    const code = normalizeLang(lang);
    return bundle.kb_docs.map((doc) => {
      const loc = localizeMap(doc.content, code);
      return {
        id: doc.id,
        icon: doc.icon,
        topic: doc.topic,
        title: loc.title,
        summary: loc.summary,
        sample_question: doc.sample_questions[code] || doc.sample_questions.en,
        helpline: doc.source.helpline || "",
      };
    });
  }

  function ask(question, lang) {
    const code = normalizeLang(lang);
    const qTokens = tokenize(question);
    const qLower = (question || "").toLowerCase();

    let bestDoc = bundle.kb_docs[0];
    let bestScore = -1;

    bundle.kb_docs.forEach((doc) => {
      let score = 0;
      const haystack = [
        doc.topic,
        ...(doc.keywords || []),
        ...Object.values(doc.sample_questions || {}),
        ...Object.values(doc.content || {}).flatMap((c) => [
          c.title,
          c.summary,
          c.simple_explanation,
          ...(c.action_steps || []),
        ]),
      ]
        .join(" ")
        .toLowerCase();

      qTokens.forEach((tok) => {
        if (haystack.includes(tok)) score += 1.5;
      });
      (doc.keywords || []).forEach((kw) => {
        if (qLower.includes(kw.toLowerCase())) score += 4;
      });

      if (score > bestScore) {
        bestScore = score;
        bestDoc = doc;
      }
    });

    const loc = localizeMap(bestDoc.content, code);
    const lowConfidence = bestScore < 1.5;
    const chosen = lowConfidence ? bundle.kb_docs[0] : bestDoc;
    const chosenLoc = localizeMap(chosen.content, code);

    return {
      question,
      lang: code,
      topic_id: chosen.id,
      topic: chosen.topic,
      icon: chosen.icon,
      title: chosenLoc.title,
      summary: lowConfidence
        ? `${(bundle.ui_strings[code] || bundle.ui_strings.en).no_match} ${chosenLoc.summary}`
        : chosenLoc.summary,
      simple_explanation: chosenLoc.simple_explanation,
      action_steps: chosenLoc.action_steps,
      source: chosen.source,
      related_services: resolveServices(chosen.related_service_ids, code),
      matched_terms: findMatchingTerms(question, code),
      confidence: lowConfidence ? 0.25 : 0.85,
      low_confidence: lowConfidence,
      mode: "offline_verified_cache",
      disclaimer: bundle.disclaimers[code] || bundle.disclaimers.en,
    };
  }

  function simplify(text, lang) {
    const ans = ask(text, lang);
    return {
      input_text: text,
      lang: ans.lang,
      matched_terms: ans.matched_terms,
      related_guide: {
        topic_id: ans.topic_id,
        title: ans.title,
        summary: ans.summary,
        simple_explanation: ans.simple_explanation,
        source: ans.source,
      },
      disclaimer: ans.disclaimer,
    };
  }

  function getGlossary(lang, query = "") {
    const code = normalizeLang(lang);
    const q = (query || "").trim().toLowerCase();
    return bundle.glossary
      .map((entry) => ({
        id: entry.id,
        category: entry.category,
        ...localizeMap(entry.translations, code),
      }))
      .filter((item) => {
        if (!q) return true;
        return `${item.term} ${item.category} ${item.simple_meaning} ${item.example}`
          .toLowerCase()
          .includes(q);
      });
  }

  function getProcedures(lang) {
    const code = normalizeLang(lang);
    return bundle.procedures.map((proc) => ({
      id: proc.id,
      icon: proc.icon,
      official_portal: proc.official_portal,
      helpline: proc.helpline,
      ...localizeMap(proc.translations, code),
    }));
  }

  function getLegalAid(lang, query = "") {
    const code = normalizeLang(lang);
    const q = (query || "").trim().toLowerCase();
    return bundle.directory
      .map((svc) => ({
        id: svc.id,
        name: svc.name,
        category: svc.category,
        helpline: svc.helpline,
        url: svc.url,
        is_toll_free: svc.is_toll_free,
        ...localizeMap(svc.translations, code),
      }))
      .filter((svc) => {
        if (!q) return true;
        return `${svc.name} ${svc.category} ${svc.helpline} ${svc.description}`
          .toLowerCase()
          .includes(q);
      });
  }

  function getLaws(lang, query = "", letter = "") {
    const code = normalizeLang(lang);
    const q = (query || "").trim().toLowerCase();
    const targetLetter = (letter || "").trim().toUpperCase();
    return (bundle.laws || [])
      .map((law) => {
        const lawLetter = (law.letter || (law.name || "").slice(0, 1)).toUpperCase();
        return {
          id: law.id,
          letter: lawLetter,
          name: law.name,
          year: law.year,
          category: law.category,
          helpline: law.helpline,
          official_url: law.official_url,
          ...localizeMap(law.translations, code),
        };
      })
      .filter((law) => {
        if (targetLetter && law.letter !== targetLetter) return false;
        if (!q) return true;
        return `${law.name} ${law.year} ${law.category} ${law.title} ${law.simple_meaning} ${(law.key_rights || []).join(" ")}`
          .toLowerCase()
          .includes(q);
      })
      .sort((a, b) => (a.name || "").localeCompare(b.name || ""));
  }

  window.OfflineLegalEngine = {
    saveBundle,
    isReady,
    getLanguages,
    getUi,
    getTopics,
    ask,
    simplify,
    getGlossary,
    getProcedures,
    getLegalAid,
    getLaws,
  };
})();
