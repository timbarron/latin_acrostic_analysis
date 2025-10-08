import numpy as np
import re
import math
import random
from create_dictionaries import stem_dict, inflects_dict
import gensim
from gensim.models import KeyedVectors
from gensim.models import Word2Vec
from sklearn.metrics.pairwise import cosine_similarity
import spacy
nlp = spacy.load("la_core_web_lg")
model = gensim.models.KeyedVectors.load_word2vec_format("latincy_w2v.txt")
#model = gensim.models.KeyedVectors.load_word2vec_format("latin_glove.txt", binary=False, no_header=True)
# model = gensim.models.KeyedVectors.load_word2vec_format("latin_w2v.txt")
stem_list = list(stem_dict.keys()) # used for zscore

def embed_passage(text):
    tokens = text.lower().split()
    vecs = []
    for w in tokens:
        if w in model:   # check if word is in the KeyedVectors vocab
            vecs.append(model[w])
    if not vecs:  # safety if no words in vocab
        return np.zeros((0, model.vector_size))
    return np.vstack(vecs)   # shape: (num_tokens_in_vocab, vector_size)


# find maximum similarity between acrostic and text
def max_sim(acrostic, text):
    # acrostic vector
    if acrostic not in model:
        # print(f"** Word '{acrostic}' not found in model vocabulary **")
        return None
    v1 = model[acrostic]

    # passage vectors
    v2 = embed_passage(text)  # <-- your updated embed_passage for gensim
    if v2.size == 0:
        return None
    
    # cosine similarities
    sims = v2 @ v1 / (np.linalg.norm(v2, axis=1) * np.linalg.norm(v1))
    return sims.max()


# find mean similarity between acrostic and text
def mean_sim(acrostic, text):
    # acrostic vector
    if acrostic not in model:
        # print(f"** Word '{acrostic}' not found in model vocabulary **")
        return None
    v1 = model[acrostic]

    # passage vectors
    v2 = embed_passage(text)  # <-- your updated embed_passage for gensim
    if v2.size == 0:
        return None
    
    # cosine similarities
    sims = v2 @ v1 / (np.linalg.norm(v2, axis=1) * np.linalg.norm(v1))
    return sims.mean()


# tokenize line of latin text into its constituent lemmas
def get_lemmas(text):
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text) 
    doc = nlp(text)
    lemmas = [token.lemma_.lower() for token in doc if token.is_alpha]
    return lemmas


# find tfidf of any word in a passage of poetry
def tfidf(lemma, passage_lemmas, doc_lemmas): 
    """
    find tfidf of a word in a passage
    
    parameters:
    ---------------
    lemma: str
        lemmatized word in the passage
    passage: str
        text of the poem excerpt containing the acrostic
    doc_lemmas: list
        list of every line in the poem, each sublist containing the lemmas included in the line
        
    returns:
    ---------------
    tfidf: float
    """
    # calculate tf
    tf = len([token for token in passage_lemmas if token == lemma]) / len(passage_lemmas) 
    
    # calculate IDF
    N = len(doc_lemmas)
    df = sum(1 for doc in doc_lemmas if lemma in doc)
    idf = math.log((1 + N) / (1 + df)) if N > 0 else 0

    tfidf = tf * idf
    return tfidf


# embed passage as a vector using tfidf weighted average
def embed_passage_tfidf(text, tfidf_func, doc_lemmas):
    passage_lemmas = get_lemmas(text)   # your existing function
    vecs = []
    weights = []

    for lemma in passage_lemmas:
        lemma = lemma.strip()
        if not lemma:
            continue

        # check if lemma exists in gensim's vocab
        if lemma in model:
            lvec = model[lemma]
            tfidf = tfidf_func(lemma, passage_lemmas, doc_lemmas)
            if tfidf is not None and tfidf > 0: # how could i get None?
                vecs.append(lvec * tfidf)
                weights.append(tfidf)

    if not vecs:  # no usable vectors
        return np.zeros(model.vector_size)

    # Weighted average
    passage_vec = np.sum(vecs, axis=0) / (sum(weights) or 1)

    # L2 normalize
    norm = np.linalg.norm(passage_vec)
    if norm > 0:
        passage_vec = passage_vec / norm

    return passage_vec


def cosine_sim_tfidf(acrostic, text, tfidf_func, doc_lemmas):
    # acrostic vector
    if acrostic not in model.key_to_index:
        # print(f"** Word '{acrostic}' not found in model vocabulary **")
        return None
    v1 = model[acrostic]

    # passage vector
    v2 = embed_passage_tfidf(text, tfidf_func, doc_lemmas)
    if v2.size == 0 or np.all(v2 == 0):
        return None
    
    # cosine similarity
    sim = v2 @ v1 / (np.linalg.norm(v2) * np.linalg.norm(v1))
    return sim


# compute the z-score of a given acrostic
def compute_zscore(acrostic, passage, sim_func, *args):
    """
    Compute z-score of similarity between an acrostic and passage
    compared to random n-length words from stem+ending combinations.

    parameters:
    ----------
    acrostic : str
        acrostic found in passage
    passage : str
        passage containing acrostic
    sim_func : function
        function to compute similarity between acrostic and passage
    *args : additional args passed to sim_func (e.g. tfidf_func, doc_lemmas)

    returns:
    -------
    float
        z-score of acrostic similarity
    """

    # similarity of actual acrostic
    sim = sim_func(acrostic, passage, *args)

    # generate random set of n-length words
    n = len(acrostic)
    nstems = [stem for stem in stem_list if len(stem) <= n]
    nwords = []
    for stem in nstems:
        for tag in stem_dict[stem]:
            if tag in inflects_dict:
                for ending in inflects_dict[tag]:
                    word = stem + ending
                    if len(word) == n:
                        nwords.append(word)

    sample = random.choices(nwords, k=5000)

    # precompute passage vector
    pvec = embed_passage_tfidf(passage, *args)

    # similarities with random words
    random_sims = []
    for word in sample:
        if word in model:  # gensim vocab check
            wvec = model[word]
            sim_val = np.dot(pvec, wvec) / (np.linalg.norm(pvec) * np.linalg.norm(wvec))
            random_sims.append(sim_val)

    if not random_sims:
        return None  # no comparable words

    # mean, sd, z-score
    mean = np.mean(random_sims)
    sd = np.std(random_sims)
    zscore = (sim - mean) / (sd if sd > 0 else 1e-9)

    return zscore


# define cosine similarity using coordinates produced by LSA
def cosine_sim_lsa(acrostic, text, vocab, lemma_coords, tfidf_func, doc_lemmas):
    # Get acrostic vector
    lemma = get_lemmas(acrostic)[0]
    if lemma not in vocab:
        # print(f"** Stem '{lemma}' not found in stem vocabulary **")
        return None
    idx = vocab.index(lemma)
    v1 = lemma_coords[idx]

    # Get passage vector
    v2 = embed_passage_lsa(text, vocab, lemma_coords, tfidf_func, doc_lemmas)
    if v2.size == 0:
        return None
    
    # Cosine similarities
    sim = v2 @ v1 / (np.linalg.norm(v2) * np.linalg.norm(v1))
    return sim

# embed a passage using coords from LSA
def embed_passage_lsa(text, vocab, lemma_coords, tfidf_func, doc_lemmas):
    passage_lemmas = get_lemmas(text)  
    vecs = []
    weights = []
    
    for lemma in passage_lemmas:
        if lemma in vocab:
            idx = vocab.index(lemma)
            lvec = lemma_coords[idx]
            norm = np.linalg.norm(lvec)
            if norm > 0:
                lvec = lvec / norm    # normalize the vector
            tfidf = tfidf_func(lemma, passage_lemmas, doc_lemmas)
            if tfidf > 0:
                vecs.append(lvec * tfidf)
                weights.append(tfidf)

    if not vecs:  # no usable vectors
        return np.zeros(lemma_coords.shape[1])

    # Weighted average
    passage_vec = np.sum(vecs, axis=0) / (sum(weights) or 1)

    # L2 normalize
    norm = np.linalg.norm(passage_vec)
    if norm > 0:
        passage_vec = passage_vec / norm

    return passage_vec # this is a single vector not a vector matrix