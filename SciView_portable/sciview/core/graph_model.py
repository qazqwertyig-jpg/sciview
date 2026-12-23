from __future__ import annotations

from collections.abc import Iterable
from itertools import combinations

import networkx as nx

from .models import Article

MAX_AUTHORS_PER_ARTICLE = 12
MAX_GRAPH_NODES = 80

def build_coauthorship_graph(
    articles: Iterable[Article], max_nodes: int = MAX_GRAPH_NODES,
    max_authors_per_article: int = MAX_AUTHORS_PER_ARTICLE,
) -> nx.Graph:
    graph = nx.Graph()

    for article in articles:
        authors = list(dict.fromkeys(filter(None, article.authors)))[:max_authors_per_article]
        for name in authors:
            if name not in graph:
                graph.add_node(name, papers=0, articles=[])
            graph.nodes[name]["papers"] += 1
            graph.nodes[name]["articles"].append(article.arxiv_id)
        for first, second in combinations(authors, 2):
            weight = graph.get_edge_data(first, second, {}).get("weight", 0) + 1
            graph.add_edge(first, second, weight=weight)

    for _, data in graph.nodes(data=True):
        data["articles"] = sorted(set(data["articles"]))
    if not 0 < max_nodes < len(graph):
        return graph

    def rank(node: str) -> tuple[int, int, str]:
        return (-graph.nodes[node]["papers"], -graph.degree(node), node.lower())

    return graph.subgraph(sorted(graph, key=rank)[:max_nodes]).copy()

def graph_summary(graph: nx.Graph) -> dict[str, float | int]:
    return {"nodes": len(graph), "edges": graph.number_of_edges(), "density": round(float(nx.density(graph)), 4)}

def top_authors(graph: nx.Graph, limit: int = 10) -> list[tuple[str, int]]:
    counts = ((node, int(n)) for node, n in graph.nodes(data="papers", default=0))
    return sorted(counts, key=lambda item: (-item[1], item[0].lower()))[:limit]
