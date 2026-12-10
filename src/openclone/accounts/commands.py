"""Unified Command Handlers for `github`, `browser`, `chatgpt`, and `openai`."""
from __future__ import annotations

import getpass
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.accounts.browser import BrowserManager
from src.openclone.accounts.chatgpt import ChatGPTAuthManager
from src.openclone.accounts.claude import ClaudeProvider
from src.openclone.accounts.github import GitHubAuthenticationManager
from src.openclone.accounts.openai_api import OpenAIProvider
from src.openclone.accounts.provider_router import UnifiedProviderRouter
from src.openclone.accounts.registry import UnifiedProviderRegistry
from src.openclone.accounts.vercel import VercelAccountManager


def _emit(payload: Any, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, default=str))
        return
    if isinstance(payload, dict):
        for k, v in payload.items():
            print(f"  {k}: {v}")
    elif isinstance(payload, list):
        for item in payload:
            print(f"  - {item}")
    else:
        print(str(payload))


def handle_browser_command(
    args: List[str],
    *,
    browser: Optional[BrowserManager] = None,
    as_json: bool = False,
) -> int:
    mgr = browser or BrowserManager()
    sub = args[0].lower() if args else "status"
    rest = args[1:] if len(args) > 1 else []

    if sub == "status":
        st = mgr.status()
        if not as_json:
            print("Browser Manager Status:")
        _emit(st, as_json=as_json)
        return 0

    if sub in ("list", "detect"):
        browsers = mgr.list_browsers()
        payload = {"default_browser": mgr.get_default(), "browsers": browsers}
        _emit(payload, as_json=as_json)
        return 0

    if sub == "default":
        if not rest:
            _emit({"default_browser": mgr.get_default()}, as_json=as_json)
            return 0
        res = mgr.set_default(rest[0])
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "profiles":
        target_b = rest[0] if rest else None
        _emit(mgr.list_profiles(target_b), as_json=as_json)
        return 0

    if sub == "configure":
        default_b = rest[rest.index("--default") + 1] if "--default" in rest and rest.index("--default") + 1 < len(rest) else None
        target_b = rest[rest.index("--browser") + 1] if "--browser" in rest and rest.index("--browser") + 1 < len(rest) else None
        prof = rest[rest.index("--profile") + 1] if "--profile" in rest and rest.index("--profile") + 1 < len(rest) else None
        res = mgr.configure(default_browser=default_b, browser=target_b, profile=prof)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "open":
        if not rest:
            print("Usage: browser open <application> [--browser <chrome|edge|firefox|brave>] [--profile <name>]")
            return 2
        return handle_open_command(rest, browser=mgr, as_json=as_json)

    print("Usage: browser <status|list|detect|default [browser]|profiles [browser]|configure|open <app>>")
    return 2


def handle_open_command(
    args: List[str],
    *,
    browser: Optional[BrowserManager] = None,
    as_json: bool = True,
) -> int:
    mgr = browser or BrowserManager()
    target = "ai"
    chosen_browser: Optional[str] = None
    chosen_profile: Optional[str] = None
    i = 0
    while i < len(args):
        tok = args[i]
        if tok == "--browser" and i + 1 < len(args):
            chosen_browser = args[i + 1]
            i += 2
            continue
        if tok == "--profile" and i + 1 < len(args):
            chosen_profile = args[i + 1]
            i += 2
            continue
        if not tok.startswith("-"):
            target = tok
        i += 1
    res = mgr.open_target(target, browser=chosen_browser, profile=chosen_profile)
    _emit(res, as_json=as_json)
    return 0 if res.get("ok") else 1


def handle_apps_command(
    args: List[str],
    *,
    browser: Optional[BrowserManager] = None,
    as_json: bool = False,
) -> int:
    mgr = browser or BrowserManager()
    sub = args[0].lower() if args else "list"
    rest = args[1:] if len(args) > 1 else []

    if sub == "list":
        cat = rest[rest.index("--category") + 1] if "--category" in rest and rest.index("--category") + 1 < len(rest) else None
        apps = [a.to_dict() for a in mgr.apps.list_apps(category=cat)]
        _emit({"count": len(apps), "applications": apps}, as_json=as_json)
        return 0

    if sub == "inspect":
        if not rest:
            print("Usage: apps inspect <application>")
            return 2
        spec = mgr.apps.get(rest[0])
        if spec is None:
            _emit({"ok": False, "error_code": "UNKNOWN_APPLICATION", "error": f"Unknown application '{rest[0]}'."}, as_json=as_json)
            return 1
        _emit({"ok": True, "application": spec.to_dict()}, as_json=as_json)
        return 0

    if sub == "open":
        if not rest:
            print("Usage: apps open <application> [--browser <browser>] [--profile <profile>]")
            return 2
        return handle_open_command(rest, browser=mgr, as_json=True)

    if sub == "register":
        def _flag(name: str, default: str = "") -> str:
            if name in rest:
                idx = rest.index(name)
                if idx + 1 < len(rest):
                    return rest[idx + 1]
            return default

        app_id = _flag("--id")
        name = _flag("--name", app_id)
        url = _flag("--url")
        if not app_id or not url:
            print("Usage: apps register --id <app-id> --name <display-name> --url <https://...> [--category <cat>] [--browser <chrome|edge|firefox|brave>]")
            return 2
        res = mgr.apps.register_custom(
            app_id=app_id,
            display_name=name,
            url=url,
            category=_flag("--category", "custom"),
            preferred_browser=_flag("--browser", mgr.get_default()),
            description=_flag("--description", ""),
        )
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "configure":
        if not rest:
            print("Usage: apps configure <application> [--browser <browser>] [--profile <profile>] [--enable|--disable]")
            return 2
        app_id = rest[0]
        b = rest[rest.index("--browser") + 1] if "--browser" in rest and rest.index("--browser") + 1 < len(rest) else None
        p = rest[rest.index("--profile") + 1] if "--profile" in rest and rest.index("--profile") + 1 < len(rest) else None
        enabled: Optional[bool] = True if "--enable" in rest else (False if "--disable" in rest else None)
        res = mgr.apps.configure(app_id, custom_browser=b, browser_profile=p, enabled=enabled)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "remove":
        if not rest:
            print("Usage: apps remove <application>")
            return 2
        res = mgr.apps.remove_custom(rest[0])
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "status":
        targets = [mgr.apps.get(rest[0])] if rest else mgr.apps.list_apps()
        rows = []
        det = mgr.launcher.detector.detect_all()
        for spec in targets:
            if spec is None:
                _emit({"ok": False, "error_code": "UNKNOWN_APPLICATION", "error": f"Unknown application '{rest[0]}'."}, as_json=as_json)
                return 1
            pref_b = (spec.custom_browser or mgr.get_default() or spec.default_browser).lower()
            launchable = bool((det.get(pref_b) or {}).get("available")) or mgr.launcher.allow_system_fallback
            auth_st, integ_st = mgr._auth_and_integration_status(spec.auth_verification)
            rows.append({
                "application": spec.app_id,
                "url": spec.url,
                "launch_status": "LAUNCHABLE" if launchable else "REGISTERED",
                "authentication_status": auth_st,
                "integration_status": integ_st,
            })
        _emit({"applications": rows} if len(rows) > 1 or not rest else rows[0], as_json=as_json)
        return 0

    print("Usage: apps <list|inspect|open|register|configure|remove|status>")
    return 2


def handle_github_command(
    args: List[str],
    *,
    gh_auth: Optional[GitHubAuthenticationManager] = None,
    browser: Optional[BrowserManager] = None,
    as_json: bool = False,
) -> int:
    mgr = gh_auth or GitHubAuthenticationManager()
    bm = browser or BrowserManager()
    sub = args[0].lower() if args else "status"
    rest = args[1:] if len(args) > 1 else []

    if sub == "connect":
        if not as_json:
            print("Connecting to GitHub...")
        proto = "ssh" if "--ssh" in rest else "https"
        res = mgr.connect(protocol=proto, web=True)
        if not res.get("ok") and res.get("instructions"):
            for line in res["instructions"]:
                print(line)
            return 1
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "status":
        st = mgr.status().to_dict()
        if not as_json:
            print("GitHub Authentication Status:")
        _emit(st, as_json=as_json)
        return 0 if st.get("authenticated") else 1

    if sub == "account":
        if rest and rest[0].lower() == "add":
            proto = "ssh" if "--ssh" in rest else "https"
            res = mgr.connect(protocol=proto, web=True)
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        if rest and rest[0].lower() == "switch":
            if len(rest) < 2:
                print("Usage: github account switch <username>")
                return 2
            res = mgr.switch_account(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        res = mgr.accounts.get_user()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "accounts":
        res = mgr.list_accounts()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "repos":
        res = mgr.repos.list_repos()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "repo":
        action = rest[0].lower() if rest else ""
        if action == "inspect" and len(rest) >= 2:
            res = mgr.repos.inspect_repo(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        if action == "create":
            opts = rest[1:]
            def _opt(flag: str, default: str = "") -> str:
                if flag in opts:
                    idx = opts.index(flag)
                    if idx + 1 < len(opts):
                        return opts[idx + 1]
                return default
            pos_name = ""
            i = 0
            while i < len(opts):
                if opts[i] in ("--description", "--homepage", "--gitignore", "--license", "--source"):
                    i += 2
                    continue
                if not opts[i].startswith("-"):
                    pos_name = opts[i]
                    break
                i += 1
            vis = "public" if "--public" in opts else ("internal" if "--internal" in opts else "private")
            desc = _opt("--description")
            auto_mode = "--auto" in opts
            approved = ("--approved" in opts) or ("-y" in opts) or ("--yes" in opts)

            # Interactive prompts when called simply as `github repo create`
            if not pos_name and not auto_mode and not as_json:
                inferred = mgr.repos.infer_project_details()
                default_name = inferred["name"]
                try:
                    entered_name = input(f"Repository name [{default_name}]: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("Cancelled.")
                    return 0
                if not entered_name:
                    print(f"Name was empty; using '{default_name}'.")
                    pos_name = default_name
                else:
                    pos_name = entered_name

                if "--description" not in opts:
                    try:
                        entered_desc = input("Description (leave empty for none): ").strip()
                    except (EOFError, KeyboardInterrupt):
                        print("Cancelled.")
                        return 0
                    desc = entered_desc
                    if not desc:
                        print("Description: (empty)")

                if "--public" not in opts and "--private" not in opts and "--internal" not in opts:
                    try:
                        entered_vis = input("Visibility [private/public] (private): ").strip().lower()
                    except (EOFError, KeyboardInterrupt):
                        print("Cancelled.")
                        return 0
                    if entered_vis in ("public", "private", "internal"):
                        vis = entered_vis

            if not approved and not as_json and not auto_mode:
                print("\nRepository Plan:")
                print(f"  Name       : {pos_name}")
                print(f"  Description: {desc if desc else '(empty)'}")
                print(f"  Visibility : {vis}")
                try:
                    ans = input("Approve creating GitHub repository? [y/N]: ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    ans = ""
                if ans not in ("y", "yes"):
                    print("Repository creation cancelled (approval not granted).")
                    return 0

            src_str = _opt("--source")
            res = mgr.repos.create_repo(
                pos_name,
                visibility=vis,
                description=desc,
                homepage=_opt("--homepage"),
                gitignore=_opt("--gitignore"),
                license_name=_opt("--license"),
                source_dir=Path(src_str) if src_str else None,
                push="--push" in opts,
                auto=(auto_mode or not pos_name),
            )
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        print("Usage: github repo <inspect <owner/repo>|create [name] [--auto] [--public|--private] [--description <text>] [--push] [--approved]>")
        return 2

    if sub == "open":
        if not as_json:
            print("Opening GitHub in Google Chrome...")
        res = bm.open_target("github")
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "accounts":
        _emit({"active_account": prov.get_active_account_id(), "accounts": prov.list_accounts()}, as_json=as_json)
        return 0

    if sub == "account":
        if rest and rest[0].lower() == "switch" and len(rest) >= 2:
            res = prov.switch_account(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        print("Usage: claude account switch <account-id>")
        return 2

    if sub == "disconnect":
        res = mgr.disconnect()
        _emit(res, as_json=as_json)
        return 0

    print("Usage: github <connect|status|account|repos|repo inspect|repo create|open|disconnect>")
    return 2


def handle_chatgpt_command(
    args: List[str],
    *,
    chatgpt: Optional[ChatGPTAuthManager] = None,
    browser: Optional[BrowserManager] = None,
    as_json: bool = False,
) -> int:
    mgr = chatgpt or ChatGPTAuthManager()
    bm = browser or BrowserManager()
    sub = args[0].lower() if args else "status"
    rest = args[1:] if len(args) > 1 else []

    if sub == "open":
        if not as_json:
            print("Opening ChatGPT in Google Chrome...")
        res = bm.open_target("chatgpt")
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "connect":
        if not as_json:
            print("Starting ChatGPT authorization...")
        with_plan = "--plan-usage" in rest
        res = mgr.connect(request_plan_usage=with_plan)
        if not res.get("ok") and not as_json:
            err = res.get("error") or "OAuth client configuration is missing or authorization failed."
            print(f"\nERROR: {err}\n")
            print("Available alternatives:")
            print("- Configure ChatGPT authentication (set OPENCLONE_CHATGPT_CLIENT_ID).")
            print("- Connect Claude (openclone claude connect).")
            print("- Configure OpenAI API (openclone openai connect).")
            print("- Connect another supported provider (openclone providers list).")
            return 1
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "status":
        st = mgr.status()
        if not as_json:
            print("ChatGPT Account Status:")
        _emit(st, as_json=as_json)
        return 0

    if sub == "models":
        res = mgr.list_models()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "accounts":
        accts = mgr.list_accounts()
        _emit({"active_account": mgr.get_active_account_id(), "accounts": accts}, as_json=as_json)
        return 0

    if sub == "account":
        act = rest[0].lower() if rest else ""
        if act == "switch" and len(rest) >= 2:
            res = mgr.switch_account(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        print("Usage: chatgpt account switch <account-id>")
        return 2

    if sub == "test":
        prompt = " ".join(rest).strip() or "Reply with OK."
        res = mgr.test_inference(prompt=prompt)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "usage":
        res = mgr.get_usage()
        _emit(res, as_json=as_json)
        return 0

    if sub == "accounts":
        _emit({"active_account": prov.get_active_account_id(), "accounts": prov.list_accounts()}, as_json=as_json)
        return 0

    if sub == "account":
        if rest and rest[0].lower() == "switch" and len(rest) >= 2:
            res = prov.switch_account(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        print("Usage: claude account switch <account-id>")
        return 2

    if sub == "disconnect":
        res = mgr.disconnect()
        _emit(res, as_json=as_json)
        return 0

    print("Usage: chatgpt <connect|status|models|test|usage|disconnect|open>")
    return 2


def handle_openai_command(
    args: List[str],
    *,
    openai_provider: Optional[OpenAIProvider] = None,
    as_json: bool = False,
) -> int:
    prov = openai_provider or OpenAIProvider()
    sub = args[0].lower() if args else "status"
    rest = args[1:] if len(args) > 1 else []

    if sub == "connect":
        if not as_json:
            print("Configuring OpenAI API...")
        api_key = None
        if "--key" in rest:
            idx = rest.index("--key")
            if idx + 1 < len(rest):
                api_key = rest[idx + 1]
        if not api_key and not os.environ.get("OPENAI_API_KEY", "").strip():
            try:
                api_key = getpass.getpass("Enter OpenAI API key (hidden): ").strip()
            except Exception:
                api_key = None
        res = prov.connect(api_key=api_key)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "status":
        st = prov.status()
        if not as_json:
            print("OpenAI API Status:")
        _emit(st, as_json=as_json)
        return 0 if st.get("state") == "CONNECTED" else 1

    if sub == "models":
        res = prov.list_models()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "test":
        prompt = " ".join(rest).strip() or "Reply with OK."
        res = prov.test(prompt=prompt)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "accounts":
        _emit({"active_account": prov.get_active_account_id(), "accounts": prov.list_accounts()}, as_json=as_json)
        return 0

    if sub == "account":
        if rest and rest[0].lower() == "switch" and len(rest) >= 2:
            res = prov.switch_account(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        print("Usage: claude account switch <account-id>")
        return 2

    if sub == "disconnect":
        res = prov.disconnect()
        _emit(res, as_json=as_json)
        return 0

    print("Usage: openai <connect|status|models|test|disconnect>")
    return 2


def handle_claude_command(
    args: List[str],
    *,
    claude_provider: Optional[ClaudeProvider] = None,
    as_json: bool = False,
) -> int:
    prov = claude_provider or ClaudeProvider()
    sub = args[0].lower() if args else "status"
    rest = args[1:] if len(args) > 1 else []

    if sub == "connect":
        if not as_json:
            print("Checking Claude installation...")
        api_key = None
        if "--api-key" in rest:
            idx = rest.index("--api-key")
            if idx + 1 < len(rest):
                api_key = rest[idx + 1]
        elif "--key" in rest:
            idx = rest.index("--key")
            if idx + 1 < len(rest):
                api_key = rest[idx + 1]
        mode = "api" if "--api" in rest else "auto"
        acct_id = rest[rest.index("--account") + 1] if "--account" in rest and rest.index("--account") + 1 < len(rest) else None
        res = prov.connect(
            mode=mode,
            api_key=api_key,
            account_id=acct_id,
            sso="--sso" in rest,
            console="--console" in rest,
        )
        if not res.get("ok") and not as_json:
            if res.get("instructions"):
                for line in res["instructions"]:
                    print(line)
            else:
                err = res.get("error") or "Claude authentication failed."
                print(f"\nERROR: {err}\n")
            print("\nAvailable alternatives:")
            print("- Configure Anthropic API key (openclone claude connect --api --key <key>).")
            print("- Configure OpenAI API (openclone openai connect).")
            print("- Connect ChatGPT (openclone chatgpt connect).")
            print("- Connect another supported provider (openclone providers list).")
            return 1
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "status":
        st = prov.status()
        if not as_json:
            print("Claude Provider Status:")
        _emit(st, as_json=as_json)
        return 0

    if sub == "models":
        res = prov.list_models()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "test":
        prompt = " ".join(rest).strip() or "Reply with OK."
        res = prov.test(prompt=prompt)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "config":
        model = rest[rest.index("--model") + 1] if "--model" in rest and rest.index("--model") + 1 < len(rest) else (rest[0] if rest and not rest[0].startswith("-") else None)
        res = prov.configure(model=model)
        _emit(res, as_json=as_json)
        return 0

    if sub == "accounts":
        _emit({"active_account": prov.get_active_account_id(), "accounts": prov.list_accounts()}, as_json=as_json)
        return 0

    if sub == "account":
        if rest and rest[0].lower() == "switch" and len(rest) >= 2:
            res = prov.switch_account(rest[1])
            _emit(res, as_json=as_json)
            return 0 if res.get("ok") else 1
        print("Usage: claude account switch <account-id>")
        return 2

    if sub == "disconnect":
        res = prov.disconnect()
        _emit(res, as_json=as_json)
        return 0

    print("Usage: claude <connect|status|models|test|config|disconnect>")
    return 2


def handle_provider_command(
    args: List[str],
    *,
    router: Optional[UnifiedProviderRouter] = None,
    chatgpt: Optional[ChatGPTAuthManager] = None,
    claude: Optional[ClaudeProvider] = None,
    openai_prov: Optional[OpenAIProvider] = None,
    as_json: bool = False,
) -> int:
    rt = router or UnifiedProviderRouter()
    sub = args[0].lower() if args else "list"
    rest = args[1:] if len(args) > 1 else []

    if sub in ("list", "status"):
        rows = rt.list_statuses(chatgpt=chatgpt, claude=claude, openai_prov=openai_prov)
        if as_json:
            _emit({"default_provider": rt.default_provider, "providers": rows}, as_json=True)
        else:
            print("Available Providers:")
            for idx, r in enumerate(rows, 1):
                tag = "Connected" if r["connected"] else r["state"].replace("_", " ").title()
                active = " (active)" if r["active"] else ""
                print(f"[{idx}] {r['display_name']}{active}\n    Status: {tag}")
        return 0

    if sub == "use":
        if not rest:
            print("Usage: provider use <chatgpt|claude|openai> [--model <model>]")
            return 2
        mdl = rest[rest.index("--model") + 1] if "--model" in rest and rest.index("--model") + 1 < len(rest) else None
        res = rt.use_provider(rest[0], model=mdl)
        if res.get("ok") and not as_json:
            print(f"Active provider: {res['active_provider']}")
        else:
            _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    print("Usage: provider <list|use <chatgpt|claude|openai>>")
    return 2


def handle_vercel_command(
    args: List[str],
    *,
    vercel: Optional[VercelAccountManager] = None,
    browser: Optional[BrowserManager] = None,
    workspace: Optional[Path] = None,
    as_json: bool = False,
) -> int:
    mgr = vercel or VercelAccountManager()
    bm = browser or BrowserManager()
    ws = (workspace or Path.cwd()).resolve()
    sub = args[0].lower() if args else "status"
    rest = args[1:] if len(args) > 1 else []

    if sub == "connect":
        if not as_json:
            print("Connecting to Vercel...")
        tok = rest[rest.index("--token") + 1] if "--token" in rest and rest.index("--token") + 1 < len(rest) else None
        res = mgr.connect(token=tok)
        if not res.get("ok") and res.get("instructions") and not as_json:
            for line in res["instructions"]:
                print(line)
            return 1
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "status":
        st = mgr.status()
        if not as_json:
            print("Vercel Account Status:")
        _emit(st, as_json=as_json)
        return 0

    if sub == "projects":
        res = mgr.list_projects()
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "inspect":
        from src.openclone.deploy.providers import VercelAdapter
        from src.openclone.deploy.connections import ConnectionManager
        _emit(VercelAdapter(ConnectionManager()).inspect_project_config(ws), as_json=as_json)
        return 0

    if sub == "deploy":
        target = "production" if ("production" in rest or "--prod" in rest) else "preview"
        approved = ("--approved" in rest) or ("-y" in rest)
        if target == "production" and not approved and not as_json:
            try:
                ans = input("Approve production deployment to Vercel? [y/N]: ").strip().lower()
                approved = ans in ("y", "yes")
            except (EOFError, KeyboardInterrupt):
                approved = False
        res = mgr.deploy(ws, target=target, approved=approved)
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "open":
        if not as_json:
            print("Opening Vercel in Google Chrome...")
        res = bm.open_target("vercel")
        _emit(res, as_json=as_json)
        return 0 if res.get("ok") else 1

    if sub == "disconnect":
        res = mgr.disconnect()
        _emit(res, as_json=as_json)
        return 0

    print("Usage: vercel <connect|status|projects|inspect|deploy [preview|production]|open|disconnect>")
    return 2
