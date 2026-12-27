# How we pick places, and why

Cities have limited money for safer streets. This site helps cities, and the people who live in them, decide where to look first. It points to places. It does not say what to build there.

## The principle: screen the whole network, not just the crash list

For decades, road agencies have chosen places for safety work by a method called network screening. Instead of simply listing the intersections with the most past crashes, they estimate how many crashes a place like each one would usually have, and combine that with the place's own record. The method is described in the Federal Highway Administration's [guidance on screening a road network](https://highways.dot.gov/safety/data-analysis-tools/systemic/screening-your-network-improve-roadway-safety-performance), and in the network screening chapter of the Highway Safety Manual, the reference that state and federal road agencies use. Two of that chapter's measures match our two lists: the expected number of crashes, and the excess of a place's crashes over what is expected for places like it, each worked out with the empirical Bayes method. It is usually applied to car crashes. We apply the same principle to crashes involving people on bikes, with our own way of working out what is typical for an intersection: from its car crashes and the bike crashes along its streets.

Why not just count past crashes? At any one intersection bike crashes are rare, so a small count is partly chance. In the cities we tested, about half of the bike crashes that happened later were at intersections with none on record before.

## Two lists that answer two questions

- **Risky intersections** are where the model expects the most bike crashes. They are mostly busy intersections: where there is a lot of traffic, there are a lot of crashes. This list shows where crashes concentrate.
- **More crashes than similar intersections** names the intersections with more bike crashes on record than is typical for an intersection like them, so a quiet intersection can be on this list. The traffic on their streets, as the model estimates it, does not explain the extra crashes, so something about the intersection may. That can make them better places to look for a fix than the busiest intersections. The other explanation is that more people ride there than the streets suggest, and the records cannot tell the two apart.

Both lists are about bike crashes. **Walking has its own lists.** The same method, given pedestrian crashes and told where shops and bus stops are, answers the same two questions for people on foot: [how the walking intersections are found](walking-intersections.md).

## Reasons to take it seriously

- **It was tested on years it had not seen.** The model was built from crashes through 2020 and scored on crashes from 2021 to 2024, in 37 California cities that played no part in building it. In every one of the 37, its top intersections held more of the later bike crashes than a list of past bike crashes did. On average, the top of its list (from 1 intersection up to 5% of a city's intersections) held 29.3% of a city's later bike crashes at intersections, against 21.3% for a list of past bike crashes.
- **It is not a secret recipe.** The textbook form of the standard method, compared after the main results were in, scores nearly as well (28.3%). The gain comes mainly from the principle, not from tuning.
- **The second list held up.** Taken together, the intersections picked from records through 2020 in the same 37 cities went on to have about 2.7 times the bike crashes usual for intersections like them in 2021 to 2024. (That is from the method as it is now; eight of those cities helped set one part of it.) The rest is from the first run of the test. Where the kind of collision could be read for earlier and later crashes, 41% of the later ones (28 of 68) repeated an earlier kind, against 20% when kinds were shuffled among the city's intersections. A city-by-city check could not be judged: it needed five cities with enough crashes, and only four had them.
- **The main tests were written down before they were run**, and the parts that did not pass are reported too. The details are in [how the risky intersections are found](risky-intersections.html).

## You don't have to take our word for it

This site is an independent volunteer project. It was not made by a city, an agency or a traffic engineer. So it is built to be checked rather than trusted:

- **The principle is the standard one,** described above, and the textbook version of it scores almost the same as ours.
- **The data are public.** Every crash comes from the state's own police records, through TIMS (UC Berkeley SafeTREC) and CCRS (California Highway Patrol). Anyone can download the same records. The streets and intersections come from OpenStreetMap.
- **Every intersection can be checked by hand.** The crash map shows each recorded crash at an intersection, one by one, with its month and year, how it happened and how badly people were hurt. If an intersection is ranked high, you can see why.
- **The tests and their rules are published** in the [technical write-up](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md), with every figure, the test plan written before the test was run, and the parts that failed.
- **The [code](https://github.com/geoff-davis/bike-safety-ca) is open.** Anyone can rerun the rankings or look for mistakes.
- **Engineers are invited to critique it.** If you work in traffic safety and see something wrong, please tell us.

## What it cannot do

- **It is done by a computer program.** The intersections it lists have not been visited systematically, though a few have been looked at in person.
- **It sees only crashes that police recorded.** Many falls and minor crashes never reach a report, and reporting habits differ between police departments and change over time.
- **The records lag, and the model does not know about recent fixes.** The newest records can be incomplete. The model uses today's street map for every year and cannot tell when a change was made. An intersection we know was physically rebuilt leaves the “More crashes than similar intersections” list for four years. After that, its crashes since the change alone decide whether it comes back; if they can't be measured, it stays watched. Paint alone does not take an intersection off. A change we don't know about can't do any of this, so such an intersection can still be listed.
- **Traffic is estimated, not counted.** We have no bike counts. Car crashes, the size of the roads and nearby bike crashes stand in for how busy an intersection is.
- **The intersection lists leave out crashes between intersections**, which are about a quarter of the bike crashes that can be placed, in the median city.
- **A rank compares places within a city.** It is not a forecast of how many crashes will happen.

## Where judgment comes in

A rank says where to look first. Whether something is wrong at a place, what it is and what would fix it is for the city's engineers to decide, working with the people who use the intersection. If you know a place has been fixed, or that the records miss something there, tell us at the address at the foot of this page.

More: [how the crash map is made](crashes.html) and [how the risky intersections are found](risky-intersections.html).
