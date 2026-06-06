from services.ollama_service import llm

def write_reply(state):

    email_text = state["email"]

    prompt = f"""
    Draft a professional reply
    to the following email.

    Email:

    {email_text}
    """

    response = llm.invoke(prompt)

    return {
        "draft_reply": response.content
    }