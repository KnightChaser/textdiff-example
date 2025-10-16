import re
from difflib import SequenceMatcher
from typing import List, Tuple, Optional

Token = Tuple[str, int, int]  # (text, start_idx, end_idx)
Diff = Tuple[
    Optional[str],
    Optional[str],
    Optional[int],
    Optional[int],
    Optional[int],
    Optional[int],
]  # (old_text, new_text, old_start, old_end, new_start, new_end)


def tokenize_with_spans(text: str) -> List[Token]:
    """
    Tokenize into words and punctuation, recording character spans.
    Whitespace is not regarded as a token.
    """
    return [
        (m.group(0), m.start(), m.end()) for m in re.finditer(r"\w+|[^\w\s]+", text)
    ]


def diff_words(a: str, b: str) -> List[Diff]:
    """
    Word-level diff between strings a and b.
    Returns tuples: (old_text, new_text, a_start, a_end, b_start, b_end)
      - Insertions: old_text/a_start/a_end = None
      - Deletions:  new_text/b_start/b_end = None
    """
    a_tokens = tokenize_with_spans(a)
    b_tokens = tokenize_with_spans(b)
    a_words = [t[0] for t in a_tokens]
    b_words = [t[0] for t in b_tokens]

    sm = SequenceMatcher(a=a_words, b=b_words, autojunk=False)
    diffs: List[Diff] = []

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace":
            a_slice = a_tokens[i1:i2]
            b_slice = b_tokens[j1:j2]
            if len(a_slice) == len(b_slice):
                # One-to-one replacement. Record each token pair.
                for (at, as_, ae), (bt, bs, be) in zip(a_slice, b_slice):
                    diffs.append((at, bt, as_, ae, bs, be))
            else:
                # Grouped replacement (e.g., "big data" -> "big-data").
                # Record as single diff with concatenated text and span covering all tokens.
                at_text = " ".join(t[0] for t in a_slice) if a_slice else None
                bt_text = " ".join(t[0] for t in b_slice) if b_slice else None
                as_ = a_slice[0][1] if a_slice else None
                ae = a_slice[-1][2] if a_slice else None
                bs = b_slice[0][1] if b_slice else None
                be = b_slice[-1][2] if b_slice else None
                diffs.append((at_text, bt_text, as_, ae, bs, be))
        elif tag == "delete":
            for at, as_, ae in a_tokens[i1:i2]:
                diffs.append((at, None, as_, ae, None, None))
        elif tag == "insert":
            for bt, bs, be in b_tokens[j1:j2]:
                diffs.append((None, bt, None, None, bs, be))
    return diffs


# --- Example ---
original = "Let me introduce: A data representation for system behavior telemetry for scalable big data security analytics is presented, affording telemetry consumers comprehensive visibility..."
changed = "Le'mme introduce: A data-representation for system behaviour telemetry for scalable big-data security analytics is presented, affording telemetry consumers visibility..."
for d in diff_words(original, changed):
    print(d)

# ('Let me', "Le ' mme", 0, 6, 0, 6)
# (None, '-', None, None, 24, 25)
# ('behavior', 'behaviour', 51, 59, 51, 60)
# (None, '-', None, None, 87, 88)
# ('comprehensive', None, 155, 168, None, None)
