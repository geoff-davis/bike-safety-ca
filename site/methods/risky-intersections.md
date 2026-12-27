# How the risky intersections are found

## The idea

A count of past crashes is a poor guide to where the next ones will be. An intersection with three bike crashes on record may be dangerous, or busy, or unlucky. An intersection with none may be safe, or its crash may just not have happened yet: in the cities tested, about half of later bike crashes were at intersections with none on record.

So the model asks a different question of each intersection: how many bike crashes would a similar intersection have? It looks first at what goes on around the intersection, which is its car crashes, the size of its roads and the bike crashes along its streets. That gives a background. Then it looks at the intersection's own bike crashes and moves the background toward them, but only part of the way, because a few crashes are partly chance.

Two lists come out of this, and they answer different questions:

- **Risky intersections:** the intersections where the most bike crashes are expected. These are mostly busy intersections.
- **More crashes than similar intersections:** the intersections with more on record than a similar intersection would usually have, busy or not.

![The stand-out list on a city's page, with the Stand-out and Risky buttons above it and its five intersections numbered on a map](../images/how-to/two-lists.png)

The picture shows the second list on a city's page, where **Stand-out** and **Risky** switch between the two. It is of a demo city: its streets are real, but every crash, count and rank in it is made up. The rest of this page says how each list is made, what its numbers mean and how far it has been tested.

## The method in brief

1. Every police-recorded injury crash involving a bicycle, and every injury crash between motor vehicles only, is placed at the intersection where it happened, if it happened at one.
2. For each intersection the model works out a background: the bike crashes a similar intersection would usually have, judged from its car crashes, the size of its roads and the bike crashes along the streets that meet there.
3. It combines that background with the bike crashes actually recorded at the intersection, as a weighted average.
4. It ranks the intersections by the result. The site shows the result as "our estimate for this intersection", in bike crashes per 10 years.

### Intersections on the city boundary

Police in the next city often file a crash at an intersection on the boundary under their own city. So for each city we count crashes within about 490 feet (150 m) of the city boundary too, whichever police filed them. Los Altos is fitted together with its five neighbors, so their crashes count already. That gives intersections on the boundary their full count, and such an intersection can be on both cities' lists. The city pages say when an intersection is on the boundary, and its rank in the other city where it is on that list too.

## What the ranking is for, and what it is not

The ranking points to places worth a closer look. It is not a verdict on any intersection. A rank says the crash records point to an intersection. It does not say what is wrong there. Deciding what is wrong at an intersection, and what to change, is for a qualified engineer who has looked at it.

Most intersections have no bike crash on record, yet across the cities tested 27% to 93% of later bike crashes (median 53%) happened at intersections with none. A list of past crashes cannot put those intersections in order. The model can.

## What the model looks at at each intersection

The model uses only a few things, all drawn from crash records and the street map:

- **Bike crashes at the intersection.** Police-recorded injury crashes involving a bicycle, after possible duplicate reports are removed.
- **Car crashes at the intersection.** Injury crashes with no cyclist and no pedestrian. No city tested has counts of bike traffic at its intersections, and car counts cover few streets, so an intersection's car crashes stand in for its car traffic.
- **The bike crash record of the streets that meet there.** Riders travel along streets, so bike crashes at a street's other intersections stand in for how many people ride on it. This intersection's own crashes are left out of its streets' figures, so they are not counted twice. An intersection where two streets meet takes riders from both, so both streets count.
- **How long each named street is**, counted as the number of intersections along it. Long named streets are the through routes.
- **The size of the roads that meet there** (since December 2026), from their OpenStreetMap road class. The model is told four things: whether every road there is a small local street, whether the biggest is a collector (a street that links local streets to main roads), whether it is a major arterial (the widest main roads), and whether no more than one named street is there, as where an unnamed lane joins a street. How much each one matters is fitted to each city's own record.

The streets and intersections are today's OpenStreetMap. Measured car volumes and modeled school bike trips were tried as extra inputs. Neither clearly improved the ranking of later crashes.

**Why road size was added.** Until December 2026 the model was not told how big the roads are. It had been tried, and it barely changed the order of the ranking. But the background matters too, because it decides which intersections are on the second list below. A check on the 22 cities on the site, fitting on part of each record and comparing with the rest, found the background was off by road size. Where only small local streets meet, it was about 40% too high, so an intersection like that had to have more crashes than it should to be listed. Where the biggest road is a collector it was about 15% too low, so some intersections were listed too easily. With road size in, the backgrounds are within about 5% for every road size. Across the 22 cities, about 80 of the 600 or so listed intersections left the lists and about 30 joined them. In all 22 cities the model finds fewer bike crashes where only small streets meet than their car crashes and streets alone would suggest: typically a little over half as many.

The model is not a statement that a street's traffic or design causes the crashes. It is a way of predicting where recorded crashes fall, justified by how well it does in tests.

## What the number means

For each intersection the model estimates the number of police-recorded bike crashes over the years the ranking was built from. That is a total for the whole period, not a count per year.

The site shows it as **our estimate for this intersection, in bike crashes per 10 years**: the estimate times 10, divided by the number of calendar years in the ranking. The latest year usually holds only part of a year of records, and it is counted as a whole year. The site shows the count on record for the same years beside it. Intersections expected to have under half a bike crash per 10 years get no circle on the map. That is most of a city's intersections, and their circles would be too small to see.

This is a rate for comparing intersections. It is not a forecast of how many crashes will happen. When the model was tested on later years, its order held up, but its level ran high. In the Los Altos study area, carried forward at the rate of the fitting years, it forecast 359 bike crashes in 2019–2022 where 261 were recorded. Across 40 test periods in 21 cities, recorded crashes were 79% of the forecast total. Recorded crashes per year fell after the fitting years, partly in 2020 and partly through changes in police reporting. A model of where crashes happen cannot know that, so no forecast of the level is offered.

It is also a count of police records, not the risk to one rider. An intersection can rank high because many people ride through it. No measure of how many people ride is used.

## A worked example

The intersection here is **made up for illustration**. Its numbers are realistic but describe no real intersection.

**The inputs.** The ranking was built from crashes in 2015 to part of 2026. Over those years the made-up intersection, where a long main road meets a shorter connecting street, has 2 bike crashes and 14 car-only crashes on record. The main road has many intersections, with a steady bike crash record at the others, and the connecting street has fewer of both.

**The background.** From the intersection's 14 car crashes, the size of its roads and its two streets' records and lengths, the model works out a background: the bike crashes a similar intersection would usually have over those years. Say it comes to 1.5.

**The weighted average.** The model then combines the background with the intersection's own 2 crashes. The weight given to the intersection's own count is larger where the background is larger, because a few crashes at a quiet intersection say less about it than a busy intersection's record says about that one. How fast the weight grows is one setting shared by every city (see "How sure the list is" below); its overall size is fitted for each city and period. In the Los Altos study area, at a background of 1.5, it comes to about 0.35 for all cyclists. The estimate is 0.65 times 1.5 plus 0.35 times 2, which is 0.975 plus 0.7: **1.7 bike crashes over 2015–2026**.

**Per 10 years.** 2015 to 2026 is 12 calendar years, counting part of 2026 as a whole year. So 1.7 times 10, divided by 12, is about **1.4 bike crashes expected per 10 years**. The site would show "about 1.4 per 10 years" beside "2 bike crashes recorded in 2015–2026".

**Where it lands.** At 1.4, well over the half-crash floor, the intersection gets a circle on the risk map, sized by that number. It appears in the lists if it is among the city's highest-ranked intersections: the city page shows the top 5, the map's list the top 20. Where it falls depends on every other intersection of the same fit.

**Two comparisons.** A second made-up intersection on the same busy streets with no bike crash on record, and the same background of 1.5, gets 0.65 times 1.5, or about 1 over the period: about 0.8 per 10 years. It is not put at zero, and it still gets a circle. And one bad stretch is not taken at face value: an intersection with 3 crashes on record but a background of 0.5, where the weight is about 0.25, gets 0.75 times 0.5 plus 0.25 times 3, or about 1.1, below the first intersection.

## How it was tested

**The idea.** Each ranking was built from crashes up to a cut-off year and scored on the bike crashes recorded after it, years the ranking had not seen.

**The main test** was on cities that played no part in building the model. 64 California cities with at least 100 bike injury crashes in 2016 to 2020 were split by a fixed rule: 22 for choosing between versions of the model and 42 for one final test. The headline uses the 37 final-test cities with at least 100 bike crashes at intersections. Rankings were built from crashes through 2020 and scored on 2021 to 2024: 3,756 later bike crashes at intersections. The measure, the margins and the claims were written down first, and the final set was scored once.

**Capture at the top.** Take the first few intersections on a list and count the share of the city's later bike crashes that happened there. Do that for every list length from 1 up to 5% of the city's intersections and average. A list in random order scores about 2.5%. A perfect list, made with hindsight, scores 67% on average: a short list cannot hold every intersection where a crash will happen.

| List | Capture at the top |
|---|---|
| This model | 29.3% |
| Standard road-safety method (empirical Bayes regression) with street information | 28.7% |
| Standard road-safety method, textbook form | 28.3% |
| Past car crashes alone | 26.7% |
| Past bike crashes alone | 21.3% |
| Random order | 2.5% |

- **Against past bike crashes alone**, the list a city makes by counting, the model is ahead by 8.0 percentage points, and in every one of the 37 cities. The range from 10,000 redraws of the cities' police agencies is 6.8 to 9.1 points.
- **Past car crashes alone** do much better than past bike crashes: where cars crash, bikes later do. The model adds 2.6 points to them and is ahead in 30 of the 37 cities.
- **The closest standard method** is only 0.6 points behind, so a standard method does nearly as well.
- On **severe and fatal crashes** alone, which police record more steadily than minor ones, the gain over past bike crashes is the same, 8.0 points.

The table is from before road size was added. Scored again on the same 37 cities with today's model, capture at the top is 29.3%, as in the table, and the order of the whole list is very slightly better. These cities had been scored before, so that is a check that nothing was lost, not a new test.

**Earlier tests on 28 development cities**, the cities the model was built on, including San Francisco, Mountain View, Palo Alto and Los Altos's neighbors, used three windows:

| Fitted on | Scored on |
|---|---|
| 2015 to 2018 | 2019–2022 |
| 2015 to 2020 | 2021–2022 |
| 2015 to 2022 | 2023 to the latest record |

These used the **rank score**: the chance that an intersection with a later bike crash is ranked above one without. 0.5 is a coin toss and 1.0 perfect. Over the 27 cities with enough later crashes to score, the model scored 0.743 to 0.903 (median 0.863), against 0.529 to 0.766 for past bike crashes alone, and beat them in every city. San Francisco scored 0.854 against 0.744, Mountain View 0.830 against 0.658, and Palo Alto 0.871 against 0.742. Los Altos, fitted with five neighboring cities, scored 0.849 inside its own limit against 0.680. Scores are not comparable between cities, because they depend on how a city's streets and crashes are spread.

The gain is mostly below the very top of the list. In five cities past bike crashes alone match or beat the model's top 25, though over all 27 cities the model's top 25 intersections held 1,923 later crashes against 1,685.

## More crashes than similar intersections

The ranking puts first the intersections where the most bike crashes are expected, and those are mostly busy ones. A second list on each city's page answers a different question: which intersections have more bike crashes on record than a similar intersection would usually have?

Take two made-up intersections with 5 bike crashes each. The first is on busy streets, and a similar intersection would usually have about 4, so 5 is ordinary there. The second is on quiet streets, and a similar intersection would usually have about 0.5, so 5 is ten times the usual and hard to explain by chance. Only the second is on this list.

**How an intersection gets on the list.** The background (step 2 of the method) is worked out before the intersection's own bike crashes are used. From the background and the intersection's count, the model gives the chance that the intersection's own rate is above its background. An intersection is listed when that chance is at least 90% and it has two or more bike crashes on record. The listed intersections are in order of the extra crashes the model expects there, which is its estimate less the background. So the chance decides whether an intersection is listed, and the extra crashes decide its place.

**How sure the list is.** How far an intersection's own rate can sit from its background is set by one setting shared by every city, fitted to the records of all 22 cities on the site together; only its overall size is fitted city by city. Until December 2026 that setting was a rounder number that overstated how far a quiet intersection could sit from its background, so two crashes at a quiet intersection looked surer than they were. We checked it by fitting the model on the first half of each city's record and comparing its forecasts with the second half: intersections listed on two crashes went on to about three quarters of the crashes forecast for them, and with the shared setting to about nine tenths. The change took some intersections with two crashes off the lists and put on some with three or more, and moved some below the 95% described next. That change left the backgrounds as they were; adding road size, described above, came after it.

**Where to see them.** The city's page lists the first five, each with what its crashes have in common, when at least 3 of them, and at least 40% of those on record for it, share something. A suggestion of what to look at follows only where that points to one. Intersections on the list for only two crashes are folded away below the rest. The crash map shows all of them: choose **Stand-out**, its short name. A bigger circle is an intersection with more extra crashes, and a darker one is an intersection where the excess is more certain.

**What the page shows.** For each intersection, the bike crashes on record beside the background, both for the years of the ranking, and, at a chance of 95% or more, that the difference is hard to explain by chance. Nothing is said about chance for the others. The crash map's pop-up says the same in a sentence: "5 bike crashes recorded in 2014–2025, where a similar intersection would usually have about 0.2 over those years. Hard to explain by chance."

**How it was tested.** The test was written down before it was run, on the 42 cities held back for the model's final test. None of them was used to build the model or this rule, though their later years had already been used to score the ranking (see section 2.6 of the technical write-up). In each, the model was fitted on the crashes up to 2020 and intersections were picked by the same rule. The bike crashes recorded at them from 2021 to 2024 were then compared with what their backgrounds alone would give, and with the model's estimates, each scaled to the city's later total. 37 of the cities had enough crashes to fit; the other five are left out.

| Intersections picked from the years up to 2020 | Intersections | Bike crashes recorded 2021–2024 | From their background | From the model's estimate |
|---|---|---|---|---|
| Unusually many: two or more on record, chance of 90% or more | 200 | 84 | 27 | 86 |
| One on record, chance of 90% or more (not listed) | 242 | 9 | 2 | 24 |
| Two or more on record, chance under 90% (not listed) | 812 | 524 | 410 | 507 |

- **The listed intersections stayed high.** They went on to record 3.1 times what their backgrounds would give (somewhere between 2.5 and 3.8 times, allowing for chance), and almost exactly what the model estimated. That passed both of those bars set in advance: well above the background, and close to the estimate.
- **Run again in December 2026.** The table is the first run. The model has changed twice since: it judges chance a little differently at quiet intersections, and it takes road size into account (see the technical write-up, sections 12.2 and 12.7). Both change which intersections are listed, so the same test was run again on the same cities each time. Today's model picked 203 intersections, which went on to record 101 bike crashes, where their backgrounds would give 38: 2.7 times (between 2.2 and 3.2, allowing for chance). The model's estimate was 101. With the first change alone it was 2.6 times. These runs are less independent than the first: both changes were chosen on this site's 22 cities, and eight of them are among the 37 here. The city pages give the newest figure.
- **The same kinds of crash came back.** A crash's kind is the movements of the cyclist and the other party, and it can be read only for two-party crashes with both movements recorded. At the listed intersections with such a crash up to 2020, 41% of the later crashes that could be read (28 of 68) repeated one of the intersection's earlier kinds. Shuffling the kinds of the city's later crashes among its intersections, keeping each intersection's number of crashes, gives 20%. That is what a fault at the intersection would produce, though many riders going one way would produce it too.
- **Too few serious crashes to say.** Counting only crashes where someone was killed or badly hurt, the listed intersections recorded 6 against about 3.4 from their background. That is the right direction, but too few crashes to pass the bar set in advance, so the test cannot say whether the list holds for serious crashes alone.
- **One crash is not enough.** Quiet intersections with a single crash often have a high chance, but they went on to record well under half of what the model estimated. That is why the list asks for two.
- **The very highest estimates run high.** Taking every intersection, those the model put at more than four times their background together went on to record about half of what it estimated for them, though still about three times their background. The listed intersections as a whole match the model's estimates.

Two parts of the test were not passed in the first run. To judge the listed intersections city by city, the plan counted only cities whose listed intersections' background gave at least two later crashes. Only 4 cities qualified, and the plan asked for 5. All 4 were above their background, but under the plan's rules a part that cannot be judged counts as not passed, so the persistence test did not formally pass. We read it as passed on the other two bars. That reading was decided after the result was seen. In the latest December 2026 run 5 cities qualified and all 5 were above their background, so that part passed. The serious-crash bar was not passed in any run. The full account, with every figure and the plan, is in [section 5.6 of the technical write-up](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#56-more-crashes-than-similar-corners).

**An earlier test.** Before that, in 23 of the development cities and the three windows above, the listed intersections went on to record 2.8 times what their backgrounds would give (1,167 against 418), and close to the model's estimate (1,118). That test was not written down in advance, and those cities' later years had already been used to test the ranking.

**What the list cannot say.** An intersection can have more crashes than its background because something about it leads to crashes, or because more people ride through it than its streets' records suggest. The records cannot tell the two apart. Two further checks bear on it, both made before road size was added:

- In Los Altos, Mountain View and Palo Alto, adding modeled school bike trips to the background left 35 of 38 listed intersections on the list. Intersections on the busiest school routes do record more crashes than their backgrounds, mostly among cyclists 18 or under, but that explains little of the list.
- In San Francisco, 10.4% of the pairs of crashes at a listed intersection had the same movements by the cyclist and the other party. At other intersections with two or more crashes it was 6.3%, and 3.8% would be expected if the patterns fell at random. The same conflict repeating is what a fault at the intersection would look like, though many riders going one way would also produce it.

**When the whole street has many crashes.** The comparison uses the bike crashes at the other intersections on the same streets, not those between intersections. Where there are many of those nearby, an intersection can be on this list partly because the whole stretch has more crashes. Its page, the list and the crash map then say so, and name the street. An intersection gets this note when three things hold: it would no longer be on the list if nearby bike crashes between intersections on its own streets were counted in its background; one of its streets has at least twice as many of them within half a mile as any other; and that count is at least 3, and higher than nine in ten of the city's intersections have on their busiest street, within a quarter mile and within half a mile. Distances are straight lines, and the counts run past the city line. The note does not change the list or its order. In our tests, counting these crashes in the background made it more accurate near them, but the lists changed more from one sample of the crashes to another than the limit we had set beforehand allowed.

## Cities with too few crashes

With fewer than 100 bike crashes at intersections in the years used, or when the fit fails, there is too little to fit the model. The code then uses a hand-built blend of the same inputs that needs no fitting. It puts intersections in order but gives no expected count, so no "per 10 years" figure can be shown. It has no background either, so such a city has no list of intersections with more crashes than similar ones. On the five held-back cities under that threshold it was 5.7 points ahead of past bike crashes alone.

The better answer is to fit a small city together with similar neighbors and read the ranking inside the city. Los Altos is fitted with Cupertino, Los Altos Hills, Mountain View, Palo Alto and Sunnyvale. Alone it falls back to the blend and scores 0.818; fitted with them it scores 0.849.

## Children

A child crash is a bike crash in which a cyclist's recorded age is 18 or under. Crashes with no cyclist's age recorded count toward all cyclists but not toward children.

A separate child ranking is built only from 100 or more child crashes at intersections. With fewer, the model cannot be fitted, and the all-cyclist ranking is used for children instead. In tests, a child ranking built from under 100 child crashes lost to the all-cyclist ranking every time (16 tests in 13 cities: 0.786 against 0.806). With 100 or more the two were level (0.833 against 0.835). Nowhere in these cities did a separate child ranking clearly beat the all-cyclist one. Where the all-cyclist ranking is used for children, that should be said. A missing child ranking is not a finding of no risk to children.

## Limits

- **Police records, not crashes.** Crashes that are not reported, most falls among them and many minor crashes, are not seen. A department's reporting habits are part of what the model learns.
- **Reporting changes.** The state's move from its older SWITRS records to the CCRS system, and changes in how departments report, move counts by more than safety does. Some departments' reports fall or stop. Palo Alto police reports nearly stop after 2022. Others file fewer minor crashes. Such intersections keep their past crashes but record few new ones. A reporting check is run before comparing years or cities, but a flag is a question for the department, not proof.
- **Chance in small counts.** A small crash count reflects chance as well as the road. That is why the model weighs each intersection's count against its background.
- **Today's street map** is used for every year. Changes to streets during the period are not seen, and neither is a fix made after a crash, which the model reads as continuing risk.
- **Crashes between intersections are left out.** They are about a quarter of located bike crashes in the median city.
- **One held-back test, on years already past.** It covers one pair of periods, larger California cities and police-recorded injury crashes. A ranking frozen now and scored on crashes not yet recorded has not been tried.
- **The busiest intersections.** In San Francisco, Long Beach and San Diego the model's counts fit clearly worse at the busiest intersections, so their expected counts should be read with more caution than their ranks.
- **Small cities** fall back to the blend, which gives no expected count, unless fitted with neighbors. A pool cannot cross a county line yet.
- **Crashes that cannot be placed.** Some crashes have no usable location. If they cluster on particular streets, those streets are ranked too low. This has not been examined.

## More detail

- [The intersection crash model](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md), the full write-up. Sections used here: [how well it performs](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#1-how-well-it-performs), [how it was evaluated](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#2-how-it-was-evaluated), [what is forecast](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#3-what-is-forecast), [forecast level and spread](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#45-forecast-level-and-spread), [performance on the development cities](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#5-performance-on-the-development-cities), [the fallback](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#6-cities-with-less-data-the-fallback), [child rankings](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#64-child-rankings), [limits](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#8-limits) and [the model](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#11-the-model).
- [Where the ranking helps most and least](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/where_the_ranking_helps.md), city by city.
- [Case study: Los Altos](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/case_study_los_altos.md), fitted with its five neighbors.
- [The guide](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md): [the intersection ranking](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#the-intersection-ranking), [the risk view on the crash map](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#crash-summaries-and-the-crash-movement-map) and [crash records](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#crash-records).
- [How the site shows the estimate](https://github.com/geoff-davis/bike-safety-ca/blob/main/src/bike_safety_ca/report/ranking.py) (`src/bike_safety_ca/report/ranking.py`).

Crash figures are built from the Transportation Injury Mapping System (TIMS), Safe Transportation Research and Education Center, University of California, Berkeley, and the California Crash Reporting System (CCRS), California Highway Patrol, via data.ca.gov. Street data © OpenStreetMap contributors, ODbL 1.0.
