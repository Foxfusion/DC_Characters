// ============================================================
// Justice League Graph Database — Example Neo4j Cypher Queries
// ============================================================

// ------------------------------------------------------------
// 1. All founding members of the Justice League of America
// ------------------------------------------------------------
MATCH (c:Character)-[m:MEMBER_OF {role: 'founding_member'}]->(t:Team {id: 'justice_league_of_america'})
RETURN c.name AS Hero, c.real_name AS Identity, m.status AS Status
ORDER BY c.name;

// ------------------------------------------------------------
// 2. All teams a specific character belongs to
// ------------------------------------------------------------
MATCH (c:Character {id: 'batman'})-[m:MEMBER_OF]->(t:Team)
RETURN t.name AS Team, m.role AS Role, m.status AS Status
ORDER BY t.name;

// ------------------------------------------------------------
// 3. Characters that belong to BOTH Justice League AND Justice League of America
// ------------------------------------------------------------
MATCH (c:Character)-[:MEMBER_OF]->(jl:Team {id: 'justice_league'})
MATCH (c)-[:MEMBER_OF]->(jla:Team {id: 'justice_league_of_america'})
RETURN c.name AS Hero, c.real_name AS Identity
ORDER BY c.name;

// ------------------------------------------------------------
// 4. All allies of Superman
// ------------------------------------------------------------
MATCH (c:Character {id: 'superman'})-[r:ALLY_OF]->(ally:Character)
RETURN ally.name AS Ally, r.description AS Description;

// ------------------------------------------------------------
// 5. All mentor/student relationships
// ------------------------------------------------------------
MATCH (mentor:Character)-[r:MENTOR_OF]->(student:Character)
RETURN mentor.name AS Mentor, student.name AS Student, r.description AS Context
ORDER BY mentor.name;

// ------------------------------------------------------------
// 6. Romantic partnerships
// ------------------------------------------------------------
MATCH (a:Character)-[r:ROMANTIC_PARTNER_OF]->(b:Character)
RETURN a.name AS Partner1, b.name AS Partner2, r.description AS Notes;

// ------------------------------------------------------------
// 7. All characters based in Gotham City
// ------------------------------------------------------------
MATCH (c:Character)-[r:RESIDES_IN]->(l:Location {id: 'gotham_city'})
RETURN c.name AS Hero, c.real_name AS Identity, r.type AS ConnectionType;

// ------------------------------------------------------------
// 8. Where is each team headquartered?
// ------------------------------------------------------------
MATCH (t:Team)-[r:BASED_AT]->(l:Location)
RETURN t.name AS Team, l.name AS Headquarters, l.location_type AS Type
ORDER BY t.name;

// ------------------------------------------------------------
// 9. Characters with flight ability
// ------------------------------------------------------------
MATCH (c:Character)-[:HAS_ABILITY]->(a:Ability {id: 'flight'})
RETURN c.name AS Hero, c.real_name AS Identity
ORDER BY c.name;

// ------------------------------------------------------------
// 10. Characters who have both superhuman_strength AND flight
// ------------------------------------------------------------
MATCH (c:Character)-[:HAS_ABILITY]->(a1:Ability {id: 'superhuman_strength'})
MATCH (c)-[:HAS_ABILITY]->(a2:Ability {id: 'flight'})
RETURN c.name AS Hero, c.species AS Species
ORDER BY c.name;

// ------------------------------------------------------------
// 11. All Green Lanterns (characters with 'green_lantern' in their id)
// ------------------------------------------------------------
MATCH (c:Character)-[m:MEMBER_OF]->(t:Team {id: 'green_lantern_corps'})
RETURN c.name AS Lantern, c.real_name AS Identity, m.role AS Role;

// ------------------------------------------------------------
// 12. Six degrees of separation — shortest path between two characters
// (Neo4j shortest path — traverses ALL relationship types)
// ------------------------------------------------------------
MATCH path = shortestPath(
    (a:Character {id: 'superman'})-[*]-(b:Character {id: 'constantine'})
)
RETURN [n IN nodes(path) | coalesce(n.name, n.id)] AS Path,
       length(path) AS Degrees;

// ------------------------------------------------------------
// 13. Most connected characters (by total edge count)
// ------------------------------------------------------------
MATCH (c:Character)-[r]-()
RETURN c.name AS Hero, count(r) AS Connections
ORDER BY Connections DESC
LIMIT 10;

// ------------------------------------------------------------
// 14. Teams with the most members
// ------------------------------------------------------------
MATCH (c:Character)-[:MEMBER_OF]->(t:Team)
RETURN t.name AS Team, count(c) AS MemberCount
ORDER BY MemberCount DESC;

// ------------------------------------------------------------
// 15. Characters who were founding members of any team
// ------------------------------------------------------------
MATCH (c:Character)-[:FOUNDED]->(t:Team)
RETURN c.name AS Founder, collect(t.name) AS TeamsFound
ORDER BY c.name;

// ------------------------------------------------------------
// 16. Detroit-era Justice League members
// ------------------------------------------------------------
MATCH (c:Character)-[m:MEMBER_OF]->(t:Team {id: 'detroit_league'})
RETURN c.name AS Hero, c.real_name AS Identity, m.role AS Role;

// ------------------------------------------------------------
// 17. Justice League Dark roster
// ------------------------------------------------------------
MATCH (c:Character)-[m:MEMBER_OF]->(t:Team {id: 'justice_league_dark'})
RETURN c.name AS Hero, c.real_name AS Identity, m.role AS Role, m.status AS Status;

// ------------------------------------------------------------
// 18. All non-human characters in the Justice League
// ------------------------------------------------------------
MATCH (c:Character)-[:MEMBER_OF]->(t:Team)
WHERE t.id IN ['justice_league', 'justice_league_of_america']
  AND c.species <> 'Human'
RETURN DISTINCT c.name AS Hero, c.species AS Species, c.home_planet AS HomeWorld
ORDER BY c.species;

// ------------------------------------------------------------
// 19. Characters connected to both Batman and Superman (mutual allies)
// ------------------------------------------------------------
MATCH (batman:Character {id: 'batman'})-[:ALLY_OF]->(c:Character)
MATCH (superman:Character {id: 'superman'})-[:ALLY_OF]->(c)
RETURN c.name AS SharedAlly;

// ------------------------------------------------------------
// 20. Full character profile with all relationships
// ------------------------------------------------------------
MATCH (c:Character {id: 'wonder_woman'})
OPTIONAL MATCH (c)-[:MEMBER_OF]->(t:Team)
OPTIONAL MATCH (c)-[:ALLY_OF]->(ally:Character)
OPTIONAL MATCH (c)-[:RESIDES_IN]->(loc:Location)
OPTIONAL MATCH (c)-[:HAS_ABILITY]->(ab:Ability)
RETURN c.name AS Name,
       c.real_name AS Identity,
       c.first_appearance AS FirstAppearance,
       collect(DISTINCT t.name) AS Teams,
       collect(DISTINCT ally.name) AS Allies,
       collect(DISTINCT loc.name) AS Locations,
       collect(DISTINCT ab.name) AS Abilities;
