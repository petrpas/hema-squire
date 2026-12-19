## ADDED Requirements

### Requirement: Clubs of a country
The fighters index SHALL answer, for one country given as its ISO 3166-1 alpha-2 code,
the distinct clubs its fighters of that country hold. A fighter SHALL count for the
country when the country read from its nationality — the way `country_code` reads one,
whatever spelling the index uses — is the one asked for. Clubs SHALL be compared as
written, after trimming: an empty club SHALL NOT be listed. They SHALL be ordered by the
number of the country's fighters holding them, most first, and alphabetically among
equals.

The answer SHALL be public and read-only, as the fighters search is: it is asked by a
visitor who has no account yet. It SHALL state nothing but club names — no fighter, no
count, no HR id. A code naming no ISO 3166-1 country SHALL be refused; a country with no
fighters SHALL be answered with an empty list.

#### Scenario: Czech clubs, most fencers first
- **WHEN** the index holds five Czech fighters of "Prague HEMA", two of "Brno Sword Club" and one Slovak fighter of "Prague HEMA", and the clubs of "CZ" are asked for
- **THEN** the answer is "Prague HEMA", then "Brno Sword Club", and nothing else

#### Scenario: Spellings of one country
- **WHEN** the index spells some Czech fighters' nationality "Czech Republic" and others "Czechia"
- **THEN** the clubs of all of them are answered for "CZ"

#### Scenario: Nothing personal in the answer
- **WHEN** the clubs of a country are asked for
- **THEN** the answer is a list of club names alone

#### Scenario: An unknown code
- **WHEN** the clubs of "XX" are asked for
- **THEN** the request is refused
