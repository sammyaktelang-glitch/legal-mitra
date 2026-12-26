"""Hybrid Verified RAG engine for Indian legal information, jargon simplification, and aid routing."""

from __future__ import annotations

import json
import logging
import math
import os
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.translator import (
    get_disclaimer,
    get_ui_strings,
    localize_record,
    normalize_lang,
    translate_text,
    translate_to_english,
)

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent / "data"

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for", "from",
    "get", "how", "i", "if", "in", "is", "it", "me", "my", "of", "on", "or",
    "that", "the", "this", "to", "what", "when", "where", "which", "who", "will",
    "with", "you", "your", "about", "into", "their", "them", "they", "have",
}

# Helpful phonetic/Hinglish/Marathish keywords to boost everyday voice queries.
TRANSLITERATION_HINTS: Dict[str, str] = {
    "muft": "free legal aid nalsa",
    "kanooni": "legal aid",
    "madad": "legal aid",
    "sahayata": "legal aid",
    "vakeel": "free lawyer legal aid",
    "vakil": "free lawyer legal aid",
    "mofat": "free legal aid",
    "kaydeshir": "legal aid",
    "shikayat": "complaint fir",
    "takrar": "complaint fir",
    "police": "fir complaint police",
    "thana": "police station fir",
    "grahak": "consumer rights",
    "upbhokta": "consumer rights",
    "dhoka": "fraud consumer cyber",
    "thagi": "cyber fraud 1930",
    "pagar": "wages salary worker",
    "majduri": "wages worker",
    "mahila": "women helpline domestic violence",
    "buzurg": "senior citizen maintenance",
    "jyeshtha": "senior citizen maintenance",
}


def _load_json(filename: str) -> list:
    with (DATA_DIR / filename).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _tokenize(text: str) -> List[str]:
    """Extract lowercase alphanumeric/Unicode word tokens excluding basic English stopwords."""
    raw = re.findall(r"[\w\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0980-\u09FF]+", (text or "").lower())
    return [tok for tok in raw if len(tok) > 1 and tok not in STOPWORDS]


def _expand_query(query: str) -> str:
    """Append transliteration hints when users speak Hinglish/Marathish words."""
    tokens = _tokenize(query)
    extras = [TRANSLITERATION_HINTS[t] for t in tokens if t in TRANSLITERATION_HINTS]
    if not extras:
        return query
    return f"{query} {' '.join(extras)}"


class LegalRAGEngine:
    """Retrieves verified Indian legal knowledge and generates accessible responses."""

    def __init__(self) -> None:
        self.kb_docs: List[dict] = _load_json("legal_kb.json")
        self.glossary: List[dict] = _load_json("glossary.json")
        self.procedures: List[dict] = _load_json("procedures.json")
        self.directory: List[dict] = _load_json("legal_aid_directory.json")
        self.laws: List[dict] = sorted(
            _load_json("laws_directory.json"),
            key=lambda item: item.get("name", "").lower(),
        )
        self.services_by_id: Dict[str, dict] = {item["id"]: item for item in self.directory}

        self._doc_tokens: List[Counter] = []
        self._doc_lengths: List[int] = []
        self._idf: Dict[str, float] = {}
        self._avg_dl: float = 1.0
        self._build_bm25_index()

    def _build_bm25_index(self) -> None:
        """Build an in-memory BM25 index across EN/HI/MR content, keywords, and sample queries."""
        doc_freq: Counter = Counter()
        for doc in self.kb_docs:
            parts: List[str] = [
                doc.get("topic", ""),
                " ".join(doc.get("keywords", [])),
                " ".join(doc.get("sample_questions", {}).values()),
            ]
            for lang_block in doc.get("content", {}).values():
                parts.append(lang_block.get("title", ""))
                parts.append(lang_block.get("summary", ""))
                parts.append(lang_block.get("simple_explanation", ""))
                parts.extend(lang_block.get("action_steps", []))

            # Weight topic + keywords higher by repeating them once in the indexable text.
            weighted_text = " ".join(parts) + " " + doc.get("topic", "") + " " + " ".join(doc.get("keywords", []))
            tokens = _tokenize(weighted_text)
            counts = Counter(tokens)
            self._doc_tokens.append(counts)
            self._doc_lengths.append(len(tokens))
            for token in counts:
                doc_freq[token] += 1

        total_docs = max(len(self.kb_docs), 1)
        self._avg_dl = sum(self._doc_lengths) / total_docs
        self._idf = {
            token: math.log((total_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for token, freq in doc_freq.items()
        }

    def _score_documents(self, query: str) -> List[Tuple[int, float]]:
        """Score all KB docs against a query using BM25 + phrase/fuzzy keyword bonus."""
        expanded = _expand_query(query)
        q_tokens = _tokenize(expanded)
        q_lower = expanded.lower()
        k1, b = 1.5, 0.75

        scored: List[Tuple[int, float]] = []
        for idx, doc in enumerate(self.kb_docs):
            counts = self._doc_tokens[idx]
            dl = max(self._doc_lengths[idx], 1)
            bm25 = 0.0
            for tok in q_tokens:
                if tok not in counts:
                    continue
                tf = counts[tok]
                idf = self._idf.get(tok, 0.0)
                bm25 += idf * ((tf * (k1 + 1)) / (tf + k1 * (1 - b + b * (dl / self._avg_dl))))

            # Exact multi-word keyword or topic phrase boost for short everyday questions.
            phrase_boost = 0.0
            for kw in doc.get("keywords", []):
                kw_l = kw.lower()
                if kw_l in q_lower:
                    phrase_boost += 3.5 + 0.5 * len(kw_l.split())
                else:
                    ratio = SequenceMatcher(None, q_lower, kw_l).ratio()
                    if ratio >= 0.72:
                        phrase_boost += 2.0 * ratio

            topic_l = doc.get("topic", "").lower()
            if topic_l and topic_l in q_lower:
                phrase_boost += 4.0

            scored.append((idx, bm25 + phrase_boost))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored

    def _retrieve_best(self, query: str, lang: str) -> Tuple[dict, float, str]:
        """Retrieve the highest-scoring verified KB document, translating query if cross-lingual."""
        scored = self._score_documents(query)
        best_idx, best_score = scored[0]
        effective_query = query

        # Cross-lingual fallback (especially for Tamil, Telugu, Bengali, or long regional queries)
        if best_score < 2.2 and lang not in ("en",):
            en_query = translate_to_english(query, source_lang=lang)
            if en_query and en_query.lower() != query.lower():
                en_scored = self._score_documents(en_query)
                if en_scored[0][1] > best_score:
                    best_idx, best_score = en_scored[0]
                    effective_query = en_query

        return self.kb_docs[best_idx], best_score, effective_query

    def _maybe_gemini_simplify(
        self,
        question: str,
        doc: dict,
        localized_content: dict,
        lang: str,
    ) -> Optional[Dict[str, Any]]:
        """Optionally use Gemini API to tailor the simplified explanation strictly from the retrieved source."""
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            return None

        target_lang_name = {
            "en": "English",
            "hi": "Hindi",
            "mr": "Marathi",
            "ta": "Tamil",
            "te": "Telugu",
            "bn": "Bengali",
            "gu": "Gujarati",
            "kn": "Kannada",
            "ml": "Malayalam",
            "pa": "Punjabi",
            "ur": "Urdu",
            "ne": "Nepali",
        }.get(lang, "English")

        prompt = (
            f"You are an Indian legal awareness assistant for citizens with limited literacy.\n"
            f"Answer the user's question in VERY SIMPLE everyday {target_lang_name} using ONLY the verified facts below.\n"
            f"Do not invent laws, fees, or sections not present in the source.\n"
            f"Return valid JSON with keys: summary (1 short sentence), simple_explanation (2-4 short easy sentences), action_steps (list of 3 short action bullets).\n\n"
            f"User question: {question}\n"
            f"Verified Source ({doc['source']['title']}):\n"
            f"Title: {localized_content['title']}\n"
            f"Summary: {localized_content['summary']}\n"
            f"Details: {localized_content['simple_explanation']}\n"
            f"Steps: {localized_content['action_steps']}\n"
        )

        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.5-flash:generateContent?key={api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        try:
            resp = httpx.post(endpoint, json=payload, timeout=8.0)
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            if (
                isinstance(parsed, dict)
                and isinstance(parsed.get("summary"), str)
                and isinstance(parsed.get("simple_explanation"), str)
                and isinstance(parsed.get("action_steps"), list)
            ):
                return parsed
        except Exception as exc:  # pragma: no cover - optional network enhancement
            logger.warning("Gemini grounded generation fallback: %s", exc)
        return None

    def find_matching_terms(self, text: str, lang: str = "en") -> List[dict]:
        """Find legal jargon terms mentioned in a query or pasted text and return simple meanings."""
        code = normalize_lang(lang)
        q_lower = (text or "").lower()
        q_en = translate_to_english(text, source_lang=code).lower() if not (text or "").isascii() else q_lower
        combined = f"{q_lower} {q_en}"

        matches: List[dict] = []
        for entry in self.glossary:
            entry_id = entry["id"].replace("-", " ")
            base_term = entry["term"].lower()
            short_name = base_term.split("(")[0].strip()
            localized = localize_record(entry["translations"], code)

            candidates = {
                entry_id,
                short_name,
                localized["term"].lower().split("(")[0].strip(),
            }
            if any(cand and len(cand) >= 3 and re.search(rf"\b{re.escape(cand)}\b", combined) for cand in candidates) or (
                any(cand in combined for cand in candidates if not cand.isascii())
            ):
                matches.append(
                    {
                        "id": entry["id"],
                        "category": entry["category"],
                        **localized,
                    }
                )
        return matches

    def _resolve_related_services(self, service_ids: List[str], lang: str) -> List[dict]:
        services: List[dict] = []
        for sid in service_ids:
            svc = self.services_by_id.get(sid)
            if not svc:
                continue
            loc = localize_record(svc["translations"], lang)
            services.append(
                {
                    "id": svc["id"],
                    "name": svc["name"],
                    "category": svc["category"],
                    "helpline": svc["helpline"],
                    "url": svc["url"],
                    "is_toll_free": svc["is_toll_free"],
                    **loc,
                }
            )
        return services

    def ask(self, question: str, lang: str = "en") -> dict:
        """Answer a citizen's question with simplified explanation, sources, and legal aid links."""
        code = normalize_lang(lang)
        clean_q = (question or "").strip()
        if not clean_q:
            raise ValueError("Please enter or speak a question.")

        doc, score, effective_q = self._retrieve_best(clean_q, code)
        matched_terms = self.find_matching_terms(clean_q, code)
        ui = get_ui_strings(code)

        # If query has low confidence (< 1.2) and doesn't match jargon, gently route to NALSA/Free Legal Aid
        low_confidence = score < 1.2
        if low_confidence:
            doc = self.kb_docs[0]  # Free Legal Aid (NALSA 15100)

        localized = localize_record(doc["content"], code)
        mode = "verified_rag_local"

        if not low_confidence:
            gemini_override = self._maybe_gemini_simplify(clean_q, doc, localized, code)
            if gemini_override:
                localized["summary"] = gemini_override["summary"]
                localized["simple_explanation"] = gemini_override["simple_explanation"]
                localized["action_steps"] = [str(s) for s in gemini_override["action_steps"][:4]]
                mode = "verified_rag_gemini"

        notice = ui["no_match"] if low_confidence else ""
        if notice:
            localized["summary"] = f"{notice} {localized['summary']}"

        return {
            "question": clean_q,
            "effective_query": effective_q,
            "lang": code,
            "topic_id": doc["id"],
            "topic": doc["topic"],
            "icon": doc["icon"],
            "title": localized["title"],
            "summary": localized["summary"],
            "simple_explanation": localized["simple_explanation"],
            "action_steps": localized["action_steps"],
            "source": doc["source"],
            "related_services": self._resolve_related_services(doc.get("related_service_ids", []), code),
            "matched_terms": matched_terms,
            "confidence": round(min(score / 8.0, 0.99), 2) if not low_confidence else 0.25,
            "low_confidence": low_confidence,
            "mode": mode,
            "disclaimer": get_disclaimer(code),
        }

    def simplify_text(self, text: str, lang: str = "en") -> dict:
        """Simplify legal jargon found in pasted text or ask the RAG engine if it's a question."""
        code = normalize_lang(lang)
        clean = (text or "").strip()
        if not clean:
            raise ValueError("Please enter legal text or a term to simplify.")

        matched_terms = self.find_matching_terms(clean, code)
        rag_answer = self.ask(clean, code)
        return {
            "input_text": clean,
            "lang": code,
            "matched_terms": matched_terms,
            "related_guide": {
                "topic_id": rag_answer["topic_id"],
                "title": rag_answer["title"],
                "summary": rag_answer["summary"],
                "simple_explanation": rag_answer["simple_explanation"],
                "source": rag_answer["source"],
            },
            "disclaimer": get_disclaimer(code),
        }

    def get_topics(self, lang: str = "en") -> List[dict]:
        """Return quick-tap topic cards with localized titles and sample questions."""
        code = normalize_lang(lang)
        items: List[dict] = []
        for doc in self.kb_docs:
            loc = localize_record(doc["content"], code)
            sample_q = doc["sample_questions"].get(code) or translate_text(
                doc["sample_questions"]["en"], code, "en"
            )
            items.append(
                {
                    "id": doc["id"],
                    "icon": doc["icon"],
                    "topic": doc["topic"],
                    "title": loc["title"],
                    "summary": loc["summary"],
                    "sample_question": sample_q,
                    "helpline": doc["source"].get("helpline", ""),
                }
            )
        return items

    def get_glossary(self, lang: str = "en", query: str = "") -> List[dict]:
        """Return simplified legal terms, optionally filtered by a search string."""
        code = normalize_lang(lang)
        q = (query or "").strip().lower()
        results: List[dict] = []
        for entry in self.glossary:
            loc = localize_record(entry["translations"], code)
            haystack = " ".join(
                [
                    entry["term"],
                    entry["category"],
                    loc.get("term", ""),
                    loc.get("simple_meaning", ""),
                    loc.get("example", ""),
                ]
            ).lower()
            if q and q not in haystack:
                continue
            results.append(
                {
                    "id": entry["id"],
                    "category": entry["category"],
                    **loc,
                }
            )
        return results

    def get_procedures(self, lang: str = "en") -> List[dict]:
        """Return localized step-by-step legal procedure guides."""
        code = normalize_lang(lang)
        guides: List[dict] = []
        for proc in self.procedures:
            loc = localize_record(proc["translations"], code)
            guides.append(
                {
                    "id": proc["id"],
                    "icon": proc["icon"],
                    "official_portal": proc["official_portal"],
                    "helpline": proc["helpline"],
                    **loc,
                }
            )
        return guides

    def get_legal_aid_directory(self, lang: str = "en", query: str = "") -> List[dict]:
        """Return localized official legal aid services and helplines."""
        code = normalize_lang(lang)
        q = (query or "").strip().lower()
        services: List[dict] = []
        for svc in self.directory:
            loc = localize_record(svc["translations"], code)
            haystack = " ".join(
                [
                    svc["name"],
                    svc["category"],
                    svc["helpline"],
                    loc.get("description", ""),
                    loc.get("when_to_contact", ""),
                ]
            ).lower()
            if q and q not in haystack:
                continue
            services.append(
                {
                    "id": svc["id"],
                    "name": svc["name"],
                    "category": svc["category"],
                    "helpline": svc["helpline"],
                    "url": svc["url"],
                    "is_toll_free": svc["is_toll_free"],
                    **loc,
                }
            )
        return services

    def get_laws(
        self, lang: str = "en", query: str = "", letter: str = ""
    ) -> List[dict]:
        """Return citizen laws in alphabetical A-Z order, filtered by search text or starting letter."""
        code = normalize_lang(lang)
        q = (query or "").strip().lower()
        target_letter = (letter or "").strip().upper()
        results: List[dict] = []

        for law in self.laws:
            law_letter = (law.get("letter") or law.get("name", "")[:1]).upper()
            if target_letter and law_letter != target_letter:
                continue
            loc = localize_record(law["translations"], code)
            haystack = " ".join(
                [
                    law.get("name", ""),
                    law.get("year", ""),
                    law.get("category", ""),
                    loc.get("title", ""),
                    loc.get("simple_meaning", ""),
                    " ".join(loc.get("key_rights", [])),
                ]
            ).lower()
            if q and q not in haystack:
                continue
            results.append(
                {
                    "id": law["id"],
                    "letter": law_letter,
                    "name": law["name"],
                    "year": law["year"],
                    "category": law["category"],
                    "helpline": law["helpline"],
                    "official_url": law["official_url"],
                    **loc,
                }
            )

        results.sort(key=lambda item: item.get("name", "").lower())
        return results
