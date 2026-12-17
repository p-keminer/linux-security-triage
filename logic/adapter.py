import sys
import subprocess

import output.output as output

def run_collection(head, commands, sudo=False):

    if not (isinstance(commands, list) or all(isinstance(command, list) for command in commands)):
        sys.exit("Expected commands in the form: [[...], [...], ...]")

    header = output.print_section(head)
    out = []
    out.append(header)
    for command in commands:
        out.append(execute_command(command, " ".join(command), sudo))

    return out

def execute_command(command, title, sudo=False):

    timeout = 10 if sudo else 3
    try:
        result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True,
                timeout=timeout
                ) 
    except FileNotFoundError:
        return output.print_output(title, f'{" ".join(command)} not found!')
    except subprocess.CalledProcessError as e:
        return output.print_output(title, e.stderr)
    except subprocess.TimeoutExpired:
        return output.print_output(title, f'{" ".join(command)} Timeout!')
    else:
        return output.print_output(title, result.stdout)