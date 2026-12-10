"""One-off verification of the signed archive and native catalog on macOS."""

import importlib.util
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time


# Pin the released source independently of the ephemeral workflow commit.
APPROVED = "6cba611a1bcabb5e0707b41c4022dd117fa73874"
# Use a native caller-provided fixture directory and the verified CLI.
root, codex = (Path(arg).resolve(strict=True) for arg in sys.argv[1:])
# Keep the baseline and released bundles separate.
source = root / "source-0612"
# Use the archive extracted by the workflow after signature validation.
candidate = root / "sabas-candidate"
# Reuse the bundle's bounded app-server protocol reader.
spec = importlib.util.spec_from_file_location("diagnostic", candidate / "scripts/Diagnose-CodexHooks.py")
# Load the reviewed helper from the exact published archive.
diagnostic = importlib.util.module_from_spec(spec)
# The import does not invoke its main entry point.
spec.loader.exec_module(diagnostic)


def require(condition, label):
    """Keep test failures distinct from timeouts and missing prerequisites."""
    # A missing property is a failed check.
    if not condition:
        # Surface only the fixed diagnostic label.
        raise RuntimeError(label)


def catalogue(environment, cwd):
    """Read the real Codex skill catalogue without starting inference."""
    # Catalog discovery requires no GitHub credentials or model API key.
    local = {key: value for key, value in environment.items()
             if key not in {"GH_TOKEN", "GITHUB_TOKEN", "OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_ACCESS_TOKEN"}}
    # Run the authenticated-by-checksum native CLI in the isolated fixture.
    with subprocess.Popen([str(codex), "app-server", "--disable", "plugins"], cwd=cwd, env=local,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        # Bound both line size and total queued messages using the shipped reader.
        inbox = queue.Queue(maxsize=128)
        # Forward protocol lines without saving or printing their raw fields.
        reader = threading.Thread(target=diagnostic.collect_lines, args=(process.stdout, inbox), daemon=True)
        # Start receiving before the handshake.
        reader.start()
        # Bound catalog discovery for each native process.
        deadline = time.monotonic() + 40

        def send(message):
            """Write one JSON Lines frame."""
            # JSON encoding avoids interpolating paths as program text.
            process.stdin.write((json.dumps(message) + "\n").encode())
            # Flush before waiting for a response.
            process.stdin.flush()

        try:
            # Introduce the disposable client without starting a turn.
            send({"id": 1, "method": "initialize",
                  "params": {"clientInfo": {"name": "sabas-mac-probe", "version": "0.6.13"}}})
            # Limit response processing to the expected request identifiers.
            diagnostic.receive(inbox, 1, deadline)
            # Complete the local handshake.
            send({"method": "initialized"})
            # Force an actual scan of skill state for the fixture.
            send({"id": 2, "method": "skills/list", "params": {"cwds": [str(cwd)], "forceReload": True}})
            # Return only typed data from the runtime.
            entry, = diagnostic.receive(inbox, 2, deadline)["data"]
            # Reject parse errors in the native catalogue.
            require(not entry["errors"], "Native catalog reports skill errors")
            # Emit names only later through assertions.
            return {skill["name"] for skill in entry["skills"] if skill.get("enabled", True)}
        finally:
            # Stop only the app-server process started by this test.
            process.kill()
            # Reap the child before changing the profile files.
            process.wait(timeout=5)


def run_ps(environment, path, *args):
    """Invoke an installer with structured, fixed arguments."""
    # The runner has no access to the user's normal profiles.
    subprocess.run(["pwsh", "-NoProfile", "-File", str(path), *args], env=environment,
                   check=True, timeout=360)


def check_symlink_regression():
    """Distinguish a release fixture defect from a runtime discovery failure."""
    # Create an actual physical temporary directory in the isolated runner.
    physical = root / "temp-physical"
    # Keep both the link and its destination inside the test root.
    physical.mkdir()
    # Reproduce the macOS default pattern of aliased temporary directories.
    alias = root / "temp-alias"
    # The test never points at a user or system path.
    alias.symlink_to(physical, target_is_directory=True)
    # Override inherited temporary directory choices without editing the ZIP.
    environment = dict(os.environ, TMPDIR=str(alias), TMP=str(alias), TEMP=str(alias))
    # Run the published diagnostic test under the symlink.
    original = subprocess.run([sys.executable, "-B", str(candidate / "tests/test_codex_hook_diagnostic.py")],
                              env=environment, capture_output=True, text=True, timeout=60)
    # Confirm the released failure matches the narrow synthetic RPC fixture.
    require(original.returncode and "test_only_read_only_rpc_methods" in original.stderr
            and "app-server closed before reply" in original.stderr, "Expected symlink failure not reproduced")
    # Compare against the one-line test correction on the temporary branch.
    repaired = Path(__file__).with_name("test_codex_hook_diagnostic.py")
    # Keep the original ZIP and installer unmodified.
    subprocess.run([sys.executable, "-B", str(repaired)], env=environment, check=True, timeout=60)
    # Report the specific failure and corrected fixture separately.
    print("MACOS_TMPDIR_REGRESSION original=FAIL test_fixture_fix=PASS", flush=True)


def lifecycle(flow):
    """Verify one isolated Codex install and removal flow."""
    # Allocate a unique test profile for each path.
    fixture = root / flow
    # Set the exact home read by the portable PowerShell installer.
    home = fixture / "home"
    # Keep hooks and chat state away from the runner's default profile.
    codex_home = fixture / "codex"
    # Use a distinct test repository for native discovery.
    repo = fixture / "git"
    # Add an unrelated skill in the same directory the installer manages.
    foreign = home / ".agents/skills/sabas-probe-foreign/SKILL.md"
    # Create and protect fixture paths from cross-flow overlap.
    foreign.parent.mkdir(parents=True)
    # Provision the independent Codex home.
    codex_home.mkdir()
    # Write a non-executable skill sentinel.
    foreign.write_text("---\nname: sabas-probe-foreign\ndescription: Synthetic fixture\n---\nFixture.\n",
                       encoding="utf-8")
    # Store only synthetic Codex configuration and instructions.
    config = codex_home / "config.toml"
    # Disable telemetry in this fixture profile.
    config.write_text("[analytics]\nenabled = false\n", encoding="utf-8")
    # Verify unrelated instructions survive managed block removal.
    agents = codex_home / "AGENTS.md"
    # Keep the unrelated text unique and identifiable.
    agents.write_text("FOREIGN_SYNTHETIC_INSTRUCTIONS\n", encoding="utf-8")
    # Seed one foreign hook, which is inventoried but never invoked.
    foreign_hook = {"type": "command", "command": "echo FOREIGN_SYNTHETIC_HOOK"}
    # Store the user configuration in a separate fixture home.
    hook_file = codex_home / "hooks.json"
    # Use the documented simple shape of a Stop hook group.
    hook_file.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [foreign_hook]}]}}), encoding="utf-8")
    # Compare unrelated bytes after installation and removal.
    before = {path: path.read_bytes() for path in (foreign, config)}
    # Use a physical temporary directory for the documented 0.6.13 workaround.
    temporary = fixture / "tmp"
    # Keep temporary writes within this installation's disposable scope.
    temporary.mkdir()
    # Normalize the path before passing it to Python and PowerShell.
    physical_temp = str(temporary.resolve())
    # Supply explicit local homes and leave the installer unattended.
    environment = dict(os.environ, HOME=str(home), CODEX_HOME=str(codex_home),
                       SABAS_SECURE_BACKUP_ROOT=str(fixture / "backups"), GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL=str(home / ".gitconfig"),
                       TMPDIR=physical_temp, TMP=physical_temp, TEMP=physical_temp)
    # Create a standalone Git root from public fixture metadata.
    subprocess.run(["git", "init", "-q", str(repo)], env=environment, check=True, timeout=15)
    # Confirm that PowerShell respects the POSIX HOME override.
    actual_home = subprocess.check_output(["pwsh", "-NoProfile", "-Command", "$HOME"], env=environment,
                                          text=True, timeout=30).strip()
    # Stop before installing if the available runtime resolves a different home.
    require(Path(actual_home).resolve() == home.resolve(), "PowerShell home isolation mismatch")
    # Confirm clean and unrelated discovery before changing the profile.
    absent = catalogue(environment, repo)
    # Keep the precondition explicit.
    require("sabas-secure-qa" not in absent and "sabas-probe-foreign" in absent, "Unexpected initial catalog")
    # Shared arguments select just the managed Security module.
    options = ("-Target", "Codex", "-Components", "Security", "-UpdateGlobalAgents", "-InstallCompletionHook")
    # Resolve the canonical installed skill by path.
    installed = home / ".agents/skills/sabas-secure-qa/SKILL.md"
    # Install either the previous package or the exact published candidate.
    if flow == "upgrade":
        # Start from the requested earlier release source.
        run_ps(environment, source / "scripts/Setup-SabasSecureDev.ps1", *options)
        # Verify the old bytes and their native discovery.
        require(installed.read_bytes() == (source / "skills/sabas-secure-qa/SKILL.md").read_bytes(),
                "0.6.12 baseline differs")
        # Observe the actual pre-update client catalog.
        require("sabas-secure-qa" in catalogue(environment, repo), "0.6.12 not discovered")
        # Use the trusted older updater to verify both attestations before running 0.6.13.
        run_ps(environment, source / "scripts/Update-SabasSecureDev.ps1", "-SignedCandidatePath",
               str(root / "sabas-candidate.zip"), "-Commit", APPROVED, *options)
    else:
        # Start directly from the independently authenticated archive.
        run_ps(environment, candidate / "scripts/Setup-SabasSecureDev.ps1", *options)
    # Compare exact managed installation bytes and verify native discovery.
    require(installed.read_bytes() == (candidate / "skills/sabas-secure-qa/SKILL.md").read_bytes(),
            "0.6.13 installation differs from release")
    # Confirm both managed and unrelated skills appear in the native catalog.
    require({"sabas-secure-qa", "sabas-probe-foreign"} <= catalogue(environment, repo),
            "Native catalog misses an installed skill")
    # Verify the optional hook is installed without granting or bypassing trust.
    hook_script = codex_home / "hooks/sabas_secure_stop.py"
    # Compare the working script to the release on both install paths.
    require(hook_script.read_bytes() == (candidate / "scripts/SabasSecureStopHook.py").read_bytes(),
            "Installed hook differs from release")
    # Retire only SABAS-managed configuration and the selected module.
    run_ps(environment, candidate / "scripts/Uninstall-SabasSecureDev.ps1", "-Target", "Codex",
           "-Components", "Security", "-RemoveGlobalAgentsBlock", "-RemoveCompletionHook",
           "-RemoveBundledUsuarioTorpe")
    # Confirm the target assets were actually removed.
    require(not installed.exists() and not hook_script.exists(), "Managed installation remains")
    # Ensure only the unrelated hook survives when the shared file is parsed.
    remaining = json.loads(hook_file.read_text(encoding="utf-8"))["hooks"]
    # Match the entire expected hook catalogue semantically.
    require(remaining == {"Stop": [{"hooks": [foreign_hook]}]}, "Unrelated hook changed")
    # Match unrelated instructions and files retained after removal.
    require(agents.read_text(encoding="utf-8").strip() == "FOREIGN_SYNTHETIC_INSTRUCTIONS" and
            all(path.read_bytes() == data for path, data in before.items()), "Unrelated files changed")
    # Use a new client after removal to avoid mistaking a cache for discovery.
    removed = catalogue(environment, repo)
    # Exclude managed assets while keeping the unrelated skill discoverable.
    require("sabas-secure-qa" not in removed and "sabas-probe-foreign" in removed, "Unexpected final catalog")
    # Emit concise, sanitized evidence per completed flow.
    print(f"MACOS_LIFECYCLE_PASS {flow} native_catalog=pass foreign_preservation=pass", flush=True)


# Separate the released failure from the supported physical-path workaround.
check_symlink_regression()
# Keep both checks in a single authorized macOS runner.
lifecycle("fresh")
# Use a separately isolated home for the signed transition.
lifecycle("upgrade")
