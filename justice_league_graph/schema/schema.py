"""
Graph Database Schema for DC Justice League / Justice League of America

Node Types:
    - Character
    - Team
    - Location
    - Ability

Relationship Types:
    - MEMBER_OF       (Character)-[:MEMBER_OF {role, status}]->(Team)
    - FOUNDED         (Character)-[:FOUNDED]->(Team)
    - ALLY_OF         (Character)-[:ALLY_OF {description}]->(Character)
    - RIVAL_OF        (Character)-[:RIVAL_OF {description}]->(Character)
    - ROMANTIC_PARTNER(Character)-[:ROMANTIC_PARTNER]->(Character)
    - MENTOR_OF       (Character)-[:MENTOR_OF]->(Character)
    - FAMILY_OF       (Character)-[:FAMILY_OF {relation}]->(Character)
    - BASED_AT        (Team)-[:BASED_AT]->(Location)
    - RESIDES_IN      (Character)-[:RESIDES_IN]->(Location)
    - HAS_ABILITY     (Character)-[:HAS_ABILITY]->(Ability)
"""

NODE_TYPES = {
    "Character": {
        "properties": [
            "id",           # unique identifier (slug)
            "name",         # hero name
            "real_name",    # civilian identity
            "alias",        # list of other names
            "species",      # human, kryptonian, etc.
            "gender",
            "status",       # active, deceased, deceased_active
            "first_appearance",
            "home_planet",
            "base",         # primary city/location
        ]
    },
    "Team": {
        "properties": [
            "id",
            "name",
            "abbreviation",
            "founded",
            "type",         # superhero_team, vigilante_network, etc.
            "status",       # active, disbanded
            "description",
        ]
    },
    "Location": {
        "properties": [
            "id",
            "name",
            "type",         # headquarters, city, planet
            "location_type",
            "description",
        ]
    },
    "Ability": {
        "properties": [
            "id",
            "name",
            "category",     # physical, mental, magical, technology
        ]
    }
}

RELATIONSHIP_TYPES = {
    "MEMBER_OF": {
        "from": "Character",
        "to": "Team",
        "properties": ["role", "status", "joined", "left"]
    },
    "FOUNDED": {
        "from": "Character",
        "to": "Team",
        "properties": []
    },
    "ALLY_OF": {
        "from": "Character",
        "to": "Character",
        "properties": ["description"]
    },
    "RIVAL_ALLY_OF": {
        "from": "Character",
        "to": "Character",
        "properties": ["description"]
    },
    "ROMANTIC_PARTNER_OF": {
        "from": "Character",
        "to": "Character",
        "properties": ["description"]
    },
    "MENTOR_OF": {
        "from": "Character",
        "to": "Character",
        "properties": ["description"]
    },
    "FAMILY_OF": {
        "from": "Character",
        "to": "Character",
        "properties": ["relation", "description"]
    },
    "BASED_AT": {
        "from": "Team",
        "to": "Location",
        "properties": ["type"]
    },
    "RESIDES_IN": {
        "from": "Character",
        "to": "Location",
        "properties": ["type"]
    },
    "HAS_ABILITY": {
        "from": "Character",
        "to": "Ability",
        "properties": []
    }
}
