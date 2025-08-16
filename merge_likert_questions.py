#!/usr/bin/env python3
"""
Merge Likert and Likert-Paraphrase Questions into Single JSONL
Combines both question types while preserving all metadata
"""

import json
import os
from typing import List, Dict

def load_likert_questions(file_path: str) -> List[Dict]:
    """Load all likert questions from JSONL file"""
    questions = []
    
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} not found")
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
                    print(f"Warning: Skipping malformed JSON on line {line_num}: {e}")
        
        print(f"Loaded {len(questions)} questions from {file_path}")
        return questions
        
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return []

def filter_likert_questions(questions: List[Dict]) -> tuple[List[Dict], List[Dict]]:
    """Separate likert and likert-paraphrase questions"""
    likert_questions = []
    paraphrase_questions = []
    
    for question in questions:
        question_type = question.get('question_type', '')
        if question_type == 'likert':
            likert_questions.append(question)
        elif question_type == 'likert-paraphrase':
            paraphrase_questions.append(question)
    
    return likert_questions, paraphrase_questions

def merge_likert_questions(input_file: str, output_file: str):
    """Merge likert and likert-paraphrase questions into single file"""
    
    print("=== Likert Questions Merger ===")
    print(f"Input file: {input_file}")
    print(f"Output file: {output_file}")
    print()
    
    # Load all questions
    all_questions = load_likert_questions(input_file)
    
    if not all_questions:
        print("No questions found to merge!")
        return False
    
    # Separate question types
    likert_questions, paraphrase_questions = filter_likert_questions(all_questions)
    
    print(f"Found {len(likert_questions)} likert questions")
    print(f"Found {len(paraphrase_questions)} likert-paraphrase questions")
    print(f"Total: {len(all_questions)} questions")
    print()
    
    # Merge all questions and sort by ID for consistent ordering
    merged_questions = likert_questions + paraphrase_questions
    merged_questions.sort(key=lambda x: x.get('id', 0))
    
    # Normalize question_type to just "likert" for all
    for question in merged_questions:
        if question.get('question_type') in ['likert', 'likert-paraphrase']:
            question['question_type'] = 'likert'
    
    # Save to output file
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            for question in merged_questions:
                f.write(json.dumps(question, ensure_ascii=False) + '\n')
        
        print(f"✅ Successfully merged {len(merged_questions)} likert questions into {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error writing to {output_file}: {e}")
        return False

def show_statistics(output_file: str):
    """Show statistics about merged questions"""
    if not os.path.exists(output_file):
        print("No merged file found to analyze")
        return
    
    try:
        stats = {}
        total_questions = 0
        
        with open(output_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                question = json.loads(line)
                quadrant = question.get('eq_quadrant', 'Unknown')
                component = question.get('eq_component', 'Unknown')
                
                if quadrant not in stats:
                    stats[quadrant] = {'total': 0, 'components': {}}
                
                stats[quadrant]['total'] += 1
                total_questions += 1
                
                if component not in stats[quadrant]['components']:
                    stats[quadrant]['components'][component] = 0
                stats[quadrant]['components'][component] += 1
        
        print("\n=== Merge Statistics ===")
        print(f"Total Likert Questions: {total_questions}")
        print()
        
        for quadrant, data in stats.items():
            print(f"{quadrant}: {data['total']} questions")
            for component, count in data['components'].items():
                component_short = component[:50] + '...' if len(component) > 50 else component
                print(f"  - {component_short}: {count}")
            print()
        
    except Exception as e:
        print(f"Error analyzing statistics: {e}")

def show_sample_questions(output_file: str, num_samples: int = 3):
    """Show sample questions from merged file"""
    if not os.path.exists(output_file):
        print("No merged file found to show samples")
        return
    
    try:
        print(f"\n=== Sample Questions ({num_samples}) ===")
        
        with open(output_file, 'r', encoding='utf-8') as f:
            sample_count = 0
            for line in f:
                if sample_count >= num_samples:
                    break
                
                line = line.strip()
                if not line:
                    continue
                
                question = json.loads(line)
                sample_count += 1
                
                print(f"\nSample {sample_count}:")
                print(f"  ID: {question.get('id', 'N/A')}")
                print(f"  Quadrant: {question.get('eq_quadrant', 'N/A')}")
                print(f"  Component: {question.get('eq_component', 'N/A')[:60]}...")
                print(f"  Question: {question.get('question', 'N/A')[:80]}...")
                print(f"  Type: {question.get('question_type', 'N/A')}")
        
    except Exception as e:
        print(f"Error showing samples: {e}")

def main():
    """Main function"""
    
    input_file = "eq_likert_questions.jsonl"
    output_file = "eq_likert_merged.jsonl"
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found")
        return
    
    # Merge questions
    success = merge_likert_questions(input_file, output_file)
    
    if success:
        # Show statistics
        show_statistics(output_file)
        
        # Show sample questions
        show_sample_questions(output_file, 3)
        
        print(f"\n✅ Merge completed successfully!")
        print(f"📁 Output file: {output_file}")
        print(f"🔄 All likert and likert-paraphrase questions normalized to 'likert' type")
    else:
        print("❌ Merge failed!")

if __name__ == "__main__":
    main()