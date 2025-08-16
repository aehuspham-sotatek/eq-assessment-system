#!/usr/bin/env python3
"""
Unified EQ Assessment Question Generator
Generates all question types: Likert, Forced-Choice, SJT, and Behavioral
"""

import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from typing import List, Dict, Any
import google.generativeai as genai
from pydantic import BaseModel
import dotenv

dotenv.load_dotenv()

# Pydantic Models
class EQQuestion(BaseModel):
    eq_quadrant: str
    eq_component: Any  # Can be string or list
    question: str
    question_type: str
    answer: str
    answer_key: str

class EQQuestions(BaseModel):
    questions: list[EQQuestion]

class UnifiedEQGenerator:
    def __init__(self, api_key: str = None, max_workers: int = 8):
        """Initialize the unified EQ generator"""
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("API key is required. Set GEMINI_API_KEY environment variable or pass it directly.")
        
        self.max_workers = max_workers
        self.results_lock = Lock()
        self.results = []
        self.question_id_counter = 1
        
        # Configure GenAI
        genai.configure(api_key=self.api_key)
        
        # Define prompts for each question type
        self.prompts = {
            'likert': self._get_likert_prompt(),
            'forced-choice': self._get_forced_choice_prompt(),
            'sjt': self._get_sjt_prompt(),
            'behavioral': self._get_behavioral_prompt()
        }

    def _get_likert_prompt(self) -> str:
        return """[Task] Create original EQ assessment Likert questions for leadership teams.

[Context] 
eq_quadrant: {eq_quadrant} 
eq_component: {eq_component}
eq_framework: {eq_framework}
key_content: {key_content}

[Constraints]
When creating these questions, remember to:
- The contents should be in Vietnamese
- Make sure that each `eq_component` should have AT LEAST 1 question Likert
- Make sure your questions are based on the `eq_framework` and `key_content`
- Make the questions and answers less encouraging for "fake-good" bias / "social desirability" since the test takers can easily choose the option with more positivity for their image
- Avoid extreme, straightforward, dramatic languages

[Instructions]
Create paired Likert questions. Generate exactly 3 question pairs (6 questions total).

For each EQ component, create:
1. **Likert question**: Positive statement measuring the competency
2. **Likert-paraphrase**: Reverse/opposite statement (same construct, different angle)

Both questions in each pair must have the same ID to combat "feel good bias."

[Output Format - JSON Object]
{{
  "questions": [
    {{
      "eq_quadrant": must be exactly "{eq_quadrant}",
      "eq_component": must be exactly "{eq_component}", 
      "question": "Vietnamese positive statement here",
      "question_type": must be "likert",
      "answer": "1 (Hoàn toàn không đồng ý), 2 (Không đồng ý), 3 (Trung lập), 4 (Đồng ý), 5 (Hoàn toàn đồng ý)",
      "answer_key": "Answer: 4-5 (Đồng ý/Hoàn toàn đồng ý) \\n Explanation: [Explanation of why agreement indicates this EQ competency]"
    }},
    {{
      "eq_quadrant": must be exactly "{eq_quadrant}",
      "eq_component": must be exactly "{eq_component}", 
      "question": "Vietnamese opposite/paraphrased statement here",
      "question_type": must be "likert-paraphrase",
      "answer": "1 (Hoàn toàn không đồng ý), 2 (Không đồng ý), 3 (Trung lập), 4 (Đồng ý), 5 (Hoàn toàn đồng ý)",
      "answer_key": "Answer: 1-2 (Không đồng ý/Hoàn toàn không đồng ý) \\n Explanation: [Explanation of why disagreement with reverse statement indicates this EQ competency]"
    }}
  ]
}}

Generate 3 question pairs now:"""

    def _get_forced_choice_prompt(self) -> str:
        return """[Task] Create original EQ assessment forced-choice questions for leadership teams based on Harrison's Model principles.

[Context] 
eq_quadrant: {eq_quadrant} 
eq_component: {eq_component}
eq_framework: {eq_framework}
key_content: {key_content}

[Instructions]
Create forced-choice questions following Harrison's Model approach. Generate exactly 3 questions.

**IMPORTANT: Create completely original content. Do NOT copy or adapt existing Harrison questionnaire items.**

Each question should:
1. Present two equally desirable leadership behaviors/traits (A and B)
2. Force respondents to choose which option is "more like them"
3. One option (A or B) should be MORE ALIGNED with the specific eq_component and eq_quadrant
4. Be balanced in social desirability (both options should seem positive)
5. Use Vietnamese language appropriate for executives/managers

[Output Format - JSON Object]
{{
  "questions": [
    {{
      "eq_quadrant": must be exactly "{eq_quadrant}",
      "eq_component": must be exactly "{eq_component}",
      "question": "Force choice question",
      "question_type": must be "forced-choice",
      "answer": "A. [option A] and B. [option B]",
      "answer_key": "Answer: A or B \\n Explanation: [Explanation of the answer]"
    }}
  ]
}}

Generate 3 original forced-choice questions now:"""

    def _get_sjt_prompt(self) -> str:
        return """[Task] Create original EQ assessment Situational Judgment Test (SJT) questions for leadership teams.

[Context] 
eq_quadrant: {eq_quadrant} 
eq_component: {eq_component}
eq_framework: {eq_framework}
key_content: {key_content}

[Constraints]
When creating these questions, remember to:
- Frame questions in a third-person or hypothetical perspective to encourage honest responses
- Make sure that each eq_component should have AT LEAST 1 question SJT
- Make sure your questions are based on the eq_framework and key_content
- The contents should be in Vietnamese
- Do not make the questions and answers encouraging for "fake-good" bias / "social desirability". Make all the answers equally plausible, addressing different level of EQ
- Make the question more realistic, complex enough, not too simple-minded and too easy for accurate EQ assessment

[Instructions]
Create SJT questions with hypothetical scenarios. Generate exactly 3 questions.

**SJT Principles:**
1. **Third-person perspective**: Frame scenarios about "a manager" or "a team leader" to reduce pressure to conform
2. **Hypothetical situations**: Use realistic but fictional workplace scenarios
3. **Effectiveness rating**: Rate responses from 1 (Not Effective) to 5 (Highly Effective)
4. **Multiple response options**: Present 3-4 possible actions/responses to rate
5. **EQ-focused scenarios**: Base situations on the provided eq_framework and key_content

[Output Format - JSON Object]
{{
  "questions": [
    {{
      "eq_quadrant": must be exactly "{eq_quadrant}",
      "eq_component": must be exactly "{eq_component}",
      "question": "Tình huống: [Hypothetical scenario in third person].",
      "question_type": must be "sjt",
      "answer": "A. [option A] B. [option B] C. [option C] (có thể có thêm D nếu cần)",
      "answer_key": "Answer: [Most effective option and rating] \\n Explanation: [Explanation of why this approach demonstrates the EQ competency and effectiveness ratings for each option]"
    }}
  ]
}}

Generate 3 original SJT questions now:"""

    def _get_behavioral_prompt(self) -> str:
        return """[Task] Create original EQ assessment behavioral questions for leadership teams.

[Context] 
eq_quadrant: {eq_quadrant} 
eq_components: {eq_components}
eq_frameworks: {eq_frameworks}
key_contents: {key_contents}

[Instructions]
Create behavioral questions that naturally elicit past experiences. Generate exactly 3 questions.

**Important: Cover maximum 3 components from the same quadrant per question.**

Each question should naturally encourage respondents to share:
- **Situation/Context**: What was happening, when, where
- **Task/Challenge**: What needed to be accomplished or resolved
- **Actions**: Specific steps they personally took
- **Results**: Outcomes and what they learned

[Output Format - JSON Object]
{{
  "questions": [
    {{
      "eq_quadrant": must be exactly "{eq_quadrant}",
      "eq_component": [list of 1-3 components from same quadrant],
      "question": "Vietnamese behavioral question that naturally elicits STAR elements",
      "question_type": must be "behavioral",
      "answer": "Mô tả chi tiết tình huống, hành động bạn đã thực hiện, và kết quả đạt được",
      "answer_key": "Answer: STAR framework assessment \\n Explanation: [Explanation of how this question assesses the EQ components through past behavior]"
    }}
  ]
}}

Generate 3 original behavioral questions now:"""

    def load_frameworks_data(self, jsonl_file: str) -> List[Dict]:
        """Load frameworks data from JSONL file"""
        data = []
        try:
            with open(jsonl_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    try:
                        data.append(json.loads(line.strip()))
                    except json.JSONDecodeError as e:
                        print(f"Warning: Skipping malformed JSON on line {line_num}: {e}")
        except FileNotFoundError:
            print(f"Error: File {jsonl_file} not found")
            return []
        
        return data

    def group_by_quadrant(self, frameworks_data: List[Dict]) -> Dict[str, List[Dict]]:
        """Group frameworks by quadrant for behavioral questions"""
        quadrants = {}
        for item in frameworks_data:
            quadrant = item['eq_quadrant']
            if quadrant not in quadrants:
                quadrants[quadrant] = []
            quadrants[quadrant].append(item)
        return quadrants

    def generate_worker(self, task_data: Dict, worker_id: int) -> List[Dict]:
        """Worker function to generate questions"""
        
        question_type = task_data['question_type']
        
        if question_type == 'behavioral':
            # Behavioral questions use multiple components
            prompt = self.prompts[question_type].format(
                eq_quadrant=task_data['eq_quadrant'],
                eq_components=', '.join(task_data['eq_components']),
                eq_frameworks=', '.join(task_data['eq_frameworks']),
                key_contents=', '.join(task_data['key_contents'])
            )
        else:
            # Other question types use single component
            prompt = self.prompts[question_type].format(
                eq_quadrant=task_data['eq_quadrant'],
                eq_component=task_data['eq_component'],
                eq_framework=task_data['eq_framework'],
                key_content=task_data['key_content']
            )
        
        try:
            print(f"Worker {worker_id}: Generating {question_type} questions for {task_data.get('eq_component', task_data.get('eq_quadrant', 'Unknown'))[:50]}...")
            
            model = genai.GenerativeModel("gemini-2.5-flash")
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    response_schema=EQQuestions,
                )
            )
            
            # Parse the response
            response_data = json.loads(response.text)
            questions = response_data.get('questions', [])
            
            # Process and add IDs to questions
            processed_questions = []
            for question_data in questions:
                # Assign unique question ID
                with self.results_lock:
                    unique_id = self.question_id_counter
                    self.question_id_counter += 1
                
                # Convert to dict and add proper ID
                question_dict = dict(question_data)
                question_dict['id'] = unique_id
                
                processed_questions.append(question_dict)
            
            print(f"Worker {worker_id}: Generated {len(processed_questions)} {question_type} questions")
            return processed_questions
                    
        except Exception as e:
            print(f"Worker {worker_id}: Error generating {question_type} questions: {e}")
            return []

    def create_tasks(self, frameworks_data: List[Dict], question_type: str, target_questions: int) -> List[Dict]:
        """Create generation tasks for specified question type"""
        tasks = []
        
        if question_type == 'behavioral':
            # Behavioral questions use multiple components from same quadrant
            quadrants = self.group_by_quadrant(frameworks_data)
            quadrant_names = list(quadrants.keys())
            
            for _ in range(target_questions // 3 + 1):  # Each task generates ~3 questions
                # Pick random quadrant
                quadrant = random.choice(quadrant_names)
                quadrant_items = quadrants[quadrant]
                
                # Pick 1-3 components randomly from the same quadrant
                num_components = random.randint(1, min(3, len(quadrant_items)))
                selected_items = random.sample(quadrant_items, num_components)
                
                # Create task with multiple components
                task = {
                    'question_type': question_type,
                    'eq_quadrant': quadrant,
                    'eq_components': [item['eq_component'] for item in selected_items],
                    'eq_frameworks': [item['eq_framework'] for item in selected_items],
                    'key_contents': [item['key_content'] for item in selected_items]
                }
                tasks.append(task)
        else:
            # Other question types use single component
            frameworks_cycle = frameworks_data.copy()
            
            while len(tasks) * 3 < target_questions:  # Each task generates ~3 questions
                if not frameworks_cycle:
                    frameworks_cycle = frameworks_data.copy()
                    random.shuffle(frameworks_cycle)  # Randomize order
                
                item = frameworks_cycle.pop(0)
                task = {
                    'question_type': question_type,
                    'eq_quadrant': item['eq_quadrant'],
                    'eq_component': item['eq_component'],
                    'eq_framework': item['eq_framework'],
                    'key_content': item['key_content']
                }
                tasks.append(task)
            
            # Trim to get close to target
            tasks = tasks[:target_questions // 3 + 1]
        
        print(f"Created {len(tasks)} {question_type} generation tasks for ~{target_questions} questions")
        return tasks

    def save_progress(self, questions: List[Dict], question_type: str, output_dir: str, batch_num: int = None):
        """Save questions to file - supports both progress and final saves"""
        if batch_num is not None:
            output_file = os.path.join(output_dir, f"eq_{question_type.replace('-', '_')}_questions_batch_{batch_num}.jsonl")
            print(f"💾 Saving batch {batch_num}: {len(questions)} {question_type} questions to {output_file}")
        else:
            output_file = os.path.join(output_dir, f"eq_{question_type.replace('-', '_')}_questions.jsonl")
            print(f"💾 Final save: {len(questions)} {question_type} questions to {output_file}")
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                for question in questions:
                    f.write(json.dumps(question, ensure_ascii=False) + '\n')
            return True
        except Exception as e:
            print(f"❌ Error saving {question_type} questions: {e}")
            return False

    def generate_questions(self, jsonl_file: str, question_type: str, target_questions: int = 50, output_dir: str = ".") -> List[Dict]:
        """Generate questions of specified type with periodic saving"""
        
        # Load frameworks data
        frameworks_data = self.load_frameworks_data(jsonl_file)
        if not frameworks_data:
            print("No frameworks data loaded")
            return []
        
        print(f"Loaded {len(frameworks_data)} framework items for {question_type} generation")
        
        # Create generation tasks
        tasks = self.create_tasks(frameworks_data, question_type, target_questions)
        
        # Reset results for this generation
        local_results = []
        save_threshold = 500  # Save every 500 questions
        batch_counter = 1
        
        print(f"Starting {question_type} generation with {self.max_workers} workers...")
        print(f"📁 Auto-save enabled: every {save_threshold} questions")
        start_time = time.time()
        
        # Execute tasks in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_task = {}
            for i, task in enumerate(tasks):
                future = executor.submit(self.generate_worker, task, i + 1)
                future_to_task[future] = task
            
            # Collect results as they complete
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                try:
                    questions = future.result()
                    local_results.extend(questions)
                    
                    # Auto-save every 500 questions
                    if len(local_results) >= save_threshold * batch_counter:
                        self.save_progress(local_results, question_type, output_dir, batch_counter)
                        batch_counter += 1
                        
                except Exception as e:
                    print(f"Task for {task.get('eq_component', task.get('eq_quadrant', 'Unknown'))[:30]} generated an exception: {e}")
        
        end_time = time.time()
        
        # Trim results to target if we have too many
        if len(local_results) > target_questions:
            random.shuffle(local_results)
            local_results = local_results[:target_questions]
        
        print(f"{question_type} generation completed in {end_time - start_time:.2f} seconds")
        print(f"Generated {len(local_results)} {question_type} questions")
        
        return local_results

    def generate_all_questions(self, jsonl_file: str, output_dir: str = ".", targets: Dict[str, int] = None):
        """Generate all question types and save to separate files"""
        
        if targets is None:
            targets = {
                'likert': 100,
                'forced-choice': 100,
                'sjt': 100,
                'behavioral': 100
            }
        
        all_results = {}
        
        print("=== Unified EQ Question Generator ===")
        print(f"Target questions: {targets}")
        print()
        
        # Generate each question type
        for question_type, target_count in targets.items():
            if target_count == 0:
                print(f"\n--- Skipping {question_type.upper()} Questions (target: 0) ---")
                all_results[question_type] = []
                continue
                
            print(f"\n--- Generating {question_type.upper()} Questions ---")
            
            questions = self.generate_questions(jsonl_file, question_type, target_count, output_dir)
            all_results[question_type] = questions
            
            # Final save to individual file (overwrites batch files)
            self.save_progress(questions, question_type, output_dir)
            print(f"✅ {len(questions)} {question_type} questions generated and saved")
        
        # Generate summary
        self._generate_summary(all_results)
        
        return all_results

    def _generate_summary(self, all_results: Dict[str, List[Dict]]):
        """Generate and display summary statistics"""
        
        total_questions = sum(len(questions) for questions in all_results.values())
        
        print(f"\n=== Generation Summary ===")
        print(f"Total Questions Generated: {total_questions}")
        print()
        
        for question_type, questions in all_results.items():
            if not questions:
                continue
                
            print(f"{question_type.upper()} Questions: {len(questions)}")
            
            # Show distribution by quadrant
            quadrants = {}
            for q in questions:
                quadrant = q.get('eq_quadrant', 'Unknown')
                quadrants[quadrant] = quadrants.get(quadrant, 0) + 1
            
            for quadrant, count in quadrants.items():
                print(f"  - {quadrant}: {count}")
            print()
        
        # Show sample questions
        print("=== Sample Questions ===")
        for question_type, questions in all_results.items():
            if questions:
                sample = questions[0]
                print(f"\n{question_type.upper()} Sample:")
                print(f"  Quadrant: {sample.get('eq_quadrant', 'N/A')}")
                component = sample.get('eq_component', [])
                if isinstance(component, list):
                    component = '; '.join(component)
                print(f"  Component: {component}")
                print(f"  Question: {sample.get('question', 'N/A')[:80]}...")

def main():
    """Main function"""
    
    # Configuration
    input_file = "frameworks_eq_data.jsonl"
    output_dir = "."
    
    targets = {
        'likert': 200,
        # 'forced-choice': 0, 
        'sjt': 200,
        # 'behavioral': 0
    }
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found")
        return
    
    try:
        # Initialize generator
        generator = UnifiedEQGenerator(max_workers=8)
        
        # Generate all question types
        results = generator.generate_all_questions(input_file, output_dir, targets)
        
        print(f"\n✅ All question types generated successfully!")
        print(f"📁 Output files saved in: {output_dir}")
        print(f"🎯 Total questions: {sum(len(q) for q in results.values())}")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure GEMINI_API_KEY environment variable is set")

if __name__ == "__main__":
    main()