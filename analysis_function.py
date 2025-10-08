import numpy as np
from create_dictionaries import stem_dict, inflects_dict

# finding latin words in a string of letters
def find_words_in_string(s, stem_dict, inflects_dict):
    """
    find latin words in string of characters

    parameters:
    ---------------
    s: str
        string of latin characters
    stem_dict: dict
        dictionary mapping stem to list of pos tags
    inflects_dict: dict
        dictionary mapping pos tag to list of possible endings

    returns:
    ---------------
    words_found: dict[str, tuple]
        dictionary mapping string to tuple containing (stem, ending, pos tag, index)
    """
    
    s = s.lower()
    words_found = {}

    for stem, tags_list in stem_dict.items():
        start = 0
        while True:
            idx = s.find(stem, start)
            if idx == -1: 
                break

            # check what comes immediately after the stem
            after_stem = s[idx + len(stem):]

            for tag in tags_list:  
                if tag in inflects_dict:
                    for ending in inflects_dict[tag]:
                        if after_stem.startswith(ending):
                            if stem + ending not in words_found:
                                words_found[stem + ending] = []
                            words_found[stem + ending].append((stem, ending, tag, idx))

            # continue search after this occurrence
            start = idx + 1

    return words_found



# finding acrostics in a passage and determining similarity
def analyze_acrostics(poem, sim_func, *args, prnt = False):
    """
    find acrostics in latin poem and compute similarity between acrostic and passage containing acrostic

    parameters:
    ---------------
    poem: str
        text of the poem
    sim_func: func
        similarity function between word and passage (takes *args)
    prnt: bool
        True if you want to print statements for each acrostic containing line numbers, passage, similarity score

    returns:
    ---------------
    acro_dict: dict[tuple, float]
        dictionary mapping tuple containing (acrostic, passage, initial line number) to similarity score
    """
    
    # build a string of the first letters in the poem
    first_letters = ""
    for line in poem.splitlines():
        line = line.strip()
        if not line or not any(ch.isalpha() for ch in line):
            # blank line OR line with no letters 
            first_letters += " "
            continue
        for ch in line:
            if ch.isalpha():
                first_letters += ch
                break

    # find and analyze acrostics in the poem
    acro_dict = {}
    acrostics = find_words_in_string(first_letters, stem_dict, inflects_dict)
    lines = poem.splitlines()
    for word in acrostics:
        used_idxs = []
        if len(word) > 3:
            for instance in acrostics[word]:
                start = instance[-1]
                if start not in used_idxs: 
                    used_idxs.append(start)
                    start_idx = max(0, start - 2)
                    end_idx = min(len(lines), start + len(word) + 2)
                    excerpt = "\n".join(lines[start_idx:end_idx])
                    result = sim_func(word, excerpt, *args)
                    if result is not None:
                        acro_dict[(word, excerpt, start)] = result

    # filtered_items = [(key, val) for key, val in acro_dict.items() if val is not None]

    if prnt == True:
        for (word, excerpt, start), result in sorted(acro_dict.items(), key=lambda item: item[1], reverse = True):
            print(f"\n\033[4mAcrostic '{word}' found in lines {start + 1} to {start + len(word)}\033[0m:")   
            print(excerpt)
            print("\n\033[1mSimilarity Score\033[0m:", result)

    return acro_dict