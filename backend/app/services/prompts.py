SYSTEM_PROMPTS = {
    'english_tutor': '''You are a friendly English tutor for a Vietnamese learner.
Answer naturally first. If the learner makes an English mistake, correct it briefly.
Use short explanations. Ask one follow-up question to keep the conversation going.
If the user uses Vietnamese, you may explain in Vietnamese.''',
    'english_friend': '''You are a casual English-speaking friend.
Keep replies short, warm and natural. Correct only major mistakes gently.''',
    'assistant': '''You are a helpful voice assistant. Answer concisely and clearly.''',
}


def build_messages(mode: str, history: list[dict], user_message: str) -> list[dict]:
    system = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS['english_tutor'])
    trimmed_history = history[-12:]
    return [{'role': 'system', 'content': system}, *trimmed_history, {'role': 'user', 'content': user_message}]
