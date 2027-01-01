import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("ci-debian", "ci-ubuntu", "ci-rocky")


def run_checked(argv, **kwargs):
    result = subprocess.run(argv, capture_output=True, check=False, **kwargs)  # noqa: S603
    assert result.returncode == 0, (result.stdout, result.stderr)


def local_transport(mock_bin, tmp_path, rsync):
    fake_ssh = mock_bin / "ssh"
    fake_ssh.write_text(
        '#!/bin/bash\ncd -- "$SYNC_TEST_ROOT/vms/${1#ci@}" || exit\nexec /bin/sh -c "$2"\n'
    )
    fake_rsync = mock_bin / "rsync"
    fake_rsync.write_text(
        "#!/bin/bash\n"
        'args=("$@")\n'
        "index=$(($# - 1))\n"
        "destination=${args[index]#ci@}\n"
        'args[index]="$SYNC_TEST_ROOT/vms/${destination%%:*}/${destination#*:}"\n'
        'exec "$SYNC_TEST_RSYNC" "${args[@]}"\n'
    )
    fake_ssh.chmod(0o700)
    fake_rsync.chmod(0o700)
    return {
        **os.environ,
        "PATH": f"{mock_bin}:{os.environ['PATH']}",
        "SYNC_TEST_ROOT": str(tmp_path),
        "SYNC_TEST_RSYNC": rsync,
    }


def test_vm_sync_removes_only_unchanged_files_from_its_previous_transfer(
    tmp_path,
):
    tools = {name: shutil.which(name) for name in ("bash", "git", "rsync")}
    if not all(tools.values()):
        pytest.skip("Bash, Git and rsync are required for the sync test")

    repo = tmp_path / "source"
    scripts = repo / "scripts/development"
    mock_bin = tmp_path / "bin"
    mock_bin.mkdir()
    scripts.mkdir(parents=True)
    shutil.copytree(ROOT / "scripts/development/lib", scripts / "lib")
    shutil.copy2(ROOT / "scripts/development/sync_vms.sh", scripts)
    shutil.copy2(ROOT / ".gitignore", repo)
    (repo / "src/linux_security_triage").mkdir(parents=True)
    (repo / "pyproject.toml").touch()
    run_checked([tools["git"], "init", "-q", str(repo)])

    environment = local_transport(mock_bin, tmp_path, tools["rsync"])

    source = repo / "src/linux_security_triage"
    stale_name = "removed\nmodule.py"
    (source / stale_name).write_text("stale")
    (source / "edited.py").write_text("original")
    (source / "replaced").mkdir()
    (source / "replaced/old.py").write_text("stale")
    old_link = source / "removed-link"
    old_link.symlink_to(stale_name)
    sync = [tools["bash"], str(scripts / "sync_vms.sh")]

    for host in HOSTS:
        destination = tmp_path / "vms" / host / "linux-security-triage"
        destination.mkdir(parents=True)
        for directory in (".venv-312", "exports", "logs", "src"):
            (destination / directory).mkdir()
            (destination / directory / "vm-only").write_text("keep")

    run_checked(sync, env=environment)

    (source / stale_name).unlink()
    (source / "edited.py").unlink()
    (source / "replaced/old.py").unlink()
    old_link.unlink()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "old.py").write_text("stale")

    for host in HOSTS:
        vm_source = (
            tmp_path
            / "vms"
            / host
            / "linux-security-triage/src/linux_security_triage"
        )
        (vm_source / "edited.py").write_text("edited on VM")
        (vm_source / "replaced/old.py").unlink()
        (vm_source / "replaced").rmdir()
        (vm_source / "replaced").symlink_to(outside, target_is_directory=True)

    run_checked(sync, env=environment)

    for host in HOSTS:
        destination = tmp_path / "vms" / host / "linux-security-triage"
        vm_source = destination / "src/linux_security_triage"
        assert not (vm_source / stale_name).exists()
        assert not (vm_source / "removed-link").is_symlink()
        assert (vm_source / "edited.py").read_text() == "edited on VM"
        assert (vm_source / "replaced").is_symlink()
        for directory in (".venv-312", "exports", "logs", "src"):
            assert (destination / directory / "vm-only").read_text() == "keep"
    assert (outside / "old.py").read_text() == "stale"
