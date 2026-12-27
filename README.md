## Moodle students accounts, email data and cohorts list bulk generator 

**English** | [Українська](README.uk.md)

I wrote this program to help myself and save time when I need to add new users to my university's Moodle. Because there are a lot of students, it is much easier to load them with .csv file in bulk.  
And the most important remark - <ins>I live in Ukraine, my university is located in Ukraine, we use ukrainian language.</ins>  So my program will be useful as is only for my ukrainian colleagues.  
The program was created specifically for my work tasks, taking into account the specifics of our Moodle and the method of mailing. But feel free to take this as a base for your customization. I will be happy, if this will help someone in their work.

What this program does:
1. Takes .csv file with last name, first name, patronymic in ukrainian language, email address and cohort;

2. To create Moodle login - transliterates full name to english language (locally, according to the [Resolution of the Cabinet of Ministers of Ukraine No. 55 of 27.01.2010](https://zakon.rada.gov.ua/laws/show/55-2010-%D0%BF)) and makes login from initials and last name;

3. Generates password (length and other settings are in `config/pswrd_gen.py`);

4. Writes full name in ukrainian language, adds email address and cohort for current user from input .csv file;

5. Generates second .csv with information for emails. I use Mozilla Thunderbird with Mail Merge add-on.

6. Generates third .csv with all cohorts from the input file, so I can add them to the Moodle in bulk.

7. Generates a fourth .csv file with all duplicate users if any are present, so that users can be added manually later.

Names and cohorts are checked letter by letter. If there is anything except Ukrainian letters (for example, a Latin "i"), the program shows the wrong characters and asks to input the correct word or to use it as is. Apostrophes and hyphens are also allowed in names, digits and hyphens - in cohorts (see `config/settings.py`).

## Examples

Input .csv needs only three headers - name,email,cohort  
The file must be in UTF-8, the delimiter can be `,` or `;`. In Excel save it as "CSV UTF-8".

```csv
name,email,cohort
Петров Петро Петрович,petrovich@petro.com,25бППП
Миколайов Микола Миколович,mykolovych@mykola.com,25мМММ
```

First .csv output will look like this. The headernames corresponds to my Moodle preferences.

```csv
username,password,lastname,firstname,email,lang,cohort1
p.p.petrov_de9f,MtAzBpR#9=9h,Петров,Петро Петрович,petrovich@petro.com,UK,25бППП
m.m.mykolaiov_8f8a,V*brAfFfo6$7,Миколайов,Микола Миколович,mykolovych@mykola.com,UK,25мМММ
```

Second .csv output will look like this. The headernames corresponds to my Mozilla Thunderbird draft message and Mail Merge add-on.  
Specifically, I use a letter template with placeholders for data from .csv files. And these headernames correspond to placeholders in letter template.

```csv
email,salutation,lastname,firstname,username,password
petrovich@petro.com,Шановний,Петров,Петро Петрович,p.p.petrov_de9f,MtAzBpR#9=9h
mykolovych@mykola.com,Шановний,Миколайов,Микола Миколович,m.m.mykolaiov_8f8a,V*brAfFfo6$7
```

Third .csv output will look like this. This file is just to load new cohorts to Moodle in bulk.

```csv
name,idnumber,description
25бППП,25бППП,
25мМММ,25мМММ,
```

All these files are in the `example` folder.

## Requirements

The program was created and tested on Python 3.10  
External libraries used:
- [email-validator](https://pypi.org/project/email-validator/)
- [requests](https://pypi.org/project/requests/)
- [python-dotenv](https://pypi.org/project/python-dotenv/)

To install all of them:</br>
`pip install -r requirements.txt`

## Usage
The program runs from CLI, typical usage is:</br>
`python moodle_bulk_gen.py -i <input_file.csv> -o <output_file.csv> -m`

- `-i` - input file;
- `-o` (optional) - output file. Without it the name of the input file with `_output` is used, for example `students.csv` -> `students_output.csv`. The names of the other files are made from it: `_email`, `_cohorts` and `_duplicates` are added;
- `-m` (optional) - use Moodle REST API to find users and cohorts that already exist in Moodle.

The program asks questions while it works, if something in the input file needs your attention. Output files are written at the very end. If the program is interrupted, run the same command again: your corrections are saved in a temporary file `<output_file>_answers.json` and will be used, so you do not need to input them again. After successful completion this file is deleted. To answer everything again, delete it yourself.

### Salutation
The email file has a salutation - "Шановний" or "Шановна". It is selected by the first name from the lists in `config/names.json`. If the name is not in the lists, the program asks which salutation to use and remembers the name in this file.

### Moodle REST API
Needed only for `-m`. Copy `.env.example` to `.env` and write your values:

- `MOODLE_URL` - address of your Moodle, it is used to check that the site is available;
- `MOODLE_REST_URL` - the same address with `/webservice/rest/server.php` at the end;
- `MOODLE_API_TOKEN` - web service token.

To get the token, in Moodle administration enable web services and the REST protocol, create an external service with the functions `core_user_get_users_by_field` and `core_cohort_search_cohorts`, and create a token for this service ([Moodle documentation](https://docs.moodle.org/503/en/Using_web_services)).

The owner of the token needs these permissions at the system level:
- `webservice/rest:use` - to use REST;
- `moodle/user:viewdetails` and `moodle/site:viewuseridentity` - to find users by email. Email must also be enabled in the "Show user identity" setting of Moodle;
- `moodle/user:viewalldetails` - to see usernames;
- `moodle/cohort:view` - to search cohorts.

Without the permissions for users Moodle does not report an error, it just does not return the user. So check it once with an email that already exists in your Moodle: it must get to the `_duplicates` file. Cohorts are searched only at the system level, not in course categories.

## Security
Output files contain passwords in plain text. Do not send or publish these files, and delete them after you have loaded the users to Moodle and sent the emails. The same applies to the temporary file `_answers.json`, it contains names and emails of students. Do not publish the `.env` file, because it contains your Moodle token.
