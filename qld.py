import sys
import json
from bs4 import BeautifulSoup

# arg version
# file_path = sys.argv[1]

# with open(file_path, "r", encoding="utf-8") as file:
#     soup = BeautifulSoup(file, "html.parser")

# hardcoded path
with open('/workspaces/qld_legal_retrieval/data/raw/Uniform Civil Procedure Rules 1999 - Queensland Legislation - Queensland Government.html', "r", encoding="utf-8") as file:
    soup = BeautifulSoup(file, "html.parser")

if soup.title:
    print(soup.title.text)

# looks through the whole DOM at once returns a list for every match it finds
headings = soup.find_all("p", class_="HeadingParagraph")

print(len(headings))

# filter by rule number
target_rules = {str(i) for i in range(280,294)}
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

with open("/workspaces/qld_legal_retrieval/data/processed/rules_280_to_293.json", "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=2, ensure_ascii=False)



        
        