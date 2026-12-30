# Did Income Keep Up With Rent?

Median household income and median gross rent for each of Chicago's 77 community areas,
every ACS 5-year release from 2005-09 to 2020-24, in 2024 dollars.

Story and interactive chart: https://bergstromgis.com/work/chicago-income-rent.html

## Sources

| Data | Source | License |
|---|---|---|
| Household income (B19001), gross rent (B25063), population (B01003), tenure (B25003) | U.S. Census Bureau, ACS 5-year, Census API | Public domain |
| Block populations for the tract crosswalk | 2000 and 2010 Census SF1, 2020 Census PL 94-171 | Public domain |
| Tract and block boundaries | Census TIGER/Line | Public domain |
| Community areas | City of Chicago Data Portal (igwz-8jzy) | City of Chicago terms of use |
| CPI-U annual average | BLS via FRED (CPIAUCSL) | Public domain |

## How to run

You need a free Census API key saved in `~/.census_api_key`.

1. `notebooks/01-income-and-rent.ipynb` downloads everything and writes `data/processed/`.
2. `python make_figures.py` makes the static figures.
3. `python site/build_page.py` and `python site/publish_surfaces.py` build the page in the website repo.

## Method notes

- Community-area medians are rebuilt from bracket counts (linear interpolation), not averaged from tract medians.
  Applied to the whole city, the method lands within 0.5% of the Census's published Chicago medians.
- Tracts that cross a community-area line are split by census-block population.
- Colors compare 2005-09 with 2020-24; a change under 5% counts as flat.

## Limits

- Neighboring 5-year releases share four years of data.
- Rising medians can reflect who moved in, not raises for the same households.
- Small community areas have fewer surveyed renters; the page flags them.

MIT license for the code.
