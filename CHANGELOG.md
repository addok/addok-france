## 1.3.0 (2026-12-30)

The data must be imported again: some housenumbers are read differently.

### Breaking changes

- Drop Python 3.9 support (end of life since October 2025) (#[25](https://github.com/addok/addok-france/pull/25))

### New features

- `disambiguate_housenumber` tells the housenumber from the name of the street, as in "30 a traversa" or "6 regiment infanterie". Add it first in `SEARCH_RESULT_PROCESSORS_PYPATHS` (#[27](https://github.com/addok/addok-france/pull/27), #[31](https://github.com/addok/addok-france/pull/31))
- Many more types of streets and places are recognized, including Basque, Breton, Catalan, Corsican and Occitan ones (#[23](https://github.com/addok/addok-france/pull/23), #[27](https://github.com/addok/addok-france/pull/27))

### Changes

- "8 bis", "8bis", "8 b" and "0008bis" are always the same housenumber, whatever the name of the street (#[22](https://github.com/addok/addok-france/pull/22), #[26](https://github.com/addok/addok-france/pull/26))
- "12 a" is read as the number 12A, whatever the name of the street (#[27](https://github.com/addok/addok-france/pull/27))
- The number of a building, a flat, a place or a post office box, and the day or the year of a date, are no longer read as the housenumber (#[27](https://github.com/addok/addok-france/pull/27), #[28](https://github.com/addok/addok-france/pull/28))
- The housenumber is no longer lost when the name of the street begins with a number, as in "12 4 vents" (#[31](https://github.com/addok/addok-france/pull/31))
- All the postcodes of a municipality are compared with the search, not only the first one (#[29](https://github.com/addok/addok-france/pull/29))
- "75016 Paris" is the arrondissement, and "75000 Paris" the whole city (#[29](https://github.com/addok/addok-france/pull/29))
- A CEDEX code no longer lowers the score of the right city (#[30](https://github.com/addok/addok-france/pull/30))
- Fix two warnings of recent versions of Python (#[21](https://github.com/addok/addok-france/pull/21))

## 1.2.0 (2025-11-01)

### New features

- An address is found by any name of its municipality, when `city` is a list: this is for the municipalities that have merged (#[18](https://github.com/addok/addok-france/pull/18))
- 22 more types of streets, and more abbreviations (#[19](https://github.com/addok/addok-france/pull/19))

### Changes

- "crs" is read as "cours" (#[16](https://github.com/addok/addok-france/pull/16))
- A postcode followed by a letter is no longer read as a housenumber (#[17](https://github.com/addok/addok-france/pull/17))
- The license is now MIT, instead of WTFPL (#[20](https://github.com/addok/addok-france/pull/20))

## 1.1.3 (2022-10-25)

### Changes

- Simplify the types of streets

## 1.1.2 (2022-10-23)

### Changes

- Fix the warnings of recent versions of Python ([addok#733](https://github.com/addok/addok/issues/733))

## 1.1.1 (2022-10-22)

### Changes

- Remove more forms of "BP", "CS", "TSA", "CIDEX" and "CEDEX" from the searches (#[7](https://github.com/addok/addok-france/pull/7))
- More abbreviations of the types of streets, with and without accents (#[14](https://github.com/addok/addok-france/pull/14))
- Fix an error when nothing is left of a search, such as "BP 18", with recent versions of Python ([addok#679](https://github.com/addok/addok/issues/679))

## 1.1.0 (2017-05-12)

### Changes

- A municipality is also found with its postcode first, as in "59000 Lille" (#[6](https://github.com/addok/addok-france/pull/6))

## 1.0.0 (2017-04-18)

First version, for addok 1.0.
