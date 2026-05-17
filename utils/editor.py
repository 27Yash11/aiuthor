from collections import Counter


def detect_repeated_phrases(
    text: str,
    min_occurrences: int = 3
):

    words = text.lower().split()

    phrases = []

    for i in range(len(words) - 2):

        phrase = " ".join(
            words[i:i+3]
        )

        phrases.append(phrase)

    counts = Counter(phrases)

    repeated = {
        phrase: count
        for phrase, count in counts.items()
        if count >= min_occurrences
    }

    return repeated
