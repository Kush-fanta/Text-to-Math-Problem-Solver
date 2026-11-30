---

# Math Problem Solver and Data Search Assistant

This project is a Streamlit-based web application that uses LangChain with Baidu's ERNIE model (served through OpenRouter) to solve mathematical problems and search for information using Wikipedia. The application is designed to provide step-by-step solutions to math problems and assist with data searches.

## Features

- **Math Problem Solver**: Solves mathematical problems using logical reasoning and step-by-step solutions.
- **Wikipedia Search**: Searches Wikipedia for information related to the user's query.
- **Interactive Chat Interface**: Provides an interactive chat interface for user queries and responses.

## Prerequisites

Before running the project, ensure you have the following installed:

- Python 3.11 or higher
- An OpenRouter API key (https://openrouter.ai/keys)

## Installation

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/Kush-fanta/Text-to-Math-Problem-Solver.git
   cd Text-to-Math-Problem-Solver
   ```

2. **Create a Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Add your API key** (optional): see [Secrets](#secrets) below. If no key is configured, the app asks for one in the sidebar.

## Tech Stack

- **Frontend:** Streamlit
- **Agent:** LangChain 1.x `create_agent` with Calculator (numexpr), Reasoning and Wikipedia tools
- **LLM:** `baidu/ernie-5.5-flash-preview:free` via [OpenRouter](https://openrouter.ai) (OpenAI-compatible API, `langchain-openai`); override with `OPENROUTER_MODEL`

## Secrets

The app reads these keys, first from Streamlit secrets and then from environment variables (a local `.env` file is loaded too):

| Key | Required | Purpose |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | Yes (or enter it in the sidebar) | OpenRouter API key |
| `OPENROUTER_MODEL` | No | OpenRouter model ID; defaults to `baidu/ernie-5.5-flash-preview:free` |

- **Locally:** copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your key (or copy `.env.example` to `.env`). Both files are git-ignored.
- **Streamlit Community Cloud:** open your app's **App settings → Secrets** and paste the same `KEY = "value"` lines.

## Running the Application Locally

1. **Activate the Virtual Environment**:
   ```bash
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

2. **Run the Streamlit App**:
   ```bash
   streamlit run math_app.py
   ```

3. **Access the Application**:
   Open your web browser and go to `http://localhost:8501` to interact with the Math Problem Solver and Data Search Assistant.

## Usage

1. **Enter OpenRouter API Key**:
   - If `OPENROUTER_API_KEY` is not set in secrets, enter your OpenRouter API key in the sidebar.

2. **Ask a Question**:
   - Enter your mathematical question or search query in the text area.
   - Click the "Find the Answer" button to get the solution or information.

3. **View Results**:
   - The application will display the solution or search results in the chat interface.

## Deployment

### Deploying on Streamlit Cloud

1. **Update `requirements.txt`**:
   - Ensure all dependencies in `requirements.txt` are valid and correctly spelled. For example:
     ```plaintext
     streamlit>=1.40,<2
     langchain>=1.5,<2
     langchain-core>=1.8,<2
     langchain-community>=0.4,<0.5
     langchain-openai>=1.8,<2
     python-dotenv>=1.0,<2
     wikipedia>=1.4,<2
     numexpr>=2.10,<3
     ```

2. **Push Changes to GitHub**:
   - Commit and push your changes to the repository:
     ```bash
     git add requirements.txt
     git commit -m "Fix dependency issues"
     git push origin main
     ```

3. **Deploy on Streamlit**:
   - Go to [Streamlit Cloud](https://streamlit.io/cloud) and deploy your app by connecting your GitHub repository.
   - Add `OPENROUTER_API_KEY` under **App settings → Secrets** (see [Secrets](#secrets)).

4. **Monitor Logs**:
   - If the deployment fails, check the logs in the Streamlit Cloud dashboard for detailed error messages.

## Dependencies

The project relies on the following Python packages:

- `streamlit`
- `langchain` (1.x, `create_agent`)
- `langchain-core`
- `langchain-openai` (OpenRouter via its OpenAI-compatible API)
- `python-dotenv`
- `langchain-community` (Wikipedia wrapper)
- `wikipedia`
- `numexpr` (safe expression evaluation for the Calculator tool)

For a complete list of dependencies, refer to the `requirements.txt` file.

## Acknowledgments

- OpenRouter for providing the API, and Baidu for the ERNIE model.
- LangChain for the framework.
- Streamlit for the web interface.

---
