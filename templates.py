import json
import os

def load_templates():
    try:
        with open("templates.json", "r") as f:
            templates = json.load(f)
    except FileNotFoundError:
        templates = {
            "Mid Exam": {
                "question_types": {
                    "MCQ": False,
                    "Descriptive": True
                },
                "num_mcq": 5,
                "num_5_marks": 3,
                "num_6_marks": 2,
                "total_marks": 30,
                "selected_option": "Easy",
                "include_answers": True
            },
            "Final Exam": {
                "question_types": {
                    "MCQ": False,
                    "Descriptive": True
                },
                "num_mcq": 10,
                "num_5_marks": 6,
                "num_6_marks": 4,
                "num_7_marks": 2,
                "total_marks": 70,
                "selected_option": "Hard",
                "include_answers": True
            }
        }
        save_templates(templates)
    return templates

def save_templates(templates):
    with open("templates.json", "w") as f:
        json.dump(templates, f, indent=4)

def add_template(name, config):
    templates = load_templates()
    templates[name] = config
    save_templates(templates)
    return templates

def delete_template(name):
    templates = load_templates()
    if name in templates:
        del templates[name]
        save_templates(templates)
    return templates