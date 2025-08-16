# EQ Assessment System

A comprehensive Emotional Intelligence (EQ) assessment system for leadership teams, managers, and executives.

## Features

### 1. Question Generation (`eq_generator_unified.py`)
- Generates multiple question types: Likert, Forced-Choice, SJT (Situational Judgment Test), and Behavioral
- Vietnamese language support
- Reduces "fake-good" bias and social desirability
- Based on comprehensive EQ frameworks

### 2. Behavioral Evaluation Service (`behavioural_eval_service.py`)
- FastAPI-based REST API for evaluating behavioral responses
- OpenAI GPT-4 integration for intelligent scoring
- STAR method evaluation (Situation, Task, Action, Result)
- Custom prompt endpoint for flexible AI interactions

## Quick Start

### Prerequisites
- Python 3.11+
- OpenAI API key
- Gemini API key (for question generation)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/aehuspham-sotatek/eq-assessment-system.git
cd eq-assessment-system
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env file with your API keys
```

### Running the Behavioral Evaluation Service

```bash
uvicorn behavioural_eval_service:app --reload
```

The API will be available at `http://localhost:8000`

### API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.

#### Endpoints:

- `POST /evaluate` - Evaluate behavioral responses using EQ scoring rubric
- `POST /custom-prompt` - Send custom prompts to AI model

### Generating EQ Questions

```bash
python eq_generator_unified.py
```

## Deployment

### Railway (Recommended)

1. Connect your GitHub repository to Railway
2. Set environment variables:
   - `OPENAI_API_KEY`
   - `GEMINI_API_KEY`
3. Deploy automatically via GitHub Actions

### Docker

```bash
docker build -t eq-assessment .
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key eq-assessment
```

## Project Structure

```
├── behavioural_eval_service.py  # FastAPI service for evaluation
├── eq_generator_unified.py      # Question generation system
├── frameworks_eq_data.jsonl     # EQ framework data
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Docker configuration
├── railway.json                # Railway deployment config
└── .github/workflows/deploy.yml # CI/CD pipeline
```

## EQ Framework

The system is based on comprehensive EQ frameworks covering:

- **Tự nhận thức bản thân** (Self-Awareness)
- **Tự quản lý** (Self-Management)  
- **Nhận thức xã hội** (Social Awareness)
- **Quản lý mối quan hệ** (Relationship Management)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - see LICENSE file for details