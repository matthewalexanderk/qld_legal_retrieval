import sys
import json
from pathlib import Path
from bs4 import BeautifulSoup

# arg version
# file_path = sys.argv[1]

# with open(file_path, "r", encoding="utf-8") as file:
#     soup = BeautifulSoup(file, "html.parser")

repo_root = Path(__file__).resolve().parent
raw_html_path = (
    repo_root
    / "data"
    / "raw"
    / "Uniform Civil Procedure Rules 1999 - Queensland Legislation - Queensland Government.html"
)

with raw_html_path.open("r", encoding="utf-8") as file:
    soup = BeautifulSoup(file, "html.parser")

if soup.title:
    print(soup.title.text)

# looks through the whole DOM at once returns a list for every match it finds
headings = soup.find_all("p", class_="HeadingParagraph")

print(len(headings))

# filter by rule number. if range, last number is inclusive
start_rule = 280
end_rule = 293
target_rules = {str(i) for i in range(start_rule, end_rule + 1)}
metadata = []
for head in headings:
    rule_num = head.find("b", class_="HeadingStyle")
    rule_title = head.find("span", class_="HeadingName")
    rule_body = head.find_next_sibling()
    if rule_num and rule_title and rule_body:
        rule_num = " ".join(rule_num.get_text(" ", strip=True).split())
        if rule_num in target_rules:
            print(rule_num)
            rule_title = " ".join(rule_title.get_text(" ", strip=True).split())
            print(rule_title)
            notes = rule_body.find_all("blockquote", class_="view-history-note")
            for note in notes:
                note.decompose()
            rule_body = " ".join(rule_body.get_text(" ", strip=True).split())
            print(rule_body)
            metadata.append({"rule_number": rule_num, "rule_title": rule_title, "rule_body": rule_body})
            print()
print(len(metadata))

output_dir = repo_root / "data" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)
output_path = output_dir / f"rules_{start_rule}_to_{end_rule}.json"

with output_path.open("w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=2, ensure_ascii=False)

with output_path.open("r", encoding="utf-8") as file:
    loaded_records = json.load(file)
    errors = []
    required_keys = ["rule_number", "rule_title", "rule_body"]
    if isinstance(loaded_records, list): 
        if len(loaded_records) != len(target_rules):
            errors.append(f"Number of records ({len(loaded_records)}) does not match expected ({len(target_rules)})")
        for i, record in enumerate(loaded_records):
            if isinstance(record, dict):
                for key in required_keys:
                    if key not in record:
                        errors.append(f"Record {i}, missing required key '{key}'.")
                    else:
                        value = record[key]
                        if not isinstance(value, str):
                            errors.append(f"non string error for record {i} and key {key}")
                        else:
                            if not value.strip():
                                errors.append(f"empty/whitespace only error for record {i} and key {key}")
                            if "\xa0" in value:
                                errors.append(f"Non breaking space error for record {i} and key {key}")
            else:
                errors.append(f"record {i} is not a dict.")
    else:
        errors.append(f"Loaded JSON is not a list")

    if not errors:
        print("Records pass key inspection")
    else:
        print(errors)
        