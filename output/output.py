import pathlib
import sys

# FILE OUTPUT







def output(*out, dateiname):

    path = pathlib.Path(dateiname)

    if path.is_dir():
       sys.exit("Output must be a file path, not a directory.") 

    try:
        path.parent.mkdir(exist_ok=True, parents=True)
        with open(dateiname, "w", encoding="utf-8") as datei:
            for outs in out:
                datei.write(outs)
    except PermissionError as e:
        print(e)
        sys.exit(f"No Output was written to {dateiname}")
    except OSError as e:
        print(e)
        sys.exit(f"No Output was written to {dateiname}")

    print_file_output(dateiname)


# TERMINAL OUTPUT

def print_section(title):
        out = "\n"+"="*20+f" {title} "+"="*20+"\n"
        print(out)

def print_output(result):
    commandline = (
            result.metadata.username + "@"
            + result.metadata.hostname + ":"
            + result.metadata.path + "$"
    )

    print(result.timestamp)
    for collections in result.raw:
        print_section(collections.title)
        for results in collections.results:
            out = f"""\n{commandline} {" ".join(results.command)}\n
stdout:\n{results.stdout.decode("utf-8", errors="replace")}\n
stderr:\n{results.stderr.decode("utf-8", errors="replace")}\n
error:\n{results.error}"""
            print(out)

def print_file_output(dateiname):

    print()
    print("-"*42)
    print(f"OUTPUT: written to {dateiname}\n")
