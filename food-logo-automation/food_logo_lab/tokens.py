"""A deliberately simple tokenizer for the project's learning demo."""

import re

TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]", re.UNICODE)


def tokenize(text):
    """Split text into lowercase word and punctuation tokens."""
    return TOKEN_PATTERN.findall(text.lower())


def encode_tokens(tokens):
    """Assign first-seen integer IDs and return the vocabulary and sequence."""
    vocabulary = {}
    encoded = []
    for token in tokens:
        if token not in vocabulary:
            vocabulary[token] = len(vocabulary)
        encoded.append(vocabulary[token])
    return vocabulary, encoded
