from email_validator import (
    validate_email, EmailNotValidError, EmailUndeliverableError
)
import config.settings as cfg
import csv
import functions.answers as answers
import os
import random
import re
import string
import unicodedata


UKRAINIAN_LETTERS = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"


def read_csv(path):
    try:
        # "utf-8-sig" also reads files with BOM, for example from Excel
        with open(path, newline="", encoding="utf-8-sig") as file:
            delimiter = ";" if ";" in file.readline() else ","
            file.seek(0)
            reader = csv.DictReader(file, delimiter=delimiter, restval="")
            reader.fieldnames = [
                name.strip().lower() for name in reader.fieldnames or []
            ]
            rows = list(reader)
    except UnicodeDecodeError:
        print(f"ERROR - '{path}' is not in UTF-8. "
              "In Excel save it as 'CSV UTF-8'.")
        exit(1)
    except OSError as e:
        print(f"ERROR - Can't read '{path}': {e}")
        exit(1)

    for name in cfg.input_fieldnames:
        if name not in reader.fieldnames:
            print(f"ERROR - Column '{name}' is not found in '{path}'.")
            print(f"Required columns: {', '.join(cfg.input_fieldnames)}")
            print(f"Found columns: {', '.join(reader.fieldnames)}")
            exit(1)

    # Skip empty rows, Excel can add them to the end of the file
    return [
        row for row in rows
        if any(row[name].strip() for name in cfg.input_fieldnames)
    ]


def write_csv(path, fieldnames, rows):
    while True:
        try:
            if rows:
                with open(path, "w", newline="", encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(rows)
            elif os.path.exists(path):
                # Nothing to write, remove the file from the previous run
                os.remove(path)
            return

        except OSError as e:
            # For example, the file is opened in Excel
            print_separator()
            print(f"ERROR - Can't write '{path}': {e}")
            input("Fix the problem and press Enter to try again: ")


def generate_username(lastname, firstname, patronymic, used_usernames):
    if patronymic:
        base = (
            firstname.lower()[0:1]
            + "."
            + patronymic.lower()[0:1]
            + "."
            + lastname.lower()
        )
    else:
        base = firstname.lower()[0:1] + "." + lastname.lower()

    username = base
    # Hex characters are always added if the username is already used
    while (
        username in used_usernames
        or (cfg.enable_hex_characters and username == base)
    ):
        hex_characters = string.hexdigits.lower()
        random_hex = "".join(random.choice(hex_characters) for _ in range(4))
        username = base + "_" + random_hex

    return username


def clean_text(text):
    # Join letters like "й" stored as two characters, remove invisible ones
    text = unicodedata.normalize("NFC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")

    return text.strip()


def normalize_name(full_name):
    text = clean_text(full_name)
    for symbol in ["`", "ʼ", "’", "‘"]:
        text = text.replace(symbol, "'")

    text = re.sub(r'[\(\[\{].*?[\)\]\}]', '', text)
    text = re.sub(r'-+', '-', text)

    # Remove punctuation around the words and "words" without any letters.
    # Everything else is left for the validate_text() check
    words = [word.strip(string.punctuation) for word in text.split()]

    return " ".join(w for w in words if any(c.isalpha() for c in w))


def print_separator():
    print("----------------------------------------")


def split_name(full_name):
    items = normalize_name(full_name).split()

    lastname = items[0] if len(items) > 0 else ""
    firstname = items[1] if len(items) > 1 else ""
    # The patronymic can have several words, for example "Гусейн огли"
    patronymic = " ".join(items[2:])

    return lastname, firstname, patronymic


def _check_email(email):
    normalized = validate_email(email, check_deliverability=False).normalized

    LOCAL_PART_RE = re.compile(r"^[a-zA-Z0-9._+-]+$")
    local_part, _domain = normalized.rsplit("@", 1)
    if not LOCAL_PART_RE.match(local_part):
        raise EmailNotValidError(
            "Email contains invalid characters "
            "(like '/' or non-English letters)"
        )

    validate_email(normalized, check_deliverability=True)

    return normalized


def _ask_override(value, value_type="address"):
    while True:
        choice = input(
            f"[R]etry with a new {value_type} / "
            "[O]verride and use it anyway? "
        ).strip().lower()
        if choice in ("r", "retry", ""):
            return False
        if choice in ("o", "override"):
            confirm = input(
                f"Use '{value}' even though it failed validation? (yes/no): "
            ).strip().lower()
            if confirm in ("y", "yes"):
                return True
        else:
            print("Please enter R or O.")


def _find_wrong_characters(text, allowed_symbols):
    allowed = UKRAINIAN_LETTERS + UKRAINIAN_LETTERS.upper() + allowed_symbols

    # dict.fromkeys() removes repeated characters and keeps their order
    return list(dict.fromkeys(c for c in text if c not in allowed))


def validate_text(text, text_type, allowed_symbols, source, person=""):
    if text and not _find_wrong_characters(text, allowed_symbols):
        return text

    # "person" is empty if the answer is the same for all students
    key = f"{text_type} | {person} | {text}"
    answer = answers.get(key)
    if answer is None:
        answer = _ask_text(text, text_type, allowed_symbols, source)
        answers.save(key, answer)

    return answer


def _ask_text(text, text_type, allowed_symbols, source):
    while True:
        wrong_characters = _find_wrong_characters(text, allowed_symbols)
        if text and not wrong_characters:
            return text

        print_separator()
        print(f"ERROR - Invalid {text_type}: {text}")
        print(f"Found in: {source}")
        if not text:
            print("Details: the value is empty")
        for char in wrong_characters:
            print(
                f"Details: '{char}' is not allowed "
                f"({unicodedata.name(char, 'UNKNOWN CHARACTER')})"
            )
        print_separator()

        if text and _ask_override(text, text_type):
            return text

        text = clean_text(input(f"Please input a valid {text_type}: "))
        if "'" in allowed_symbols:
            text = re.sub("[`ʼ’‘]", "'", text)
        print_separator()


def validate_email_address(email, person):
    key = f"email | {person} | {email}"
    answer = answers.get(key)
    if answer is None:
        answer, asked = _ask_email(email)
        if asked:
            answers.save(key, answer)

    return answer


def _ask_email(email):
    given_email = email.strip()
    asked = False

    while True:
        try:
            return _check_email(given_email), asked

        except EmailUndeliverableError as e:
            print_separator()
            print(
                f"WARNING - Address looks valid but is undeliverable:"
                f" {given_email}"
            )
            print(f"Details: {e}")
            print_separator()

            if _ask_override(given_email):
                return validate_email(
                    given_email, check_deliverability=False
                ).normalized, True

        except EmailNotValidError as e:
            print_separator()
            print(f"ERROR - Invalid E-Mail address: {given_email}")
            print(f"Details: {e}")
            print_separator()

            if _ask_override(given_email):
                return given_email, True

        asked = True
        given_email = input("Please input a valid E-Mail address: ").strip()
        print("Validating the provided E-Mail address...")
        print_separator()
