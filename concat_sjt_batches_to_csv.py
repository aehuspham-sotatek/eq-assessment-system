#!/usr/bin/env python3
"""
Concatenate SJT Batch Files and Convert to CSV
Combines SJT batch_1, batch_2, batch_3 files and converts to CSV format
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

def load_jsonl_file(file_path: str) -> List[Dict]:
    """Load questions from a single JSONL file"""
    questions = []
    
    if not os.path.exists(file_path):
        print(f"Warning: File {file_path} not found")
        return []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    question = json.loads(line)
                    if question:
                        questions.append(question)
                except json.JSONDecodeError as e:
                    print(f"Warning: Skipping malformed JSON in {file_path} line {line_num}: {str(e)[:50]}...")
        
        if questions:
            print(f"Loaded {len(questions)} questions from {file_path}")
        
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
    
    return questions

def concat_sjt_batches_to_csv(batch_files: List[str], output_file: str):
    """Concatenate SJT batch files and convert to CSV"""
    
    print(f"=== Concatenating SJT Batch Files to CSV ===")
    print(f"Input files: {batch_files}")
    print(f"Output file: {output_file}")
    print()
    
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
    
    all_questions = []
    
    # Load all batch files
    for batch_file in batch_files:
        if os.path.exists(batch_file):
            questions = load_jsonl_file(batch_file)
            all_questions.extend(questions)
        else:
            print(f"Warning: Batch file {batch_file} not found, skipping...")
    
    if not all_questions:
        print("No questions found to convert!")
        return False
    
    print(f"\nTotal questions loaded: {len(all_questions)}")
    
    # Process questions to unified CSV format
    processed_questions = []
    skipped_count = 0
    
    for question in all_questions:
        try:
            question_type = question.get('question_type', '')
            
            # Validate question_type for SJT - handle malformed entries
            if question_type != 'sjt':
                if question_type:  # Only log if not empty
                    if len(question_type) > 100:  # Malformed long entry
                        if skipped_count < 5:  # Show first 5 examples
                            print(f"Skipping malformed entry: question_type='{question_type[:100]}...'")
                    else:
                        print(f"Warning: Unexpected question_type '{question_type}', expected 'sjt'")
                skipped_count += 1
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
            processed_questions.append(record)
            
        except Exception as e:
            print(f"Warning: Error processing question: {e}")
            skipped_count += 1
    
    if skipped_count > 0:
        print(f"Skipped {skipped_count} invalid entries")
    
    if not processed_questions:
        print("No valid SJT questions found to convert!")
        return False
    
    # Remove duplicates by ID (in case batch files overlap)
    unique_questions = {}
    for question in processed_questions:
        original_id = question['original_id']
        if original_id not in unique_questions:
            unique_questions[original_id] = question
        # Keep the last occurrence if there are duplicates
    
    final_questions = list(unique_questions.values())
    
    if len(final_questions) < len(processed_questions):
        print(f"Removed {len(processed_questions) - len(final_questions)} duplicate questions")
    
    # Sort by original ID for consistent ordering
    final_questions.sort(key=lambda x: int(x['original_id']) if str(x['original_id']).isdigit() else 0)
    
    # Write to CSV
    try:
        with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=csv_headers)
            
            # Write header
            writer.writeheader()
            
            # Write all questions
            for question in final_questions:
                writer.writerow(question)
        
        print(f"✅ Successfully converted {len(final_questions)} unique SJT questions to {output_file}")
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
        print(f"Total SJT Questions: {total_questions}")
        print()
        
        for question_type, data in stats.items():
            print(f"{question_type.upper()} Questions: {data['total']}")
            for quadrant, count in data['quadrants'].items():
                quadrant_display = quadrant if quadrant else '(Empty)'
                print(f"  - {quadrant_display}: {count}")
            print()
        
        # Show ID range
        with open(csv_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            ids = []
            for row in reader:
                original_id = row['original_id']
                if original_id.isdigit():
                    ids.append(int(original_id))
            
            if ids:
                print(f"ID Range: {min(ids)} to {max(ids)}")
        
    except Exception as e:
        print(f"Error analyzing statistics: {e}")

def show_sample_records(csv_file: str, num_samples: int = 3):
    """Show sample records from CSV"""
    if not os.path.exists(csv_file):
        print("No CSV file found to show samples")
        return
    
    try:
        print(f"\n=== Sample SJT Records ({num_samples}) ===")
        
        with open(csv_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            
            for i, row in enumerate(reader, 1):
                if i > num_samples:
                    break
                
                print(f"\nSample {i}:")
                print(f"  ID: {row['id']}")
                print(f"  Original ID: {row['original_id']}")
                print(f"  Quadrant: {row['eq_quadrant']}")
                print(f"  Component: {row['eq_component'][:50]}..." if len(row['eq_component']) > 50 else f"  Component: {row['eq_component']}")
                print(f"  Question: {row['question'][:100]}..." if len(row['question']) > 100 else f"  Question: {row['question']}")
        
    except Exception as e:
        print(f"Error showing samples: {e}")

def main():
    """Main function"""
    
    # SJT batch files to concatenate
    batch_files = [
        "eq_sjt_questions_batch_1.jsonl",
        "eq_sjt_questions_batch_2.jsonl", 
        "eq_sjt_questions_batch_3.jsonl"
    ]
    
    output_file = "eq_sjt_all_batches.csv"
    
    # Check which batch files exist
    print("=== Checking Input Files ===")
    existing_files = []
    for batch_file in batch_files:
        if os.path.exists(batch_file):
            file_size = os.path.getsize(batch_file)
            print(f"✅ {batch_file} ({file_size:,} bytes)")
            existing_files.append(batch_file)
        else:
            print(f"❌ {batch_file} (not found)")
    print()
    
    if not existing_files:
        print("Error: No SJT batch files found")
        return
    
    # Concatenate and convert to CSV
    success = concat_sjt_batches_to_csv(existing_files, output_file)
    
    if success:
        # Show statistics
        show_statistics(output_file)
        
        # Show sample records
        show_sample_records(output_file, 3)
        
        print(f"\n✅ Concatenation and conversion completed successfully!")
        print(f"📁 Input files: {len(existing_files)} batch files")
        print(f"📁 Output file: {output_file} (CSV)")
        print(f"🔗 Duplicates removed based on original ID")
        print(f"🆔 ID format: sjt[original_id]")
        print(f"📊 File format: CSV with UTF-8-BOM encoding")
        
    else:
        print("❌ Conversion failed!")

if __name__ == "__main__":
    main()