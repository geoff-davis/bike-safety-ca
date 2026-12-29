# How the crash map is made

## The method in brief

1. Take police reports of injury crashes from two public sources, and remove reports that look like the same crash filed twice.
2. Put each crash on the map, at the point the record gives or at one worked out from the street names on the report.
3. Count a crash at an intersection if it lies close to one, or if the report names two streets that meet there. Otherwise it is a crash between intersections.
4. Read each party's direction and movement, and sort the crash by what the other party was doing and by which side of the road the cyclist is drawn on.
5. Draw every bike crash on an interactive map with filters, and total the same records for the city page.

**The walking map** is made the same way from the crashes that hurt someone in which a pedestrian was involved, except that it has no collision diagrams, because reports do not say which side of an intersection the person was crossing. Zoomed in, an intersection with more than one crash is a circle with its count, and beside it are the kinds of crash that happened there more than once (three at most), each with its count. A crash between a cyclist and a person walking is on both maps. Its lists are explained in [how the walking intersections are found](walking-intersections.md).

## Where the records come from

There are two sources.

- **TIMS**, the Transportation Injury Mapping System, from the Safe Transportation Research and Education Center (SafeTREC) at the University of California, Berkeley. It is built from the state's crash records, holds injury crashes only, and SafeTREC adds map points where it can. Records are read from 2015 (TIMS no longer offers 2014) up to the date of the export. TIMS runs months behind.
- **CCRS**, the California Crash Reporting System, published by the California Highway Patrol (CHP) on [data.ca.gov](https://data.ca.gov/dataset/ccrs). Records are read from 2016. CCRS is updated monthly, and later reports and corrections keep arriving.

TIMS is the main source. CCRS adds what TIMS lacks: crashes after the TIMS export, the few injury crashes TIMS does not have, and map points where TIMS has none. CCRS replaced the state's older records system and now feeds TIMS. Local police departments moved to it at different times. The map carries both sources' credits.

## What is in the records, and what is not

Each record is a crash a police officer reported, with the date and hour, the streets, the lighting, the worst injury and the officer's judgment of the main cause. Each person or vehicle involved is a "party", with the kind of road user, the direction of travel, the movement just before the crash, the age, and whether the officer judged that party most at fault.

What is missing:

- **Crashes nobody reported to the police.** Most falls are among them.
- **Crashes with no injury.** TIMS holds injury crashes only. CCRS also holds property-damage-only crashes, but the counts here use injury crashes so that the two sources are compared like for like.
- **Lanes and streets.** Reports give a compass direction and a movement, not which lane anyone was in, and often not which street.
- **Some ages.** Records found only in CCRS often lack the cyclist's age.

When two reports describe one crash, for example from two agencies, they are flagged as possible duplicates and left out of every count. Nothing is deleted, and the pairs are kept for checking.

## How a crash is placed

**The point.** Across the 28 California cities studied, about 92% of injury crashes take their point from TIMS, 3% from CCRS and 2% from the street names on the report. About 3% have no usable point. A crash with no point, or with a CCRS point more than 0.6 miles (1 km) from both streets its report names, is placed where the two named streets cross in the report's city (using OpenStreetMap or a county road layer), then moved any stated distance and direction along the named road ("150 feet north of Oak"). A report with a distance but no direction stays at the intersection, and its pop-up says so.

**The intersection.** An intersection is a place where three or more streets meet. Intersections within about 80 feet (25 m) of each other count as one. A crash counts at an intersection if:

- it lies within about 115 feet (35 m) of it; or
- the report says it happened at the intersection of two streets that both meet there, and it lies within about 330 feet (100 m).

Nearness does not count when the report names two streets and neither meets at that intersection. That points to somewhere else, such as a freeway above a surface street, or to a wrong point. A crash recorded up to about 330 feet (100 m) outside the city's outline can count at an intersection inside it. Other crashes are "away from an intersection", about a quarter of located bike crashes in the median city.

**Crashes on the city boundary.** Police in the next city often file a crash at an intersection on the boundary under their own city. So each city's area is the city and about 490 feet (150 m) around it, and every crash in it counts, whichever police filed it. Los Altos is fitted together with its five neighbors, so their crashes count there already. The map opens on the city and can show the 150 m around it too. How this works in the ranking is under [intersections on the city boundary](risky-intersections.md#intersections-on-the-city-boundary).

## The filters and terms on the map

The filters apply to the recorded crashes, the view the map opens on. The count at the top right says how many match them in the area chosen, and the side panel says how many of those are in the map's window. The **?** beside a filter or the view buttons says what it means, and pressing it leaves the filter as it was.

| Filter | What it does |
|---|---|
| **Cyclists** | All ages, 18 or under, or adult. A crash with no cyclist age recorded appears under "all ages" only. |
| **Area** | The city itself, or the wider area around it. A city studied with its neighbors shows only the city and a margin around it, such as "within 300 m". |
| **Years** | The first and last year to show. |
| **School commute hours only** | Weekdays outside the summer break, with the crash between 7:00 and 8:59 am or 2:00 and 4:59 pm. This is a rough flag, because the summer break is set per city (by default 8 June to 14 August) and other school holidays are not known. |
| **Cause** | The main cause the officer recorded, as a category of traffic violation, such as unsafe speed or not yielding to a pedestrian. The menu has the causes on this map, the most common first. |
| **Other party** | What the other vehicle or person was doing just before the crash: turning, going straight, stopped or parked, or no other party (a cyclist alone on the report). |
| **Side of road** | Wrong side, from the police report; facing traffic, from the directions only; either of those; or wrong side cited, but not against the cyclist. See the next section. |
| **After dark only** | Lighting recorded as dark, with street lights, without them, or with them not working. Dusk and dawn do not count. |
| **Show** | The view buttons, at the left of the controls, when the city has a ranking. **Recorded crashes** shows each crash, with the filters. **Risky intersections** shows the intersections where the crash model expects the most bike crashes, busy ones first. **Stand-out**, where a city has any, is short for More crashes than similar intersections: it shows the intersections with more bike crashes on record than a similar intersection would usually have, busy or not. Both model views are explained on [the model's own page](risky-intersections.md), and the filters do not apply to them. |
| **Print** | Prints what is on screen on a landscape page, with the filters, the key, a scale bar, the data credits and the side panel's tables. |

**What the map shows at each zoom.** Zoomed out, each intersection is a circle sized by its crash count and colored by its worst injury. In the middle range each crash is a dot, and a crash with a cyclist 18 or under has an outlined dot. Zoomed in to an intersection, the crashes become a **collision diagram**: a sketch of each crash drawn from each party's reported direction and movement, not a reconstruction. Each road user is drawn keeping right (a cyclist near the curb), and the crash is placed where their paths first meet. A pedestrian the report says was not in the road is drawn just outside the street's edge. Reports do not say on which side of the street, so a pedestrian walking along the cyclist's street is drawn on the cyclist's side, and the pop-up says so. A ring marks a crash after dark, and a dot on the tail of an arrow marks the party at fault. Crashes at one intersection whose reports give the same directions and movements are drawn once, with heavier arrows and their count on the dot. Where an intersection has more than six different drawings and some repeat, only those that repeat most are drawn (five at most), and a dashed box in the middle counts the others, which its pop-up lists and can show faintly. Drawings that would lie on one another are set side by side. An intersection stays a numbered circle until the zoom has room for its drawings: three at the first diagram zoom, six at the next and fourteen at the one after. These limits are a judgment about what can be read, not a tested rule.

**Terms, as the map's tooltips define them:**

- **Worst injury**: the worst injury anyone in the crash suffered, as the officer recorded it. The grades are fatal (died within 30 days), a suspected serious injury (such as broken bones, severe cuts or burns, or loss of consciousness), a visible injury that is not serious (such as bruises or minor cuts), and no visible injury but pain reported.
- **At fault**: the party the officer judged most at fault. This is the officer's view at the scene, not a court finding.
- **Cause coded**: the primary collision factor, the officer's judgment of the main cause, as a category of California Vehicle Code violation.
- **Pattern**: what the parties were doing just before the crash, such as a car turning left and a cyclist going straight. The side panel lists **repeated patterns**, those in more than one crash in view. Click one to pick out its crashes.

## Movement and side of road

**Movement.** Each party's arrow shows its recorded movement: going straight, turning left or right, turning with the side not recorded, stopped or parked, backing, or movement not stated. The direction is the officer's north, south, east or west, along the street the person was on, which [often has to be worked out](#which-street-each-person-was-on). A pattern is relative ("same direction", "opposite direction", "from the cyclist's left or right"), so the same conflict from any approach counts once.

### Which street each person was on

A report gives each person's direction as north, south, east or west. Few streets run exactly that way. Where two streets cross at a slant, both can be about as near to "north", and the word alone does not say which one the person was on. The map settles it in this order:

1. **The street the report names for that person**, if it is one of the streets there. Spelling may differ ("Third St" for 3rd Street), but a different ending does not match: Alma Street is not Alma Lane. Many reports leave it blank, and Oakland police reports always do.
2. **The street that police agency usually describes with that word.** Officers tend to use one pair of words for a street along its whole length: Market Street in San Francisco runs northeast, and reports call it east and west. The usual pair is learned from the same agency's other reports, first those within 800 meters and then all of them, and is used only where they lean clearly one way. One agency's habit is never used for another's reports. The person stays on that street even if the map has no way into the intersection along it in that direction, because it ends there or is one-way.
3. **The street nearest to the direction**, if neither of those settles it. This was the only rule before December 2026. If the nearest road has no name on the map, or none is near the direction, the nearest named street is used. That is not done for someone entering traffic, backing or parking, who may have come out of a driveway.

Away from an intersection, a person is drawn along the street the report names for them, or else along the crash's own street.

Whether two people were going the same way, opposite ways or crossing is then read from the streets they were put on. Where step 2 or 3 puts someone on a street that is not the nearest one, the crash's pop-up says the street was worked out, how, and that it may be wrong. Someone kept on a street that ends there is drawn along its line, heading the way the report says, so the arrow can start where the map has no street. It shows the direction, not a road. The choice changes how a crash is drawn and described. It does not change where it is or which crashes an intersection's ranking counts.

**How it was tested.** Where a report does name the person's street, we hid the name, let the rule choose, and compared.

The first test was of the first two steps, with the nearest street after them:

| Reports tested | People | On the right street before | On the right street with these steps | Moved to the right street | Moved off it |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 cities the rule was designed on | 1,276 | 557 | 939 | 417 | 35 |
| 16 other cities | 21,388 | 14,475 | 17,847 | 3,546 | 174 |
| San Francisco, against the city's own records | 6,848 | 4,883 | 5,918 | 1,061 | 26 |

A person near two cities can be counted for both. The rest of those moved went from one wrong street to another.

**Where it fell short.** Before the test we set marks it had to reach: no city worse than before, at least 8 of every 10 people moved landing on the right street, and at most 1 in 10 moved off it. Three results missed, and we chose to use the rule anyway, because over all the cities, and in Oakland too, it puts several people right for each one it puts wrong:

- **Cupertino** got slightly worse: 110 of 143 people on the right street, from 113. Four people in two crashes at one intersection were moved wrongly, because one agency's habit for a street had been learned from only six crashes, none of them nearby.
- **Oakland, reports that name the street:** 492 of 716 people on the right street, from 412. Of 141 people moved, 106 went to the right street and 26 were moved off it. These reports are by other agencies, not by Oakland police.
- **Oakland police reports** never name the person's street, so the rule cannot be checked on them at intersections. We could only check people away from intersections, where the crash's own street is the likely answer: 1,275 of 1,664 on the right street, from 786. Of 754 people moved, 583 went to the right street and 94 were moved off it.

So Oakland is where a person's street is least certain. Even with the rule, a good share of people there may be drawn on the wrong street, and a single diagram should be checked against the original report before anything rests on it.

**Two later rules.** Keeping a person on a street that ends, and preferring a named street, were added after looking at people the first steps still got wrong. They were designed on half of the crashes and tested once on the other half. "Before" here is the first two steps:

| Reports tested | People | On the right street before | On the right street with both rules | Moved to the right street | Moved off it |
| --- | ---: | ---: | ---: | ---: | ---: |
| 22 cities | 11,257 | 9,318 | 9,857 | 639 | 100 |
| San Francisco, against the city's own records | 3,395 | 2,922 | 3,018 | 104 | 8 |

They passed the marks set for this test. They miss the marks of the first test: only 68% of the people they moved in the 22 cities landed on the right street, where that test asked for 80%, and 11% were moved off it, where it asked for at most 10%. Most of the rest went from one wrong street to another. Their weak spots:

- **Small side streets that end at a through road.** In Pleasanton the rules moved 11 people off the right street and 4 to it. Nearly all of the 11 were on the through road, and the rule kept them on the side street.
- **Unnamed roads.** A name in the report is the only answer we can check against, and an unnamed road has none. So the test cannot show how often someone really was on a driveway, a path or an alley when the rule puts them on a named street.

### Wrong-side riding

Most cyclists are drawn riding with traffic. A crash where the report or its directions say otherwise falls into one of three categories at most, named as in the **Side of road** filter, the pop-ups and the streets table:

- **Wrong side, from the police report**: the report has the cyclist "traveling wrong way", or the cause is wrong side of road and the cyclist is the party at fault.
- **Wrong side cited, but not against the cyclist**: the cause is wrong side of road, but the cyclist is not the party recorded at fault. No cyclist is drawn against traffic.
- **Facing traffic, from the directions only**: the report does not say which side of the road the cyclist was on, but its directions and movements put them facing oncoming traffic. For a crash between one cyclist and one motor vehicle, with both directions recorded, four patterns count: a cyclist turning right across a car going the same way; a car turning right meeting a cyclist from its right; a car turning right meeting an oncoming cyclist; a car turning left meeting a cyclist going the same way. Also, where the reported movements meet only if the cyclist was on the other side, the cyclist is drawn there with a dotted line. This says how the crash is drawn, not what the cyclist did: a direction on the report may be wrong, and a cyclist on the sidewalk or in the crosswalk would be drawn the same way. A person walking may face traffic or go with it, so where the other person was on foot, the report settles neither one's side. A pedestrian who was not in the road does not count toward this: they are drawn beside the cyclist whichever way they were walking, because walking toward a cyclist from beside the street says nothing about the cyclist's side.

The first two are what the officer wrote. The third is worked out from the directions. A party that "crossed into the opposing lane" is drawn across the center line and is not counted as wrong-side riding. Where the movements do not meet at all, no meeting point is made up. At an intersection the crash is counted in the dashed box of crashes not drawn; away from one, each party is drawn in its reported direction. The pop-up says a direction or movement on the report may be wrong.

## How the counts on the city page are made

The city page's counts come from the same crash tables as the map. The summary tables give injury crashes by year and group, bike crashes by coded cause and by time of day, and cyclists by age band. Possible duplicate reports are left out. A bike crash with no age recorded counts toward all cyclists but not toward the child figures, which cover known ages only.

"In the city" means two things for these totals: the report names the city, and the city's map shows the crash. A report that names the city but places the crash beyond its map is left out. One Los Altos report places its crash in Los Altos Hills, for example. The intersection ranking uses the city outline instead, so the two counts can differ.

## Limits

- **Under-reporting.** These are police records, not all crashes. Crashes never reported, most falls among them, are not seen.
- **Reporting changes by department and year.** A fall in reports looks like a fall in crashes. Departments change records systems, stop filing some kinds of report, or file under another agency's code, most likely around the move to CCRS. Over 2015 to 2025, in 19 of the 28 cities checked at least one agency's yearly count settled at a new level (26 agencies in all), most often a fall in "complaint of pain" crashes, the least serious grade. CCRS's newer injury grades mean counts by severity are not comparable across an agency's change of system.
- **The latest year is partial.** It is unfinished, TIMS lags CCRS, and later reports keep arriving. In 2026 so far, 43% of injury crashes in the studied cities are in CCRS only, and those often lack the cyclist's age, so child counts are low.
- **The street a person was on** is often worked out from a compass word and can be wrong, most of all in Oakland. See [which street each person was on](#which-street-each-person-was-on).
- **Coding errors.** The records are not an official record. They are corrected after the fact, points can be wrong (some early CCRS points are many miles off), and a direction or movement can be wrong. Nothing here checks a crash against the original report.
- **Not an engineering judgment.** The map points to places worth a closer look. Deciding what to change is for a qualified engineer who has looked.

## A worked example

*This crash is made up for illustration. It is not a real record.*

**The record.** A weekday in October, in the 3 pm hour, at "Elm St" and "Oak Ave". Daylight. Worst injury: a visible injury. Collision type: broadside. Party 1 is a car, northbound, making a right turn, marked at fault. Party 2 is a bicycle ridden by a 12-year-old, southbound, going straight. The cause is a turning violation, not wrong side of road. The TIMS point lies about 65 feet (20 m) from the intersection of Elm Street and Oak Avenue.

**Placement.** The point is within about 115 feet (35 m) of the intersection, so the crash counts there.

**Movement and side of road.** The headings are opposite, so the pattern is the cyclist going straight and a car turning right from the opposite direction. The report does not say wrong side: the cyclist is not "traveling wrong way" and the cause is not wrong side of road. But one cyclist and one motor vehicle, both directions recorded, with a car turning right meeting an oncoming cyclist, puts it under **facing traffic, from the directions only**.

**Filters it passes.** Cyclists: all ages and 18 or under, not adult. Area: the city. School commute hours: yes, a weekday outside the summer break between 2:00 and 4:59 pm. Other party: turning. Side of road: "facing traffic, from the directions only" and "either of those", not "wrong side, from the police report" or "wrong side cited, but not against the cyclist". After dark: no.

**On the map.** Zoomed out, it adds one to the Elm and Oak circle, whose color is the worst injury among all its crashes. In the middle range it is a dot in the visible-injury color, outlined because the cyclist is 18 or under. Zoomed in, the collision diagram shows a red cyclist arrow and a blue car arrow turning right, with a dot on the car's tail for fault, meeting at an injury dot. The cyclist is drawn on the far side of the road, and the pop-up says "Drawn riding toward oncoming traffic, from the directions in the police report: car turning right met an oncoming cyclist. The report does not say which side of the road the cyclist was on, and a direction on it may be wrong.", with "(school commute hours)" beside the date. There is no after-dark ring.

## More detail

- [Guide: building the crash tables](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#building-the-crash-tables)
- [Guide: checking for changes in police reporting](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#check-for-changes-in-police-reporting-first)
- [Guide: crash summaries and the crash movement map](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#crash-summaries-and-the-crash-movement-map)
- [Guide: crash records, their sources and terms](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#crash-records)
- [Forecasting model, section 7: the crash records](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#7-the-crash-records), including how crashes are placed (section 7.5).
- [Forecasting model, section 8: limits](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/forecasting_model.md#8-limits)
- [Ranking intersections from crash history alone](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/crash_history_method.md), an earlier note
