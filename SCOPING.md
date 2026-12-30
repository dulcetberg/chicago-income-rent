# Chicago neighborhoods: income vs. rent (scoping, 2026-12-29)

Inspired by the mechanics of visquill.com/gallery/gdp-and-co2 (linked scatter + map,
color by direction of change since a baseline, click for a path). Different subject,
geography, data and look; built with our own D3/Leaflet code.

## Question
In each of Chicago's 77 community areas, did household income keep up with rent?

## Data
- ACS 5-year, Census API, Cook County tracts:
  - B19001 household income (16 brackets, top $200k+)
  - B25063 gross rent (cash-rent brackets; top is $2,000+ through 2014, $3,500+ from 2015)
  - B01003 population (dot size); B25003 renter households (context)
- Releases available: 2009 (2005-09) through 2024 (2020-24). 2025 not out yet (404).
- Community areas: Chicago Data Portal igwz-8jzy (77 areas).
- Tracts: TIGER 2000 (for 2009 release), 2010 (2010-2019 releases), 2020 (2020+ releases).

## Method
- Medians rebuilt from brackets summed to community areas (linear interpolation).
  Never average tract medians.
  Check: no community area's median falls in an open top bracket (2009 or 2024).
- Tract nesting: about 95% of tracts sit 95%+ inside one community area. About 44 of the
  2010/2020 tracts are split or partly outside the city. Plan: allocate split tracts by
  census-block population, not area.
- Dollars: adjust everything to 2024 dollars with R-CPI-U-RS (Census guidance for ACS).
- Animation frames: every annual 5-year release 2009-2024 (16 frames, overlapping windows,
  labeled as such). Direction colors compare the non-overlapping endpoints 2005-09 vs 2020-24.
  Little change = both measures within 5%.

## First look (area-weighted, CPI-U, rough)
- (superseded by nb01: 27 Rising, 16 Gaining ground, 13 Falling behind, 11 Rent outran income, 10 Little change)
- Rent far ahead of income: Near South Side (rent +108%, income flat), South Deering,
  Hegewisch, Hyde Park, Morgan Park.
- Biggest income gains: Lower West Side (Pilsen) +64%, West Town +60%, Logan Square +51%,
  Avondale, Humboldt Park, Albany Park.

## Limits to state
- Income is for all households; rent is for renters only. Option: renter income (B25118, coarser brackets).
- A change in median can mean residents were replaced, not that the same people got richer.
- Margins of error are larger in small community areas and in the 2005-09 release.
