import os
import re
from dotenv import load_dotenv
from utils.embeddings import get_all_text, search

load_dotenv()

MAX_CONTEXT_CHARS = int(os.getenv('MAX_CONTEXT_CHARS', '2000'))
SEARCH_K = int(os.getenv('SEARCH_K', '5'))
SUMMARY_SENTENCES = int(os.getenv('SUMMARY_SENTENCES', '3'))
QUIZ_QUESTIONS = int(os.getenv('QUIZ_QUESTIONS', '4'))

STOPWORDS = {
    'the', 'and', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'of', 'in', 'to', 'for', 'with', 'on', 'that', 'this', 'it', 'as', 'at',
    'by', 'from', 'or', 'but', 'not', 'which', 'you', 'your', 'their', 'they',
    'we', 'our', 'us', 'them', 'can', 'will', 'would', 'should', 'could',
    'may', 'might', 'has', 'have', 'had', 'do', 'does', 'did', 'so', 'if', 'then'
}


def _normalize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def _build_frequency(text: str) -> dict[str, int]:
    words = [word for word in _normalize(text) if word not in STOPWORDS]
    freq = {}
    for word in words:
        freq[word] = freq.get(word, 0) + 1
    return freq


def _sentence_score(sentence: str, frequency: dict[str, int]) -> int:
    words = _normalize(sentence)
    base_score = sum(frequency.get(word, 0) for word in words)
    length_bonus = min(max(len(words) - 5, 0), 20)
    return base_score * 2 + length_bonus


def _prepare_context(query: str, k: int = SEARCH_K) -> str:
    chunks = search(query, k=k)
    if not chunks:
        return ""

    unique_chunks = []
    seen = set()
    for chunk in chunks:
        normalized = chunk.strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            unique_chunks.append(normalized)

    return " ".join(unique_chunks)[:MAX_CONTEXT_CHARS]


def _best_sentence(context: str, question: str) -> str:
    sentences = re.split(r'(?<=[.!?])\s+', context.strip())
    query_terms = set(_normalize(question))
    if not query_terms:
        return sentences[0] if sentences else context.strip()

    best = ""
    best_score = 0
    for sentence in sentences:
        words = _normalize(sentence)
        score = sum(1 for w in words if w in query_terms)
        if score > best_score:
            best_score = score
            best = sentence

    if best_score > 0:
        return best.strip()
    return sentences[0].strip() if sentences else context.strip()


def _simple_chat_response(question: str) -> str | None:
    normalized = _normalize(question)
    normalized_set = set(normalized)
    text = question.lower().strip()

    greetings = {"hi", "hello", "hey", "good morning", "good afternoon", "good evening"}
    if any(greet in text for greet in greetings) and len(normalized) <= 4:
        return "Hello! I'm your study assistant. Upload a PDF and ask me questions about it."

    if "help" in normalized_set and "study" in normalized_set:
        return "Sure! I can help you study. Upload a PDF and ask me questions about the content."

    if "help" in normalized_set:
        return "I can help you with your uploaded PDF. Try asking for a summary, a quiz, or a question about the document."

    if "thank" in normalized_set or "thanks" in normalized_set:
        return "You're welcome! Feel free to ask another question."

    if "bye" in normalized_set or "goodbye" in normalized_set:
        return "Goodbye! Come back anytime when you want to study."

    if "can" in normalized_set and "you" in normalized_set and "help" in normalized_set:
        return "Yes, I can help you study. Upload a PDF and ask me anything about its contents."

    return None


def _extract_top_sentences(text: str, count: int = SUMMARY_SENTENCES) -> list[str]:
    sentences = re.split(r'(?<=[.!?])\s+', text.replace('\n', ' ').strip())
    frequency = _build_frequency(text)
    scored = [
        (index, _sentence_score(sentence, frequency), sentence.strip())
        for index, sentence in enumerate(sentences)
        if sentence.strip() and len(sentence.strip()) > 40
    ]

    if not scored:
        return [sentence.strip() for sentence in sentences if sentence.strip()][:count]

    scored.sort(key=lambda item: (-item[1], item[0]))
    top_sentences = sorted(scored[: count * 2], key=lambda item: item[0])
    selected = [sentence for _, _, sentence in top_sentences][:count]
    if len(selected) < count:
        first_sentences = [sentence.strip() for sentence in sentences if sentence.strip()]
        for sentence in first_sentences:
            if sentence not in selected:
                selected.append(sentence)
            if len(selected) >= count:
                break
    return selected[:count]


def _generate_question_answer(sentence: str):
    sentence = sentence.strip()
    match = re.search(
        r"^(.+?)\s+(is|are|was|were|means|refers to|includes|contains)\s+(.+?)(?:[.?!]|$)",
        sentence,
        re.IGNORECASE,
    )
    if match:
        subject = match.group(1).strip()
        verb = match.group(2).lower()
        answer = match.group(3).strip().rstrip('.!?')
        if verb in {"is", "was"}:
            question = f"What is {subject}?"
        elif verb in {"are", "were"}:
            question = f"What are {subject}?"
        elif verb in {"means", "refers to"}:
            question = f"What does {subject} {verb}?"
        elif verb in {"includes", "contains"}:
            question = f"What does {subject} include?"
        else:
            question = f"What {verb} {subject}?"
        return question, answer

    tokens = re.findall(r"\b[^\W\d_]{6,}\b", sentence)
    tokens = [token for token in tokens if token.lower() not in STOPWORDS]
    if tokens:
        token = max(tokens, key=len)
        blank = "_____"
        question_text = re.sub(rf"\b{re.escape(token)}\b", blank, sentence, count=1, flags=re.IGNORECASE)
        question = f"Fill in the blank: {question_text}"
        return question, token

    return None


def ask_question(question: str) -> str:
    if not question or not question.strip():
        return "Please enter a question to ask about the uploaded PDF."

    chat_fallback = _simple_chat_response(question)
    if chat_fallback:
        return chat_fallback

    context = _prepare_context(question)
    if not context:
        return "No document content is available to answer that question. Upload a PDF first."

    answer = _best_sentence(context, question)
    if not answer:
        return "I found relevant document content, but could not generate a precise answer."
    return answer


def summarize_docs() -> str:
    context = get_all_text()
    if not context:
        return "No document content is available to summarize. Upload a PDF first."

    top_sentences = _extract_top_sentences(context, SUMMARY_SENTENCES)
    if not top_sentences:
        return context[:MAX_CONTEXT_CHARS].strip()

    summary = " ".join(top_sentences).strip()
    if summary and not summary.endswith('.'):
        summary += '.'
    return summary


def generate_quiz() -> list[dict[str, str]]:
    context = get_all_text()
    if not context:
        return []

    top_sentences = _extract_top_sentences(context, QUIZ_QUESTIONS * 2)
    quiz = []

    for sentence in top_sentences:
        if len(quiz) >= QUIZ_QUESTIONS:
            break
        qa_pair = _generate_question_answer(sentence)
        if qa_pair:
            question, answer = qa_pair
            quiz.append({"question": question, "answer": answer})

    return quiz
