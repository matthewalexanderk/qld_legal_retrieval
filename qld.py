import sys
import json
from pathlib import Path
from typing import List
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

# filter by rule number. last rule number is inclusive
start_rule = 280
end_rule = 294
target_rules = {str(i) for i in range(start_rule, end_rule + 1)}

current_chapter, current_part, current_div = None, None, None
stop_classes = {"HeadingParagraph", "ChapterHeadingParagraph", "PartHeadingParagraph", "OtherHeadingParagraph"}
metadata = [] # stores parsed rule dicts (rule_number, rule_title, rule_body)

for elements in soup.find_all(["div", "p"], class_=["ChapterHeadingParagraph", "PartHeadingParagraph", "OtherHeadingParagraph", "HeadingParagraph"]): # loops through each rule heading element

    if elements.name == "div" and ("ChapterHeadingParagraph" in elements.get("class", [])):
        chapter_num = elements.find("span", class_="HeadingNumber")
        if chapter_num: # skip if chapter number tag is missing
            chapter_num = " ".join(chapter_num.get_text(" ", strip=True).split())
        else:
            chapter_num = None
        
        chapter_title = elements.find("span", class_="HeadingName")
        if chapter_title: # skip if chapter title tag is missing
            chapter_title = " ".join(chapter_title.get_text(" ", strip=True).split())
        else:
            chapter_title = None
        
        current_chapter = {"chapter number": chapter_num, "chapter title": chapter_title}
        current_part, current_div = None, None
        continue

    elif elements.name == "div" and ("PartHeadingParagraph" in elements.get("class", [])):
        part_num = elements.find("span", class_="HeadingNumber")
        if part_num: # skip if part number tag is missing
            part_num = " ".join(part_num.get_text(" ", strip=True).split())
        else:
            part_num = None
        
        part_title = elements.find("span", class_="PartHeadingName")
        if part_title: # skip if part title tag is missing
            part_title = " ".join(part_title.get_text(" ", strip=True).split())
        else:
            part_title = None
        current_part = {"part number": part_num, "part title": part_title}
        current_div = None
        continue

    elif elements.name == "div" and ("OtherHeadingParagraph" in elements.get("class", [])):
        div_num = elements.find("span", class_="HeadingNumber")
        if div_num: # skip if division number tag is missing
            div_num = " ".join(div_num.get_text(" ", strip=True).split())
        else:
            div_num = None

        div_title = elements.find("span", class_="HeadingName")
        if div_title: # skip if division title tag is missing
            div_title = " ".join(div_title.get_text(" ", strip=True).split())
        else:
            div_title = None
        current_div = {"div number": div_num, "div title": div_title}
        continue

    elif elements.name == "p" and ("HeadingParagraph" in elements.get("class", [])):
        rule_num = elements.find("b", class_="HeadingStyle") # rule number tag inside heading
        rule_title = elements.find("span", class_="HeadingName") # rule title tag inside heading
        body_parts = [] # collects cleaned text from each sibling belonging to this rule

        if not rule_num or not rule_title: # skip if either required heading tag is missing
            continue
        for sibling in elements.find_next_siblings(): # walk following sibling elements after head
            # stop at the next rule heading; assembling and saving happens after this loop
            if any(cls in stop_classes for cls in sibling.get("class", [])):
                break
            # otherwise, clean this sibling element and keep its text for the current rule in body_parts
            else:
                notes = sibling.find_all("blockquote", class_="view-history-note") # find history notes
                for note in notes: # remove history notes from the parsed tree
                    note.decompose()
                sibling_text = " ".join(sibling.get_text(" ", strip=True).split()) # normalise whitespace
                if sibling_text: # append only non-empty text
                    body_parts.append(sibling_text)
    else:
        continue

    # join collected sibling text and normalize rule number and title strings
    rule_body = " ".join(body_parts)
    rule_num = " ".join(rule_num.get_text(" ", strip=True).split())
    rule_title = " ".join(rule_title.get_text(" ", strip=True).split())

    # skip incomplete rules; warn if a rule in target_rules is missing a field
    if not rule_num or not rule_title or not rule_body:
        if rule_num in target_rules:
            print(f"Warning: skipping rule {rule_num} due to missing or empty fields.")
        continue
    
    if rule_num in target_rules: # keep and print only rules in the target range
        print(current_chapter)
        print(current_part)
        print(current_div)
        print(rule_num)
        print(rule_title)
        print(rule_body)
        metadata.append({
            "chapter": current_chapter.copy() if current_chapter else None,
            "part": current_part.copy() if current_part else None,
            "division": current_div.copy() if current_div else None,
            "rule_number": rule_num,
            "rule_title": rule_title,
            "rule_body": rule_body,
        })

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
        for i, record in enumerate(loaded_records):
            if isinstance(record, dict):
                if record.get("rule_number") not in target_rules:
                    errors.append(f"Record {i} has unexpected rule_number '{record.get('rule_number')}'.")
                for key in required_keys:
                    if key not in record:
                        errors.append(f"Record {i}, missing required key '{key}'.")
                    else:
                        value = record[key]
                        if not isinstance(value, str):
                            errors.append(f"Non-string error for record {i} and key {key}")
                        else:
                            if not value.strip():
                                errors.append(f"Empty/whitespace only error for record {i} and key {key}")
                            if "\xa0" in value:
                                errors.append(f"Non breaking space error for record {i} and key {key}")
            else:
                errors.append(f"Record {i} is not a dict.")
    else:
        errors.append(f"Loaded JSON is not a list")

    if not errors:
        print("Records pass key inspection")
    else:
        print(len(errors))

# # chunking
def get_chunks(records: List[dict], chunk_size: int, overlap_percent: float) -> List[dict]:

    if chunk_size <= 0:
        raise ValueError("Chunk size cannot be 0 or a negative number.")
    
    elif overlap_percent < 0:
        raise ValueError("Overlap percent cannot be a negative number.")

    elif overlap_percent >= 1:
        raise ValueError("Overlap percent cannot be greater than or equal to 1.")

    overlap_size = int(chunk_size * overlap_percent)
    if overlap_size >= chunk_size:
        raise ValueError("Overlap size cannot be greater than or equal to the chunk size.")

    step_size = chunk_size - overlap_size
    chunks = []

    for record in records:
        base_context = record.copy()
        base_context.pop("rule_body", None)
        if len(record["rule_body"]) <= chunk_size:
            chunk = {**base_context, "chunk_index": 1, "chunk_text": record["rule_body"]}
            chunks.append(chunk)
        else:
            chunk_index = 1
            start = 0
            while start < len(record["rule_body"]):
                text_slice = record["rule_body"][start:start+chunk_size]
                chunk = {**base_context, "chunk_index": chunk_index, "chunk_text": text_slice}
                chunks.append(chunk)

                chunk_index += 1
                start += step_size

    return chunks

chunks_result = get_chunks(records=loaded_records, chunk_size=700, overlap_percent=0.2)
print()
print(chunks_result[0])
print()
print(chunks_result[1])  # Print the first chunk for inspection

            

            



