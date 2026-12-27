import json
import os


# User's corrections are saved to a temporary file after each answer. If the
# program is interrupted, they are used again on the next run
answers: dict = {}
answers_file = None


def load(path):
    global answers_file
    answers_file = path
    answers.clear()

    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as file:
            answers.update(json.load(file))
        print(f"Found saved answers from the interrupted run: {len(answers)}")
        print(f"To answer again, delete the file: {path}")


def get(key):
    return answers.get(key)


def save(key, value):
    answers[key] = value

    try:
        # Replace the file only when the new one is completely written
        temp_file = answers_file + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(answers, file, ensure_ascii=False, indent=4)
        os.replace(temp_file, answers_file)
    except OSError as e:
        print(f"WARNING - Can't save the answer to '{answers_file}': {e}")


def delete():
    if os.path.exists(answers_file):
        os.remove(answers_file)
