from utils.ai_tells import AI_TELLS


def detect_ai_tells(
    text: str
):

    detected = []

    lower_text = text.lower()

    for phrase in AI_TELLS:

        if phrase.lower() in lower_text:

            detected.append(phrase)

    return detected


def analyze_sentence_rhythm(
    text: str
):

    sentences = text.split(".")

    lengths = [
        len(sentence.split())
        for sentence in sentences
        if sentence.strip()
    ]

    if not lengths:

        return {
            "average_length": 0,
            "variation": 0
        }

    avg_length = sum(lengths) / len(lengths)

    variation = max(lengths) - min(lengths)

    return {
        "average_length": avg_length,
        "variation": variation
    }
