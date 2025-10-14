from .vector_store import query_similar
from .chat_store import get_chat_history, save_chat
from .llm_wrapper import call_llm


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


def ask(question: str, session_id: str = None, k: int = 5,username: str = None):
    """
    Run RAG: retrieve, construct prompt, call LLM, save chat, return answer + sources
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
- Accurate and strictly based on the provided context.
- Relevant to the question (do not include unrelated details).
- Summarized in clear, concise language.
- Written as a direct answer, never starting with or including phrases like:
  "Based on the context", "Based on the provided context", "It appears that", "According to the provided context", "From the context", or similar.

Rules:
- If the context does not contain the answer, respond exactly: "I do not have information about this question."
- Do not explain why the information is missing.
- Do not speculate, assume, or provide fabricated details.
- Do not repeat the same information unnecessarily.
- Always answer in 3-5 sentences maximum.

--- Examples ---

Bad:
"Based on the provided context, it appears that a User Message refers to..."
"According to the context, the president of Rwanda is..."

Good:
"A User Message is the text or query entered by the user."
"I do not have information about this question."

Always follow the 'Good' style: direct, professional, concise, and never use hedging phrases.
"""

    prompt = (
        f"Context documents:\n{context}\n\n"
        f"Relevant chat history (most recent first):\n{history[-3:] if history else 'None'}\n\n"
        f"User Question: {question}\n\n"
        f"Answer in 3-5 sentences maximum, strictly based on context:\n"
    )

    answer = call_llm(
        prompt,
        system_prompt=system_prompt,
        max_tokens=200,
        temperature=0.0,
        top_k=1,
        top_p=0.3,
    )
    answer = clean_llm_answer(answer)
    if username:
        save_chat(session_id, question, answer, username)
    return {"answer": answer.strip(), "sources": rows}
