def erase_inline_comments(line):
    return line.split("#", 1)[0].split(";", 1)[0].strip()