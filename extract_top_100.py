import json
import csv
import sys
from pathlib import Path

# Paths
SUBMISSION_PATH = 'submission.csv'
CANDIDATES_PATH = r'[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl'
OUTPUT_PATH = 'top_100.json'

def main():
    print("Reading submission.csv to get top 100 candidate IDs...")
    top_candidates = []
    
    try:
        with open(SUBMISSION_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                top_candidates.append(row)
    except FileNotFoundError:
        print(f"Error: {SUBMISSION_PATH} not found.")
        sys.exit(1)

    # Make a fast lookup map
    id_to_metadata = { c['candidate_id']: c for c in top_candidates }
    target_ids = set(id_to_metadata.keys())

    print(f"Loaded {len(target_ids)} candidates from submission. Extracting rich profiles...")

    extracted_profiles = {}
    
    with open(CANDIDATES_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip(): continue
            candidate = json.loads(line)
            cid = candidate.get('candidate_id')
            if cid in target_ids:
                # Merge ranking data with original profile data
                candidate['ranking_metadata'] = id_to_metadata[cid]
                extracted_profiles[cid] = candidate
                target_ids.remove(cid)
                if not target_ids:
                    break  # Found all 100

    print(f"Successfully extracted {len(extracted_profiles)} rich profiles.")
    
    # Sort them by rank to keep the output clean
    final_list = list(extracted_profiles.values())
    final_list.sort(key=lambda x: int(x['ranking_metadata']['rank']))

    with open(OUTPUT_PATH, 'w', encoding='utf-8') as out:
        json.dump(final_list, out, indent=2)
        
    print(f"Saved payload to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
