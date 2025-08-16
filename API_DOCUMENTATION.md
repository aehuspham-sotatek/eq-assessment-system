# EQ Assessment API Documentation

## Overview
FastAPI service for Emotional Intelligence (EQ) assessment and AI interactions.

**Base URL**: `http://localhost:8000` (when running locally)
**API Title**: EQ Answer Evaluator API
**Version**: 1.0.0

---

## Endpoints

### 1. POST `/evaluate`
**Description**: Evaluates a user's behavioral answer for EQ components using a two-step process.

**Process**:
1. **Prerequisite Check**: Verifies if the answer covers all required STAR framework elements
2. **EQ Scoring**: Assigns a score from 1-5 based on EQ competency rubric

#### Request Schema
```json
{
  "answer": "string (minimum 50 characters)"
}
```

**Required Fields**:
- `answer`: The user's detailed behavioral answer to be evaluated

**Validation Rules**:
- Minimum length: 50 characters
- Must provide specific situation, participants, actions, emotions, and outcomes

#### Response Schema
```json
{
  "score": "integer | string"
}
```

**Response Values**:
- `1-5`: EQ competency score where:
  - **1**: Very poor or no relevant insight
  - **2**: Minimal awareness; lacks specifics or reflection
  - **3**: Some reflection with partial clarity on emotions/behaviors
  - **4**: Clear EQ insight plus relevant examples
  - **5**: Thorough self-awareness with articulated growth plan
- `"Not enough information"`: When answer doesn't meet STAR framework requirements

#### Example Request
```bash
curl -X POST "http://localhost:8000/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "answer": "In my role as team lead, I encountered a situation where two team members had a heated disagreement about project direction. I noticed tensions rising and emotions getting involved. I scheduled individual meetings with each person to understand their perspectives and concerns. Then I facilitated a group discussion where we focused on finding common ground. The result was a collaborative solution that incorporated both viewpoints, and the team dynamic improved significantly. I learned the importance of early intervention in conflicts."
  }'
```

#### Example Response
```json
{
  "score": 4
}
```

---

### 2. POST `/custom-prompt`
**Description**: Sends a custom prompt to the AI model with configurable parameters for flexible interactions.

#### Request Schema
```json
{
  "prompt": "string (minimum 10 characters)",
  "max_tokens": "integer (default: 500)",
  "temperature": "float (default: 0.7)"
}
```

**Required Fields**:
- `prompt`: Custom prompt text to send to AI model

**Optional Fields**:
- `max_tokens`: Maximum response length (50-4000 tokens, default: 500)
- `temperature`: AI creativity setting (0.0-2.0, default: 0.7)
  - Lower values (0.0-0.3): More focused, deterministic responses
  - Higher values (0.7-2.0): More creative, varied responses

#### Response Schema
```json
{
  "response": "string",
  "tokens_used": "integer"
}
```

**Response Fields**:
- `response`: The AI model's response to the custom prompt
- `tokens_used`: Total number of tokens consumed (input + output)

#### Example Request
```bash
curl -X POST "http://localhost:8000/custom-prompt" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain the key components of emotional intelligence in leadership",
    "max_tokens": 300,
    "temperature": 0.5
  }'
```

#### Example Response
```json
{
  "response": "Emotional intelligence in leadership encompasses four key components: 1) Self-awareness - understanding your own emotions and their impact; 2) Self-regulation - managing emotions effectively under pressure; 3) Social awareness - reading others' emotions and organizational dynamics; 4) Relationship management - influencing and inspiring others through emotional connection. Leaders with high EQ create psychologically safe environments, make better decisions by considering emotional factors, and build stronger team cohesion.",
  "tokens_used": 145
}
```

---

## Error Responses

### HTTP Status Codes
- `400`: Bad Request - Invalid input data
- `422`: Validation Error - Request doesn't meet schema requirements
- `500`: Internal Server Error - Unexpected server error
- `503`: Service Unavailable - AI service unavailable

### Error Response Format
```json
{
  "detail": "Error description"
}
```

### Example Error Response
```json
{
  "detail": "AI service unavailable: API rate limit exceeded"
}
```

---

## Configuration

### Environment Variables
- `OPENAI_API_KEY`: Required OpenAI API key for GPT-4 Turbo access

### AI Model
- **Model**: GPT-4 Turbo
- **Purpose**: High-quality EQ assessment and general AI interactions

---

## Running the Server

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variable
export OPENAI_API_KEY="your_openai_api_key"

# Run the server
uvicorn behavioural_eval_service:app --reload

# Server will be available at: http://localhost:8000
# API documentation: http://localhost:8000/docs
```

---

## Use Cases

### EQ Assessment (`/evaluate`)
- Behavioral interview evaluation
- Leadership competency assessment
- Performance review scoring
- Training program evaluation

### Custom AI Interactions (`/custom-prompt`)
- Generate EQ-related content
- Create assessment questions
- Analyze organizational scenarios
- Provide coaching insights
- Generate training materials

---

## Rate Limits & Costs
- Dependent on OpenAI API limits and pricing
- Monitor token usage via `tokens_used` field in responses
- Implement appropriate rate limiting for production use