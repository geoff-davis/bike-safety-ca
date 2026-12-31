# Data usage rights

What we may do with each source of data, what we must say when we publish, and
what to check before adding a place. It summarises published terms as read on the
dates given; it is not legal advice, and the sources' own terms govern.

## In use now

| Source | Terms | What we must do | Read |
| --- | --- | --- | --- |
| TIMS crash records (UC Berkeley) | [Its own terms](https://tims.berkeley.edu/about.php#terms). They do not restrict publishing what is built from the data. Not labelled public domain. | Credit it in the words its terms give. Do not use it in connection with the pending litigation its terms describe. | November 2026 |
| CCRS crash records (California Highway Patrol) | [Labelled "Other (Public Domain)"](https://data.ca.gov/dataset/ccrs), "No restrictions on public use" | Nothing required; we credit it anyway | November 2026 |
| OpenStreetMap streets | [Open Database License (ODbL) 1.0](https://www.openstreetmap.org/copyright) | Credit "© OpenStreetMap contributors" and make the licence clear, by naming it or linking the copyright page; data we alter and pass on goes out under the same licence | December 2026 |

The credits' exact wording, and more on what the crash records may be used for,
are under [Crash records](guide.md#crash-records) in the guide.

**Another California city** uses these same sources, so it needs no new check of
its crash records. Anything else a city supplies, such as its own street, signal
or project files, has its own terms: read them first.

## Toronto and Melbourne (experimental maps)

| Source | Terms | What we must do | Read |
| --- | --- | --- | --- |
| Toronto Police Service, traffic collisions | [Open Government Licence – Ontario](https://www.tps.ca/data-maps/resources/licence/), also stated on the file itself. The [site's terms](https://www.tps.ca/data-maps/resources/terms-use/) forbid trying to work out exact addresses | "Contains information licensed under the Open Government Licence – Ontario", with a link; suggest no endorsement; use no personal information or logos | December 2026 |
| City of Toronto, serious-injury collisions, traffic signals and cycling network | [Open Government Licence – Toronto](https://www.toronto.ca/city-government/data-research-maps/open-data/open-data-licence/), stated on each dataset | The same, naming the Toronto licence | December 2026 |
| Victoria Road Crash Data, Department of Transport and Planning | [CC BY 4.0](https://discover.data.vic.gov.au/dataset/victoria-road-crash-data) | Name the State of Victoria, link the licence, and say the data was changed | December 2026 |
| Overture Maps: streets and bus stops, and shops for the walking model | [Streets and bus stops: ODbL, from OpenStreetMap. Shops: CDLA Permissive 2.0 and Apache 2.0](https://docs.overturemaps.org/attribution/), from Meta, Microsoft, Foursquare and others | Credit OpenStreetMap as above; name Overture Maps for the shops | December 2026 |

The maps show each crash's month and hour, never its exact date, and no ages beyond
child or adult.

## Finland (nothing published yet)

| Source | Terms | What we must do | Read |
| --- | --- | --- | --- |
| Statistics Finland, crash points | [CC BY 4.0](https://stat.fi/org/lainsaadanto/copyright_en.html) for its open data; the map service itself states no licence | Name Statistics Finland as the source, link the licence, and say the data was changed | December 2026 |
| City of Helsinki, crash register | [CC BY 4.0](https://www.avoindata.fi/data/en/dataset/liikenneonnettomuudet-helsingissa) | The same, naming the City of Helsinki | December 2026 |
| Finnish Transport Infrastructure Agency (Väylä), crash and party tables | [CC BY 4.0 on the open data portal](https://www.avoindata.fi/data/en/dataset/tieliikenneonnettomuudet). On the agency's own download site, each yearly file for 2014 to 2021 states CC BY 4.0 inside it (`datapackage.json`). **Not confirmed for 2022 to 2024**: those files carry no licence note | The same, naming the agency. Confirm the licence of the 2022 to 2024 files before publishing anything made from them | December 2026 |

**Still open before a Finnish map is published:** the licence of the agency's
2022 to 2024 files, and privacy. An open licence does not settle data protection law, which we have not checked. The records
carry no names, but a place, month, hour and severity can point to a known person.
Someone who knows Finnish data protection rules should look first. Showing the year
without the hour, and corner totals in place of single crashes, would be a cautious
start.

## Before adding a place outside California

Do this before downloading its records, and add a row here with the date.

1. **Whose data is it, and under what licence?** Read the licence where the files are
   downloaded, not only on a portal that lists them. If none is stated, ask the
   publisher.
2. **May we publish** maps of single crashes, totals and rankings? May anyone reuse
   them, commercially too? A "non-commercial" or "no derivatives" licence needs a
   decision first.
3. **What must we say?** The credit's wording, a link to the licence, a note that the
   data was changed.
4. **Any limit on use,** such as lawsuits, or on passing the records on?
5. **Privacy.** Which fields could point to a person (exact date, hour, age), and what
   does the law there say about publishing them?

Being able to download a file is not permission to publish it. A place looked at only
for research, and not listed above, has not had this check.

Record tables are never committed to this repository, whatever their licence.
