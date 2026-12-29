import json

import pytest

from addok.batch import process_documents
from addok.config import config
from addok.core import search, Result
from addok.ds import get_document
from addok.helpers.text import Token
from addok_france.utils import (clean_query, extract_address, flag_housenumber,
                                fold_ordinal, glue_ordinal, make_labels,
                                remove_leading_zeros)


@pytest.mark.parametrize("input,expected", [
    ("2 allée Jules Guesde 31068 TOULOUSE CEDEX 7",
     "2 allée Jules Guesde 31 TOULOUSE"),
    ("7, avenue Léon-Blum 31507 Toulouse Cedex 5",
     "7, avenue Léon-Blum 31 Toulouse"),
    ("159, avenue Jacques-Douzans 31604 Muret Cedex",
     "159, avenue Jacques-Douzans 31 Muret"),
    ("2 allée Jules Guesde BP 7015 31068 TOULOUSE",
     "2 allée Jules Guesde 31068 TOULOUSE"),
    ("2 allée Jules Guesde B.P. 7015 31068 TOULOUSE",
     "2 allée Jules Guesde 31068 TOULOUSE"),
    ("2 allée Jules Guesde B.P. N 7015 31068 TOULOUSE",
     "2 allée Jules Guesde 31068 TOULOUSE"),
    ("BP 80111 159, avenue Jacques-Douzans 31604 Muret",
     "159, avenue Jacques-Douzans 31604 Muret"),
    ("12, place de l'Hôtel-de-Ville BP 46 02150 Sissonne",
     "12, place de l'Hôtel-de-Ville 02150 Sissonne"),
    ("6, rue Winston-Churchill CS 40055 60321 Compiègne",
     "6, rue Winston-Churchill 60321 Compiègne"),
    ("BP 80111 159, avenue Jacques-Douzans 31604 Muret Cedex",
     "159, avenue Jacques-Douzans 31 Muret"),
    ("BP 20169 Cite administrative - 8e étage Rue Gustave-Delory 59017 Lille",
     "Cite administrative - Rue Gustave-Delory 59017 Lille"),
    ("12e étage Rue Gustave-Delory 59017 Lille",
     "Rue Gustave-Delory 59017 Lille"),
    ("12eme étage Rue Gustave-Delory 59017 Lille",
     "Rue Gustave-Delory 59017 Lille"),
    ("12ème étage Rue Gustave-Delory 59017 Lille",
     "Rue Gustave-Delory 59017 Lille"),
    ("Rue Louis des Etages", "Rue Louis des Etages"),
    ("route express", "route express"),
    ("air s/ l'adour", "air sur l'adour"),
    ("air-s/-l'adour", "air sur l'adour"),
    ("Saint Didier s/s Ecouves", "Saint Didier sous Ecouves"),
    ("La Chapelle-aux-Brocs", "La Chapelle-aux-Brocs"),
    ("Lieu-Dit Les Chênes", "Les Chênes"),
    ("Lieu Dit Les Chênes", "Les Chênes"),
    ("LieuDit Les Chênes", "Les Chênes"),
    ("Lieux-Dits Les Chênes", "Les Chênes"),
    ("Lieu-Dit", "Lieu-Dit"),
    ("rue de la rente du lieu-dit la gachère",
     "rue de la rente du lieu-dit la gachère"),
    ("32bis Rue des Vosges93290",
     "32bis Rue des Vosges 93290"),
    ("20 avenue de Ségur TSA 30719 75334 Paris Cedex 07",
     "20 avenue de Ségur 75 Paris"),
    ("20 avenue de Ségur TSA No30719 75334 Paris Cedex 07",
     "20 avenue de Ségur 75 Paris"),
    ("20 avenue de Ségur TSA N 30719 75334 Paris Cedex 07",
     "20 avenue de Ségur 75 Paris"),
    ("20 rue saint germain CIDEX 304 89110 Poilly-sur-tholon",
     "20 rue saint germain 89110 Poilly-sur-tholon"),
    ("20 rue saint germain CIDEX N°304 89110 Poilly-sur-tholon",
     "20 rue saint germain 89110 Poilly-sur-tholon"),
    ("bp 18", ""),
])
def test_clean_query(input, expected):
    assert clean_query(input) == expected


@pytest.mark.parametrize("input,expected", [
    ('Immeuble Plein-Centre 60, avenue du Centre 78180 Montigny-le-Bretonneux',
     '60, avenue du Centre 78180 Montigny-le-Bretonneux'),
    ('75, rue Boucicaut 92260 Fontenay-aux-Roses',
     '75, rue Boucicaut 92260 Fontenay-aux-Roses'),
    ('rue Boucicaut 92260 Fontenay-aux-Roses',
     'rue Boucicaut 92260 Fontenay-aux-Roses'),
    ("Maison de l'emploi et de la formation 13, rue de la Tuilerie 70400 Héricourt",  # noqa
     "13, rue de la Tuilerie 70400 Héricourt"),
    # ("Parc d'activités Innopole 166, rue Pierre-et-Marie-Curie 31670 Labège",
    #  "166, rue Pierre-et-Marie-Curie 31670 Labège"),
    # ("32, allée Henri-Sellier Maison des solidarités 31400 Toulouse",
    #  "32, allée Henri-Sellier 31400 Toulouse"),
    # ("Centre d'Affaires la Boursidiere - BP 160 - Bâtiment Maine 4ème étage Le Plessis Robinson 92357 France",  # noqa
    #  "Le Plessis Robinson 92357 France"),
    # ("21 Rue Clef 34 Rue Daubenton",
    # "21 Rue Clef"),
    ("Tribunal d'instance de Guebwiller 1, place Saint-Léger 68504 Guebwiller",
     "1, place Saint-Léger 68504 Guebwiller"),
    ("Centre social 3 rue du Laurier 73000 CHAMBERY",
     "3 rue du Laurier 73000 CHAMBERY"),
    ("Maison de la Médiation 72 Chaussée de l'Hôtel de Ville 59650 VILLENEUVE D ASCQ",  # noqa
     "72 Chaussée de l'Hôtel de Ville 59650 VILLENEUVE D ASCQ"),
    ("2, Grande rue 62128 Écoust-Saint-Mein",
     "2, Grande rue 62128 Écoust-Saint-Mein"),
    ("Le Haut de la Rue du Bois 77122 Monthyon",
     "Le Haut de la Rue du Bois 77122 Monthyon"),
    ("Sous la Rue du Temple 62800 Liévin",
     "Sous la Rue du Temple 62800 Liévin"),
    # Two spaces after housenumber.
    ("resid goelands 28  impasse des petrels 76460 Saint-valery-en-caux",
     "28  impasse des petrels 76460 Saint-valery-en-caux"),
    # Two spaces before bis.
    ("resid goelands 28  bis impasse des petrels 76460 Saint-valery-en-caux",
     "28  bis impasse des petrels 76460 Saint-valery-en-caux"),
    # No spaces before bis.
    ("resid goelands 28bis impasse des petrels 76460 Saint-valery-en-caux",
     "28bis impasse des petrels 76460 Saint-valery-en-caux"),
    ("boulevard jean larrieu 44000 mont de marsan",
     "boulevard jean larrieu 44000 mont de marsan"),
    ("PARC D ACTIVITE DE SAUMATY 26 AV ANDRE ROUSSIN 13016 MARSEILLE 16",
     "26 AV ANDRE ROUSSIN 13016 MARSEILLE 16"),
    ("Non matching pattern",
     "Non matching pattern"),
    ("Résidence Les Pins 14 mail des bordelais bordeaux",
     "14 mail des bordelais bordeaux"),
    ("SCI Les Vignes 3 lieu-dit Goujon 33710 Lansac",
     "3 lieu-dit Goujon 33710 Lansac"),
    # The number of the way comes before the one of a building or of a post
    # office box, whose place has a name too.
    ("Bât 3 résidence les Pins 12 rue des Lilas 35400 Saint-Malo",
     "12 rue des Lilas 35400 Saint-Malo"),
    ("SARL Dupont BP 123 ZA du Moulin 12 rue des Lilas 35400 Saint-Malo",
     "12 rue des Lilas 35400 Saint-Malo"),
    ("SARL Dupont BP 123 ZA du Moulin 35400 Saint-Malo",
     "SARL Dupont BP 123 ZA du Moulin 35400 Saint-Malo"),
    ("SARL Dupont CS 1234 ZA du Moulin 8 lotissement les Pins 35400 Saint-Malo",
     "8 lotissement les Pins 35400 Saint-Malo"),
    ("SCI Dupont 8 résidence les Pins 35400 Saint-Malo",
     "8 résidence les Pins 35400 Saint-Malo"),
    ("SARL Dupont 208 stretta di a funtana 20167 Alata",
     "208 stretta di a funtana 20167 Alata"),
    ("SARL Dupont 12 petite rue 35400 Saint-Malo",
     "12 petite rue 35400 Saint-Malo"),
    # A year is not a housenumber.
    ("rue du 8 mai 1945 mont 35400 Saint-Malo",
     "rue du 8 mai 1945 mont 35400 Saint-Malo"),
    ("SARL Dupont 1945 rue des Lilas 35400 Saint-Malo",
     "1945 rue des Lilas 35400 Saint-Malo"),
    ("Résidence du 8 mai 12 rue des Lilas 35400 Saint-Malo",
     "12 rue des Lilas 35400 Saint-Malo"),
])
def test_extract_address(input, expected):
    assert extract_address(input) == expected


@pytest.mark.parametrize("query,expected", [
    ("Escalier 4 porte 12 85 rue reignier 33100 bordeaux",
     "85 rue reignier 33100 bordeaux"),
    ("Bat 2 Residence Les Jardins 85 rue reignier bordeaux",
     "85 rue reignier bordeaux"),
    ("Appt 3 Résidence les Pins 14 allée des Bordelais Bordeaux",
     "14 allée des Bordelais Bordeaux"),
    ("Bât 4 Esc 2 Porte 7 22 avenue Jean Jaurès 69007 Lyon",
     "22 avenue Jean Jaurès 69007 Lyon"),
    ("Bâtiment B 12 rue des Lilas 59000 Lille",
     "12 rue des Lilas 59000 Lille"),
    # The building or the address may be in a place, or both in a way.
    ("Appt 3 résidence les Pins 14 lotissement Bellevue Lille",
     "14 lotissement Bellevue Lille"),
    ("Bât 3 allée des Pins 12 rue des Lilas 59000 Lille",
     "12 rue des Lilas 59000 Lille"),
    ("Bât 3 résidence les Pins 12 porte de Vincennes 75012 Paris",
     "12 porte de Vincennes 75012 Paris"),
    # Other ways of typing it.
    ("Bât. 3 résidence les Pins 14 lotissement Bellevue Lille",
     "14 lotissement Bellevue Lille"),
    ("Appt n°3 villa Bellevue 14 lotissement Bellevue Lille",
     "14 lotissement Bellevue Lille"),
    ("APPT N° 12 VILLA BELLEVUE 14 LOTISSEMENT BELLEVUE LILLE",
     "14 LOTISSEMENT BELLEVUE LILLE"),
    ("Appt 12B résidence les Pins 14 lotissement Bellevue Lille",
     "14 lotissement Bellevue Lille"),
    # The number comes before "étage", not after.
    ("3e étage 85 résidence les Pins 59000 Lille",
     "85 résidence les Pins 59000 Lille"),
    # After the address.
    ("SARL Dupont 12 rue des Lilas bât 3 porte 4 59000 Lille",
     "12 rue des Lilas bât 3 porte 4 59000 Lille"),
    # No other number: keep this one.
    ("Bât 3 résidence les Pins 59000 Lille", "3 résidence les Pins 59000 Lille"),
    ("Immeuble 12 rue des Lilas 59000 Lille", "12 rue des Lilas 59000 Lille"),
    ("Résidence la Porte 12 rue des Lilas Lille", "12 rue des Lilas Lille"),
    ("12 porte de Vincennes 75012 Paris", "12 porte de Vincennes 75012 Paris"),
    ("Escalier 4 59000 Lille", "Escalier 4 59000 Lille"),
])
def test_extract_address_after_the_number_of_a_building(query, expected):
    assert extract_address(query) == expected


@pytest.mark.parametrize("query,expected", [
    # Before a type of way, an adjective is part of the way.
    ("SARL Dupont 12 vieux chemin de Lyon", "12 vieux chemin de Lyon"),
    ("SARL Dupont 12 bis vieille route de Lyon", "12 bis vieille route de Lyon"),
    ("SARL Dupont 12 grand'rue Troyes", "12 grand'rue Troyes"),
    ("Bât 3 résidence les Pins 12 petite rue Haute", "12 petite rue Haute"),
    ("Bât 3 résidence les Pins 12 Grand-Rue Troyes", "12 Grand-Rue Troyes"),
    ("Bât 3 vieux moulin 12 ancien chemin de Lyon", "12 ancien chemin de Lyon"),
    # Before anything else, it is part of a place.
    ("12 vieux moulin", "12 vieux moulin"),
    ("SARL Dupont 12 vieux moulin Dirinon", "12 vieux moulin Dirinon"),
    ("SARL Dupont 12 grande couture Troyes", "12 grande couture Troyes"),
    # The number of a way comes before the one of a place.
    ("Bât 3 vieux moulin 12 rue des Lilas", "12 rue des Lilas"),
    ("Bât 3 grand moulin 12 rue des Lilas", "12 rue des Lilas"),
    ("Bât 3 petite ferme 12 rue des Lilas", "12 rue des Lilas"),
    ("Bât 3 vieux pont 12 rue des Lilas", "12 rue des Lilas"),
    ("12 rue des Lilas 3 vieux moulin", "12 rue des Lilas 3 vieux moulin"),
])
def test_extract_address_with_an_adjective(query, expected):
    assert extract_address(query) == expected


@pytest.mark.parametrize("inputs,expected", [
    (['6', 'bis'], ['6bis']),
    (['6'], ['6']),
    (['6', 'avenue'], ['6', 'avenue']),
    (['60', 'bis', 'avenue'], ['60bis', 'avenue']),
    (['600', 'ter', 'avenue'], ['600ter', 'avenue']),
    (['6', 'quinquies', 'avenue'], ['6quinquies', 'avenue']),
    (['60', 'sexies', 'avenue'], ['60sexies', 'avenue']),
    (['600', 'quater', 'avenue'], ['600quater', 'avenue']),
    (['6', 's', 'avenue'], ['6s', 'avenue']),
    (['60b', 'avenue'], ['60b', 'avenue']),
    (['600', 'b', 'avenue'], ['600b', 'avenue']),
    (['241', 'r', 'de'], ['241', 'r', 'de']),
    (['120', 'r', 'renard'], ['120', 'r', 'renard']),
    (['241', 'r', 'rue'], ['241r', 'rue']),
    (['12', '4', 'vents'], ['12', '4', 'vents']),
    (['places', '1', '2', '3'], ['places', '1', '2', '3']),
    (['4', '6', 'bis', 'avenue'], ['4', '6bis', 'avenue']),
    (['place', 'des', 'terreaux'], ['place', 'des', 'terreaux']),
    (['rue', 'du', 'bis'], ['rue', 'du', 'bis']),
    # Ordinal words are glued whatever follows (lieux-dits, untyped names…).
    (['8', 'bis', 'rampe', 'saint', 'martin'], ['8bis', 'rampe', 'saint', 'martin']),
    (['12', 'bis', 'la', 'croix'], ['12bis', 'la', 'croix']),
    (['1', 'ter', 'lieu', 'dit', 'goujon'], ['1ter', 'lieu', 'dit', 'goujon']),
    (['62', 'bis', 'zone', 'industrielle'], ['62bis', 'zone', 'industrielle']),
    (['4', 'quater', 'hent', 'meur'], ['4quater', 'hent', 'meur']),
    (['12', 'b', 'la', 'croix'], ['12b', 'la', 'croix']),
    (['12', 'B', 'la', 'croix'], ['12B', 'la', 'croix']),
    # So is "a" after the first number.
    (['12', 'a', 'la', 'croix'], ['12a', 'la', 'croix']),
    (['12', 'A', 'traversa'], ['12A', 'traversa']),
    (['rue', 'du', '8', 'mai', '1945', 'a', 'paris'],
     ['rue', 'du', '8', 'mai', '1945', 'a', 'paris']),
    # Other single letters need a street type (or nothing) after them.
    (['12', 'l', 'oree', 'du', 'bois'], ['12', 'l', 'oree', 'du', 'bois']),
    (['120', 'r', 'renard'], ['120', 'r', 'renard']),
])
def test_glue_ordinal(inputs, expected):
    tokens = [Token(input_, position=i) for i, input_ in enumerate(inputs)]
    assert list(glue_ordinal(tokens)) == expected


@pytest.mark.parametrize("inputs,expected", [
    (['6b'], True),
    (['6'], True),
    (['9303'], True),
    (['93031'], False),  # postcode
    (['6', 'avenue'], True),
    (['60b', 'avenue'], True),
    (['600t', 'avenue'], True),
    (['6c', 'avenue'], True),
    (['60s', 'avenue'], True),
    (['600q', 'avenue'], True),
    (['6s', 'avenue'], True),
    (['60b', 'avenue'], True),
    (['600b', 'avenue'], True),
    (['241', 'r', 'de'], True),
    (['241r', 'rue'], True),
    (['place', 'des', 'terreaux'], False),
    (['rue', 'du', 'bis'], False),
    (['9', 'grand', 'rue'], True),
    (['15', 'bld', 'hugo'], True),
    (['22', 'blvd', 'republique'], True),
    (['8', 'ch', 'oliviers'], True),
    (['12', 'chem', 'jean'], True),
    (['5', 'pass', 'montmartre'], True),
    (['3', 'dom', 'foret'], True),
    (['18', 'res', 'mimosas'], True),
    (['25', 'prom', 'anglais'], True),
    (['7', 'ham', 'vallee'], True),
    (['10', 'fbg', 'martin'], True),
    (['14', 'carr', 'etoile'], True),
    (['9', 'trav', 'champs'], True),
    (['20', 'espl', 'gaulle'], True),
    (['15', 'jard', 'plantes'], True),
    (['3', 'jetée', 'port'], True),
    (['3', 'jetee', 'port'], True),
    (['3', 'jtée', 'port'], True),
    (['3', 'jtee', 'port'], True),
    (['7', 'plle', 'parc'], True),
    (['12', 'prvs', 'dame'], True),
    (['18', 'qrt', 'latin'], True),
    (['25', 'rlle', 'chat'], True),
    (['8', 'tsse', 'soleil'], True),
    (['10', 'vlla', 'roses'], True),
    (['4', 'lieu', 'dit', 'goujon'], True),
    (['14', 'mail', 'bordelais'], True),
    (['3', 'venelle', 'moulin'], True),
    (['12', 'hent', 'meur'], True),
    (['62', 'zone', 'industrielle'], True),
    ([], False),  # Case of an empty string after clean query. Should not fail.
])
def test_flag_housenumber(inputs, expected):
    tokens = [Token(input_) for input_ in inputs]
    tokens = list(flag_housenumber(tokens))
    assert tokens == inputs
    if inputs:
        assert (tokens[0].kind == 'housenumber') == expected


@pytest.mark.parametrize("query,expected", [
    ("8 mai 1945 nevers", []),
    ("14 juillet pau", []),
    ("8 rue du 8 mai 1945 nevers", ["8"]),
    ("12 rue 8 mai 1945 nevers", ["12"]),
    ("45 mars gimel", ["45"]),
    ("rue du 8 mai 1945 mont de marsan", []),
    ("12 rue du 8 mai 1945 mont de marsan", ["12"]),
    ("sarl dupont 1945 rue des lilas", ["1945"]),
    ("residence du 8 mai 12 rue des lilas", ["12"]),
])
def test_flag_housenumber_but_not_a_date(query, expected):
    tokens = [Token(word, position=i) for i, word in enumerate(query.split())]
    tokens = flag_housenumber(tokens)
    assert [token for token in tokens if token.kind == "housenumber"] == expected


@pytest.mark.parametrize("street_type,should_match", [
    # Boulevard abbreviations
    ('bld', True),
    ('blvd', True),
    ('bvd', True),
    ('boulevard', True),
    # Chemin abbreviations
    ('ch', True),
    ('chem', True),
    ('chemin', True),
    # Passage
    ('pass', True),
    ('passage', True),
    # Domaine
    ('dom', True),
    ('domaine', True),
    # Residence
    ('res', True),
    ('rés', True),
    ('residence', True),
    # Promenade
    ('prom', True),
    ('promenade', True),
    # Hameau
    ('ham', True),
    ('hameau', True),
    # Faubourg
    ('fbg', True),
    ('faubourg', True),
    # Carrefour
    ('carr', True),
    ('carrefour', True),
    # Traverse
    ('trav', True),
    ('traverse', True),
    # Esplanade
    ('espl', True),
    ('esp', True),
    ('esplanade', True),
    # Jardin
    ('jard', True),
    ('jardin', True),
    # Jetée - all variants
    ('jetée', True),
    ('jetee', True),
    ('jtée', True),
    ('jtee', True),
    # Passerelle
    ('plle', True),
    ('passerelle', True),
    # Parvis
    ('prvs', True),
    ('parvis', True),
    # Quartier
    ('qrt', True),
    ('quartier', True),
    # Ruelle
    ('rlle', True),
    ('ruelle', True),
    # Terrasse
    ('tsse', True),
    ('terrasse', True),
    # Villa
    ('vlla', True),
    ('villa', True),
    # Lieu-dit
    ('lieu', True),
    ('lieudit', True),
    ('lieu-dit', True),
    ('ld', True),
    # Zones
    ('zone', True),
    ('za', True),
    ('zac', True),
    ('zi', True),
    # Other types found in BAN street names
    ('venelle', True),
    ('mail', True),
    ('corniche', True),
    ('rampe', True),
    ('pont', True),
    # Regional types (Breton, Occitan, Catalan)
    ('hent', True),
    ('cami', True),
    ('camin', True),
    ('carrer', True),
    ('carriera', True),
    ('streat', True),
    ('karrika', True),
    # Corsican types
    ('strada', True),
    ('stretta', True),
    ('stritta', True),
    ('carrughju', True),
    ('piazza', True),
    # Words before a type
    ('petite', True),
    ('vieille', True),
    ('haute', True),
    # Places
    ('village', True),
    ('vge', True),
    ('moulin', True),
    ('château', True),
    ('cités', True),
    ('résidences', True),
    # Negative cases - should NOT match
    ('a', False),
    ('u', False),
    ('lieux', False),
    # Often follow the number of a flat, not a housenumber.
    ('escalier', False),
    ('immeuble', False),
    ('chez', False),
    ('xyz', False),
    ('abc', False),
    ('test', False),
])
def test_street_type_patterns(street_type, should_match):
    """Test that street type patterns match expected abbreviations."""
    from addok_france.utils import TYPES_PATTERN
    result = bool(TYPES_PATTERN.match(street_type))
    assert result == should_match, \
        f"Pattern should {'match' if should_match else 'not match'} '{street_type}'"



@pytest.mark.parametrize("input,expected", [
    ('60bis', '60b'),
    ('60BIS', '60b'),
    ('60ter', '60t'),
    ('4terre', '4terre'),
    ('60quater', '60q'),
    ('60 bis', '60 bis'),
    ('bis', 'bis'),
])
def test_fold_ordinal(input, expected):
    assert fold_ordinal(Token(input)) == expected


@pytest.mark.parametrize("input,expected", [
    ('03', '3'),
    ('00009', '9'),
    ('02230', '02230'),  # Do not affect postcodes.
    ('0', '0'),
    ('0003bis', '3bis'),
    ('0003B rue des lilas', '3B rue des lilas'),
    ('0003 bis', '3 bis'),
    ('02230bis', '02230bis'),
])
def test_remove_leading_zeros(input, expected):
    assert remove_leading_zeros(input) == expected


def test_index_housenumbers_use_processors(config):
    doc = {
        'id': 'xxxx',
        '_id': 'yyyy',
        'type': 'street',
        'name': 'rue des Lilas',
        'city': 'Paris',
        'lat': '49.32545',
        'lon': '4.2565',
        'housenumbers': {
            '1 bis': {
                'lat': '48.325451',
                'lon': '2.25651'
            }
        }
    }
    process_documents(json.dumps(doc))
    stored = get_document('d|yyyy')
    assert stored['housenumbers']['1b']['raw'] == '1 bis'


@pytest.mark.parametrize("input,expected", [
    ('rue du 8 mai troyes', False),
    ('8 rue du 8 mai troyes', '8'),
    ('3 rue du 8 mai troyes', '3'),
    ('3 bis rue du 8 mai troyes', '3 bis'),
    ('3 bis r du 8 mai troyes', '3 bis'),
    ('3bis r du 8 mai troyes', '3 bis'),
    ('8 mai troyes', False),
])
def test_match_housenumber(input, expected):
    doc = {
        'id': 'xxxx',
        '_id': 'yyyy',
        'type': 'street',
        'name': 'rue du 8 Mai',
        'city': 'Troyes',
        'lat': '49.32545',
        'lon': '4.2565',
        'housenumbers': {
            '3': {
                'lat': '48.325451',
                'lon': '2.25651'
            },
            '3 bis': {
                'lat': '48.325451',
                'lon': '2.25651'
            },
            '8': {
                'lat': '48.325451',
                'lon': '2.25651'
            },
        }
    }
    process_documents(json.dumps(doc))
    result = search(input)[0]
    assert (result.type == 'housenumber') == bool(expected)
    if expected:
        assert result.housenumber == expected


@pytest.mark.parametrize("name,numbers,typed,expected", [
    # The letter begins the name.
    ("L'Allée", ["47"], "47 l'allée", "47"),
    ("A Traversa", ["30"], "30 a traversa", "30"),
    ("U Carrughju", ["30"], "30 u carrughju", "30"),
    ("Rue Haute", ["12"], "12 r haute", "12"),
    ("L’Allée", ["47"], "47 l allee", "47"),
    ("Rue Grande", ["12"], "12 r grande", "12"),
    (["Rue Grande", "Grand Chemin"], ["12"], "12 r grande", "12"),
    # Not this number of the street, or no number at all.
    ("L'Allée", ["46"], "47 l'allée", None),
    ("L'Allée", [], "47 l'allée", None),
    # The letter is the end of the number.
    ("A Traversa", ["30", "30A"], "30 a traversa", "30A"),
    ("La Croix", ["12", "12A"], "12 a la croix", "12A"),
    ("L'Allée", ["47", "47L"], "47 l'allée", "47L"),
    ("Allée des Lilas", ["47", "47L"], "47 l allée des lilas", "47L"),
    ("Rue Grande", ["12", "12R"], "12 r rue grande", "12R"),
    # The street does not have it, and its name does not begin with the letter.
    ("Allée des Lilas", ["47"], "47 l allée des lilas", None),
    ("L'Allée", ["47"], "47l l'allée", None),
])
@pytest.mark.parametrize("filters", [{}, {"type": "housenumber"}])
def test_letter_after_the_number_may_begin_the_name(
    name, numbers, typed, expected, filters
):
    doc = {
        'id': 'xxxx',
        '_id': 'yyyy',
        'type': 'street',
        'name': name,
        'city': 'Troyes',
        'lat': '49.32545',
        'lon': '4.2565',
    }
    if numbers:
        doc['housenumbers'] = {
            number: {'lat': '48.325451', 'lon': '2.25651'} for number in numbers
        }
    process_documents(json.dumps(doc))
    results = search(typed, **filters)
    if expected:
        assert results[0].housenumber == expected
        assert results[0].type == "housenumber"
    else:
        assert not any(result.housenumber for result in results)


def test_match_housenumber_with_multiple_tokens(monkeypatch):
    # Not with the config fixture: with addok 1.3.2, it fails to restore the
    # setting on pytest 9.
    monkeypatch.setitem(config, 'SYNONYMS', {'18': 'dix huit'})
    doc = {
        'id': 'xxxx',
        '_id': 'yyyy',
        'type': 'street',
        'name': 'rue du 8 Mai',
        'city': 'Troyes',
        'lat': '49.32545',
        'lon': '4.2565',
        'housenumbers': {
            '8': {
                'lat': '48.8',
                'lon': '2.25651'
            },
            '10': {
                'lat': '48.10',
                'lon': '2.25651'
            },
            '18': {
                'lat': '48.18',
                'lon': '2.25651'
            },
        }
    }
    process_documents(json.dumps(doc))
    result = search('8 rue du 8 mai')[0]
    assert result.housenumber == '8'
    assert result.lat == '48.8'
    result = search('10 rue du 8 mai')[0]
    assert result.housenumber == '10'
    assert result.lat == '48.10'
    result = search('18 rue du 8 mai')[0]
    assert result.housenumber == '18'
    assert result.lat == '48.18'


def test_make_labels(config):
    doc = {
        'id': 'xxxx',
        '_id': 'yyyy',
        'type': 'street',
        'name': 'rue des Lilas',
        'city': 'Paris',
        'postcode': '75010',
        'lat': '49.32545',
        'lon': '4.2565',
        'housenumbers': {
            '1 bis': {
                'lat': '48.325451',
                'lon': '2.25651'
            }
        }
    }
    process_documents(json.dumps(doc))
    result = Result(get_document('d|yyyy'))
    result.housenumber = '1 bis'  # Simulate match_housenumber
    make_labels(None, result)
    assert result.labels == [
        '1 bis rue des Lilas 75010 Paris',
        'rue des Lilas 75010 Paris',
        '1 bis rue des Lilas 75010',
        'rue des Lilas 75010',
        '1 bis rue des Lilas Paris',
        'rue des Lilas Paris',
        '1 bis rue des Lilas',
        'rue des Lilas'
    ]


@pytest.mark.parametrize("typed", ["3b", "3 b", "3bis", "3 bis", "3 BIS"])
@pytest.mark.parametrize("stored", ["3b", "3B", "3bis", "3 bis"])
@pytest.mark.parametrize("autocomplete", [True, False])
def test_spelling_of_the_ordinal_does_not_lower_the_score(
    typed, stored, autocomplete
):
    doc = {
        "id": "xxxx",
        "_id": "yyyy",
        "type": "street",
        "name": "rue des Lilas",
        "city": "Paris",
        "postcode": "75010",
        "lat": "49.32545",
        "lon": "4.2565",
        "housenumbers": {stored: {"lat": "48.325451", "lon": "2.25651"}},
    }
    process_documents(json.dumps(doc))
    address = "rue des Lilas 75010 Paris"
    result = search(f"{typed} {address}", autocomplete=autocomplete)[0]
    assert str(result) == f"{stored} {address}"
    assert result.str_distance >= config.MATCH_THRESHOLD


def test_make_labels_merged_cities(config):
    """Test labels generation for addresses in merged municipalities."""
    doc = {
        "_id": "53543a313139353538390000",
        "id": "53543a313139353538390000",
        "type": "street",
        "postcode": "49120",
        "lat": "47.1469",
        "lon": "-0.75745",
        "name": "RUE PIERRE LEPOUREAU",
        "city": [
            "ST GEORGES DES GARDES (CHEMILLE EN ANJOU)",
            "ST GEORGES DES GARDES",
            "CHEMILLE EN ANJOU",
        ],
        "housenumbers": {
            "2 BIS": {
                "lat": "47.1504",
                "lon": "-0.757414"
            }
        }
    }

    process_documents(json.dumps(doc))
    result = Result(get_document('d|53543a313139353538390000'))
    result.housenumber = '2 bis'
    make_labels(None, result)

    # Should generate labels for each city variant
    # Labels are generated in priority order (via insert(0))
    assert '2 bis RUE PIERRE LEPOUREAU 49120 ST GEORGES DES GARDES (CHEMILLE EN ANJOU)' in result.labels
    assert 'RUE PIERRE LEPOUREAU 49120 ST GEORGES DES GARDES (CHEMILLE EN ANJOU)' in result.labels
    assert '2 bis RUE PIERRE LEPOUREAU 49120 ST GEORGES DES GARDES' in result.labels
    assert 'RUE PIERRE LEPOUREAU 49120 ST GEORGES DES GARDES' in result.labels
    assert '2 bis RUE PIERRE LEPOUREAU 49120 CHEMILLE EN ANJOU' in result.labels
    assert 'RUE PIERRE LEPOUREAU 49120 CHEMILLE EN ANJOU' in result.labels
    # Verify all 3 city variants are present
    assert any('ST GEORGES DES GARDES (CHEMILLE EN ANJOU)' in label for label in result.labels)
    assert any('ST GEORGES DES GARDES' in label and 'CHEMILLE EN ANJOU' not in label for label in result.labels)
    assert any('CHEMILLE EN ANJOU' in label and 'ST GEORGES DES GARDES' not in label for label in result.labels)


def test_make_labels_empty_city_list(config):
    """Test that empty city list generates base labels without city."""
    doc = {
        "_id": "53543a313139353538390001",
        "id": "53543a313139353538390001",
        "type": "street",
        "postcode": "75010",
        "lat": "48.8566",
        "lon": "2.3522",
        "name": "RUE DE TEST",
        "city": [],  # Empty list should be treated as None
    }

    process_documents(json.dumps(doc))
    result = Result(get_document('d|53543a313139353538390001'))
    make_labels(None, result)

    # Should generate base labels without city
    assert 'RUE DE TEST 75010' in result.labels or 'RUE DE TEST' in result.labels
    # Should not be empty
    assert len(result.labels) > 0


def test_make_labels_city_none(config):
    """Test that None city value generates base labels."""
    doc = {
        "_id": "53543a313139353538390002",
        "id": "53543a313139353538390002",
        "type": "street",
        "postcode": "75011",
        "lat": "48.8566",
        "lon": "2.3522",
        "name": "AVENUE EXEMPLE",
        "city": None,
    }

    process_documents(json.dumps(doc))
    result = Result(get_document('d|53543a313139353538390002'))
    make_labels(None, result)

    # Should generate base labels without city
    assert any('AVENUE EXEMPLE' in label for label in result.labels)
    assert len(result.labels) > 0


def test_make_labels_single_city_string(config):
    """Test that single city as string still works (backward compatibility)."""
    doc = {
        "_id": "53543a313139353538390003",
        "id": "53543a313139353538390003",
        "type": "street",
        "postcode": "69001",
        "lat": "45.7640",
        "lon": "4.8357",
        "name": "RUE DE LYON",
        "city": "LYON",
    }

    process_documents(json.dumps(doc))
    result = Result(get_document('d|53543a313139353538390003'))
    make_labels(None, result)

    # Should generate labels with city
    assert any('LYON' in label for label in result.labels)
    assert any('RUE DE LYON' in label for label in result.labels)
    assert len(result.labels) > 0


def test_make_municipality_labels(config):
    doc = {
        'id': 'xxxx',
        '_id': 'yyyy',
        'type': 'municipality',
        'name': 'Lille',
        'city': 'Lille',
        'postcode': '59000',
        'lat': '49.32545',
        'lon': '4.2565',
    }
    process_documents(json.dumps(doc))
    result = Result(get_document('d|yyyy'))
    make_labels(None, result)
    assert result.labels == [
        'Lille',
        '59000 Lille',
        'Lille 59000',
    ]


def test_make_labels_with_several_postcodes(config):
    doc = {
        "id": "xxxx",
        "_id": "yyyy",
        "type": "municipality",
        "name": "Bordeaux",
        "city": "Bordeaux",
        "postcode": ["33000", "33800"],
        "lat": "44.851895",
        "lon": "-0.587877",
    }
    process_documents(json.dumps(doc))
    result = Result(get_document("d|yyyy"))
    make_labels(None, result)
    assert result.labels[0] == "Bordeaux"
    assert "33000 Bordeaux" in result.labels
    assert "Bordeaux 33000" in result.labels
    assert "33800 Bordeaux" in result.labels
    assert "Bordeaux 33800" in result.labels


def test_make_labels_with_several_postcodes_and_cities(config):
    doc = {
        "id": "xxxx",
        "_id": "yyyy",
        "type": "street",
        "name": "rue des Lilas",
        "city": ["Bordeaux", "Caudéran"],
        "postcode": ["33000", "33200"],
        "lat": "44.851895",
        "lon": "-0.587877",
    }
    process_documents(json.dumps(doc))
    result = Result(get_document("d|yyyy"))
    make_labels(None, result)
    assert result.labels[0] == "rue des Lilas 33000 Bordeaux"
    assert "rue des Lilas 33200 Bordeaux" in result.labels
    assert "rue des Lilas 33000 Caudéran" in result.labels
    assert "rue des Lilas 33200 Caudéran" in result.labels


def test_make_labels_with_empty_postcode_list(config):
    doc = {
        "id": "xxxx",
        "_id": "yyyy",
        "type": "municipality",
        "name": "Bordeaux",
        "city": "Bordeaux",
        "postcode": [],
        "lat": "44.851895",
        "lon": "-0.587877",
    }
    process_documents(json.dumps(doc))
    result = Result(get_document("d|yyyy"))
    make_labels(None, result)
    assert result.labels == ["Bordeaux"]


def test_make_labels_with_a_number_as_postcode(config):
    doc = {
        "id": "xxxx",
        "_id": "yyyy",
        "type": "municipality",
        "name": "Bordeaux",
        "city": "Bordeaux",
        "postcode": 33000,
        "lat": "44.851895",
        "lon": "-0.587877",
    }
    process_documents(json.dumps(doc))
    result = Result(get_document("d|yyyy"))
    make_labels(None, result)
    assert "33000 Bordeaux" in result.labels


@pytest.mark.parametrize("autocomplete", [True, False])
def test_any_postcode_of_a_municipality_gives_the_same_score(autocomplete):
    doc = {
        "id": "xxxx",
        "_id": "yyyy",
        "type": "municipality",
        "name": "Bordeaux",
        "city": "Bordeaux",
        "postcode": ["33000", "33200", "33800"],
        "lat": "44.851895",
        "lon": "-0.587877",
        "importance": 0.6,
    }
    process_documents(json.dumps(doc))
    first = search("33000 Bordeaux", autocomplete=autocomplete)[0]
    for query in ("33800 Bordeaux", "Bordeaux 33200"):
        result = search(query, autocomplete=autocomplete)[0]
        assert result.score == first.score
        # The response does not depend on the postcode typed.
        assert str(result) == "Bordeaux"
        assert result.postcode == "33000"


@pytest.mark.parametrize("autocomplete", [True, False])
@pytest.mark.parametrize(
    "query, expected",
    [
        ("75016 Paris", "Paris 16e Arrondissement"),
        ("Paris 75016", "Paris 16e Arrondissement"),
        ("75116 Paris", "Paris 16e Arrondissement"),
        ("75001 Paris", "Paris 1er Arrondissement"),
        ("Paris 16e Arrondissement", "Paris 16e Arrondissement"),
        ("75016 Paris 16e Arrondissement", "Paris 16e Arrondissement"),
        ("Paris", "Paris"),
        ("75000 Paris", "Paris"),
    ],
)
def test_postcode_of_an_arrondissement(query, expected, autocomplete):
    for id_, name, postcodes, importance in (
        ("75056", "Paris", ["75001", "75016", "75116"], 0.67),
        ("75101", "Paris 1er Arrondissement", ["75001"], 0.45),
        ("75116", "Paris 16e Arrondissement", ["75016", "75116"], 0.54),
    ):
        doc = {
            "id": id_,
            "_id": id_,
            "type": "municipality",
            "name": name,
            "city": name,
            "postcode": postcodes,
            "lat": "48.859",
            "lon": "2.347",
            "importance": importance,
        }
        process_documents(json.dumps(doc))
    result = search(query, autocomplete=autocomplete)[0]
    assert str(result) == expected
    assert result.str_distance >= config.MATCH_THRESHOLD


@pytest.fixture
def grenoble():
    for doc in (
        {"id": "38185", "type": "municipality", "name": "Grenoble", "importance": 0.6},
        {"id": "38185_1", "type": "street", "name": "Place de Verdun"},
    ):
        doc = {"city": "Grenoble", "postcode": "38000", "importance": 0.4, **doc}
        process_documents(json.dumps({"_id": doc["id"], "lat": 45.18, "lon": 5.73, **doc}))
    process_documents(json.dumps({
        "id": "31555_1", "_id": "31555_1", "type": "street", "name": "Rue de Grenoble",
        "city": "Toulouse", "postcode": "31500", "importance": 0.6,
        "lat": 43.6, "lon": 1.47,
        "housenumbers": {"38": {"id": "31555_1_38", "lat": 43.6, "lon": 1.47}},
    }))


@pytest.mark.parametrize("autocomplete", [True, False])
@pytest.mark.parametrize("query, expected", [
    ("38021 Grenoble Cedex 1", "Grenoble"),
    ("38021 GRENOBLE CEDEX", "Grenoble"),
    ("38021 Grenoble Cédex 1", "Grenoble"),
    ("38000 Grenoble Cedex", "Grenoble"),
    ("Grenoble Cedex 1", "Grenoble"),
    ("Place de Verdun 38021 Grenoble Cedex 1", "Place de Verdun 38000 Grenoble"),
])
def test_cedex_does_not_lower_the_score(grenoble, query, expected, autocomplete):
    result = search(query, autocomplete=autocomplete)[0]
    # What is displayed does not depend on what is typed.
    assert str(result) == expected
    assert result.postcode == "38000"
    assert result.str_distance >= config.MATCH_THRESHOLD


def test_cedex_code_of_another_department_lowers_the_score(grenoble):
    result = search("69021 Grenoble Cedex 1")[0]
    assert result.str_distance < config.MATCH_THRESHOLD


@pytest.mark.parametrize("autocomplete", [True, False])
@pytest.mark.parametrize("name, typed, expected", [
    # The number of the name.
    ("Rue du 6e Régiment d'Infanterie", "6 regiment infanterie", None),
    ("Rue du 6e Régiment d'Infanterie", "6 regiment infanterie troyes", None),
    ("Rue de la 1ère Armée", "1 armee", None),
    ("Rue des 4 Vents", "4 vents", None),
    ("4 Vents", "4 vents", None),
    (["Rue Haute", "Rue des 4 Vents"], "4 vents", None),
    # The housenumber.
    ("Rue des 4 Vents", "4 rue des 4 vents", "4"),
    ("Rue des 4 Vents", "4 4 vents", "4"),
    ("Rue des 4 Vents", "6 4 vents", "6"),
    ("Rue du 6e Régiment d'Infanterie", "6 6e regiment infanterie", "6"),
    ("Rue des 2 Rues", "2 rue des 2 rues", "2"),
    ("Rue des 4 Vents", "4 rue des vents", "4"),
    ("Rue des Vents", "4 vents", "4"),
    ("Les Vents 4", "4 les vents", "4"),
])
def test_number_of_the_name_is_not_a_housenumber(name, typed, expected, autocomplete):
    process_documents(json.dumps({
        "id": "xxxx",
        "_id": "yyyy",
        "type": "street",
        "name": name,
        "city": "Troyes",
        "lat": "49.32545",
        "lon": "4.2565",
        "housenumbers": {
            number: {"lat": "48.325451", "lon": "2.25651"}
            for number in ("1", "2", "4", "6")
        },
    }))
    result = search(typed, autocomplete=autocomplete)[0]
    assert result.housenumber == expected
    assert result.type == ("housenumber" if expected else "street")


def test_number_of_the_name_when_only_housenumbers_are_wanted():
    process_documents(json.dumps({
        "id": "xxxx",
        "_id": "yyyy",
        "type": "street",
        "name": "Rue des 4 Vents",
        "city": "Troyes",
        "lat": "49.32545",
        "lon": "4.2565",
        "housenumbers": {"4": {"lat": "48.325451", "lon": "2.25651"}},
    }))
    assert search("4 vents", type="housenumber")[0].housenumber == "4"
