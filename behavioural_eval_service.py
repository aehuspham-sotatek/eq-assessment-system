import os
import openai
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from typing import Union

# --- Configuration ---
# Load environment variables from .env file
load_dotenv()

# Set up OpenAI API key
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable not set.")
openai.api_key = api_key

# --- Pydantic Models for Request and Response ---

class UserAnswerRequest(BaseModel):
    """Defines the structure of the incoming request."""
    answer: str = Field(
        ..., 
        min_length=50, # A reasonable minimum length for a long answer
        description="The user's long answer to be evaluated for EQ components."
    )

class EvaluationResponse(BaseModel):
    """Defines the structure of the API response."""
    score: Union[int, str] = Field(
        ...,
        description="The evaluation score (1-5) or 'Not enough information'."
    )

class CustomPromptRequest(BaseModel):
    """Defines the structure for custom prompt requests."""
    prompt: str = Field(
        ..., 
        min_length=10,
        description="Custom prompt to send to the AI model."
    )
    max_tokens: int = Field(
        default=500,
        ge=50,
        le=4000,
        description="Maximum number of tokens for the AI response."
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Temperature setting for AI creativity (0.0-2.0)."
    )

class CustomPromptResponse(BaseModel):
    """Defines the structure of the custom prompt API response."""
    response: str = Field(
        ...,
        description="The AI model's response to the custom prompt."
    )
    tokens_used: int = Field(
        ...,
        description="Number of tokens used in the response."
    )

# --- FastAPI App Instance ---
app = FastAPI(
    title="EQ Answer Evaluator API",
    description="Uses NLP to evaluate a user's answer for Emotional Intelligence components.",
    version="1.0.0"
)


# --- Helper Function for AI Interaction ---

def get_llm_evaluation(prompt: str, temperature: float = 0.0, max_tokens: int = 100) -> tuple[str, int]:
    """
    Sends a prompt to the OpenAI API and returns the model's response and token usage.
    Handles potential API errors.
    """
    try:
        response = openai.chat.completions.create(
            model="gpt-4-turbo", # Using a powerful model for better nuance
            messages=[
                {"role": "system", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens
        )
        content = response.choices[0].message.content.strip()
        tokens_used = response.usage.total_tokens if response.usage else 0
        return content, tokens_used
    except openai.APIError as e:
        print(f"OpenAI API Error: {e}")
        raise HTTPException(status_code=503, detail=f"AI service unavailable: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An internal error occurred during AI evaluation.")


# --- API Endpoint ---

@app.post("/evaluate", response_model=EvaluationResponse)
async def evaluate_answer(request: UserAnswerRequest):
    """
    Evaluates a user's answer based on specified EQ components.

    This endpoint first checks if the answer provides enough information.
    If it does, it proceeds to score the answer on a 1-5 scale.
    """
    user_answer = request.answer

    # --- Step 1: Prerequisite Check ---
    prerequisite_prompt = f"""
    Analyze the following text to determine if it covers all five of these required aspects:
    1.  A specific situation or context.
    2.  Who participated in that situation.
    3.  What happened (the events or actions).
    4.  The emotional state of the participants.
    5.  The results or outcome of the situation.

    If the text covers ALL FIVE aspects, respond with ONLY the word "YES".
    If the text is missing one or more of these aspects, respond with ONLY the word "NO".

    User Answer:
    ---
    {user_answer}
    ---
    """
    
    prerequisite_result, _ = get_llm_evaluation(prerequisite_prompt)

    if "NO" in prerequisite_result.upper():
        return EvaluationResponse(score="Not enough information")

    # --- Step 2: EQ Scoring Evaluation ---
    scoring_prompt = f"""
    You are an expert EQ assessor. Your task is to evaluate the user's answer and assign a score from 1 to 5 based STRICTLY on the provided rubric.

    **Scoring Rubric:**
    - **1:** Very poor or no relevant insight. The answer is superficial or completely misses the point.
    - **2:** Minimal awareness; lacks specifics or reflection. The user might state an emotion but shows no understanding of its cause or impact.
    - **3:** Some reflection with partial clarity on emotions/behaviors. The user identifies emotions and behaviors but the connection between them is weak or not fully explored.
    - **4:** Clear EQ insight plus relevant examples. The user clearly articulates the situation, emotions, and behaviors and how they are linked.
    - **5:** Thorough self-awareness or interpersonal insight; well-articulated plan for growth. The user not only understands the situation deeply but also reflects on what they learned or how they would act differently in the future.

    **Instructions:**
    Read the user's answer below. Based on the rubric, determine the most fitting score.
    Respond with ONLY a single integer number from 1 to 5. Do not provide any explanation, text, or punctuation.

    **User Answer:**
    ---
    {user_answer}
    ---
    """

    score_result, _ = get_llm_evaluation(scoring_prompt)

    # --- Step 3: Parse and Return the Final Score ---
    try:
        # The model should return just a number, but we validate it
        final_score = int(score_result)
        if 1 <= final_score <= 5:
            return EvaluationResponse(score=final_score)
        else:
            # If the model returns a number outside the range, it's an error
            raise ValueError("Score out of range")
    except (ValueError, TypeError):
        # If the model fails to return a clean number, handle it gracefully
        print(f"Warning: LLM returned an invalid score format: '{score_result}'. Defaulting or erroring.")
        raise HTTPException(
            status_code=500, 
            detail=f"AI model returned an invalid score format: '{score_result}'"
        )


@app.post("/custom-prompt", response_model=CustomPromptResponse)
async def custom_prompt(request: CustomPromptRequest):
    """
    Sends a custom prompt to the AI model and returns the response.
    
    This endpoint allows flexible interaction with the AI model using
    custom prompts with configurable parameters.
    """
    try:
        response_content, tokens_used = get_llm_evaluation(
            prompt=request.prompt,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        return CustomPromptResponse(
            response=response_content,
            tokens_used=tokens_used
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions from get_llm_evaluation
        raise
    except Exception as e:
        # Handle any unexpected errors
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing the custom prompt: {str(e)}"
        )


# --- To run the server (from your terminal) ---
# uvicorn main:app --reload