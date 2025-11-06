import re
from .vector_store import query_similar
from .chat_store import get_chat_history, save_chat
from .llm_wrapper import call_llm
from .llm_wrapper import generate_chat_title_ollama


def build_context_from_docs(rows, max_chars=4000):
    """
    Convert retrieved rows into a single cleaned context string for the LLM.
    Removes boilerplate phrases and limits total size to max_chars.
    """
    forbidden_phrases = [
        "Based on the provided context",
        "Based on the context",
        "According to the provided context",
        "It appears that",
        "From the context",
    ]

    def clean_text(text: str) -> str:
        for phrase in forbidden_phrases:
            text = text.replace(phrase, "")
        return text.strip()

    parts = []
    total = 0
    for r in rows:
        snippet = clean_text(r["content"])
        source = f"(source={r['source_file']}, page={r['page']}, chunk={r['chunk_id']})"
        s = f"{snippet}\n-- {source}\n\n"
        parts.append(s)
        total += len(s)
        if total > max_chars:
            break

    return "\n".join(parts)


def ask(question: str, session_id: str = None, k: int = 10, username: str = None):
    """
    Run RAG: retrieve, construct prompt, call LLM, save chat, return answer + sources + title.
    """
    rows = query_similar(question, k=k)
    context = build_context_from_docs(rows)
    history = get_chat_history(username) if username else []

    def clean_llm_answer(answer: str) -> str:
        forbidden = [
            "Based on the provided context",
            "Based on the context",
            "According to the provided context",
            "It appears that",
            "From the context",
            "According to the context",
        ]
        for phrase in forbidden:
            answer = answer.replace(phrase, "")
        return answer.strip()

    system_prompt = """
You are an expert assistant for the Rwanda Revenue Authority.

Your answers must always be:
- Formal, professional, and objective.
- Answer clearly using only available data.
- Accurate and strictly based on the provided context.
- Relevant to the question.
- Summarized in clear, concise language.
- Direct — never start with phrases like “Based on the context”.

Rules:
- If the context does not contain the answer, respond exactly: "I do not have information about this question."
- Never cite sources in the answer.
- Keep answers between 3–5 sentences.
"""

    prompt = (
        f"Context documents:\n{context}\n\n"
        f"Relevant chat history (most recent first):\n{history[-3:] if history else 'None'}\n\n"
        f"User Question: {question}\n\n"
        f"Answer in 3–5 sentences maximum, strictly based on context:\n"
    )

    raw_answer = call_llm(
        prompt,
        system_prompt=system_prompt,
        max_tokens=200,
        temperature=0.0,
        top_k=1,
        top_p=0.3,
    )

    # Extract only LLM content
    if isinstance(raw_answer, dict):
        llm_content = raw_answer.get("message", {}).get("content", "")
    else:
        match = re.search(r"content='(.*?)'", str(raw_answer), re.DOTALL)
        llm_content = match.group(1) if match else str(raw_answer)

    cleaned_answer = clean_llm_answer(llm_content)
    chat_title = generate_chat_title_ollama(question)

    if username:
        save_chat(session_id, question, cleaned_answer, username, chat_title)

    return {
        "session_id": session_id,
        "title": chat_title,
        "question": question,
        "answer": cleaned_answer.strip(),
        "sources": rows,
    }
