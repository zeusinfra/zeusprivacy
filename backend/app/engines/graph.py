from collections import defaultdict


def build_identity_graph(client_id: int, identities, findings):
    nodes = []
    edges = []
    by_key = {}
    for identity in identities:
        key = (identity.kind.upper(), identity.normalized_value)
        node = {"id": f"identity:{identity.id}", "node_type": identity.kind.upper(), "label": identity.value, "normalized_label": identity.normalized_value, "confidence": identity.confidence}
        by_key[key] = node
        nodes.append(node)
    for finding in findings:
        source_node = {"id": f"finding:{finding.id}", "node_type": "FINDING", "label": finding.title, "normalized_label": finding.url or "", "confidence": finding.confidence}
        nodes.append(source_node)
        identity_node = by_key.get((finding.category.upper(), finding.related_identifier.casefold()))
        if identity_node:
            edges.append({"from": identity_node["id"], "to": source_node["id"], "relation": "FOUND_ON", "confidence": finding.confidence, "evidence_count": 1, "explanation": "O resultado foi retornado para o identificador consultado."})
    grouped = defaultdict(list)
    for identity in identities:
        grouped[identity.normalized_value].append(identity)
    for normalized, items in grouped.items():
        if len(items) > 1 and normalized:
            for left, right in zip(items, items[1:]):
                if left.kind.upper() != "NAME" and right.kind.upper() != "NAME":
                    edges.append({"from": f"identity:{left.id}", "to": f"identity:{right.id}", "relation": "SAME_AS", "confidence": 0.95, "evidence_count": 1, "explanation": "Os identificadores possuem o mesmo valor normalizado."})
    return {"client_id": client_id, "nodes": nodes, "edges": edges}
