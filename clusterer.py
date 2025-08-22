
from typing import List, Dict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from keys import CLUSTER_SIMILARITY_THRESHOLD


def _make_corpus(articles: List[Dict]) -> List[str]:
    """
    Give this little guy a list of articles, it will return a list of strings, each containing the concatenated title and description.
    """

    texts = []
    for a in articles:
        txt = " ".join(filter(None, [a.get("title", ""), a.get("description", "")]))
        texts.append(txt)
    return texts


def cluster_articles(articles: List[Dict], threshold: float = CLUSTER_SIMILARITY_THRESHOLD):
    """
    Greedy clustering used,
    - greedily group items with similarity >= threshold
    this returns list of clusters; each cluster is list of article indices.
    """
    if not articles:  # basic if nothing. would need to test on how it looks many many articles and many skipped 
        return []

    corpus = _make_corpus(articles)
    vect = TfidfVectorizer(stop_words="english", max_features=2000) # 2000 mostly arbitrary it is just what the tutorals give
    tf = vect.fit_transform(corpus)
    cos = cosine_similarity(tf)
    n = len(articles)
    assigned = [False] * n
    clusters = []

    # this is the greedy part
    for i in range(n): 
        if assigned[i]:
            continue
        cluster = [i]
        assigned[i] = True
        for j in range(i + 1, n):
            if not assigned[j] and cos[i, j] >= threshold:
                cluster.append(j)
                assigned[j] = True
        clusters.append(cluster)
    # this just sorts the clister by the greadiest frist
    clusters.sort(key=lambda c: len(c), reverse=True)
    return clusters
