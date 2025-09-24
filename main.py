import os
import sys
from functions.get_files_info import *
from google import genai
from google.genai import types
from dotenv import load_dotenv

q = "'"
system_prompt = system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_run_python_file,
        schema_write_file
    ]
)

def main(): 
    load_dotenv()
    verbose = "--verbose" in sys.argv
    args = []
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            args.append(arg)
    if not args:
        print("AI Code Assistant")
        print('\nUsage: python main.py "your prompt here" [--verbose]')
        print('Example: python main.py "How do I fix the calculator?"')
        sys.exit(1)

    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    user_prompt = " ".join(args)

    if verbose:
        print(f"User prompt: {user_prompt}")
    messages = [
    types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]
    i = 0
    try:
        while i < 20:
            response = generate_content(client,messages,verbose)
            if isinstance(response,str):
                print(f"{response}")
                break
            i += 1
    except OSError as e:
        print(f"Error: {e}")
    
    
    


def generate_content(client, messages,verbose):
    content = client.models.generate_content(model="gemini-2.0-flash-001",contents=messages,config=types.GenerateContentConfig(
       tools=[available_functions],system_instruction=system_prompt)) 
    if verbose:
        print("Prompt tokens:", content.usage_metadata.prompt_token_count)
        print("Response tokens:", content.usage_metadata.candidates_token_count)

    if not content.function_calls:
        return content.text
    for c in content.candidates:
        messages.append(types.Content(role="model",parts=c.content.parts))
    function_responses = []
    for f in content.function_calls:
        result = call_function(f,verbose)
        if (
            not result.parts
            or not result.parts[0].function_response
        ):
            raise Exception("empty function call result")
        if verbose:
            print(f"-> {result.parts[0].function_response.response}")
        function_responses.append(result.parts[0])
        messages.append(types.Content(role="user",parts=[types.Part(text=result.parts[0].function_response.response['result'])]))
    if not function_responses:
        raise Exception("no function responses generated, exiting.")
    


if __name__ == "__main__":
    main()



