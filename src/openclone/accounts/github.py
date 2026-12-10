"""GitHub CLI (gh) Authentication, Account, Repository, and Git Credential Manager."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.openclone.accounts.registry import (
    ProviderAuthState,
    UnifiedProviderRegistry,
    VerificationMilestones,
)
from src.openclone.accounts.security import redact_secrets


CommandRunner = Callable[[List[str], bool], subprocess.CompletedProcess]


def _default_runner(cmd: List[str], interactive: bool = False) -> subprocess.CompletedProcess:
    if interactive:
        return subprocess.run(cmd, text=True)
    return subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=20,
    )


@dataclass
class GitHubCredentialStatus:
    installed: bool
    authenticated: bool
    state: ProviderAuthState
    username: str = ""
    protocol: str = "https"
    scopes: List[str] = field(default_factory=list)
    git_configured: bool = False
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["state"] = self.state.value
        return d


class GitHubCLIManager:
    """Detects GitHub CLI (`gh`) and executes `gh` commands safely."""

    def __init__(
        self,
        which_fn: Optional[Callable[[str], Optional[str]]] = None,
        runner: Optional[CommandRunner] = None,
    ) -> None:
        self._which = which_fn or shutil.which
        self._runner = runner or _default_runner

    def get_path(self) -> Optional[str]:
        return self._which("gh")

    def is_installed(self) -> bool:
        return bool(self.get_path())

    def get_version(self) -> Optional[str]:
        gh = self.get_path()
        if not gh:
            return None
        try:
            proc = self._runner([gh, "--version"], False)
            if proc.returncode == 0:
                first = (proc.stdout or "").strip().splitlines()
                return first[0] if first else "gh"
        except Exception:
            pass
        return None

    @staticmethod
    def install_instructions() -> List[str]:
        return [
            "GitHub CLI (`gh`) is not installed.",
            "Install on Windows (winget): winget install --id GitHub.cli",
            "Or download the official installer: https://cli.github.com/",
            "After installation, restart your terminal and run: github connect",
        ]

    def run(self, args: List[str], interactive: bool = False) -> subprocess.CompletedProcess:
        gh = self.get_path()
        if not gh:
            raise FileNotFoundError("GitHub CLI (`gh`) is not installed.")
        return self._runner([gh, *args], interactive)


class GitHubAccountManager:
    """Retrieves safe, non-secret GitHub account metadata via `gh api user`."""

    def __init__(self, cli: GitHubCLIManager) -> None:
        self.cli = cli

    def get_user(self) -> Dict[str, Any]:
        if not self.cli.is_installed():
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "error": "GitHub CLI (`gh`) not installed."}
        try:
            proc = self.cli.run(["api", "user"], interactive=False)
        except Exception as exc:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": redact_secrets(str(exc))}

        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "Failed to query GitHub user.").strip())
            low = err.lower()
            state = ProviderAuthState.EXPIRED if ("expired" in low or "bad credentials" in low or "401" in low) else ProviderAuthState.NOT_AUTHORIZED
            return {"ok": False, "state": state.value, "error": err}

        try:
            data = json.loads(proc.stdout or "{}")
            return {
                "ok": True,
                "login": data.get("login", ""),
                "name": data.get("name") or "",
                "html_url": data.get("html_url", ""),
                "type": data.get("type", "User"),
                "public_repos": data.get("public_repos", 0),
            }
        except Exception as exc:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": f"Invalid JSON from `gh api user`: {exc}"}


class GitHubRepositoryManager:
    """Manages GitHub repositories via authenticated `gh` CLI."""

    def __init__(self, cli: GitHubCLIManager) -> None:
        self.cli = cli

    def list_repos(self, limit: int = 20) -> Dict[str, Any]:
        if not self.cli.is_installed():
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "error": "GitHub CLI (`gh`) not installed."}
        proc = self.cli.run(
            ["repo", "list", "--limit", str(limit), "--json", "nameWithOwner,visibility,url,updatedAt"],
            interactive=False,
        )
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "Failed to list repositories.").strip())
            state = ProviderAuthState.NOT_AUTHORIZED if ("403" in err or "auth" in err.lower()) else ProviderAuthState.FAILED
            return {"ok": False, "state": state.value, "error": err}
        try:
            repos = json.loads(proc.stdout or "[]")
            return {"ok": True, "repos": repos}
        except Exception as exc:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": str(exc)}

    def inspect_repo(self, repo: str) -> Dict[str, Any]:
        if not self.cli.is_installed():
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "error": "GitHub CLI (`gh`) not installed."}
        target = repo.strip()
        if not target:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": "Repository name is required (e.g. owner/repo)."}
        proc = self.cli.run(
            ["repo", "view", target, "--json", "nameWithOwner,description,visibility,url,defaultBranchRef,isPrivate"],
            interactive=False,
        )
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "Repository inspection failed.").strip())
            low = err.lower()
            if "403" in low or "permission" in low or "denied" in low or "unauthorized" in low:
                state = ProviderAuthState.NOT_AUTHORIZED
            elif "not logged" in low or "authentication" in low:
                state = ProviderAuthState.NOT_CONFIGURED
            else:
                state = ProviderAuthState.FAILED
            return {"ok": False, "state": state.value, "error": err}
        try:
            return {"ok": True, "repo": json.loads(proc.stdout or "{}")}
        except Exception as exc:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": str(exc)}

    @staticmethod
    def infer_project_details(workspace_root: Optional[Path] = None) -> Dict[str, str]:
        """Infer repository name and description from workspace manifests."""
        ws = (workspace_root or Path.cwd()).resolve()
        name = re.sub(r"[^a-zA-Z0-9._-]+", "-", ws.name).strip("-") or "openclone-project"
        desc = ""
        pyproj = ws / "pyproject.toml"
        pkg = ws / "package.json"
        if pyproj.is_file():
            for line in pyproj.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if s.startswith("name") and "=" in s and not name:
                    name = s.split("=", 1)[1].strip().strip('"\'')
                elif s.startswith("description") and "=" in s and not desc:
                    desc = s.split("=", 1)[1].strip().strip('"\'')
        elif pkg.is_file():
            try:
                data = json.loads(pkg.read_text(encoding="utf-8"))
                if data.get("name"):
                    name = str(data["name"]).split("/")[-1]
                if data.get("description"):
                    desc = str(data["description"])
            except Exception:
                pass
        return {"name": name, "description": desc}

    def create_repo(
        self,
        name: str = "",
        visibility: str = "private",
        description: str = "",
        *,
        homepage: str = "",
        gitignore: str = "",
        license_name: str = "",
        source_dir: Optional[Path] = None,
        push: bool = False,
        auto: bool = False,
        workspace_root: Optional[Path] = None,
    ) -> Dict[str, Any]:
        if not self.cli.is_installed():
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "error": "GitHub CLI (`gh`) not installed."}
        inferred = self.infer_project_details(workspace_root or source_dir) if (auto or not name.strip() or not description.strip()) else {"name": "", "description": ""}
        repo_name = name.strip() or inferred["name"]
        repo_desc = description.strip() or (inferred["description"] if auto else "")
        vis = visibility.strip().lower()
        if vis not in ("private", "public", "internal"):
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": f"Invalid visibility '{visibility}'."}
        cmd = ["repo", "create", repo_name, f"--{vis}"]
        if repo_desc:
            cmd.extend(["--description", repo_desc])
        if homepage.strip():
            cmd.extend(["--homepage", homepage.strip()])
        if gitignore.strip():
            cmd.extend(["--gitignore", gitignore.strip()])
        if license_name.strip():
            cmd.extend(["--license", license_name.strip()])
        if source_dir is not None:
            cmd.extend(["--source", str(Path(source_dir).resolve()), "--remote", "origin"])
            if push:
                cmd.append("--push")
        elif push:
            cmd.extend(["--source", str((workspace_root or Path.cwd()).resolve()), "--remote", "origin", "--push"])
        proc = self.cli.run(cmd, interactive=False)
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "Repository creation failed.").strip())
            state = ProviderAuthState.NOT_AUTHORIZED if ("403" in err or "permission" in err.lower()) else ProviderAuthState.FAILED
            return {"ok": False, "state": state.value, "error": err}
        return {
            "ok": True,
            "name": repo_name,
            "visibility": vis,
            "description": repo_desc,
            "pushed": bool(push),
            "output": redact_secrets((proc.stdout or "").strip()),
        }


class GitHubConnectionValidator:
    """Validates `gh auth status`, `gh api user`, and `git` credential helper integration."""

    def __init__(
        self,
        cli: GitHubCLIManager,
        accounts: GitHubAccountManager,
        git_runner: Optional[Callable[[List[str]], subprocess.CompletedProcess]] = None,
    ) -> None:
        self.cli = cli
        self.accounts = accounts
        self._git_runner = git_runner or (
            lambda args: subprocess.run(
                ["git", *args],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=10,
            )
        )

    def validate(self) -> GitHubCredentialStatus:
        if not self.cli.is_installed():
            return GitHubCredentialStatus(
                installed=False,
                authenticated=False,
                state=ProviderAuthState.NOT_INSTALLED,
                error="GitHub CLI (`gh`) is not installed.",
            )

        proc = self.cli.run(["auth", "status", "--hostname", "github.com"], interactive=False)
        raw_out = redact_secrets(f"{proc.stdout or ''}\n{proc.stderr or ''}".strip())
        low = raw_out.lower()

        if proc.returncode != 0:
            if "expired" in low or "invalid" in low or "re-authenticate" in low:
                state = ProviderAuthState.EXPIRED
            elif "not logged" in low or "no oauth" in low or "none" in low:
                state = ProviderAuthState.NOT_CONFIGURED
            else:
                state = ProviderAuthState.FAILED
            return GitHubCredentialStatus(
                installed=True,
                authenticated=False,
                state=state,
                error=raw_out or "GitHub CLI is not authenticated.",
            )

        # Parse non-secret metadata from `gh auth status`
        username = ""
        m_user = re.search(r"Logged in to github\.com account\s+([A-Za-z0-9-]+)", raw_out)
        if m_user:
            username = m_user.group(1)
        protocol = "ssh" if "git operations protocol: ssh" in low else "https"
        scopes: List[str] = []
        m_scopes = re.search(r"Token scopes:\s*(.+)", raw_out)
        if m_scopes:
            scopes = [s.strip().strip("'\"") for s in m_scopes.group(1).split(",") if s.strip()]

        user_info = self.accounts.get_user()
        if not user_info.get("ok"):
            return GitHubCredentialStatus(
                installed=True,
                authenticated=False,
                state=ProviderAuthState(user_info.get("state", ProviderAuthState.EXPIRED.value)),
                username=username,
                protocol=protocol,
                scopes=scopes,
                error=str(user_info.get("error", "Unable to verify GitHub user.")),
            )
        username = str(user_info.get("login") or username)

        git_configured = False
        try:
            gproc = self._git_runner(["config", "--get-all", "credential.https://github.com.helper"])
            if gproc.returncode == 0 and "gh" in (gproc.stdout or "").lower():
                git_configured = True
        except Exception:
            pass

        return GitHubCredentialStatus(
            installed=True,
            authenticated=True,
            state=ProviderAuthState.CONNECTED,
            username=username,
            protocol=protocol,
            scopes=scopes,
            git_configured=git_configured,
        )


class GitHubAuthenticationManager:
    """Coordinates `github connect/status/account/repos/disconnect` using official `gh` CLI."""

    def __init__(
        self,
        cli: Optional[GitHubCLIManager] = None,
        registry: Optional[UnifiedProviderRegistry] = None,
        git_runner: Optional[Callable[[List[str]], subprocess.CompletedProcess]] = None,
    ) -> None:
        self.cli = cli or GitHubCLIManager()
        self.registry = registry or UnifiedProviderRegistry()
        self.accounts = GitHubAccountManager(self.cli)
        self.repos = GitHubRepositoryManager(self.cli)
        self.validator = GitHubConnectionValidator(self.cli, self.accounts, git_runner=git_runner)

    def status(self) -> GitHubCredentialStatus:
        st = self.validator.validate()
        self.registry.update(
            "github",
            state=st.state,
            account_label=st.username,
            scopes=st.scopes,
            milestones=VerificationMilestones(
                browser_opened=st.authenticated,
                account_authenticated=st.authenticated,
                permissions_granted=st.authenticated,
                provider_connected=st.authenticated and st.git_configured,
                model_inference_verified=False,
            ),
            last_error=st.error,
        )
        return st

    def connect(self, protocol: str = "https", web: bool = True, hostname: str = "github.com") -> Dict[str, Any]:
        if not self.cli.is_installed():
            self.registry.update("github", state=ProviderAuthState.NOT_INSTALLED, last_error="gh CLI missing")
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_INSTALLED.value,
                "instructions": self.cli.install_instructions(),
            }

        proto = protocol.strip().lower()
        if proto not in ("https", "ssh"):
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": "Protocol must be 'https' or 'ssh'."}

        self.registry.update(
            "github",
            state=ProviderAuthState.AUTHENTICATING,
            milestones=VerificationMilestones(browser_opened=web),
            last_error="",
        )

        cmd = ["auth", "login", "--hostname", hostname, "--git-protocol", proto]
        if web:
            cmd.append("--web")

        proc = self.cli.run(cmd, interactive=True)
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "GitHub authentication was cancelled or failed.").strip())
            self.registry.update("github", state=ProviderAuthState.FAILED, last_error=err)
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": err}

        # Configure Git credential helper
        setup_proc = self.cli.run(["auth", "setup-git"], interactive=False)
        st = self.status()
        return {
            "ok": st.authenticated,
            "status": st.to_dict(),
            "setup_git_ok": setup_proc.returncode == 0,
        }

    def list_accounts(self, hostname: str = "github.com") -> Dict[str, Any]:
        """List all GitHub accounts currently authenticated in `gh` CLI."""
        if not self.cli.is_installed():
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "accounts": [], "error": "GitHub CLI (`gh`) is not installed."}
        proc = self.cli.run(["auth", "status", "--hostname", hostname], interactive=False)
        raw_out = redact_secrets(f"{proc.stdout or ''}\n{proc.stderr or ''}".strip())
        accounts: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None
        for line in raw_out.splitlines():
            m_user = re.search(r"Logged in to [^\s]+ account\s+([A-Za-z0-9-]+)", line)
            if m_user:
                if current:
                    accounts.append(current)
                current = {"username": m_user.group(1), "active": False, "protocol": "https"}
                continue
            if current is not None:
                low = line.lower()
                if "active account:" in low:
                    current["active"] = "true" in low
                elif "git operations protocol:" in low:
                    current["protocol"] = "ssh" if "ssh" in low else "https"
        if current:
            accounts.append(current)
        if not accounts and proc.returncode != 0:
            return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "accounts": [], "error": raw_out}
        if len(accounts) == 1 and not any(a["active"] for a in accounts):
            accounts[0]["active"] = True
        return {"ok": True, "accounts": accounts}

    def switch_account(self, username: str, hostname: str = "github.com") -> Dict[str, Any]:
        """Switch active GitHub account using `gh auth switch` and update Git credentials."""
        if not self.cli.is_installed():
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "error": "GitHub CLI (`gh`) is not installed."}
        target = username.strip()
        if not target:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": "GitHub username is required."}
        proc = self.cli.run(["auth", "switch", "--hostname", hostname, "--user", target], interactive=False)
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or f"Failed to switch GitHub account to '{target}'.").strip())
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": err}
        self.cli.run(["auth", "setup-git"], interactive=False)
        st = self.status()
        return {"ok": st.authenticated, "active_account": st.username or target, "status": st.to_dict()}

    def disconnect(self, hostname: str = "github.com") -> Dict[str, Any]:
        if self.cli.is_installed():
            try:
                self.cli.run(["auth", "logout", "--hostname", hostname], interactive=False)
            except Exception:
                pass
        rec = self.registry.disconnect("github")
        return {"ok": True, "state": rec.state.value}
