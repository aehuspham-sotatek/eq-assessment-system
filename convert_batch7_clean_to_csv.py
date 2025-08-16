#!/usr/bin/env python3
"""
Convert Likert Batch 7 JSONL to CSV (Clean Version)
Converts batch_7 file, filtering out malformed entries with invalid question_type values
"""

import json
import csv
import os
from typing import List, Dict, Any

def is_valid_question_type(question_type: str) -> bool:
    """Check if question_type is valid (not malformed)"""
    valid_types = ['likert', 'likert-paraphrase']
    return question_type in valid_types

def format_eq_component(eq_component: Any) -> str:
    """Format eq_component field - handle both string and list formats"""
    if isinstance(eq_component, list):
        return '; '.join(eq_component)
    elif isinstance(eq_component, str):
        return eq_component
    else:
        return str(eq_component) if eq_component else ''

def create_unified_id(question_type: str, original_id: Any) -> str:
    """Create unified ID format: question_type + original_id"""
    clean_type = question_type.replace('-', '').lower()
    return f"{clean_type}{original_id}"

def convert_jsonl_to_csv_clean(input_file: str, output_file: str):
    """Convert JSONL file to CSV format, filtering malformed entries"""
    
    print(f"=== Converting {input_file} to CSV (Clean Version) ===")
    print(f"Output file: {output_file}")
    print()
    
    if not os.path.exists(input_file):
        print(f"Error: Input file {input_file} not found")
        return False
    
    # CSV headers
    csv_headers = [
        'id',
        'original_id', 
        'eq_quadrant',
        'eq_component',
        'question',
        'question_type',
        'answer',
        'answer_key'
    ]
    
    questions = []
    skipped_count = 0
    
    # Load JSONL file
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    question = json.loads(line)
                    if question:
                        question_type = question.get('question_type', '')
                        
                        # Skip malformed entries with invalid question_type
                        if not is_valid_question_type(question_type):
                            skipped_count += 1
                            if skipped_count <= 5:  # Show first 5 skipped entries
                                print(f"Skipping malformed entry on line {line_num}: question_type='{question_type[:100]}...'")
                            continue
                        
                        # Process valid question
                        record = {
                            'original_id': question.get('id', ''),
                            'id': create_unified_id(question_type, question.get('id', '')),
                            'eq_quadrant': question.get('eq_quadrant', ''),
                            'eq_component': format_eq_component(question.get('eq_component', '')),
                            'question': question.get('question', ''),
                            'question_type': question_type,
                            'answer': question.get('answer', ''),
                            'answer_key': question.get('answer_key', '')
                        }
                        questions.append(record)
                        
                except json.JSONDecodeError as e:
                    print(f"Warning: Skipping malformed JSON on line {line_num}: {e}")
                    skipped_count += 1
        
        print(f"Loaded {len(questions)} valid questions from {input_file}")
        if skipped_count > 0:
            print(f"Skipped {skipped_count} malformed entries")
        
    except Exception as e:
        print(f"Error loading {input_file}: {e}")
        return False
    
    if not questions:
        print("No valid questions found to convert!")
        return False
    
    # Sort by question type and original ID for consistent ordering
    questions.sort(key=lambda x: (x['question_type'], int(x['original_id']) if str(x['original_id']).isdigit() else 0))
    
    # Write to CSV
    try:
        with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=csv_headers)
            
            # Write header
            writer.writeheader()
            
            # Write all questions
            for question in questions:
                writer.writerow(question)
        
        print(f"✅ Successfully converted {len(questions)} valid questions to {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error writing CSV file: {e}")
        return False

def show_statistics(csv_file: str):
    """Show statistics about converted CSV"""
    if not os.path.exists(csv_file):
        print("No CSV file found to analyze")
        return
    
    try:
        stats = {}
        total_questions = 0
        
        with open(csv_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            
            for row in reader:
                question_type = row['question_type']
                quadrant = row['eq_quadrant']
                
                if question_type not in stats:
                    stats[question_type] = {'total': 0, 'quadrants': {}}
                
                stats[question_type]['total'] += 1
                total_questions += 1
                
                if quadrant not in stats[question_type]['quadrants']:
                    stats[question_type]['quadrants'][quadrant] = 0
                stats[question_type]['quadrants'][quadrant] += 1
        
        print("\n=== Clean CSV Statistics ===")
        print(f"Total Valid Questions: {total_questions}")
        print()
        
        for question_type, data in stats.items():
            print(f"{question_type.upper()} Questions: {data['total']}")
            for quadrant, count in data['quadrants'].items():
                print(f"  - {quadrant}: {count}")
            print()
        
    except Exception as e:
        print(f"Error analyzing statistics: {e}")

def main():
    """Main function"""
    
    input_file = "eq_likert_questions_batch_7.jsonl"
    output_file = "eq_likert_batch_7_clean.csv"
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found")
        return
    
    # Convert JSONL to CSV (clean version)
    success = convert_jsonl_to_csv_clean(input_file, output_file)
    
    if success:
        # Show statistics
        show_statistics(output_file)
        
        print(f"\n✅ Clean conversion completed successfully!")
        print(f"📁 Input file: {input_file} (JSONL)")
        print(f"📁 Output file: {output_file} (CSV - Clean)")
        print(f"🧹 Malformed entries filtered out")
        print(f"🆔 ID format: [question_type][original_id]")
        print(f"📊 File format: CSV with UTF-8-BOM encoding")
        
    else:
        print("❌ Conversion failed!")

if __name__ == "__main__":
    main()