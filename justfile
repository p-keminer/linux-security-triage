set positional-arguments
set quiet
set no-exit-message

scripts_dir := "./scripts/development"

# Show available development commands
default:
    @just --list

# Set up development environments
setup *args:
    "{{scripts_dir}}/setup.sh" "$@"

# Synchronize development environments
sync *args:
    "{{scripts_dir}}/sync.sh" "$@"

# Validate source code and run tests
validate *args:
    "{{scripts_dir}}/validate.sh" "$@"

# Format source code and apply safe fixes
validate-packages:
    "{{scripts_dir}}/validate-packages.sh"

# Check dependency versions
versions:
    "{{scripts_dir}}/pip-versions.sh"

# Build distribution packages
format *args:
    "{{scripts_dir}}/format.sh" "$@"

# Validate distribution packages
build:
    "{{scripts_dir}}/build.sh"

tests:
    python -m pytest

live-tests:
    python -m pytest --live -m live

all-tests:
    python -m pytest --live


# Build and validate distribution packages
packages: build validate-packages

# Run complete project validation
check-all: validate packages