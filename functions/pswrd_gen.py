import config.pswrd_gen as cfg
import secrets
import string


def generate_password():
    if (
        cfg.lowercase + cfg.uppercase + cfg.digits + cfg.special_chars
        > cfg.length
    ):
        raise ValueError(
            "ERROR: password length in config/pswrd_gen.py is less than "
            "the total number of required characters!"
        )

    alphabet = [
        c for c in string.ascii_letters + string.digits + cfg.specials
        if c not in cfg.exclude_chars
    ]

    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(cfg.length))
        if (
            sum(c.islower() for c in password) >= cfg.lowercase
            and sum(c.isupper() for c in password) >= cfg.uppercase
            and sum(c.isdigit() for c in password) >= cfg.digits
            and sum(c in cfg.specials for c in password) == cfg.special_chars
            and password[0] not in cfg.specials
        ):
            return password
