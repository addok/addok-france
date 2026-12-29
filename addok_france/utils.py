import re
from itertools import product

from addok.helpers.index import preprocess
from addok.helpers.text import ascii

# Types of ways. They come before the types of places when an address has both, see
# extract_address.
WAYS = [
    "all([ée]es?)?",
    "av(enue)?",
    "b(oulevar|l?v?)?d",
    "b(ou)?cle",
    "ber(ges?)?",
    "calade",
    "cami(n)?",
    "carraire",
    "carrer",
    "carr[èe]re",
    "carri[èe]re",
    "cav[ée]e",
    "charri[èe]re",
    "chasse",
    "cheminement",
    "contour",
    "corniche",
    "c(ou)?rs?",
    "c[ôo]te",
    "carr?(efour)?",
    "chauss[ée]e",
    "che?(m(in)?)?",
    "descente",
    "desserte",
    "devi(ation)?",
    "dig(ue)?",
    "draille",
    "embr(anchement)?",
    "espl?(anade)?",
    "f(aubour|b|bour)?g",
    "giratoire",
    "gr(e|es|s)?",
    "hent",
    "imp(asse)?",
    "j[ée]?t[ée]e",
    "lev[ée]e",
    "mail",
    "mont[ée]e",
    "p(arvis|rvs?|vr)?",
    "p(asserel|l)?le",
    "pav[ée]",
    "piste",
    "p(lace)?tte",
    "placis",
    "plan",
    "p(or)?te",
    "pas(se)?",
    "pass(age)?",
    "pl(ace)?",
    "porte",
    "pro?m(enade)?",
    "qu?(ai)?",
    "qu[ée]reux",
    "rampe",
    "rang[ée]e",
    "rempart",
    "ronde",
    "r(ou)?te",
    "r(uel|l)?le",
    "r(ue)?",
    "rd?pt",
    "rocade",
    "rond[- ]point",
    "ruette",
    "sent(e|ier)",
    "servitude",
    "squ?(are)?",
    "t(erra)?sse",
    "trav(erse)?",
    "travers[ée]e",
    "tunn?(el)?",
    "venelle",
    "via",
    "viad(uc)?",
    "vie",
    "voie",
    # Basque
    "karrika",
    # Breton
    "straed",
    "streat",
    # Catalan and Occitan
    "carrera",
    "carriera",
    "carriero",
    "pla[çc]a",
    # Corsican
    "caminu",
    "carrughju",
    "chjassu",
    "corsu",
    "piazza",
    "strada",
    "str[ei]tta",
    "strittonu",
    "traversa",
    "viale",
]
# Types of places, which may have housenumbers of their own.
PLACES = [
    "aer(odrome)?",
    "bois",
    "carr[ée]",
    "c(en)?tre",
    "ch(am)?p",
    "ch[âa]teau",
    "cit[ée]s?",
    "clos",
    "coron",
    "coteau",
    "dom(aine)?",
    "enclos",
    "espace",
    "eta?ng",
    "éta?ng",
    "ferme",
    "ham(eau)?",
    "jard(in)?",
    "ld",
    "lieu([- ]?dit)?",
    "lieudit",
    "l[ôo]t(issement)?",
    "mas",
    "mont",
    "moulin",
    "parc",
    "plaine",
    "plateau",
    "pont",
    "pr[ée]",
    "q(uart(ier)?|ua|rt(ier)?)",
    "r[ée]s(idences?)?",
    "taillis",
    "vall[ée]e",
    "vallon",
    "v(illa)?ge",
    "v(il|l)?la",
    "z(one|a|ac|i)",
    "[îi]lot",
    # Corsican
    "casale",
    "paisolu",
]
# Words that often begin a name, before its type or not: "Vieux Chemin", "Grand'Rue",
# "Vieux Moulin".
ADJECTIVES = [
    "anc(ien(ne)?)?",
    "bas(se)?",
    "gr(ande?)?",
    "haute?",
    "nouvelle",
    "petite?",
    "vieille",
    "vieux",
]
WAYS_REGEX = rf"(({'|'.join(ADJECTIVES)})[ '’-])?({'|'.join(WAYS)})"
PLACES_REGEX = "|".join(PLACES + ADJECTIVES)
TYPES_REGEX = "|".join(WAYS + PLACES + ADJECTIVES)
ORDINAL_REGEX = "bis|ter|quater|quinquies|sexies|[a-z]"

FOLD = {
    "bis": "b",
    "ter": "t",
    "quater": "q",
    "quinquies": "c",
    "sexies": "s",
}

# Words followed by a number that is not a housenumber ("BP 12 ZA du Moulin").
BOXES = ["bp", r"b\.p\.", "cs", "tsa", "cidex"]

# Words followed by the number of a part of a building ("Escalier 4 porte 12"). Not
# "étage", which comes after its number ("3e étage 12 rue des Lilas").
BUILDINGS = [
    "app?t",
    "appartement",
    "b[âa]t(iment)?",
    "bloc",
    "bt",
    "entr[ée]e",
    "esc(alier)?",
    "hall",
    "imm(euble)?",
    "lgt",
    "log(ement)?",
    "p(or)?te",
]

# Four digits after a month are a year: "rue du 8 mai 1945 Mont-de-Marsan".
MONTHS = [
    "janvier",
    "f[ée]vrier",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "ao[ûu]t",
    "septembre",
    "octobre",
    "novembre",
    "d[ée]cembre",
]
MONTHS_PATTERN = re.compile("|".join(MONTHS), flags=re.IGNORECASE)
DAYS_PATTERN = re.compile(r"[1-9]|[12]\d|3[01]")


def not_after(words):
    return "".join(rf"(?<!\b{word} )" for word in words)


def address_pattern(types, before=""):
    number = rf"\b(\d{{1,3}}|{not_after(MONTHS)}\d{{4}})"
    return re.compile(
        rf"{before}{number}( *({ORDINAL_REGEX}))?,? +({types}) .*",
        flags=re.IGNORECASE,
    )


# Try to match address pattern when the search string contains extra info (for
# example "22 rue des Fleurs 59350 Lille" will be extracted from
# "XYZ Ets bâtiment B 22 rue des Fleurs 59350 Lille Cedex 23").
WAY_ADDRESS_PATTERN = address_pattern(WAYS_REGEX)
PLACE_ADDRESS_PATTERN = address_pattern(PLACES_REGEX, before=not_after(BOXES))

# Match "Bât 3", "appt n° 12b", etc.
BUILDING_NUMBER_PATTERN = re.compile(
    rf"\b({'|'.join(BUILDINGS)})\.? *(n[°o]\.? *)?\d{{1,4}}[a-z]?\b",
    flags=re.IGNORECASE,
)

# Match "bis", "ter", "b", etc.
ORDINAL_PATTERN = re.compile(r"\b(" + ORDINAL_REGEX + r")\b", flags=re.IGNORECASE)

# Match "rue", "boulevard", "bd", etc.
TYPES_PATTERN = re.compile(r"\b(" + TYPES_REGEX + r")\b", flags=re.IGNORECASE)


# Match number + ordinal, once glued by glue_ordinal (or typed like this in the
# search string, for example "6bis", "234ter").
FOLD_PATTERN = re.compile(r"^(\d{1,4})(" + ORDINAL_REGEX + ")$", flags=re.IGNORECASE)


# Match number with leading zeros, maybe glued to its ordinal (for example "0003",
# "0003bis"). Limit digits from 1 to 3 in order to avoid processing postcodes.
LEADING_ZEROS_PATTERN = re.compile(
    r"\b0+(\d{1,3}(" + ORDINAL_REGEX + r")?)\b", flags=re.IGNORECASE
)


# Match number once cleaned by glue_ordinal and fold_ordinal (for example
# "6b", "234t"…)
NUMBER_PATTERN = re.compile(r"\b\d{1,4}[a-z]?\b", flags=re.IGNORECASE)

# Match number + single letter typed apart (for example "30 a").
NUMBER_AND_LETTER_PATTERN = re.compile(r"(\d{1,4}) ([a-z])", flags=re.IGNORECASE)

CLEAN_PATTERNS = (
    (r"([\d]{5})", r" \1 "),
    (r"(^| )(b\.?p\.?|cs|tsa|cidex) *(n(o|°|) *|)[\d]+ *", r"\1"),
    (r"([\d]{2})[\d]{3}(.*)c(e|é)dex ?[\d]*", r"\1\2"),
    (r"c(e|é)dex ?[\d]*", ""),
    (r"\d{,2}(e|[eè]me) ([eé]tage)", ""),
    (" {2,}", " "),
    ("[ -]s/[ -]", " sur "),
    ("[ -]s/s[ -]", " sous "),
    ("^lieux?[ -]?dits?\\b(?=.)", ""),
)
CLEAN_COMPILED = list(
    (re.compile(pattern, flags=re.IGNORECASE), replacement)
    for pattern, replacement in CLEAN_PATTERNS
)


def clean_query(q):
    for pattern, repl in CLEAN_COMPILED:
        q = pattern.sub(repl, q)
    q = q.strip()
    return q


def extract_address(q):
    # The number of a building counts only when there is no other one: in "Appt 3
    # allée des Pins 12 rue des Lilas", hide it to find the 12.
    hidden = BUILDING_NUMBER_PATTERN.sub(lambda m: "_" * len(m.group()), q)
    for text in (hidden, q):
        # The number of a way comes first: in "3 résidence les Pins 12 rue des
        # Lilas", 3 is the building.
        m = WAY_ADDRESS_PATTERN.search(text) or PLACE_ADDRESS_PATTERN.search(text)
        if m:
            return q[m.start() : m.end()]
    return q


def neighborhood(iterable, first=None, last=None):
    """
    Yield the (previous, current, next) items given an iterable.

    You can specify a `first` and/or `last` item for bounds.
    """
    iterator = iter(iterable)
    previous = first
    try:
        current = next(iterator)  # Throws StopIteration if empty.
    except StopIteration:
        pass
    else:
        for next_ in iterator:
            yield (previous, current, next_)
            previous = current
            current = next_
        yield (previous, current, last)


def glue_ordinal(tokens):
    previous = None
    for _, token, next_ in neighborhood(tokens):
        if next_ and token.isdigit() and len(token)<5:
            if previous is not None:
                # Two numbers in a row: "12 4 vents".
                yield previous
            previous = token
            continue
        if previous is not None:
            # Ordinal words ("bis", "ter"…) are glued whatever follows, as
            # the street name may have no type ("12 bis la croix").
            # Single letters are ambiguous ("241 r de" means "rue"), so
            # they must be followed by a type or nothing. Except "b", which
            # is a common way to write "bis" and hardly ever begins a name,
            # and "a", the most common letter, after the first number only:
            # elsewhere it may mean "à" ("rue du 8 mai 1945 à Paris").
            if ORDINAL_PATTERN.match(token) and (
                len(token) > 1
                or token.lower() == "b"
                or (token.lower() == "a" and previous.is_first)
                or not next_
                or TYPES_PATTERN.match(next_)
            ):
                raw = "{} {}".format(previous, token)
                # Space removed to maximize chances to get a hit.
                token = previous.update(raw.replace(" ", ""), raw=raw)
            else:
                # False positive.
                yield previous
            previous = None
        yield token


def is_in_date(previous, token, next_):
    """Is this number the day or the year of a date ("8 mai 1945")?"""
    if next_ and MONTHS_PATTERN.fullmatch(next_):
        return DAYS_PATTERN.fullmatch(token)
    if previous and MONTHS_PATTERN.fullmatch(previous):
        return len(token) == 4
    return False


def flag_housenumber(tokens):
    # Only keep first match (avoid noise in the middle of the search query).
    found = False
    for previous, token, next_ in neighborhood(tokens):
        if (
            (token.is_first or (next_ and TYPES_PATTERN.match(next_)))
            and NUMBER_PATTERN.match(token)
            and not is_in_date(previous, token, next_)
            and not found
        ):
            token.kind = "housenumber"
            found = True
        yield token


def fold_ordinal(s):
    """3bis => 3b."""
    if s[0].isdigit() and not s.isdigit():
        try:
            number, ordinal = FOLD_PATTERN.findall(s)[0]
        except (IndexError, ValueError):
            pass
        else:
            s = s.update("{}{}".format(number, FOLD.get(ordinal.lower(), ordinal)))
    return s


def remove_leading_zeros(s):
    """0003 => 3, 0003bis => 3bis."""
    return LEADING_ZEROS_PATTERN.sub(r"\g<1>", s)


def is_number_of_name(query, number, names):
    """
    Is this number the one of the name, in "6 regiment infanterie" for "Rue du 6e
    Régiment d'Infanterie"? The same word must follow it, maybe not typed in full.
    Typed twice, the first one is the housenumber: "6 6e regiment infanterie".
    """
    number = rf"\b{re.escape(number.raw)}(?:er|ere|re|nd|nde|e|eme|ieme)?\b[ -]*"
    typed = re.findall(number + "([a-z]*)", ascii(query), re.IGNORECASE)
    if len(typed) != 1 or not typed[0]:
        return False
    return any(re.search(number + typed[0], ascii(n), re.IGNORECASE) for n in names)


def disambiguate_housenumber(helper, result):
    """
    Tell the housenumber from the name of the street, now that this name is known.

    In "6 regiment infanterie", 6 belongs to "Rue du 6e Régiment d'Infanterie": do not
    match the number 6 of this street, unless only housenumbers are wanted.

    Match the number 30 when "30 a traversa" is typed and the street is "A
    Traversa": the letter begins the name, it is not the end of the number. But if
    the street has a number 30A, it is the one wanted.

    "r" also stands for "rue": "12 r grande" is the number 12 of "Rue Grande".

    It must run before addok.helpers.results.match_housenumber, which matches the
    number, and removes the results without it when only housenumbers are wanted.
    """
    if not helper.check_housenumber or len(helper.housenumbers) != 1:
        return
    typed = helper.housenumbers[0]
    names = result._rawattr("name")
    if typed in result.housenumbers:
        if not helper.only_housenumber and is_number_of_name(helper.query, typed, names):
            del result.housenumbers[typed]
        return
    match = NUMBER_AND_LETTER_PATTERN.fullmatch(typed.raw)
    if not match:
        return
    number, letter = match.groups()
    beginning = "r(ue)?" if letter.lower() == "r" else letter
    if not any(re.match(rf"{beginning}\b", ascii(name), re.IGNORECASE) for name in names):
        return
    # Same processing as in addok.helpers.index.prepare_housenumbers.
    number = "".join(preprocess(number))
    if number in result.housenumbers:
        data = result.housenumbers[number]
        result.housenumber = data.pop("raw")
        result.type = "housenumber"
        result.update(data)


# A postcode like 75016 ends with the number of an arrondissement. In the BAN, an
# arrondissement is a municipality, and the whole city has the postcodes of all of
# them. "75016 Paris" is the arrondissement; the whole city is "Paris", or
# "75000 Paris", a postcode that no address uses.
ARRONDISSEMENT_POSTCODE_PATTERN = re.compile(r"(\d\d)0(0[1-9]|1\d|20)")
ARRONDISSEMENT_NAME_PATTERN = re.compile(r"(.+) \d+(er|e) Arrondissement")


# What was typed for the code and the word in "38021 Grenoble Cedex 1".
CEDEX_PATTERN = re.compile(r"(?:(\d{5})\b.*)?\b(c[eé]dex(?: ?\d+)?)", re.IGNORECASE)


def make_labels(helper, result):
    """
    Generate search labels for a result.

    For addresses in merged municipalities (communes nouvelles), the city field
    can be a list containing all valid city names (historical and new).
    This allows addresses to be found using any of their valid city names.
    In the same way, a municipality can have several postcodes. The first value of
    a list is the one displayed.

    Labels are generated in priority order using insert(0), where the last-added
    label appears first. This ordering is important for result scoring in addok.
    """
    if result.labels:
        return
    housenumber = getattr(result, "housenumber", None)
    housenumbers = [housenumber] if housenumber else []
    # "3 bis" in the query matches "3b" in the data: it is the same number, so
    # its spelling must not lower the score. Also add the number as typed (there
    # is none in reverse).
    if housenumber and getattr(helper, "housenumbers", None):
        typed = helper.housenumbers[0].raw
        if typed != housenumber:
            housenumbers.insert(0, typed)

    def add(labels, label):
        """
        Add a label to the list, with insert(0) for priority ordering.
        If housenumber is present, also adds the housenumber variants. The one
        written as in the data comes first, as the first label is displayed.
        """
        labels.insert(0, label)
        for number in housenumbers:
            labels.insert(0, "{} {}".format(number, label))

    # Support both single city (string) and merged municipalities (list)
    raw_city = result._rawattr("city")
    # Normalize to list: if list, use as-is; if empty list, treat as [None]; if scalar, wrap in list
    if isinstance(raw_city, list):
        cities = raw_city if raw_city else [None]
    else:
        cities = [raw_city]

    postcodes = result._rawattr("postcode") or [None]
    if result.type == "municipality" and postcodes[0]:
        match = ARRONDISSEMENT_POSTCODE_PATTERN.fullmatch(str(postcodes[0]))
        if match and not ARRONDISSEMENT_NAME_PATTERN.fullmatch(result.name):
            postcodes = ["{}000".format(match[1])]
    names = result._rawattr("name")
    if not isinstance(names, (list, tuple)):
        names = [names]

    # There is no query in reverse.
    cedex = CEDEX_PATTERN.search(getattr(helper, "query", ""))

    # Generate labels for each name x city x postcode combination
    for name, city, postcode in product(names, cities, postcodes):
        labels = []
        label = name
        if postcode and result.type == "municipality":
            match = ARRONDISSEMENT_NAME_PATTERN.fullmatch(name)
            if match:
                whole_city = match[1]
                add(labels, "{} {}".format(whole_city, postcode))
                add(labels, "{} {}".format(postcode, whole_city))
            add(labels, "{} {}".format(label, postcode))
            add(labels, "{} {}".format(postcode, label))
        add(labels, label)
        if city and city != label:
            add(labels, "{} {}".format(label, city))
            if postcode:
                label = "{} {}".format(label, postcode)
                add(labels, label)
                label = "{} {}".format(label, city)
                add(labels, label)
        result.labels.extend(labels)
        if cedex:
            # The data does not have these codes: write the label as in the query, so
            # that they do not lower the score. A code only stands for a postcode of
            # the same department.
            code, word = cedex.groups()
            if code and postcode and code[:2] == str(postcode)[:2]:
                labels = [label.replace(str(postcode), code) for label in labels]
            result.labels.extend("{} {}".format(label, word) for label in labels)
