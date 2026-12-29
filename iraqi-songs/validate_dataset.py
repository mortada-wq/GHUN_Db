import json
import os
import sys

def validate_dataset(dataset_path):
    schema_path = os.path.join(dataset_path, "annotations", "schema_config.json")
    manifest_path = os.path.join(dataset_path, "annotations", "manifest.jsonl")
    
    with open(schema_path, 'r') as f:
        schema = json.load(f)
    
    allowed_maqams = set(schema["controlled_vocabulary"]["primary_maqam"])
    allowed_iqas = set(schema["controlled_vocabulary"]["iqa_rhythm"])
    
    if not os.path.exists(manifest_path):
        print(f"Error: {manifest_path} not found.")
        return False
        
    with open(manifest_path, 'r') as f:
        for line_num, line in enumerate(f, 1):
            try:
                entry = json.loads(line)
                track_id = entry.get("track_id")
                
                # Validate audio existence
                audio_path = os.path.join(dataset_path, entry["audio_path"])
                if not os.path.exists(audio_path):
                    print(f"Error: Audio file {audio_path} not found for track {track_id}")
                    return False
                    
                # Validate controlled vocabulary
                if entry.get("primary_maqam") not in allowed_maqams:
                    print(f"Error: Invalid primary_maqam '{entry.get('primary_maqam')}' in track {track_id}")
                    return False
                
                if entry.get("iqa_rhythm") not in allowed_iqas:
                    print(f"Error: Invalid iqa_rhythm '{entry.get('iqa_rhythm')}' in track {track_id}")
                    return False
                    
            except Exception as e:
                print(f"Error parsing line {line_num}: {e}")
                return False
                
    print("Validation successful.")
    return True

if __name__ == "__main__":
    if not validate_dataset("ghun-dataset"):
        sys.exit(1)
