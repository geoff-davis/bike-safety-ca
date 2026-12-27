# How the walking intersections are found

A city's page and its **Walking** crash map list the intersections to look at first for people on foot. The method is the one behind the [bike lists](risky-intersections.md), given pedestrian crashes in place of bike crashes and told where shops and bus stops are.

## The method

1. Take the pedestrian injury crashes that police recorded since 2015, and count each one that happened at an intersection.
2. Work out how many a similar intersection would usually have. That comes from its car crashes, the size of its streets, the pedestrian crashes along them, how many shops and services are within 200 m, and how many bus stops are within 100 m.
3. Move that figure part of the way toward the intersection's own count. The more there is to go on, the further it moves.
4. Make two lists. **Stand-out** has the intersections with clearly more pedestrian crashes than similar ones. **Risky**, on the map, has the highest estimates.

Why shops and bus stops? Few intersections have a count of people walking. Shops, restaurants, clinics and bus stops are mapped nearly everywhere, and people walk to them, so they partly stand in for how many people are on foot.

## How far it has been checked

We tested it on 34 California cities that had not been used for pedestrian crashes before. The lists were made from the crashes of 2015 to 2020 and scored once, on those of 2021 to 2024. The comparison covers the 29 cities with enough crashes.

Each figure is the share of later pedestrian crashes at intersections that a list caught, averaged over lists of every length up to 5% of a city's intersections. It is not the result for the short list on a city's page.

| List | Later pedestrian crashes it caught |
| --- | ---: |
| Walking model | 31.6% |
| Bike model's method, without shops and bus stops | 31.3% |
| Most past pedestrian crashes | 25.0% |

- **For finding risky intersections, shops and bus stops add almost nothing.** Both models do better than counting past crashes.
- **They matter for the comparison with similar intersections.** Without them, that figure is too low on shopping streets, so intersections there look worse than they are. Its average error falls from 14.6% to 3.3%.
- **Stand-out intersections stayed worse.** The 277 it named had 192 crashes in the later years, where similar intersections had 78.
- **It was slightly weaker for the worst crashes.** It caught 32.0% of later fatal and severe crashes, and the version without shops and bus stops caught 32.4%.

## What it cannot tell you

- **It is not the risk to each person walking.** A busy intersection can rank high because many people walk there.
- **It cannot say why an intersection stands out.** Reports often do not say which crosswalk was used, so the walking map has no collision diagrams.
- **It holds only what police recorded**, and reporting differs between cities and years.
- **It uses today's map for every year.** A shop that opened in 2023 counts for earlier years too, and nobody has checked how complete the mapped shops and bus stops are.
- **A city with few pedestrian crashes is not ranked.** Its page says so and links to the map of recorded crashes. Pleasanton is one.
- **Biking and walking counts are not added together.** A crash between a cyclist and a person walking is in both.

## More detail

- [The walking model](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/walking_model.md), the full write-up.
- [How the risky intersections are found](risky-intersections.md), for the bike lists and the parts both share.

Crash figures are built from the Transportation Injury Mapping System (TIMS), Safe Transportation Research and Education Center, University of California, Berkeley, and the California Crash Reporting System (CCRS), California Highway Patrol, via data.ca.gov. Streets, shops and bus stops © OpenStreetMap contributors, ODbL 1.0.
