"""OpenClone Dedicated Desktop Terminal Application (tkinter)."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from pathlib import Path
from typing import Dict, Optional

from src.openclone.desktop.core_bridge import DesktopCoreBridge, TerminalTabSession


BG_DARK = "#0E1117"
BG_PANEL = "#161B22"
BG_INPUT = "#1C2128"
BORDER = "#30363D"
GOLD = "#F59E0B"
GOLD_BRIGHT = "#FBBF24"
TEXT_PRIMARY = "#F3F4F6"
TEXT_MUTED = "#9CA3AF"

SIDEBAR_SECTIONS = (
    "Overview",
    "Terminal",
    "Agents",
    "Skills",
    "Providers",
    "Projects",
    "Registry",
    "Logs",
    "Settings",
)


class OpenCloneDesktopApp:
    """Dedicated Desktop Terminal GUI backed by DesktopCoreBridge."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.bridge = DesktopCoreBridge(workspace_root=workspace_root)
        self.root = tk.Tk()
        self.root.title("OpenClone Terminal")
        self.root.geometry("1180x760")
        self.root.minsize(840, 540)
        self.root.configure(bg=BG_DARK)

        self._tab_widgets: Dict[str, Dict[str, object]] = {}
        self._active_tab_id: Optional[str] = None
        self._history_idx: int = -1

        self._build_styles()
        self._build_layout()
        self._bind_shortcuts()
        self._add_tab(mode="openclone", title="OpenClone 1")
        self._refresh_status_bar()
        self._poll_output()

    def _build_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=BG_DARK, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG_PANEL, foreground=TEXT_MUTED, padding=(12, 6))
        style.map("TNotebook.Tab", background=[("selected", BG_INPUT)], foreground=[("selected", GOLD_BRIGHT)])

    def _build_layout(self) -> None:
        # Top Brand Header
        hdr = tk.Frame(self.root, bg=BG_PANEL, height=48, highlightthickness=1, highlightbackground=BORDER)
        hdr.pack(side=tk.TOP, fill=tk.X)
        tk.Label(hdr, text="OPENCLONE", fg=GOLD_BRIGHT, bg=BG_PANEL, font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT, padx=(14, 8), pady=10)
        tk.Label(hdr, text="AI SOFTWARE ENGINEERING FRAMEWORK", fg=TEXT_MUTED, bg=BG_PANEL, font=("Segoe UI", 9)).pack(side=tk.LEFT, pady=10)

        btn_bar = tk.Frame(hdr, bg=BG_PANEL)
        btn_bar.pack(side=tk.RIGHT, padx=10)
        for lbl, cmd in (
            ("+ OpenClone", lambda: self._add_tab(mode="openclone")),
            ("+ Git Bash", lambda: self._add_tab(mode="git-bash")),
            ("+ PowerShell", lambda: self._add_tab(mode="powershell")),
            ("+ CMD", lambda: self._add_tab(mode="cmd")),
            ("Clear", self._clear_active_tab),
            ("Search", self._search_active_tab),
            ("Ctrl+C", self._interrupt_active_tab),
        ):
            tk.Button(
                btn_bar, text=lbl, command=cmd, bg=BG_INPUT, fg=TEXT_PRIMARY,
                activebackground=GOLD, activeforeground=BG_DARK, relief=tk.FLAT, padx=10, pady=4,
            ).pack(side=tk.LEFT, padx=3)

        self._default_shell_var = tk.StringVar(value=self.bridge.get_preferred_shell())
        shell_choices = ["openclone", "git-bash", "powershell", "pwsh", "cmd"]
        shell_combo = ttk.Combobox(btn_bar, textvariable=self._default_shell_var, values=shell_choices, width=12, state="readonly")
        shell_combo.pack(side=tk.LEFT, padx=(6, 2))
        shell_combo.bind("<<ComboboxSelected>>", self._on_default_shell_changed)

        # Body: Left Sidebar + Main Content
        body = tk.Frame(self.root, bg=BG_DARK)
        body.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        sidebar = tk.Frame(body, bg=BG_PANEL, width=185, highlightthickness=1, highlightbackground=BORDER)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)
        for sec in SIDEBAR_SECTIONS:
            tk.Button(
                sidebar,
                text=sec,
                anchor="w",
                command=lambda s=sec: self._select_section(s),
                bg=BG_PANEL,
                fg=TEXT_PRIMARY,
                activebackground=BG_INPUT,
                activeforeground=GOLD_BRIGHT,
                relief=tk.FLAT,
                padx=16,
                pady=8,
                font=("Segoe UI", 10),
            ).pack(fill=tk.X)

        self.main_area = tk.Frame(body, bg=BG_DARK)
        self.main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Terminal Notebook
        self.terminal_frame = tk.Frame(self.main_area, bg=BG_DARK)
        self.terminal_frame.pack(fill=tk.BOTH, expand=True)
        self.notebook = ttk.Notebook(self.terminal_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=6, pady=(6, 0))
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        self.notebook.bind("<Configure>", self._on_terminal_resize)

        # Command Input Bar
        in_bar = tk.Frame(self.terminal_frame, bg=BG_PANEL, height=44)
        in_bar.pack(fill=tk.X, padx=6, pady=6)
        tk.Label(in_bar, text="OpenClone>", fg=GOLD_BRIGHT, bg=BG_PANEL, font=("Consolas", 10, "bold")).pack(side=tk.LEFT, padx=(10, 6))
        self.cmd_entry = tk.Entry(in_bar, bg=BG_INPUT, fg=TEXT_PRIMARY, insertbackground=GOLD_BRIGHT, relief=tk.FLAT, font=("Consolas", 10))
        self.cmd_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        self.cmd_entry.bind("<Return>", self._on_submit)
        self.cmd_entry.bind("<Up>", self._on_history_up)
        self.cmd_entry.bind("<Down>", self._on_history_down)
        tk.Button(in_bar, text="Run", command=lambda: self._on_submit(None), bg=GOLD, fg=BG_DARK, relief=tk.FLAT, padx=14, pady=4, font=("Segoe UI", 9, "bold")).pack(side=tk.RIGHT, padx=8)

        # Inspector Frame (for non-Terminal sidebar items)
        self.inspector_frame = tk.Frame(self.main_area, bg=BG_DARK)
        self.inspector_text = tk.Text(self.inspector_frame, bg=BG_DARK, fg=TEXT_PRIMARY, font=("Consolas", 10), relief=tk.FLAT, wrap=tk.WORD)
        self.inspector_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Bottom Status Bar
        self.status_bar = tk.Label(
            self.root,
            text="",
            anchor="w",
            bg=BG_PANEL,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            padx=12,
            pady=5,
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-t>", lambda _e: self._add_tab(mode="openclone"))
        self.root.bind("<Control-l>", lambda _e: self._clear_active_tab())
        self.root.bind("<Control-f>", lambda _e: self._search_active_tab())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _select_section(self, section: str) -> None:
        if section == "Terminal":
            self.inspector_frame.pack_forget()
            self.terminal_frame.pack(fill=tk.BOTH, expand=True)
            self.cmd_entry.focus_set()
            return
        self.terminal_frame.pack_forget()
        self.inspector_frame.pack(fill=tk.BOTH, expand=True)
        self.inspector_text.delete("1.0", tk.END)
        self.inspector_text.insert("1.0", self.bridge.get_sidebar_data(section))

    def _add_tab(self, *, mode: str = "openclone", title: Optional[str] = None) -> None:
        sess = self.bridge.create_tab(mode=mode, title=title)
        frame = tk.Frame(self.notebook, bg=BG_DARK)
        txt = tk.Text(frame, bg=BG_DARK, fg=TEXT_PRIMARY, insertbackground=GOLD_BRIGHT, font=("Consolas", 10), relief=tk.FLAT, wrap=tk.WORD)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert(tk.END, f"Welcome to OpenClone Desktop Terminal ({sess.title}).\nType 'help' or 'doctor' below.\n\n")
        txt.configure(state=tk.DISABLED)
        self.notebook.add(frame, text=sess.title)
        self.notebook.select(frame)
        self._tab_widgets[sess.tab_id] = {"frame": frame, "text": txt, "session": sess}
        self._active_tab_id = sess.tab_id
        if mode in TerminalTabSession.SYSTEM_SHELLS:
            sess.start_system_shell()
        self.cmd_entry.focus_set()

    def _on_default_shell_changed(self, _evt: object) -> None:
        chosen = self._default_shell_var.get().strip()
        try:
            self.bridge.set_preferred_shell(chosen)
            self._refresh_status_bar()
        except Exception as exc:
            sess = self._active_session()
            if sess:
                sess._append_output(f"[ERROR] {exc}")

    def _on_terminal_resize(self, evt: object) -> None:
        sess = self._active_session()
        if not sess:
            return
        w = getattr(evt, "width", 960)
        h = getattr(evt, "height", 500)
        cols = max(60, int(w / 8))
        rows = max(16, int(h / 18))
        sess.resize(cols, rows)

    def _on_tab_changed(self, _evt: object) -> None:
        cur = self.notebook.select()
        for tid, info in self._tab_widgets.items():
            if str(info["frame"]) == str(cur):
                self._active_tab_id = tid
                break

    def _active_session(self) -> Optional[TerminalTabSession]:
        if not self._active_tab_id:
            return None
        info = self._tab_widgets.get(self._active_tab_id)
        return info["session"] if info else None  # type: ignore[return-value]

    def _on_submit(self, _evt: object) -> None:
        cmd = self.cmd_entry.get().strip()
        self.cmd_entry.delete(0, tk.END)
        sess = self._active_session()
        if not sess or not cmd:
            return
        self._history_idx = -1
        sess.execute(cmd)
        self._refresh_status_bar()

    def _on_history_up(self, _evt: object) -> str:
        sess = self._active_session()
        if not sess or not sess.history:
            return "break"
        if self._history_idx == -1:
            self._history_idx = len(sess.history) - 1
        else:
            self._history_idx = max(0, self._history_idx - 1)
        self.cmd_entry.delete(0, tk.END)
        self.cmd_entry.insert(0, sess.history[self._history_idx])
        return "break"

    def _on_history_down(self, _evt: object) -> str:
        sess = self._active_session()
        if not sess or not sess.history or self._history_idx == -1:
            return "break"
        if self._history_idx < len(sess.history) - 1:
            self._history_idx += 1
            val = sess.history[self._history_idx]
        else:
            self._history_idx = -1
            val = ""
        self.cmd_entry.delete(0, tk.END)
        self.cmd_entry.insert(0, val)
        return "break"

    def _clear_active_tab(self) -> None:
        sess = self._active_session()
        if sess:
            sess.execute("clear")

    def _interrupt_active_tab(self) -> None:
        sess = self._active_session()
        if sess:
            sess.interrupt()

    def _search_active_tab(self) -> None:
        if not self._active_tab_id:
            return
        term = simpledialog.askstring("Search Terminal", "Find text:")
        if not term:
            return
        txt: tk.Text = self._tab_widgets[self._active_tab_id]["text"]  # type: ignore[assignment]
        txt.tag_remove("search_hit", "1.0", tk.END)
        idx = txt.search(term, "1.0", nocase=True, stopindex=tk.END)
        if idx:
            end_idx = f"{idx}+{len(term)}c"
            txt.tag_add("search_hit", idx, end_idx)
            txt.tag_config("search_hit", background=GOLD, foreground=BG_DARK)
            txt.see(idx)
        else:
            messagebox.showinfo("Search Terminal", f"'{term}' not found.")

    def _poll_output(self) -> None:
        for tid, info in list(self._tab_widgets.items()):
            sess: TerminalTabSession = info["session"]  # type: ignore[assignment]
            txt: tk.Text = info["text"]  # type: ignore[assignment]
            while not sess.output_queue.empty():
                line = sess.output_queue.get_nowait()
                txt.configure(state=tk.NORMAL)
                if line == "__CLEAR__":
                    txt.delete("1.0", tk.END)
                else:
                    txt.insert(tk.END, line + "\n")
                    txt.see(tk.END)
                txt.configure(state=tk.DISABLED)
        self.root.after(80, self._poll_output)

    def _refresh_status_bar(self) -> None:
        st = self.bridge.get_status_bar_info()
        self.status_bar.configure(
            text=(
                f"OpenClone v{st['version']}   |   "
                f"Provider: {st['provider']} ({st['connection']})   |   "
                f"Model: {st['model']}   |   "
                f"Runtime: {st['runtime']}"
            )
        )

    def _on_close(self) -> None:
        self.bridge.close_all()
        self.root.destroy()

    def run(self) -> int:
        self.root.mainloop()
        return 0


def launch_desktop(workspace_root: Optional[Path] = None) -> int:
    return OpenCloneDesktopApp(workspace_root=workspace_root).run()
