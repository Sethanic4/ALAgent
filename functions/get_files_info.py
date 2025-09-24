import os
import subprocess
from google.genai import types
MAX_CHARS = 10000

def get_files_info(working_directory, directory="."):
   
    ab_path_dir = os.path.abspath(os.path.join(working_directory,directory))
    ab_path_work = os.path.abspath(working_directory)
    if not ab_path_dir.startswith(ab_path_work):
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
    if not os.path.isdir(ab_path_dir):
        return f'Error: "{directory}" is not a directory'
    result = []
    try:
        for file in os.listdir(ab_path_dir):
            full_path = os.path.join(ab_path_dir,file)
            if os.path.isfile(full_path):
                filesize = os.path.getsize(full_path)
            elif os.path.isdir(full_path):
                filesize = 0
                for dirpath, dirnames, filenames in os.walk(full_path):
                    for f in filenames:
                        fp = os.path.join(dirpath,f)
                        if os.path.isfile(fp):
                            filesize += os.path.getsize(fp)
            placeholder = (f"- {file}: file_size={filesize} is_dir={os.path.isdir(full_path)}")
            result.append(placeholder)
    except Exception as e :
        print(f"Error {e}")
    return "\n".join(result)

def get_file_content(working_directory, file_path):
    truncated = False
    file_content_string = ""
    ab_path_dir = os.path.abspath(os.path.join(working_directory,file_path))
    ab_path_work = os.path.abspath(working_directory)
    if not ab_path_dir.startswith(ab_path_work):
        return f'Error: Cannot list "{file_path}" as it is outside the permitted working directory'
    if not os.path.isfile(ab_path_dir):
        return f'Error: "{file_path}" is not a file'
    try:
        with open(ab_path_dir,"r") as f:
            chars_read = 0
            while chars_read < MAX_CHARS:
                chunk = f.read(1024)
                if not chunk:
                    break
                file_content_string += chunk
                chars_read += len(chunk)
                if chars_read >= MAX_CHARS:
                    truncated = True
    except OSError as e:
        print(f"Error: could not read file {file_path}. {e}")
        file_content_string = ""
        truncated = False
    if truncated:
        file_content_string = file_content_string[:MAX_CHARS]
        file_content_string += f'[... File "{file_path}" truncated at 10000 characters]'

    return file_content_string

def write_file(working_directory, file_path, content):
    ab_path_dir = os.path.abspath(os.path.join(working_directory,file_path))
    ab_path_work = os.path.abspath(working_directory)
    if not ab_path_dir.startswith(ab_path_work):
        return f'Error: Cannot list "{file_path}" as it is outside the permitted working directory'
    if not os.path.exists(ab_path_dir):
        if not os.path.exists(ab_path_work):
            os.makedirs(ab_path_work)
        with open(ab_path_dir,"w") as f:
            f.write(content)
            return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    try:
        with open(ab_path_dir,'w') as f:
            f.write(content)
            return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except:
        return f'Error. Could not write to "{file_path}"'

def run_python_file(working_directory, file_path, args=[]):
    try:
        ab_path_dir = os.path.abspath(os.path.join(working_directory,file_path))
        ab_path_work = os.path.abspath(working_directory)
        if not ab_path_dir.startswith(ab_path_work):
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        if not os.path.exists(ab_path_dir):
            return f'Error: File "{file_path}" not found.'
        if not file_path.endswith(".py") :
            return f'Error: "{file_path}" is not a Python file.'
        result_args = ["python",ab_path_dir]
        for i in args:
            result_args.append(i)
        result = subprocess.run(
            result_args,
            capture_output=True,
            text=True,
            check=True,
            timeout=30
            )
        if  not result.stdout and  not result.stderr:
            return "No output produced."
        final_result = f'STDOUT:{result.stdout} STDERR:{result.stderr}'
        if not result.returncode == 0:
            final_result += f"Process exited with code {result.returncode}"
    except OSError as e:
        return f'Error: executing Python file: {e}'
    return final_result

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Reads the first 10k characters in a given file, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The name of the file or path to it. Combines with the working directory to form an absolute path to the file",
            ),
        },
    ),
)

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs python file with associated arguements, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The name of the file or path to it. Combines with the working directory to form an absolute path to the file",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                description="A list of arguements for the described function provided in a list",
                items=types.Schema(
                    type=types.Type.STRING,)
            ),
        },
    ),
)

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Overwrites a file with the provided contents or creates the file if it didn't exist, constrained to the working directory",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The name of the file or path to it. Combines with the working directory to form an absolute path to the file",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The content provided to overwrite the file with",
            ),
        },
    ),
)

def call_function(function_call_part, verbose=False):
    my_args = function_call_part.args
    my_args['working_directory'] = './calculator'
    
    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f"Calling function: {function_call_part.name}")
    match function_call_part.name:
        case "write_file":
            result = write_file(**my_args)
            return types.Content(
                role="tool",
                parts=[
                    types.Part.from_function_response(
                        name=function_call_part.name,
                        response={"result": result},
                    )
                ],
            )
        case "run_python_file":
            result = run_python_file(**my_args)
            return types.Content(
                role="tool",
                parts=[
                    types.Part.from_function_response(
                        name=function_call_part.name,
                        response={"result": result},
                    )
                ],
            )
        case "get_file_content":
            result = get_file_content(**my_args)
            return types.Content(
                role="tool",
                parts=[
                    types.Part.from_function_response(
                        name=function_call_part.name,
                        response={"result": result},
                    )
                ],
            )
        case "get_files_info":
            result = get_files_info(**my_args)
            return types.Content(
                role="tool",
                parts=[
                    types.Part.from_function_response(
                        name=function_call_part.name,
                        response={"result": result},
                    )
                ],
            )
        case _:
            return types.Content(
                role="tool",
                parts=[
                    types.Part.from_function_response(
                        name=function_call_part.name,
                        response={"error": f"Unknown function: {function_call_part.name}"},
                    )
                ],
            )
    return ""