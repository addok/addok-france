# addok-france

An [addok](https://github.com/addok/addok) plugin for the addresses in France: how they are written,
and how they are displayed.

## What it does

- **Finds the address in a longer text**, such as "SARL Dupont, bâtiment B, 12 rue des Lilas".
- **Leaves out what is not in the data**: "BP 12", "CEDEX 19", "3e étage".
- **Reads the housenumber**: "60 bis" and "60b" are the same number, and "8 mai 1945" has none.
- **Writes the label** of the results as on an envelope: "12 Rue des Lilas 93100 Montreuil".

It works well with [addok-fr](https://github.com/addok/addok-fr), which knows the French language:
abbreviations, and words that sound the same.

## Installation

    pip install addok-france

## Configuration

The plugin does nothing by itself: add its steps to the [configuration file](https://addok.readthedocs.io/en/latest/config/) of addok. Here
they are, among the default ones:

```python
QUERY_PROCESSORS_PYPATHS = [
    'addok.helpers.text.check_query_length',
    'addok_france.extract_address',
    'addok_france.clean_query',
    'addok_france.remove_leading_zeros',
]

PROCESSORS_PYPATHS = [
    'addok.helpers.text.tokenize',
    'addok.helpers.text.normalize',
    'addok_france.glue_ordinal',
    'addok_france.fold_ordinal',
    'addok_france.flag_housenumber',
    'addok.helpers.text.synonymize',
]

SEARCH_RESULT_PROCESSORS_PYPATHS = [
    'addok_france.disambiguate_housenumber',
    'addok.helpers.results.match_housenumber',
    'addok_france.make_labels',
    'addok.helpers.results.score_by_importance',
    'addok.helpers.results.score_by_autocomplete_distance',
    'addok.helpers.results.score_by_ngram_distance',
    'addok.helpers.results.score_by_geo_distance',
]
```

With addok-fr, also add `'addok_fr.phonemicize'` at the end of `PROCESSORS_PYPATHS`.

The steps of `PROCESSORS_PYPATHS` change the index: run `addok reset`, and import your data again.

## The steps

### On the text of a search

- `extract_address` keeps the address out of a longer text: "Appartement 3, bâtiment B, 12 rue des
  lilas 75019 Paris" becomes "12 rue des lilas 75019 Paris".
- `clean_query` removes what is not in the data, such as "BP 12", "CEDEX 19" or "3e étage".
- `remove_leading_zeros` reads "0003 rue des lilas" as "3 rue des lilas".

### On the words, of the searches and of the data

- `glue_ordinal` joins a number and its ordinal: "60 bis" becomes "60bis".
- `fold_ordinal` shortens the ordinal, so that "60bis" and "60b" are the same number.
- `flag_housenumber` tells which number is the housenumber: the 12 of "12 rue du 8 mai", and none in
  "rue du 8 mai 1945".

### On the results

- `disambiguate_housenumber` tells the housenumber from the name of the street. It must come first.
    - A letter after the number: "30 a traversa" is the number 30A if the street has one, else the
      number 30 of "A Traversa".
    - A number of the name: "6 regiment infanterie" is "Rue du 6e Régiment d'Infanterie", and not its
      number 6. "6 rue du 6e regiment" is still the number 6.
- `make_labels` writes the labels, and replaces the one of addok. It also compares the search with the
  other names and postcodes of a municipality, when `city` or `postcode` is a list.

## More

- [Changelog](https://github.com/addok/addok-france/blob/main/CHANGELOG.md)
- [Documentation of addok](https://addok.readthedocs.io/en/latest/)
- Ask a question on the [forum](https://forum.geocommuns.fr/c/adresses/addok-le-geocodeur/17), in
  French or in English
- Report a problem in the [issues of addok](https://github.com/addok/addok/issues)

addok-france is released under the MIT License.
