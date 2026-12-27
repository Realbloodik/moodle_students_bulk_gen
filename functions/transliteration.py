import re


# Official Ukrainian to Latin transliteration table, approved by
# the Cabinet of Ministers of Ukraine, Resolution No. 55 of 27.01.2010
LETTERS = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d",
    "е": "e", "є": "ie", "ж": "zh", "з": "z", "и": "y", "і": "i",
    "ї": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n",
    "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ю": "iu", "я": "ia",
    # The soft sign and the apostrophe are not transliterated
    "ь": "", "'": "",
}

# These letters are transliterated differently at the beginning of a word
FIRST_LETTERS = {"є": "ye", "ї": "yi", "й": "y", "ю": "yu", "я": "ya"}


def _transliterate_word(match):
    word = match.group()
    result = ""

    for i, char in enumerate(word):
        letter = char.lower()
        if i == 0 and letter in FIRST_LETTERS:
            latin = FIRST_LETTERS[letter]
        elif letter == "г" and word[i - 1:i].lower() == "з":
            # "зг" is "zgh", so it is not confused with "ж" - "zh"
            latin = "gh"
        else:
            # Characters that are not in the table are left as is
            latin = LETTERS.get(letter, letter)
        result += latin.capitalize() if char.isupper() else latin

    return result


def transliterate(text):
    # Each part of a hyphenated name is treated as a separate word
    return re.sub(r"[^\s-]+", _transliterate_word, text)
