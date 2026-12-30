# Did Income Keep Up With Rent?

*Subtitle:* How household income and rent changed in each of Chicago's 77 community areas from 2005-09 to 2020-24, after inflation.

*Stats row:* 77 community areas · 16 Census releases · 2024 dollars

## The short answer

Across the whole city, yes, barely. After inflation, the median Chicago household's income rose 14% between 2005-09 and 2020-24, and median rent rose 14%. Renters' own incomes rose faster, 26%.

Neighborhood by neighborhood, the answer splits. In 27 community areas, home to about 4 in 10 Chicagoans, income and rent both climbed. In 11, rent rose while income stayed flat or fell. In 13, all on the South and Far South Sides, income fell.

## Explore it

[VIZ: INTERACTIVE]

Each dot is a community area. Move right and the neighborhood's median household income goes up; move up and its median rent goes up. Both scales are logarithmic, so the same distance means the same percentage change anywhere on the chart. Dot size is population.

Colors compare the latest release, 2020-24, with the first, 2005-09. A change of less than 5% counts as flat.

- **Rising:** income and rent both up.
- **Rent outran income:** rent up, income flat or down.
- **Gaining ground:** income up, rent flat or down.
- **Falling behind:** income down.
- **Little change:** income flat, rent flat or down.

Drag the slider or press play to watch the years change. Click a dot or a neighborhood on the map to draw its path. Click a group in the legend to show only that group.

## Rent outran income

| Community area | Income change | Rent change | Median rent, 2020-24 |
|---|---|---|---|
| Near South Side | +2% | +107% | $2,389 |
| Hyde Park | +1% | +30% | $1,604 |
| Hegewisch | -6% | +23% | $1,241 |
| Mount Greenwood | +3% | +21% | $1,477 |
| Morgan Park | -13% | +16% | $1,521 |
| North Park | -4% | +11% | $1,299 |

The Near South Side is the extreme case, and it's a special one. New apartment towers went up around the South Loop through this whole period. By 2010-14 the median rent had jumped from about $1,150 to $2,090 in today's dollars, and the population nearly doubled over the whole period, to about 30,000. The median household there already earned about $118,000, so this is new luxury rentals pulling the median up, not existing tenants being squeezed.

Hyde Park and Morgan Park are closer to the usual worry: rents up 16% to 30% while the typical household's income went nowhere.

## Where incomes jumped

| Community area | Income change | Rent change | Median income, 2020-24 |
|---|---|---|---|
| Lower West Side (Pilsen) | +64% | +27% | $80,300 |
| West Town | +60% | +42% | $141,000 |
| Logan Square | +51% | +33% | $108,200 |
| Avondale | +44% | +33% | $93,900 |
| Humboldt Park | +41% | +1% | $56,500 |
| Albany Park | +35% | +16% | $86,500 |

These look like good news on the chart: incomes rising faster than rent. But a neighborhood's median income can rise because the people living there got raises, or because higher-earning people moved in and lower-earning people moved out. The Census numbers can't tell those apart. Pilsen, Logan Square and West Town are the city's best-known gentrification stories, and the second explanation is likely a big part of it here. Pilsen's population fell from about 37,500 to 33,400 while its median income rose by about $31,000.

## Falling behind

All 13 community areas where income fell are on the South and Far South Sides: Fuller Park (-40%), South Deering (-31%), Calumet Heights (-16%), South Chicago (-15%), Roseland (-13%), Chatham, Auburn Gresham and others. In 10 of the 13, rent fell too. That reads less like rent getting more affordable and more like weaker demand in places that have been losing people.

## The citywide picture

[CHART: CITYWIDE]

The city as a whole spent the first half of this period recovering. Household income in 2010-14 was still about 7% below where it had been in 2005-09, while rent had barely moved. Incomes caught up only in the late 2010s. Renters' incomes rose more than everyone's, from about $44,300 to $55,600 in 2024 dollars, but the same caution applies: some of that is who rents now, not how much the same renters earn.

## Where the numbers come from

- **Income and rent:** U.S. Census Bureau, American Community Survey 5-year estimates, tables B19001 (household income) and B25063 (gross rent, which includes utilities the tenant pays), for every Cook County census tract, 2005-09 through 2020-24. Public domain.
- **Community areas:** City of Chicago Data Portal.
- **How tracts become neighborhoods:** most census tracts sit inside one community area. For the few that cross a boundary, households are split by where people live, using census block populations from the 2000, 2010 and 2020 censuses.
- **Medians:** rebuilt for each community area from the Census's income and rent brackets, not by averaging tract medians, which would be wrong. As a check, the same method applied to the whole city lands within 0.5% of the Census's own published Chicago medians in every release I tested.
- **Inflation:** every figure is in 2024 dollars, using the Consumer Price Index (CPI-U) annual average.

Limits worth knowing:

- Each release covers five years, and neighboring releases share four of them, so the animation moves smoothly by design. The colors only compare the first and last releases, which share no years.
- Census tract lines changed in 2010 and 2020. The crosswalk handles that, but small jumps right at those years can come partly from the switch.
- In seven small community areas (Edison Park, Forest Glen, Fuller Park, Burnside, Hegewisch, Mount Greenwood and Beverly), fewer than 1,000 renter households answered in some years, so their rent figures are less reliable. The tooltip flags them.
- Income covers all households. Rent covers only renters paying cash rent.

Code:
