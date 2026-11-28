from dataclasses import dataclass
import re


@dataclass
class DetectionResult:
    is_question_or_request: bool
    reason: str
    normalized_text: str


# Conversational greetings or filler prefixes that often precede a spoken question
_LEADING_FILLER_RE = re.compile(
    r"^(?:(?:hey|hi|hello|okay|ok|so|well|um|uh|alright|please|excuse me|quick question)\b[\s,.:;-]*)+",
    re.IGNORECASE,
)

# Interrogative question starters ("What...", "How many...", "Who...", "When...", "Where...", "Why...", "Which...")
# Also catches common Whisper phonetic mishearings at the start of a question:
# - "Water some..." -> "What are some..."
# - "Watch the..." / "Watt is..." -> "What is..."
_WH_STARTER_RE = re.compile(
    r"^(?:what|what's|whats|water\s+(?:some|the|are)|how|who|who's|whos|when|when's|where|where's|why|which|whose)\b",
    re.IGNORECASE,
)

# Auxiliary / modal verb question starters ("Did we...", "Can you...", "Is the...", "Are we...", "Do we...", "Could you...")
_AUX_STARTER_RE = re.compile(
    r"^(?:did|do|does|is|are|was|were|can|could|will|would|should|shall|have|has|had|may|might)\s+"
    r"(?:we|you|they|i|he|she|it|the|this|that|there|anyone|somebody|someone|our|any)\b",
    re.IGNORECASE,
)

# Direct request / imperative starters ("Tell me...", "Explain...", "Explaining...", "Define...", "List...", "Show me...", "Give me...")
_REQUEST_STARTER_RE = re.compile(
    r"^(?:tell\s+(?:me|us)|explain(?:ing)?(?:\s+to\s+me|\s+me)?|define|describe|clarify|summarize|list|show\s+(?:me|us)|give\s+(?:me|us)|remind\s+(?:me|us)|check\s+(?:if|whether|how|what|who|when|where))\b",
    re.IGNORECASE,
)

# Embedded question phrases after a polite lead-in ("I was wondering how many...", "Do you know what...")
_EMBEDDED_QUESTION_RE = re.compile(
    r"\b(?:do\s+you\s+know|can\s+you\s+tell\s+(?:me|us)|could\s+you\s+tell\s+(?:me|us)|"
    r"can\s+you\s+explain|could\s+you\s+explain|i\s+was\s+wondering|let\s+me\s+ask)\s+"
    r"(?:what|how|who|when|where|why|which|if|whether)\b",
    re.IGNORECASE,
)

# Tag questions at the end of an utterance ("..., right?", "..., isn't it?", "..., did we?")
_TAG_QUESTION_RE = re.compile(
    r",\s*(?:right|correct|isn't\s+it|aren't\s+we|didn't\s+we|did\s+we|do\s+we|is\s+it|can\s+we)\s*\??$",
    re.IGNORECASE,
)

# Greeting / thanks / name-only callout patterns that must NEVER trigger an answer
_GREETING_OR_THANKS_RE = re.compile(
    r"^(?:thanks|thank\s+you|good\s+(?:morning|afternoon|evening)|nice\s+to\s+meet\s+you|see\s+you|bye)\b",
    re.IGNORECASE,
)


class QuestionDetector:
    """
    Step 2.3: Rule-based question and spoken-request detector.
    - Detects direct questions ("How many...", "What is...", "Did we...", "Can you...")
    - Detects spoken requests ("Tell me...", "Explain...", "Define...")
    - Works even if speech-to-text omits the trailing question mark.
    - If a multi-sentence utterance contains both a statement and a question (e.g., from background video
      or a speaker prefacing their question), extracts the clean question sentence.
    - Excludes declarative statements ("We decided 12 stalls..."), agenda transitions
      ("Let us move on..."), and name-only greetings ("Hey Ali, thanks for joining...").
    """

    def _detect_single(self, text: str) -> DetectionResult:
        raw = (text or "").strip()
        if not raw:
            return DetectionResult(False, "empty", "")

        # Collapse whitespace
        cleaned = re.sub(r"\s+", " ", raw).strip()
        # Normalize common STT phonetic mishearings at the start of a question
        cleaned = re.sub(r"^[Ww]ater,?\s+some\b", "What are some", cleaned)
        cleaned = re.sub(r"^(What\s+(?:is|are))\s+our\s+(?=[a-z])", r"\1 a ", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"^[Ee]xplaining\s+(?:what|how|why|the)\b", lambda m: "Explain " + m.group(0).split()[1], cleaned)
        has_question_mark = cleaned.endswith("?")

        # Strip punctuation from the edges for lexical checks
        core = cleaned.rstrip("?.!,;:").strip()
        words = core.split()

        # Too short to be a meaningful question/request (e.g., "Yes", "Okay", "Ali?")
        if len(words) < 3:
            return DetectionResult(False, "too_short", cleaned)

        # Strip leading filler/greeting ("Hey,", "Okay, so", "Please")
        stripped = _LEADING_FILLER_RE.sub("", core).strip()
        # If stripping filler leaves < 3 words (e.g., "Hey Ali"), it's a name-only mention
        stripped_words = stripped.split()
        if len(stripped_words) < 3:
            return DetectionResult(False, "name_or_filler_only", cleaned)

        # Exclude polite social thanks/greetings ("Hey Ali, thanks for joining the call")
        if _GREETING_OR_THANKS_RE.match(stripped):
            return DetectionResult(False, "social_greeting_or_thanks", cleaned)

        # 1. Check WH- question starter ("How many...", "What is...", "Who is...", "When is...")
        if _WH_STARTER_RE.match(stripped):
            return DetectionResult(True, "wh_question_starter", cleaned)

        # 2. Check auxiliary/modal question starter ("Did we...", "Can you...", "Is the...")
        if _AUX_STARTER_RE.match(stripped):
            return DetectionResult(True, "auxiliary_question_starter", cleaned)

        # 3. Check imperative request starter ("Tell me...", "Explain...", "Define...")
        if _REQUEST_STARTER_RE.match(stripped):
            return DetectionResult(True, "imperative_request_starter", cleaned)

        # 4. Check embedded question ("Do you know what...", "Can you tell me how...")
        if _EMBEDDED_QUESTION_RE.search(stripped):
            return DetectionResult(True, "embedded_question_phrase", cleaned)

        # 5. Check tag question ("..., right?")
        if _TAG_QUESTION_RE.search(cleaned):
            return DetectionResult(True, "tag_question", cleaned)

        # 6. Fallback: explicit question mark on a sentence with >= 4 words that isn't a greeting
        if has_question_mark and len(stripped_words) >= 4:
            return DetectionResult(True, "explicit_question_mark", cleaned)

        return DetectionResult(False, "declarative_statement", cleaned)

    def detect(self, text: str) -> DetectionResult:
        raw = (text or "").strip()
        if not raw:
            return DetectionResult(False, "empty", "")

        cleaned = re.sub(r"\s+", " ", raw).strip()
        # Split multi-sentence transcripts on sentence boundaries (. ? !)
        sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", cleaned) if s.strip()]
        if len(sentences) > 1:
            # Prefer the most recent valid question sentence in the utterance.
            # If the question sentence is short or contains pronouns/references ("What should I prefer?",
            # "What about the second one?") and is preceded by a setup sentence in the same utterance
            # ("I was thinking of using C++ or Java for DSA. What should I prefer?"), keep the full utterance
            # so the setup context is never lost!
            for idx in range(len(sentences) - 1, -1, -1):
                sent = sentences[idx]
                res = self._detect_single(sent)
                if res.is_question_or_request:
                    if idx > 0 and len(sent.split()) <= 8 and len(cleaned) <= 220:
                        return DetectionResult(True, res.reason, cleaned)
                    return res

        return self._detect_single(cleaned)


question_detector = QuestionDetector()
