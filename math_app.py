import math
import os
import re
import traceback

import numexpr
import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import tool
from langchain_community.utilities import WikipediaAPIWrapper

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_LLM_MODEL = "baidu/ernie-5.5-flash-preview:free"


def get_secret(name):
    """Read a setting from Streamlit secrets, falling back to environment variables / .env."""
    try:
        value = st.secrets.get(name)
    except Exception:  # st.secrets raises when no secrets.toml exists
        value = None
    return value or os.getenv(name)


def describe_api_error(exc: Exception, _depth: int = 0) -> str | None:
    """Plain-language message for common OpenRouter/API failures, or None if it's something else.

    Also checks the wrapped cause (__cause__ / __context__), since LangGraph or the agent may
    re-raise the original API error inside another exception.
    """
    status = getattr(exc, "status_code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    name = " ".join(cls.__name__ for cls in type(exc).__mro__)  # class name plus base classes
    if status == 429 or "RateLimit" in name:
        return ("The AI service is busy right now: the shared free quota has been used up. "
                "Please try again in a few minutes, or paste your own OpenRouter API key in the sidebar.")
    if status in (401, 403) or "Authentication" in name or "PermissionDenied" in name:
        return "The OpenRouter API key was rejected. Check the key in the sidebar or the app's secrets."
    if status == 402 or "InsufficientCredits" in name:
        return "The OpenRouter account is out of credits for this model. Try again later or use your own key."
    if status in (502, 503) or "APIConnection" in name or "APITimeout" in name or "InternalServer" in name:
        return "The AI service didn't respond. Please try again in a moment."
    inner = exc.__cause__ or exc.__context__
    if _depth < 2 and inner is not None and inner is not exc:
        return describe_api_error(inner, _depth + 1)
    return None


def show_api_error(exc: Exception) -> None:
    """Show a failed AI request in the page instead of Streamlit's uncaught-exception box."""
    message = describe_api_error(exc)
    if message:
        print(f"AI request failed: {exc!r}")
        st.warning(message)
    else:
        traceback.print_exception(exc)
        st.error("Sorry, something went wrong while answering. Please try again.")
        with st.expander("Technical details"):
            st.code("".join(traceback.format_exception(exc)), language=None)


def strip_think(text):
    """Remove any <think>...</think> reasoning block a reasoning model may put in its reply."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


LLM_MODEL = get_secret("OPENROUTER_MODEL") or DEFAULT_LLM_MODEL

# Set up Streamlit app
st.set_page_config(page_title="Text to Math Problem Solver and Data Search Assistant")
st.title("Text to Math Problem Solver using ERNIE via OpenRouter")

# OpenRouter API Key: from secrets / environment, else from the sidebar
# The app's own key (secrets / env) is the default; a key typed in the sidebar overrides it.
default_api_key = get_secret("OPENROUTER_API_KEY")
user_api_key = st.sidebar.text_input(
    label="OpenRouter API Key (optional)" if default_api_key else "OpenRouter API Key",
    type="password",
    help="Optional: use your own key. Leave empty to use the app's built-in key." if default_api_key else None,
).strip()
openrouter_api_key = user_api_key or default_api_key
if user_api_key:
    st.sidebar.caption("Using your OpenRouter API key.")
elif default_api_key:
    st.sidebar.caption("Using the app's built-in OpenRouter key.")
if not openrouter_api_key:
    st.info("Please enter your OpenRouter API Key to continue")
    st.stop()

# Initialize the LLM through OpenRouter's OpenAI-compatible API (create_agent needs a tool-calling model)
llm = ChatOpenAI(model=LLM_MODEL, api_key=openrouter_api_key, base_url=OPENROUTER_BASE_URL)

# Initialize Tools
wikipedia_wrapper = WikipediaAPIWrapper()


@tool("Wikipedia", description="A tool for searching Wikipedia to find information.")
def wikipedia_tool(query: str) -> str:
    return wikipedia_wrapper.run(query)


# Initialize Math Tool (replaces LLMMathChain: evaluates the expression safely with numexpr, no eval)
def evaluate_expression(expression: str) -> str:
    local_dict = {"pi": math.pi, "e": math.e}
    output = str(numexpr.evaluate(expression.strip(), global_dict={}, local_dict=local_dict))
    return re.sub(r"^\[|\]$", "", output)


@tool(
    "Calculator",
    description="A tool for evaluating a single numeric math expression, e.g. '37593 * 67' or '(2 + 3) ** 2 / sqrt(16)'.",
)
def calculator(expression: str) -> str:
    try:
        return evaluate_expression(expression)
    except Exception as e:
        return f"Could not evaluate '{expression}': {e}. Provide a single valid numeric expression."

# Math Problem Tool
prompt = """
You are an agent tasked with solving the user's mathematical question. Logically arrive at the solution and display it step-by-step for the question below.
Question: {question}
Answer:
"""

prompt_template = PromptTemplate(
    input_variables=["question"],
    template=prompt
)

chain = prompt_template | llm | StrOutputParser()


@tool("Reasoning", description="A tool for solving math problems using logical reasoning.")
def reasoning_tool(question: str) -> str:
    return strip_think(chain.invoke({"question": question}))


# Initialize Agent
assistant_agent = create_agent(
    model=llm,
    tools=[wikipedia_tool, calculator, reasoning_tool],
    system_prompt=(
        "You are a helpful math assistant. Solve the user's question step by step. "
        "Use the Calculator tool for numeric expressions, the Reasoning tool for word problems "
        "that need logical reasoning, and the Wikipedia tool to look up facts. "
        "Finish with a clear final answer."
    ),
)


def run_agent(user_ques):
    result = assistant_agent.invoke({"messages": [HumanMessage(content=user_ques)]})
    return strip_think(result["messages"][-1].text), result["messages"]


def show_intermediate_steps(messages):
    """Show tool calls and tool results (replaces StreamlitCallbackHandler, which targets legacy agents)."""
    steps = [m for m in messages if isinstance(m, ToolMessage) or (isinstance(m, AIMessage) and m.tool_calls)]
    if not steps:
        return
    with st.expander("Intermediate steps", expanded=False):
        for m in steps:
            if isinstance(m, AIMessage):
                for tc in m.tool_calls:
                    st.markdown(f"**Tool call:** `{tc['name']}` with input `{tc['args']}`")
            else:
                st.markdown(f"**{m.name} result:**")
                st.text(str(m.content))

# Initialize Session State for Messages
if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {"role": "assistant", "content": "Hi, I'm a Math ChatBot who can solve any math problem!"}
    ]

# Display Previous Messages
for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

# Function to Generate Response
def generate_response(user_ques):
    try:
        return run_agent(user_ques)[0]
    except Exception as e:
        return describe_api_error(e) or f"An error occurred: {str(e)}"

# User Interaction
question = st.text_area("Enter the Question")
if st.button("Find the Answer"):
    if question:
        st.chat_message("user").write(question)
        try:
            with st.spinner("Generating response..."):
                response, agent_messages = run_agent(question)
        except Exception as e:
            # Rate limit, bad key, outage...: show a message and keep the app usable (nothing saved to history)
            show_api_error(e)
        else:
            show_intermediate_steps(agent_messages)

            # Add the question and the answer to session state
            st.session_state.messages.append({"role": "user", "content": question})
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.chat_message("assistant").write(response)
    else:
        st.warning("Please enter a question.")