import io
import re
from collections import Counter
from biased_words import biased_words
from docx import Document
import PyPDF2


def clean_text(text: str) -> str:
    """Lowercase and remove punctuation from text."""
    if not text:
        return ""
    return re.sub(r"[^\w\s]", "", text.lower())


def detect_bias(text: str):
    """Detect biased words in text and return list of detections.

    Each detection is a dict: {'word': original_word, 'suggestion': suggestion, 'count': n}
    """
    if not text:
        return []

    # Build cleaned lookup so keys match cleaned words (punctuation removed)
    cleaned_to_original = {}
    cleaned_to_suggestion = {}
    for k, v in biased_words.items():
        ck = re.sub(r"[^\w\s]", "", k.lower())
        cleaned_to_original[ck] = k
        cleaned_to_suggestion[ck] = v

    cleaned = clean_text(text)
    words = cleaned.split()
    counts = Counter(words)

    detections = []
    for ck, orig in cleaned_to_original.items():
        if counts.get(ck, 0) > 0:
            detections.append({
                "word": orig,
                "suggestion": cleaned_to_suggestion[ck],
                "count": counts[ck],
            })

    return detections


def read_uploaded_file(uploaded_file) -> str:
    """Read uploaded file (txt, docx, pdf) and return extracted text as string."""
    if uploaded_file is None:
        return ""

    name = getattr(uploaded_file, "name", "").lower()

    # Ensure the file pointer is at the start if possible
    try:
        uploaded_file.seek(0)
    except Exception:
        pass

    # Handle text files
    if name.endswith(".txt"):
        try:
            raw = uploaded_file.read()
            if isinstance(raw, bytes):
                try:
                    return raw.decode("utf-8")
                except Exception:
                    return raw.decode("latin-1", errors="ignore")
            return str(raw)
        except Exception:
            return ""

    # Handle DOCX using python-docx directly on the file-like object
    if name.endswith(".docx"):
        try:
            try:
                uploaded_file.seek(0)
            except Exception:
                pass

            doc = Document(uploaded_file)
            paragraphs = [(p.text or "") for p in doc.paragraphs]
            # Filter out empty paragraphs and strip whitespace
            paragraphs = [p.strip() for p in paragraphs if p.strip()]
            return "\n".join(paragraphs)
        except Exception:
            # Fallback: read bytes then parse
            try:
                raw = uploaded_file.read()
                fp = io.BytesIO(raw)
                doc = Document(fp)
                paragraphs = [(p.text or "") for p in doc.paragraphs]
                paragraphs = [p.strip() for p in paragraphs if p.strip()]
                return "\n".join(paragraphs)
            except Exception:
                return ""

    # Handle PDFs by reading bytes into BytesIO for PyPDF2
    if name.endswith(".pdf"):
        try:
            try:
                uploaded_file.seek(0)
            except Exception:
                pass
            raw = uploaded_file.read()
            fp = io.BytesIO(raw)
            reader = PyPDF2.PdfReader(fp)
            texts = []
            for page in reader.pages:
                try:
                    texts.append(page.extract_text() or "")
                except Exception:
                    texts.append("")
            return "\n".join(texts)
        except Exception:
            return ""

    # Unknown type: attempt to read/decode as text
    try:
        try:
            uploaded_file.seek(0)
        except Exception:
            pass
        raw = uploaded_file.read()
        if isinstance(raw, bytes):
            try:
                return raw.decode("utf-8")
            except Exception:
                return raw.decode("latin-1", errors="ignore")
        return str(raw)
    except Exception:
        return ""


def auto_correct_text(text: str, detected_words) -> str:
    """Replace biased words with suggested neutral alternatives."""
    if not detected_words:
        return text

    result = text
    words_sorted = sorted(detected_words, key=lambda x: len(x["word"]), reverse=True)
    for item in words_sorted:
        word = item["word"]
        suggestion = item["suggestion"]
        pattern = re.compile(re.escape(word), flags=re.IGNORECASE)
        result = pattern.sub(suggestion, result)

    return result


def calculate_bias_score(text: str, detected_words) -> float:
    """Calculate bias score as (biased word occurrences / total words) * 100."""
    cleaned = clean_text(text)
    words = cleaned.split()
    total = len(words) if words else 0
    biased_count = sum(item.get("count", 0) for item in detected_words) if detected_words else 0
    if total == 0:
        return 0.0
    score = (biased_count / total) * 100
    return round(score, 2)


def highlight_text(text: str, detected_words) -> str:
    """Return HTML with biased words highlighted in red."""
    if not detected_words:
        # Escape minimal HTML and return original text inside a div
        return f"<div>{text}</div>"

    result = text
    # Sort by length to avoid partial overlapping replacements
    words_sorted = sorted(detected_words, key=lambda x: len(x["word"]), reverse=True)
    for item in words_sorted:
        word = item["word"]
        # Case-insensitive replace preserving original case
        pattern = re.compile(re.escape(word), flags=re.IGNORECASE)

        def _wrap(m):
            return f"<span style='color:red;font-weight:bold'>{m.group(0)}</span>"

        result = pattern.sub(_wrap, result)

    return f"<div>{result}</div>"
