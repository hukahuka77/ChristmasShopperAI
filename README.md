# Christmas Shopper AI 🎄

An AI agent that helps you plan and execute your Christmas shopping.

## Features
- **Gift Ideation**: Uses LLMs to generate personalized gift suggestions based on recipient interests.
- **Smart Searching**: Uses Playwright to find real products on Amazon.
- **Human-in-the-loop**: You approve every purchase before it happens.
- **Automated Carting**: Adds approved items to your Amazon cart.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. Create a `.env` file with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_key_here
   ```

3. Create a `recipients.yaml` file (see example).

4. Run the shopper:
   ```bash
   python main.py
   ```
