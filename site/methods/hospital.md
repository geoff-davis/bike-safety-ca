# How the hospital injury figures are made

## The method in brief

1. Download published counts of walking and biking injuries treated in emergency departments and admitted to hospital from the California Department of Public Health (CDPH). Most are grouped by the patient's county of residence, and some by the county of the hospital. They are also grouped by age and sex.
2. Divide each count by the number of residents of the same place, ages and years, from the U.S. Census Bureau, and give it as a rate per 100,000 residents a year.
3. Where CDPH hides a small count, treat it as "some whole number from 1 to 10" and show the result as a range. Never guess the hidden number or work it out from other figures.
4. On the charts, add an interval showing how much the figure could move by chance alone.
5. Credit CDPH and the Census Bureau on every table and chart.

## Where the figures come from

The counts come from CDPH's EpiCenter – California Injury Data Online ([skylab4.cdph.ca.gov/epicenter](https://skylab4.cdph.ca.gov/epicenter/)). EpiCenter publishes non-fatal injury counts from the state's hospital discharge data. Two kinds of care are counted:

- **Emergency department (ED) visits**: patients treated in an emergency department without being admitted to that hospital.
- **Hospital admissions**: patients admitted for a hospital stay. A visit that ends in admission at the same hospital counts once, as an admission, not as an ED visit as well.

Admissions use EpiCenter's "comprehensive" definition: a stay counts if a bicycle-injury code appears anywhere on the record.

Resident numbers come from the U.S. Census Bureau's Population Estimates Program: the yearly county estimates by age and sex, each for 1 July.

## What counts as a bike injury

A case is counted when EpiCenter records the injury as **unintentional** and its cause falls under one of EpiCenter's two bicycle groups:

| EpiCenter group | What it covers |
| --- | --- |
| "MVT-Pedal Cyclist" | A person on a bicycle hurt in a traffic crash with a motor vehicle |
| "Pedal Cyclist, Other" | Other bicycle injuries: falls, crashes on paths, collisions with other bicycles or with pedestrians |

The pages use the first group to say how often a motor vehicle was involved.

Since October 2022, the diagnosis codes hospitals use can name an **electric (assisted) bicycle**. These e-bike injuries are counted under the same two groups, and the project separates them using EpiCenter's detailed cause description.

EpiCenter counts a visit once under each cause it is coded with, so a table split by cause adds up to a little more than the number of visits. CDPH confirmed this in November 2026. Where the pages give rates, they use EpiCenter's tables of unique visits, which count each visit once. Where they split by cause, such as e-bike or motor vehicle, the figures are shares of coded injuries.

## Pages that also cover walking

The county pages and the state page also show people hurt while walking. Walking and biking are shown side by side and never added together.

- **Hospital figures for pedestrians** come from EpiCenter's group "MVT-Pedestrian": people on foot hit by a motor vehicle in traffic. The rates by age and by race and ethnicity also include "Pedestrian, Other", such as driveway and parking-lot crashes, because EpiCenter's county tables for those were taken with both groups together. EpiCenter counts people on scooters, skateboards and wheelchairs as pedestrians.
- **Two places of counting.** Figures are given for people who live in the county, and for people treated at hospitals in it.
- **Police figures** come from the California Crash Reporting System (CCRS), for crashes in the county from 2022 to 2024. A person counts if the report says they were hurt or killed while walking or cycling and a motor vehicle was involved. Crashes with only property damage are left out. A crash with more than one report is counted once, from the report that replaced the others. People killed are counted separately from people hurt.
- **Cities with missing reports** are marked, using the same check as the city pages.
- **City rates** are people police recorded as hurt or killed per 100,000 residents a year. Residents are the Census Bureau's 2024 city estimates, averaged over the three years. A city has no rate if police reports appear to be missing, or if fewer than 20 people were hurt.
- **Rates by race and ethnicity** are given only for groups with no hidden counts and at least 50 cases in two years. They come with the 95% range for chance. The counts are not shown. Residents are from the Census Bureau's 2024 county estimates.
- **What cities could do** lists a step only where that county's figures support it. Each suggested street change or program has a link to a source we opened and read, and one without a source is left out. Steps that only gather information say so.

Police and hospital figures are never combined, and one is not used to correct the other.

## Why the figures are by county and statewide, not by city

EpiCenter's smallest area is the county, and the county is where the patient **lives**, not where the crash happened. The records have no city, ZIP code, street or crash location. So the site can show hospital figures for a county, such as Santa Clara County or San Francisco County, and for all of California, but not for a single city or intersection.

## How rates are computed

A rate is a count divided by the residents of the same county (or the whole state), age group and years, given per 100,000 residents a year.

The rates by age and the sections about biking alone, except the trends, cover **2023–2024**, the first two full years in which hospital records could name an e-bike. The yearly averages near the top of the county and state pages cover 2022–2024. For the rates, the two years are taken together. The population is the residents in 2023 plus the residents in 2024 ("resident-years"), so the result is a yearly rate. On county pages the youngest and oldest groups are joined (0–9 and 65 and over) because county counts are small and more of them are hidden.

The pages show:

- ED visits, admissions, and both together, per 100,000 residents a year, by age and by age and sex;
- the share of injuries treated that were admissions, as a rough guide to how serious they were;
- how often a motor vehicle was involved, by age.

Rates by sex include only records marked male or female, the two groups the Census counts.

## How small counts are handled

EpiCenter does not publish any count from 1 to 10. Such cells are blank in its tables, or "suppressed". A blank cell is not zero, and it is not unknown either: it holds a whole number from 1 to 10. A group with no row in the table had no cases.

The pages follow these rules:

- A hidden count enters every calculation as "a whole number from 1 to 10". The result is a range: the lowest and highest values the published and hidden counts allow. Ranges are rounded outwards, so the page never claims more than is known.
- A hidden count is **never** worked out by subtracting other figures from a total, and no single stand-in number (such as 5) is ever used in its place.
- If a total that must be exact, such as visits in a year, contains a hidden cell, the report stops instead of treating the blank as zero.
- No count under 11 is published, and no share of a group that could be under 11 people: "0%" or "100%" of a few people would say something about each of them.
- Totals are exact. Beside an exact total, a detailed split can let a reader work out a hidden count. Before a county or state report is written, a check takes every printed figure as known exactly and finds the lowest and highest each hidden count could be. If any has fewer than five possible values left, the report leaves out its figures by age and sex, and if needed one age from its split by motor vehicle. If that is not enough, it is not written.

## Intervals and uncertainty

Counts go up and down by chance even when the underlying risk is steady. The charts show two kinds of uncertainty:

- **Bars**: the figure itself, with a paler end where hidden counts leave a range.
- **Thin lines**: a 95% interval for chance, treating 2023–2024 as one draw of the underlying risk. For rates this is the exact Poisson interval. For shares (such as the share admitted) it is the Wilson interval. Each runs from the lowest to the highest count the hidden cells allow.

Ranges in the tables come from hidden counts, and do not cover chance. A narrow range is not a precise finding. Neither kind of uncertainty covers differences in how hospitals code injuries.

## E-bikes and trends on the state page

The statewide page splits injuries by e-bike or ordinary bicycle, using the cause description. It shows the e-bike share of injuries treated, by age and sex; how often a motor vehicle was involved for each kind of bicycle; and the share admitted. The e-bike share is a **floor**, because no code says a bicycle's kind is unknown, so a record that does not name an e-bike counts as an ordinary bicycle.

A separate statewide e-bike page covers ages 10 to 84. Most e-bike counts are hidden, so its figures are ranges, which do not allow for chance. Because the share admitted varies with age, it compares e-bike admissions with the number expected if e-bike riders were admitted as often as other cyclists of the same ages.

**Trends** cover 2016–2024:

- visits and admissions per 100,000 residents for four broad age groups (under 15, 15–24, 25–64, 65 and over), with each visit counted once;
- the share of injuries involving a motor vehicle, by year;
- the e-bike share from 2023 only, its first full year.

Two years are too few for an e-bike trend, and a share that grows as coders take up a new code does not show growth in injuries alone.

## A worked example

*The numbers in this example are made up for illustration. They are not from any real county.*

Take ages 10–14 in an imagined county, 2023–2024.

1. **Counts from EpiCenter.** The table of unique visits by age shows 180 ED visits for ages 10–14. The admissions cell for the same ages is blank: suppressed, so it holds 1 to 10.
2. **Population.** The Census estimates show 60,000 residents aged 10–14 on 1 July 2023 and 60,000 on 1 July 2024: 120,000 resident-years.
3. **ED rate.** 180 ÷ 120,000 × 100,000 = **150.0 visits per 100,000 residents a year**.
4. **Interval for chance.** The exact 95% Poisson interval for a count of 180 runs from about 154.7 to 208.3 visits, which gives **128.9 to 173.6 per 100,000**. The chart draws this as a thin line.
5. **The suppressed admissions.** 1 to 10 admissions ÷ 120,000 × 100,000 gives **0.8 to 8.4 per 100,000 a year (suppressed)**, rounded outwards. The 95% interval for chance runs from the low end for 1 case to the high end for 10: about 0.02 to 15.3 per 100,000.
6. **Both together.** 181 to 190 cases give **150.8 to 158.4 per 100,000 a year**.
7. **Share admitted.** The lowest share pairs the fewest admissions with the most other cases (1 of 181). The highest pairs the most admissions with the fewest other cases (10 of 190). The page shows **0% to 6%**.

## How these figures relate to police crash counts

The crash maps on this site come from police crash reports. Those reports are made mainly for collisions involving motor vehicles. Hospital counts also include falls and other bicycle injuries that police reports seldom cover, so they show part of the problem that crash maps miss.

The two are different sources counting different things: hospital figures are by where the patient lives, or for some by where they were treated, with no crash location; police reports are by where the crash happened. The site never combines them, and they should not be added together.

## Credit and the EpiCenter user agreement

EpiCenter's user agreement asks anyone who uses its figures to:

- credit CDPH/EpiCenter in anything made from the counts;
- tell CDPH of any publication that uses them, at [EpiCenter@cdph.ca.gov](mailto:EpiCenter@cdph.ca.gov);
- never try to identify any person.

Every table and chart on the hospital pages carries the credit: *Source: California Department of Public Health, EpiCenter – California Injury Data Online. Residents: U.S. Census Bureau, Population Estimates Program.* If you reuse the figures, keep the credit and tell CDPH.

## Limits

- **Per resident, not per ride.** There is no count of riders or miles. A place or age group where more people ride will have more injuries per resident.
- **Visits, not people.** The counts are hospital visits, and one person can have several.
- **Where people live, not where they crashed.** Most counts are by county of residence. Those marked as treated in the county are by where the hospital is. Neither says where the person was hurt.
- **Coding.** A record names an e-bike or a motor vehicle only if it was noted. Hospitals differ in how fully they code causes, and a change in recording looks like a change in injuries.
- **Seriousness and coding.** An e-bike is probably named more often on an admitted patient's fuller record, which would make e-bike injuries look more serious than they are.
- **Comparing counties is not yet done.** The project has a method, tested on made-up data, for comparing all 58 counties fairly after allowing for age and small numbers. It needs every county's tables, which have not yet been pulled.

## More detail

- How counties are compared, including the statistics for hidden counts: [docs/county_rates_method.md](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/county_rates_method.md)
- How to pull the tables and build the hospital reports: [docs/guide.md, "Bicycle injuries treated in hospital"](https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/guide.md#bicycle-injuries-treated-in-hospital)
