"""
Justice League Graph Database
An in-memory graph database built with Python, backed by JSON data files.

Supports:
  - Node creation and lookup (Character, Team, Location, Ability)
  - Edge creation with typed relationships and properties
  - Graph traversal and querying
  - Shortest path between characters
  - Export to Neo4j Cypher, DOT (Graphviz), and adjacency list
"""

from __future__ import annotations

import json
import os
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).parent / "data"


# ---------------------------------------------------------------------------
# Core graph structures
# ---------------------------------------------------------------------------

class Node:
    """A node in the graph representing a Character, Team, Location, or Ability."""

    def __init__(self, node_id: str, label: str, properties: dict[str, Any]):
        self.id = node_id
        self.label = label          # Character | Team | Location | Ability
        self.properties = properties

    def __repr__(self) -> str:
        name = self.properties.get("name", self.id)
        return f"<{self.label} id={self.id!r} name={name!r}>"

    def get(self, key: str, default: Any = None) -> Any:
        return self.properties.get(key, default)


class Edge:
    """A directed edge between two nodes with a relationship type."""

    def __init__(
        self,
        from_id: str,
        to_id: str,
        rel_type: str,
        properties: dict[str, Any] | None = None,
    ):
        self.from_id = from_id
        self.to_id = to_id
        self.rel_type = rel_type
        self.properties = properties or {}

    def __repr__(self) -> str:
        return f"({self.from_id})-[:{self.rel_type}]->({self.to_id})"


# ---------------------------------------------------------------------------
# Graph database
# ---------------------------------------------------------------------------

class GraphDB:
    """
    An in-memory directed graph database for DC Justice League characters.

    Storage:
        nodes  : dict[str, Node]             — keyed by node id
        edges  : list[Edge]                  — all edges
        _adj   : dict[str, list[Edge]]       — adjacency list (from_id -> edges)
        _radj  : dict[str, list[Edge]]       — reverse adjacency (to_id -> edges)
    """

    def __init__(self):
        self.nodes: dict[str, Node] = {}
        self.edges: list[Edge] = []
        self._adj: dict[str, list[Edge]] = defaultdict(list)
        self._radj: dict[str, list[Edge]] = defaultdict(list)

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------

    def add_node(self, node_id: str, label: str, properties: dict[str, Any]) -> Node:
        node = Node(node_id, label, properties)
        self.nodes[node_id] = node
        return node

    def add_edge(
        self,
        from_id: str,
        to_id: str,
        rel_type: str,
        properties: dict[str, Any] | None = None,
    ) -> Edge:
        if from_id not in self.nodes:
            raise KeyError(f"Node '{from_id}' not found")
        if to_id not in self.nodes:
            raise KeyError(f"Node '{to_id}' not found")
        edge = Edge(from_id, to_id, rel_type, properties)
        self.edges.append(edge)
        self._adj[from_id].append(edge)
        self._radj[to_id].append(edge)
        return edge

    # ------------------------------------------------------------------
    # Queries — nodes
    # ------------------------------------------------------------------

    def get_node(self, node_id: str) -> Node | None:
        return self.nodes.get(node_id)

    def find_nodes(self, label: str | None = None, **filters) -> list[Node]:
        """Return nodes optionally filtered by label and property values."""
        results = []
        for node in self.nodes.values():
            if label and node.label != label:
                continue
            if all(node.properties.get(k) == v for k, v in filters.items()):
                results.append(node)
        return results

    def characters(self) -> list[Node]:
        return self.find_nodes(label="Character")

    def teams(self) -> list[Node]:
        return self.find_nodes(label="Team")

    def locations(self) -> list[Node]:
        return self.find_nodes(label="Location")

    # ------------------------------------------------------------------
    # Queries — edges / traversal
    # ------------------------------------------------------------------

    def outgoing(self, node_id: str, rel_type: str | None = None) -> list[Edge]:
        edges = self._adj.get(node_id, [])
        if rel_type:
            edges = [e for e in edges if e.rel_type == rel_type]
        return edges

    def incoming(self, node_id: str, rel_type: str | None = None) -> list[Edge]:
        edges = self._radj.get(node_id, [])
        if rel_type:
            edges = [e for e in edges if e.rel_type == rel_type]
        return edges

    def neighbors(self, node_id: str, rel_type: str | None = None) -> list[Node]:
        return [self.nodes[e.to_id] for e in self.outgoing(node_id, rel_type)]

    def team_members(self, team_id: str) -> list[tuple[Node, Edge]]:
        """Return (Character, MEMBER_OF edge) pairs for a given team."""
        edges = self.incoming(team_id, rel_type="MEMBER_OF")
        return [(self.nodes[e.from_id], e) for e in edges]

    def character_teams(self, character_id: str) -> list[tuple[Node, Edge]]:
        """Return (Team, MEMBER_OF edge) pairs for a given character."""
        edges = self.outgoing(character_id, rel_type="MEMBER_OF")
        return [(self.nodes[e.to_id], e) for e in edges]

    def get_allies(self, character_id: str) -> list[Node]:
        return self.neighbors(character_id, rel_type="ALLY_OF")

    def get_mentors(self, character_id: str) -> list[Node]:
        """Return characters who mentor the given character."""
        edges = self.incoming(character_id, rel_type="MENTOR_OF")
        return [self.nodes[e.from_id] for e in edges]

    def get_students(self, character_id: str) -> list[Node]:
        return self.neighbors(character_id, rel_type="MENTOR_OF")

    def get_family(self, character_id: str) -> list[tuple[Node, str]]:
        edges = self.outgoing(character_id, rel_type="FAMILY_OF")
        return [(self.nodes[e.to_id], e.properties.get("description", "")) for e in edges]

    def shared_teams(self, char_a: str, char_b: str) -> list[Node]:
        """Return teams that both characters belong to."""
        teams_a = {e.to_id for e in self.outgoing(char_a, "MEMBER_OF")}
        teams_b = {e.to_id for e in self.outgoing(char_b, "MEMBER_OF")}
        return [self.nodes[tid] for tid in teams_a & teams_b]

    # ------------------------------------------------------------------
    # Shortest path (BFS) — undirected over all edge types
    # ------------------------------------------------------------------

    def shortest_path(self, from_id: str, to_id: str) -> list[str] | None:
        """
        Return the shortest sequence of node ids connecting from_id to to_id
        (treats all edges as undirected for connectivity purposes).
        Returns None if no path exists.
        """
        if from_id not in self.nodes or to_id not in self.nodes:
            return None
        if from_id == to_id:
            return [from_id]

        visited = {from_id}
        queue: deque[list[str]] = deque([[from_id]])

        # Build undirected adjacency for traversal
        undirected: dict[str, set[str]] = defaultdict(set)
        for edge in self.edges:
            undirected[edge.from_id].add(edge.to_id)
            undirected[edge.to_id].add(edge.from_id)

        while queue:
            path = queue.popleft()
            current = path[-1]
            for neighbor in undirected[current]:
                if neighbor == to_id:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])
        return None

    def six_degrees(self, char_a: str, char_b: str) -> list[str] | None:
        """Return the shortest connection path between two characters."""
        path = self.shortest_path(char_a, char_b)
        return path

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def stats(self) -> dict[str, Any]:
        label_counts: dict[str, int] = defaultdict(int)
        for node in self.nodes.values():
            label_counts[node.label] += 1

        rel_counts: dict[str, int] = defaultdict(int)
        for edge in self.edges:
            rel_counts[edge.rel_type] += 1

        return {
            "total_nodes": len(self.nodes),
            "total_edges": len(self.edges),
            "nodes_by_label": dict(label_counts),
            "edges_by_type": dict(rel_counts),
        }

    # ------------------------------------------------------------------
    # Exports
    # ------------------------------------------------------------------

    def to_cypher(self) -> str:
        """Generate Neo4j Cypher CREATE statements for the entire graph."""
        lines = ["// === Neo4j Cypher — Justice League Graph Database ===", ""]

        # Nodes
        lines.append("// --- Nodes ---")
        for node in self.nodes.values():
            props = _cypher_props(node.properties)
            lines.append(f"CREATE (n_{node.id}:{node.label} {props})")
        lines.append("")

        # Edges
        lines.append("// --- Relationships ---")
        for edge in self.edges:
            props = _cypher_props(edge.properties) if edge.properties else ""
            prop_str = f" {props}" if props else ""
            lines.append(
                f"CREATE (n_{edge.from_id})-[:{edge.rel_type}{prop_str}]->(n_{edge.to_id})"
            )

        return "\n".join(lines)

    def to_dot(self, show_labels: bool = True) -> str:
        """Export as a Graphviz DOT file."""
        lines = ["digraph JusticeLeague {", '    rankdir=LR;', '    node [shape=box];', ""]

        color_map = {
            "Character": "lightblue",
            "Team": "lightyellow",
            "Location": "lightgreen",
            "Ability": "lightsalmon",
        }

        for node in self.nodes.values():
            color = color_map.get(node.label, "white")
            name = node.properties.get("name", node.id).replace('"', '\\"')
            label = f"{name}\\n[{node.label}]" if show_labels else name
            lines.append(f'    n_{node.id} [label="{label}" style=filled fillcolor="{color}"];')

        lines.append("")
        for edge in self.edges:
            lines.append(f'    n_{edge.from_id} -> n_{edge.to_id} [label="{edge.rel_type}"];')

        lines.append("}")
        return "\n".join(lines)

    def to_adjacency_list(self) -> dict[str, list[dict]]:
        """Return adjacency list as a plain Python dict."""
        adj: dict[str, list[dict]] = {}
        for node_id, node in self.nodes.items():
            adj[node_id] = [
                {
                    "to": e.to_id,
                    "rel_type": e.rel_type,
                    "properties": e.properties,
                }
                for e in self._adj[node_id]
            ]
        return adj


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _cypher_props(props: dict) -> str:
    """Convert a properties dict to a Cypher property string."""
    parts = []
    for k, v in props.items():
        if v is None:
            continue
        if isinstance(v, str):
            escaped = v.replace("'", "\\'")
            parts.append(f"{k}: '{escaped}'")
        elif isinstance(v, list):
            items = ", ".join(f"'{i}'" if isinstance(i, str) else str(i) for i in v)
            parts.append(f"{k}: [{items}]")
        elif isinstance(v, bool):
            parts.append(f"{k}: {str(v).lower()}")
        else:
            parts.append(f"{k}: {v}")
    return "{" + ", ".join(parts) + "}"


# ---------------------------------------------------------------------------
# Database loader
# ---------------------------------------------------------------------------

def load_database() -> GraphDB:
    """Build and return a populated GraphDB instance from JSON data files."""
    db = GraphDB()

    # --- Load characters ---
    with open(DATA_DIR / "characters.json") as f:
        char_data = json.load(f)

    ability_nodes: set[str] = set()

    for char in char_data["characters"]:
        char_id = char["id"]
        props = {k: v for k, v in char.items() if k not in ("abilities", "id")}
        db.add_node(char_id, "Character", props)

        # Create Ability nodes and HAS_ABILITY edges
        for ability in char.get("abilities", []):
            if ability not in ability_nodes:
                db.add_node(
                    ability,
                    "Ability",
                    {"name": ability.replace("_", " ").title(), "id": ability},
                )
                ability_nodes.add(ability)
            db.add_edge(char_id, ability, "HAS_ABILITY")

    # --- Load teams ---
    with open(DATA_DIR / "teams.json") as f:
        team_data = json.load(f)

    for team in team_data["teams"]:
        team_id = team["id"]
        props = {k: v for k, v in team.items() if k not in ("founding_members", "members", "id")}
        db.add_node(team_id, "Team", props)

        # FOUNDED edges for founding members
        for member_id in team.get("founding_members", []):
            if member_id in db.nodes:
                db.add_edge(member_id, team_id, "FOUNDED")

    # --- Load locations ---
    with open(DATA_DIR / "locations.json") as f:
        loc_data = json.load(f)

    for loc in loc_data["locations"]:
        loc_id = loc["id"]
        props = {k: v for k, v in loc.items() if k not in ("teams", "residents", "id")}
        db.add_node(loc_id, "Location", props)

    # --- Load relationships ---
    with open(DATA_DIR / "relationships.json") as f:
        rel_data = json.load(f)

    # Memberships
    for m in rel_data["memberships"]:
        char_id = m["character"]
        team_id = m["team"]
        if char_id in db.nodes and team_id in db.nodes:
            props = {k: v for k, v in m.items() if k not in ("character", "team")}
            db.add_edge(char_id, team_id, "MEMBER_OF", props)

    # Character-to-character relationships
    rel_type_map = {
        "ally": "ALLY_OF",
        "rival_ally": "RIVAL_ALLY_OF",
        "romantic_partner": "ROMANTIC_PARTNER_OF",
        "mentor_student": "MENTOR_OF",
        "mentor_associate": "MENTOR_OF",
        "family": "FAMILY_OF",
        "adversarial_ally": "RIVAL_ALLY_OF",
    }
    for rel in rel_data["character_relationships"]:
        from_id = rel["from"]
        to_id = rel["to"]
        rel_type = rel_type_map.get(rel["type"], "ALLY_OF")
        if from_id in db.nodes and to_id in db.nodes:
            props = {"description": rel.get("description", "")}
            db.add_edge(from_id, to_id, rel_type, props)

    # Team → Location
    for tl in rel_data["team_locations"]:
        team_id = tl["team"]
        loc_id = tl["location"]
        if team_id in db.nodes and loc_id in db.nodes:
            db.add_edge(team_id, loc_id, "BASED_AT", {"type": tl.get("type", "")})

    # Character → Location
    for cl in rel_data["character_locations"]:
        char_id = cl["character"]
        loc_id = cl["location"]
        if char_id in db.nodes and loc_id in db.nodes:
            db.add_edge(char_id, loc_id, "RESIDES_IN", {"type": cl.get("type", "")})

    return db


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    db = load_database()
    s = db.stats()

    print("=" * 60)
    print("  Justice League Graph Database")
    print("=" * 60)
    print(f"  Total nodes : {s['total_nodes']}")
    print(f"  Total edges : {s['total_edges']}")
    print()
    print("  Nodes by label:")
    for label, count in sorted(s["nodes_by_label"].items()):
        print(f"    {label:<15} {count}")
    print()
    print("  Edges by relationship type:")
    for rel, count in sorted(s["edges_by_type"].items()):
        print(f"    {rel:<30} {count}")
    print()

    # Demo queries
    print("-" * 60)
    print("  Original Justice League of America Founding Members:")
    for node, edge in db.team_members("justice_league_of_america"):
        if edge.properties.get("role") == "founding_member":
            print(f"    • {node.get('name')} ({node.get('real_name')})")

    print()
    print("  Justice League (New 52 + Modern) Core Members:")
    for node, edge in db.team_members("justice_league"):
        role = edge.properties.get("role", "member")
        if "founding" in role or role == "core_member":
            print(f"    • {node.get('name')} ({node.get('real_name')}) — {role}")

    print()
    print("  Batman's allies:")
    for ally in db.get_allies("batman"):
        print(f"    • {ally.get('name')}")

    print()
    print("  Green Arrow & Black Canary share teams:")
    shared = db.shared_teams("green_arrow", "black_canary")
    for team in shared:
        print(f"    • {team.get('name')}")

    print()
    print("  Shortest path: Superman → Nightwing:")
    path = db.six_degrees("superman", "nightwing")
    if path:
        path_names = [db.nodes[nid].get("name", nid) for nid in path]
        print("    " + " → ".join(path_names))

    print()
    print("  Shortest path: Aquaman → Constantine:")
    path = db.six_degrees("aquaman", "constantine")
    if path:
        path_names = [db.nodes[nid].get("name", nid) for nid in path]
        print("    " + " → ".join(path_names))

    # Export files
    output_dir = Path(__file__).parent
    cypher_path = output_dir / "queries" / "seed.cypher"
    dot_path = output_dir / "queries" / "graph.dot"
    adj_path = output_dir / "queries" / "adjacency.json"

    cypher_path.parent.mkdir(exist_ok=True)

    with open(cypher_path, "w") as f:
        f.write(db.to_cypher())

    with open(dot_path, "w") as f:
        f.write(db.to_dot())

    with open(adj_path, "w") as f:
        json.dump(db.to_adjacency_list(), f, indent=2)

    print()
    print(f"  Exports written to:")
    print(f"    {cypher_path}")
    print(f"    {dot_path}")
    print(f"    {adj_path}")
    print("=" * 60)
