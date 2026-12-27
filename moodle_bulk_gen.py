import argparse
import config.settings as cfg
import functions.answers as answers
import functions.api as api
import functions.duplicates as duplicates
import functions.misc as misc
import functions.moodle as moodle
import functions.names as names
import functions.pswrd_gen as pswrd_gen
import functions.transliteration as translit
import os
import requests


# Main program
def main():
    # Command-line arguments parsing
    parser = argparse.ArgumentParser(
        description="Generate Moodle user accounts information, "
        "email and cohorts lists"
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="The file for the program to use",
        type=str,
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="The destination of the output file",
        type=str,
    )
    parser.add_argument(
        "-m",
        "--moodle_rest",
        action="store_true",
        help="Use Moodle REST API for cohorts and users duplicates check"
    )
    args = parser.parse_args()

    # Command-line arguments validation
    if not args.input.lower().endswith(".csv"):
        parser.error("Input file must be in .csv format.")

    if not args.output:
        name, ext = os.path.splitext(args.input)
        args.output = f"{name}_output{ext}"
    elif not args.output.lower().endswith(".csv"):
        parser.error("Output file must be in .csv format.")

    if os.path.abspath(args.input).lower() == os.path.abspath(
            args.output).lower():
        parser.error("Input and output files must be different.")

    if not os.path.isdir(os.path.dirname(os.path.abspath(args.output))):
        parser.error("The folder for the output file does not exist.")

    misc.print_separator()
    print(
        "A program for generating Moodle user accounts information "
        "for bulk uploading, emailing, and cohort lists."
    )
    misc.print_separator()

    # Moodle API status check
    if args.moodle_rest:
        cfg.check_moodle_settings()
        session = requests.session()
        api.api_status_check(
            session, cfg.MOODLE_URL, "Moodle")
        moodle.check_api_access()

    # Check if the names JSON file exists and load names from it
    names.check_json_file_exists()
    names.load_names_from_json()

    misc.print_separator()

    # Read the input file
    input_rows = misc.read_csv(args.input)

    # Load answers saved by the interrupted run
    base = os.path.splitext(args.output)[0]
    answers.load(f"{base}_answers.json")

    # Rows for the output files
    students = []
    emails = []
    duplicate_users = []

    cohorts_temp = []
    usernames = set()
    processed_rows = 0

    for row in input_rows:
        processed_rows += 1

        # Original data of the student for questions and saved answers
        student = f"{row['name']}, {row['email']}"

        # Read and clean the cohort field from the input CSV
        cohort = misc.clean_text(row["cohort"])

        # Check that the cohort is written in Ukrainian. The answer is
        # remembered, so it is asked only once for each cohort
        if cohort:
            cohort = misc.validate_text(
                cohort, "cohort", cfg.cohort_allowed_symbols,
                f"{student}, {row['cohort']}")

        if cohort and cohort not in cohorts_temp:
            if (
                not args.moodle_rest
                or not moodle.check_if_cohort_exists(cohort)
            ):
                cohorts_temp.append(cohort)

        # Check E-Mail validity and normalize it
        email = misc.validate_email_address(
            row["email"].strip(), student)

        # Check if the email already exists in the students list
        duplicate_found, duplicate_username = duplicates.check_for_duplicate(
            email, students, args.moodle_rest)
        if duplicate_found:
            duplicate_users.append(
                {
                    "username": duplicate_username,
                    "email": email,
                    "cohort1": cohort,
                }
            )
            print(f"{processed_rows} - {email} - DUPLICATE user found!")
            continue

        # Receive firstname, lastname and patronymic in Ukrainian
        # from the name field of the input CSV file
        lastname_ukr, firstname_ukr, patronymic_ukr = misc.split_name(
            row["name"].strip())

        # Check that each part of the name is written in Ukrainian
        lastname_ukr = misc.validate_text(
            lastname_ukr, "last name", cfg.name_allowed_symbols,
            student, student)
        firstname_ukr = misc.validate_text(
            firstname_ukr, "first name", cfg.name_allowed_symbols,
            student, student)
        if patronymic_ukr:
            patronymic_ukr = misc.validate_text(
                patronymic_ukr, "patronymic", cfg.name_allowed_symbols + " ",
                student, student)

        if " " in patronymic_ukr:
            print(
                f"WARNING - More than 3 words in name: {row['name']}. "
                f"Patronymic is: {patronymic_ukr}"
            )

        # First name and patronymic go to the same column
        full_firstname = f"{firstname_ukr} {patronymic_ukr}".strip()

        # Transliterate name in Ukrainian to English
        lastname_eng = translit.transliterate(lastname_ukr)
        firstname_eng = translit.transliterate(firstname_ukr)
        patronymic_eng = translit.transliterate(patronymic_ukr)

        # Generate username based on the transliterated name
        username = misc.generate_username(
            lastname_eng, firstname_eng, patronymic_eng, usernames)
        usernames.add(username)
        if not username.isascii():
            print(
                f"WARNING - Non-Ukrainian letters in name: {row['name']}. "
                f"Please check the username: {username}"
            )

        # Generate password
        password = pswrd_gen.generate_password()

        # Add to the main output for Moodle bulk upload
        students.append(
            {
                "username": username,
                "password": password,
                "lastname": lastname_ukr,
                "firstname": full_firstname,
                "email": email,
                "lang": "UK",
                "cohort1": cohort,
            }
        )
        print(f"{processed_rows} - {username} - user account info generated")

        # Select correct salutation for email based on the first name
        salutation = names.select_salutation(firstname_ukr)

        # Add to the email output for sending emails to students
        emails.append(
            {
                "email": email,
                "salutation": salutation,
                "lastname": lastname_ukr,
                "firstname": full_firstname,
                "username": username,
                "password": password,
            }
        )
        print(f"    {username} - email info generated")

    misc.print_separator()

    # Prepare unique cohorts list for the output cohorts file
    cohorts = [
        {"name": cohort, "idnumber": cohort, "description": ""}
        for cohort in cohorts_temp
    ]
    for cohort in cohorts_temp:
        print(f"{cohort} - cohort record added")

    if not cohorts_temp:
        print("No new cohorts were added")

    # Write all output files
    misc.write_csv(args.output, cfg.students_fieldnames, students)
    misc.write_csv(f"{base}_email.csv", cfg.email_fieldnames, emails)
    misc.write_csv(f"{base}_cohorts.csv", cfg.cohort_fieldnames, cohorts)
    misc.write_csv(
        f"{base}_duplicates.csv", cfg.duplicates_fieldnames, duplicate_users)

    # All files are written, saved answers are not needed anymore
    answers.delete()

    misc.print_separator()
    print("Done!")
    print(f"Processed {processed_rows} rows.")
    misc.print_separator()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped. Your answers are saved, run the same command "
              "to continue.")
        exit(1)
