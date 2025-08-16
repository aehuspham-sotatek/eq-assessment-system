#!/usr/bin/env python3
"""
Convert Likert Batch 7 JSONL to CSV
Converts the batch_7 file containing 3,502 likert questions to CSV format
"""

import json
import csv
import os
from typing import List, Dict, Any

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

def convert_jsonl_to_csv(input_file: str, output_file: str):
    """Convert JSONL file to CSV format"""
    
    print(f"=== Converting {input_file} to CSV ===")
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
                        # Process question to unified format
                        record = {
                            'original_id': question.get('id', ''),
                            'id': create_unified_id(question.get('question_type', 'likert'), question.get('id', '')),
                            'eq_quadrant': question.get('eq_quadrant', ''),
                            'eq_component': format_eq_component(question.get('eq_component', '')),
                            'question': question.get('question', ''),
                            'question_type': question.get('question_type', ''),
                            'answer': question.get('answer', ''),
                            'answer_key': question.get('answer_key', '')
                        }
                        questions.append(record)
                        
                except json.JSONDecodeError as e:
                    print(f"Warning: Skipping malformed JSON on line {line_num}: {e}")
        
        print(f"Loaded {len(questions)} questions from {input_file}")
        
    except Exception as e:
        print(f"Error loading {input_file}: {e}")
        return False
    
    if not questions:
        print("No questions found to convert!")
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
        
        print(f"✅ Successfully converted {len(questions)} questions to {output_file}")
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
        
        print("\n=== CSV Statistics ===")
        print(f"Total Questions: {total_questions}")
        print()
        
        for question_type, data in stats.items():
            print(f"{question_type.upper()} Questions: {data['total']}")
            for quadrant, count in data['quadrants'].items():
                print(f"  - {quadrant}: {count}")
            print()
        
        # Show ID format samples
        print("=== Sample Unified IDs ===")
        with open(csv_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            samples_shown = {}
            
            for row in reader:
                question_type = row['question_type']
                if question_type not in samples_shown:
                    print(f"{question_type}: {row['id']} (original: {row['original_id']})")
                    samples_shown[question_type] = True
                    
                if len(samples_shown) >= 2:  # Show sample from each type
                    break
        
    except Exception as e:
        print(f"Error analyzing statistics: {e}")

def show_sample_records(csv_file: str, num_samples: int = 3):
    """Show sample records from CSV"""
    if not os.path.exists(csv_file):
        print("No CSV file found to show samples")
        return
    
    try:
        print(f"\n=== Sample Records ({num_samples}) ===")
        
        with open(csv_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            
            for i, row in enumerate(reader, 1):
                if i > num_samples:
                    break
                
                print(f"\nSample {i}:")
                print(f"  ID: {row['id']}")
                print(f"  Original ID: {row['original_id']}")
                print(f"  Type: {row['question_type']}")
                print(f"  Quadrant: {row['eq_quadrant']}")
                print(f"  Component: {row['eq_component'][:50]}..." if len(row['eq_component']) > 50 else f"  Component: {row['eq_component']}")
                print(f"  Question: {row['question'][:80]}..." if len(row['question']) > 80 else f"  Question: {row['question']}")
        
    except Exception as e:
        print(f"Error showing samples: {e}")

def main():
    """Main function"""
    
    input_file = "eq_likert_questions_batch_7.jsonl"
    output_file = "eq_likert_batch_7.csv"
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found")
        return
    
    # Convert JSONL to CSV
    success = convert_jsonl_to_csv(input_file, output_file)
    
    if success:
        # Show statistics
        show_statistics(output_file)
        
        # Show sample records
        show_sample_records(output_file, 3)
        
        print(f"\n✅ Conversion completed successfully!")
        print(f"📁 Input file: {input_file} (JSONL)")
        print(f"📁 Output file: {output_file} (CSV)")
        print(f"🆔 ID format: [question_type][original_id]")
        print(f"📊 File format: CSV with UTF-8-BOM encoding")
        
    else:
        print("❌ Conversion failed!")

if __name__ == "__main__":
    main()