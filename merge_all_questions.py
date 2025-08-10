#!/usr/bin/env python3
"""
Merge All EQ Question Types into Single CSV
Combines Likert, Forced-Choice, SJT, and Behavioral questions with unified ID format
"""

import json
import csv
import os
from typing import List, Dict, Any

class EQQuestionMerger:
    def __init__(self):
        """Initialize the EQ question merger"""
        self.question_files = {
            'likert': 'eq_likert.jsonl',
            'forced-choice': 'eq_forced_choice_pairs.jsonl', 
            'sjt': 'eq_sjt_questions.jsonl',
            'behavioral': 'eq_behavioral_questions_extracted.jsonl'
        }
        
        self.output_file = 'eq_assessment_all_questions.csv'
        
        # CSV headers
        self.csv_headers = [
            'id',
            'original_id', 
            'eq_quadrant',
            'eq_component',
            'question',
            'question_type',
            'answer',
            'answer_key'
        ]

    def load_jsonl_file(self, file_path: str, question_type: str) -> List[Dict]:
        """Load questions from JSONL file - handles both single and multiple JSON objects per line"""
        questions = []
        
        if not os.path.exists(file_path):
            print(f"Warning: File {file_path} not found, skipping {question_type} questions")
            return []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                
                # Try to parse as single JSON array first
                try:
                    if content.startswith('[') and content.endswith(']'):
                        data = json.loads(content)
                        if isinstance(data, list):
                            questions = data
                            print(f"Loaded {len(questions)} {question_type} questions from {file_path} (JSON array)")
                            return questions
                except json.JSONDecodeError:
                    pass
                
                # Parse line by line for JSONL format
                lines = content.split('\n')
                for line_num, line in enumerate(lines, 1):
                    line = line.strip()
                    if not line:  # Skip empty lines
                        continue
                    
                    # Handle multiple JSON objects on single line (concatenated format)
                    if line.count('}{') > 0:
                        # Split concatenated JSON objects using regex to be more precise
                        import re
                        
                        # Find all complete JSON objects in the line
                        extracted_objects = []
                        brace_count = 0
                        current_obj = ""
                        in_string = False
                        escape_next = False
                        
                        for i, char in enumerate(line):
                            if escape_next:
                                escape_next = False
                                current_obj += char
                                continue
                                
                            if char == '\\':
                                escape_next = True
                                current_obj += char
                                continue
                            
                            if char == '"' and not escape_next:
                                in_string = not in_string
                            
                            current_obj += char
                            
                            if not in_string:
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    
                                    # When braces are balanced, we have a complete JSON object
                                    if brace_count == 0:
                                        try:
                                            obj = json.loads(current_obj.strip())
                                            if obj and 'question_type' in obj:
                                                extracted_objects.append(obj)
                                            current_obj = ""
                                        except json.JSONDecodeError:
                                            current_obj = ""
                        
                        questions.extend(extracted_objects)
                        if len(extracted_objects) > 0:
                            print(f"  Extracted {len(extracted_objects)} objects from line {line_num}")
                        
                    else:
                        # Single JSON object per line
                        try:
                            question = json.loads(line)
                            if question:
                                questions.append(question)
                        except json.JSONDecodeError as e:
                            print(f"Warning: Skipping malformed JSON in {file_path} line {line_num}: {str(e)[:50]}...")
            
            print(f"Loaded {len(questions)} {question_type} questions from {file_path}")
            
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            
        return questions

    def format_eq_component(self, eq_component: Any) -> str:
        """Format eq_component field - handle both string and list formats"""
        if isinstance(eq_component, list):
            return '; '.join(eq_component)  # Join list with semicolon
        elif isinstance(eq_component, str):
            return eq_component
        else:
            return str(eq_component) if eq_component else ''

    def create_unified_id(self, question_type: str, original_id: Any) -> str:
        """Create unified ID format: question_type + original_id"""
        # Clean question_type for ID (remove hyphens, make lowercase)
        clean_type = question_type.replace('-', '').lower()
        return f"{clean_type}{original_id}"

    def process_questions(self, questions: List[Dict], question_type: str) -> List[Dict]:
        """Process questions to unified format"""
        processed = []
        
        for question in questions:
            # Create unified record
            record = {
                'original_id': question.get('id', ''),
                'id': self.create_unified_id(question_type, question.get('id', '')),
                'eq_quadrant': question.get('eq_quadrant', ''),
                'eq_component': self.format_eq_component(question.get('eq_component', '')),
                'question': question.get('question', ''),
                'question_type': question_type,
                'answer': question.get('answer', ''),
                'answer_key': question.get('answer_key', '')
            }
            
            processed.append(record)
        
        return processed

    def merge_all_questions(self) -> bool:
        """Merge all question types into single CSV"""
        all_questions = []
        
        print("=== EQ Question Merger ===")
        print(f"Output file: {self.output_file}")
        print()
        
        # Load and process each question type
        for question_type, file_path in self.question_files.items():
            print(f"Processing {question_type} questions...")
            
            questions = self.load_jsonl_file(file_path, question_type)
            
            if questions:
                processed = self.process_questions(questions, question_type)
                all_questions.extend(processed)
                print(f"✅ Added {len(processed)} {question_type} questions")
            else:
                print(f"⚠️  No {question_type} questions found")
            print()
        
        if not all_questions:
            print("❌ No questions found to merge!")
            return False
        
        # Sort by question type and original ID for consistent ordering
        all_questions.sort(key=lambda x: (x['question_type'], int(x['original_id']) if str(x['original_id']).isdigit() else 0))
        
        # Write to CSV
        try:
            with open(self.output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=self.csv_headers)
                
                # Write header
                writer.writeheader()
                
                # Write all questions
                for question in all_questions:
                    writer.writerow(question)
            
            print(f"✅ Successfully merged {len(all_questions)} questions into {self.output_file}")
            return True
            
        except Exception as e:
            print(f"❌ Error writing CSV file: {e}")
            return False

    def show_statistics(self):
        """Show statistics about merged questions"""
        if not os.path.exists(self.output_file):
            print("No merged file found to analyze")
            return
        
        try:
            stats = {}
            total_questions = 0
            
            with open(self.output_file, 'r', encoding='utf-8-sig') as csvfile:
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
            
            print("\n=== Merge Statistics ===")
            print(f"Total Questions: {total_questions}")
            print()
            
            for question_type, data in stats.items():
                print(f"{question_type.upper()} Questions: {data['total']}")
                for quadrant, count in data['quadrants'].items():
                    print(f"  - {quadrant}: {count}")
                print()
            
            # Show sample unified IDs
            print("=== Sample Unified IDs ===")
            with open(self.output_file, 'r', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)
                samples_shown = {}
                
                for row in reader:
                    question_type = row['question_type']
                    if question_type not in samples_shown:
                        print(f"{question_type}: {row['id']} (original: {row['original_id']})")
                        samples_shown[question_type] = True
                        
                    if len(samples_shown) >= 4:  # Show sample from each type
                        break
            
        except Exception as e:
            print(f"Error analyzing statistics: {e}")

    def show_sample_records(self, num_samples: int = 2):
        """Show sample records from merged CSV"""
        if not os.path.exists(self.output_file):
            print("No merged file found to show samples")
            return
        
        try:
            print(f"\n=== Sample Records ({num_samples} per question type) ===")
            
            with open(self.output_file, 'r', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)
                
                samples_by_type = {}
                
                for row in reader:
                    question_type = row['question_type']
                    
                    if question_type not in samples_by_type:
                        samples_by_type[question_type] = []
                    
                    if len(samples_by_type[question_type]) < num_samples:
                        samples_by_type[question_type].append(row)
                
                for question_type, samples in samples_by_type.items():
                    print(f"\n--- {question_type.upper()} Samples ---")
                    for i, sample in enumerate(samples, 1):
                        print(f"\nSample {i}:")
                        print(f"  ID: {sample['id']}")
                        print(f"  Quadrant: {sample['eq_quadrant']}")
                        print(f"  Component: {sample['eq_component'][:50]}..." if len(sample['eq_component']) > 50 else f"  Component: {sample['eq_component']}")
                        print(f"  Question: {sample['question'][:80]}..." if len(sample['question']) > 80 else f"  Question: {sample['question']}")
                        
        except Exception as e:
            print(f"Error showing samples: {e}")

def main():
    """Main function"""
    
    print("🔄 EQ Assessment Questions Merger")
    print("Combining all question types into single CSV file\n")
    
    # Initialize merger
    merger = EQQuestionMerger()
    
    # Show input files
    print("=== Input Files ===")
    for question_type, file_path in merger.question_files.items():
        exists = "✅" if os.path.exists(file_path) else "❌"
        print(f"{exists} {question_type}: {file_path}")
    print()
    
    # Merge all questions
    success = merger.merge_all_questions()
    
    if success:
        # Show statistics
        merger.show_statistics()
        
        # Show sample records
        merger.show_sample_records(2)
        
        print(f"\n✅ Merge completed successfully!")
        print(f"📁 Output file: {merger.output_file}")
        print(f"🆔 ID format: [question_type][original_id]")
        print(f"📊 File format: CSV with UTF-8-BOM encoding")
        
    else:
        print("❌ Merge failed!")

if __name__ == "__main__":
    main()