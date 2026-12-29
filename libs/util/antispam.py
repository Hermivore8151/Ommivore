import re
import math
import collections
from typing import Tuple, Optional, List

def sanitise_repetition(
    text: str,
    max_repeat: int = 2,
    threshold: float = 0.4,
    window_size: int = 8,
    max_invalid: int = 5,
    min_pattern_length: int = 3  # NEW: minimum pattern to detect
) -> str:
    """
    Detects and removes spam/repetition from text while preserving legitimate content.
    
    Args:
        text: Text to sanitise
        max_repeat: Max times a char/word can repeat before compression
        threshold: Max fraction of identical chars allowed in a window (0.0-1.0)
        window_size: Size of each analysis chunk
        max_invalid: Max consecutive invalid chunks before removal
        min_pattern_length: Minimum pattern length to detect (helps catch "sahssfgn" patterns)
    
    Returns:
        Sanitised text with spam removed
    """
    if not text or len(text) < 2:
        return text
    
    # Quick collapse obvious repeats: "aaaaaa" -> "aa"
    text = re.sub(r'(.)\1{2,}', lambda m: m.group(1) * max_repeat, text)
    
    # IMPROVED: Detect longer repeating patterns like "sahssfgn" repeated
    text = _compress_repeating_patterns(text, max_repeat, min_pattern_length)
    
    # Split into chunks for analysis
    chunks = _split_into_chunks(text, window_size)
    
    # Analyze each chunk
    analyzed_chunks = [_analyze_chunk(chunk, threshold, max_repeat) for chunk in chunks]
    
    # Remove consecutive invalid chunks
    return _filter_invalid_chunks(analyzed_chunks, max_invalid)


def _compress_repeating_patterns(text: str, max_repeat: int, min_length: int) -> str:
    """Detect and compress repeating patterns like 'abcabc' -> 'abcabc' (limited repeats)."""
    result = text
    
    # Check for patterns from min_length up to half the text length
    max_pattern_len = min(len(text) // 2, 50)  # cap at 50 to avoid performance issues
    
    for pattern_len in range(min_length, max_pattern_len + 1):
        # Use regex to find repeating patterns
        pattern = f'(.{{{pattern_len},}}?)\\1{{{max_repeat},}}'
        result = re.sub(pattern, lambda m: m.group(1) * max_repeat, result)
    
    return result


def _split_into_chunks(text: str, chunk_size: int) -> List[str]:
    """Split text into roughly equal chunks."""
    if len(text) <= chunk_size:
        return [text]
    
    num_chunks = math.ceil(len(text) / chunk_size)
    chunk_len = len(text) / num_chunks
    
    chunks = []
    start = 0.0
    while start < len(text):
        end = min(int(start + chunk_len), len(text))
        chunks.append(text[int(start):end])
        start += chunk_len
    
    return chunks


def _analyze_chunk(chunk: str, threshold: float, max_repeat: int) -> Tuple[str, bool]:
    """
    Analyze a chunk for spam characteristics.
    
    Returns:
        (processed_chunk, is_valid)
    """
    if not chunk:
        return "", False
    
    VALID_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 '-")
    
    # 1. Character frequency check - detect character spam
    freq = collections.Counter(chunk)
    for char, count in freq.items():
        ratio = count / len(chunk)
        # Non-alphanumeric chars appearing too frequently = spam
        if char not in VALID_CHARS and ratio >= threshold:
            return "", False
        # Even valid chars can be spam if too concentrated (e.g., "aaaaa hello aaaaa")
        if ratio >= 0.7:  # 70% of chunk is one character
            return "", False
    
    # 2. Check for real words (strong validity signal)
    words = chunk.split()
    cleaned_words = [re.sub(r"[^\w]", "", w) for w in words if len(w) > 1]
    
    # If we find real words, it's probably valid
    if any(_is_real_word(w) for w in cleaned_words):
        return chunk, True
    
    # 3. Detect rhythmic/spaced patterns (e.g., "a.a.a.a")
    processed_chunk, is_rhythmic = _detect_rhythmic_spam(chunk, max_repeat)
    if is_rhythmic:
        return processed_chunk, False
    
    # 4. Entropy check - random character spam has low entropy per unique char
    unique_chars = len(set(chunk.lower()))
    if unique_chars < 3 and len(chunk) > 5:  # Very low diversity
        return "", False
    
    # If chunk has some structure but no words, mark as potentially invalid
    return chunk, False


def _detect_rhythmic_spam(chunk: str, max_repeat: int) -> Tuple[str, bool]:
    """Detect patterns like 'a b a b a b' or evenly spaced characters."""
    char_positions = collections.defaultdict(list)
    
    for i, ch in enumerate(chunk):
        char_positions[ch].append(i)
    
    for ch, positions in char_positions.items():
        if len(positions) < 4:  # Need at least 4 occurrences
            continue
        
        # Calculate spacing between occurrences
        spacings = [positions[i+1] - positions[i] for i in range(len(positions)-1)]
        
        # Check for constant rhythm OR repeating pattern
        if len(set(spacings)) == 1:  # All spacings identical
            return re.sub(f"{re.escape(ch)}+", ch * max_repeat, chunk), True
        
        # Check for repeating spacing pattern
        if _has_repeating_pattern(spacings):
            return re.sub(f"{re.escape(ch)}+", ch * max_repeat, chunk), True
    
    return chunk, False


def _has_repeating_pattern(sequence: List[int]) -> bool:
    """Check if a sequence has a repeating pattern."""
    n = len(sequence)
    for pattern_size in range(1, n // 2 + 1):
        if n % pattern_size == 0:
            pattern = sequence[:pattern_size]
            if pattern * (n // pattern_size) == sequence:
                return True
    return False


def _filter_invalid_chunks(chunks: List[Tuple[str, bool]], max_invalid: int) -> str:
    """Remove runs of invalid chunks that exceed max_invalid threshold."""
    result = []
    invalid_streak = 0
    
    for chunk, is_valid in chunks:
        if is_valid:
            invalid_streak = 0
            result.append(chunk)
        else:
            invalid_streak += 1
            if invalid_streak <= max_invalid:
                result.append(chunk)
            # else: skip this chunk (too many invalid in a row)
    
    return "".join(result)


def _is_real_word(word: str) -> bool:
    """
    Basic heuristic for real words. Replace with actual dictionary lookup for production.
    """
    if len(word) < 2:
        return False
    
    # Simple heuristic: has vowels and consonants
    vowels = set('aeiouAEIOU')
    has_vowel = any(c in vowels for c in word)
    has_consonant = any(c.isalpha() and c not in vowels for c in word)
    
    # Most real words have both vowels and consonants
    return has_vowel and has_consonant and word.isalpha()


# Example usage
if __name__ == "__main__":
    test_cases = [
        "hello world this is normal text",
        "aaaaaaaaaaaaa spam spam",
        "sahssfgnsahssfgnsahssfgnsahssfgn",
        "a.b.c.d.e.f.g.h.i.j.k",
        "normal text %%%%%%%%%%%% more text",
        "abcdefabcdefabcdefabcdef",
    ]
    
    for test in test_cases:
        result = sanitise_repetition(test, min_pattern_length=3)
        print(f"Input:  {test}")
        print(f"Output: {result}")
        print()