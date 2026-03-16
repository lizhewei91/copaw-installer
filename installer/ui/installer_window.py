# -*- coding: utf-8 -*-
"""CoPaw Installer – multi-page wizard window."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

import customtkinter as ctk
from tkinter import filedialog

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

CLR_BG = "#0f172a"
CLR_CARD = "#1e293b"
CLR_HEADER = "#0f172a"
CLR_GREEN = "#22c55e"
CLR_RED = "#ef4444"
CLR_BLUE = "#3b82f6"
CLR_YELLOW = "#f59e0b"
CLR_GRAY = "#94a3b8"
CLR_TEXT = "#f1f5f9"
CLR_MUTED = "#64748b"

DEFAULT_INSTALL_DIR = r"C:\Program Files (x86)\copaw"


class InstallerWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("CoPaw 安装程序")
        self.geometry("700x520")
        self.resizable(False, False)
        self.configure(fg_color=CLR_BG)

        # Detect existing installation
        from installer.core.detect import get_install_info
        self._install_info = get_install_info()

        self._pages: list[ctk.CTkFrame] = []
        self._current_page = 0
        self._install_dir = ctk.StringVar(value=DEFAULT_INSTALL_DIR)
        self._create_desktop = ctk.BooleanVar(value=True)
        self._cancel_flag = False

        self._build_chrome()

        if self._install_info:
            self._show_already_installed_page()
        else:
            self._build_all_pages()
            self._show_page(0)

    # ── Chrome (header + footer) ───────────────────────────────────────────

    def _build_chrome(self):
        # Header
        self._header = ctk.CTkFrame(self, fg_color=CLR_CARD, corner_radius=0, height=72)
        self._header.pack(fill="x", side="top")
        self._header.pack_propagate(False)

        ctk.CTkLabel(
            self._header,
            text="🐾  CoPaw 安装程序",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(side="left", padx=24, pady=16)

        self._step_lbl = ctk.CTkLabel(
            self._header,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=CLR_MUTED,
        )
        self._step_lbl.pack(side="right", padx=24)

        # Content area
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.pack(fill="both", expand=True, padx=0, pady=0)

        # Footer
        self._footer = ctk.CTkFrame(self, fg_color=CLR_CARD, corner_radius=0, height=60)
        self._footer.pack(fill="x", side="bottom")
        self._footer.pack_propagate(False)

        btn_frame = ctk.CTkFrame(self._footer, fg_color="transparent")
        btn_frame.pack(side="right", padx=20, pady=10)

        self._btn_cancel = ctk.CTkButton(
            btn_frame, text="取消", width=90, height=36,
            fg_color="#374151", hover_color="#4b5563",
            command=self._on_cancel,
        )
        self._btn_cancel.pack(side="left", padx=(0, 8))

        self._btn_back = ctk.CTkButton(
            btn_frame, text="< 上一步", width=90, height=36,
            fg_color="#374151", hover_color="#4b5563",
            command=self._go_back,
            state="disabled",
        )
        self._btn_back.pack(side="left", padx=(0, 8))

        self._btn_next = ctk.CTkButton(
            btn_frame, text="下一步 >", width=110, height=36,
            fg_color=CLR_BLUE, hover_color="#2563eb",
            command=self._go_next,
        )
        self._btn_next.pack(side="left")

    def _update_nav(self):
        idx = self._current_page
        total = len(self._pages)
        self._step_lbl.configure(text=f"步骤 {idx + 1} / {total}")
        self._btn_back.configure(state="normal" if idx > 0 else "disabled")

    # ── Page navigation ────────────────────────────────────────────────────

    def _clear_content(self):
        for w in self._content.winfo_children():
            w.destroy()

    def _show_page(self, idx: int):
        # Hide all pages, show the target
        for i, page in enumerate(self._pages):
            if i == idx:
                page.place(relwidth=1, relheight=1)
                page.lift()
            else:
                page.place_forget()
        self._current_page = idx
        self._update_nav()

    def _go_next(self):
        if self._current_page < len(self._pages) - 1:
            if self._current_page == 1:  # options page
                if not self._validate_options():
                    return
            self._show_page(self._current_page + 1)
            if self._current_page == 2:  # progress page
                self._btn_next.configure(state="disabled", text="安装中…")
                self._btn_back.configure(state="disabled")
                self._btn_cancel.configure(state="normal", text="取消安装")
                self._start_install()

    def _go_back(self):
        if self._current_page > 0:
            self._show_page(self._current_page - 1)

    def _on_cancel(self):
        if self._current_page == 2:
            self._cancel_flag = True
            self._btn_cancel.configure(text="正在取消…", state="disabled")
            if hasattr(self, "_installer"):
                self._installer.cancel()
        else:
            self.destroy()

    # ── Already installed page ─────────────────────────────────────────────

    def _show_already_installed_page(self):
        self._clear_content()
        self._btn_next.configure(state="disabled")
        self._btn_back.configure(state="disabled")
        self._btn_cancel.configure(text="关闭")
        self._step_lbl.configure(text="")

        frame = ctk.CTkFrame(self._content, fg_color="transparent")
        frame.place(relwidth=1, relheight=1)

        inner = ctk.CTkFrame(frame, fg_color=CLR_CARD, corner_radius=16)
        inner.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.85, relheight=0.75)

        ctk.CTkLabel(
            inner, text="✅", font=ctk.CTkFont(size=48)
        ).pack(pady=(30, 8))

        ctk.CTkLabel(
            inner,
            text="CoPaw 已安装",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=CLR_GREEN,
        ).pack(pady=(0, 4))

        install_dir = self._install_info.get("install_dir", "未知")
        ctk.CTkLabel(
            inner,
            text=f"安装位置：{install_dir}",
            font=ctk.CTkFont(size=13),
            text_color=CLR_MUTED,
        ).pack(pady=(0, 20))

        btn_frame = ctk.CTkFrame(inner, fg_color="transparent")
        btn_frame.pack(pady=(0, 20))

        ctk.CTkButton(
            btn_frame,
            text="▶  启动管理界面",
            width=160, height=40,
            fg_color=CLR_GREEN, hover_color="#16a34a",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._launch_manager,
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame,
            text="🗑  卸载 CoPaw",
            width=160, height=40,
            fg_color=CLR_RED, hover_color="#b91c1c",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._start_uninstall_flow,
        ).pack(side="left", padx=8)

    def _launch_manager(self):
        install_dir = self._install_info.get("install_dir", "")
        manager_exe = Path(install_dir) / "copaw-manager" / "copaw-manager.exe"
        if manager_exe.exists():
            subprocess.Popen(
                [str(manager_exe)],
                stdin=subprocess.DEVNULL,
                cwd=str(manager_exe.parent),
                creationflags=subprocess.DETACHED_PROCESS,
            )
            self.after(500, self.destroy)
        else:
            self._show_error_msg(f"未找到 copaw-manager.exe\n路径：{manager_exe}\n请重新安装。")

    def _start_uninstall_flow(self):
        self._clear_content()
        self._build_uninstall_page()

    def _build_uninstall_page(self):
        frame = ctk.CTkFrame(self._content, fg_color="transparent")
        frame.place(relwidth=1, relheight=1)

        self._btn_next.configure(state="disabled")
        self._btn_back.configure(state="disabled")
        self._btn_cancel.configure(text="关闭", command=self.destroy)
        self._step_lbl.configure(text="卸载")

        ctk.CTkLabel(
            frame,
            text="🗑  正在卸载 CoPaw",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(pady=(28, 12))

        self._uninstall_progress = ctk.CTkProgressBar(frame, width=560, height=16)
        self._uninstall_progress.pack(pady=(0, 12))
        self._uninstall_progress.set(0)

        self._uninstall_step_lbl = ctk.CTkLabel(
            frame, text="准备卸载…",
            font=ctk.CTkFont(size=13), text_color=CLR_MUTED,
        )
        self._uninstall_step_lbl.pack(pady=(0, 8))

        self._uninstall_log = ctk.CTkTextbox(
            frame, height=220, width=640,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#0d1117", text_color="#d1d5db",
        )
        self._uninstall_log.pack(padx=20, pady=(0, 16))

        # Start uninstall in background
        install_dir = self._install_info.get("install_dir", str(Path.home() / ".copaw"))
        threading.Thread(
            target=self._run_uninstall, args=(install_dir,), daemon=True
        ).start()

    def _run_uninstall(self, install_dir: str):
        from installer.core.uninstaller import Uninstaller

        def log_cb(msg):
            self.after(0, lambda m=msg: self._append_uninstall_log(m))

        def prog_cb(pct, step):
            self.after(0, lambda p=pct, s=step: self._update_uninstall_progress(p, s))

        u = Uninstaller(install_dir, log_cb=log_cb, progress_cb=prog_cb)
        ok = u.run()
        self.after(0, lambda: self._on_uninstall_done(ok))

    def _append_uninstall_log(self, msg: str):
        self._uninstall_log.configure(state="normal")
        self._uninstall_log.insert("end", msg + "\n")
        self._uninstall_log.configure(state="disabled")
        self._uninstall_log.see("end")

    def _update_uninstall_progress(self, pct: float, step: str):
        if pct >= 0:
            self._uninstall_progress.set(pct / 100)
        self._uninstall_step_lbl.configure(text=step)

    def _on_uninstall_done(self, ok: bool):
        if ok:
            self._uninstall_step_lbl.configure(text="✅ 卸载完成", text_color=CLR_GREEN)
        else:
            self._uninstall_step_lbl.configure(text="❌ 卸载遇到问题，请手动清理", text_color=CLR_RED)
        self._btn_cancel.configure(text="关闭", state="normal", command=self.destroy)

    # ── Page builders ──────────────────────────────────────────────────────

    def _build_all_pages(self):
        self._pages = [
            self._build_welcome_page(),
            self._build_options_page(),
            self._build_progress_page(),
            self._build_finish_page(),
        ]

    def _build_welcome_page(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self._content, fg_color="transparent")

        inner = ctk.CTkFrame(frame, fg_color=CLR_CARD, corner_radius=16)
        inner.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.88, relheight=0.88)

        ctk.CTkLabel(
            inner, text="🐾",
            font=ctk.CTkFont(size=52),
        ).pack(pady=(28, 4))

        ctk.CTkLabel(
            inner, text="欢迎安装 CoPaw",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            inner,
            text="CoPaw 是一个强大的 AI 助手，支持多种渠道集成。\n本向导将引导您完成安装过程。",
            font=ctk.CTkFont(size=14),
            text_color=CLR_MUTED,
            justify="center",
        ).pack(pady=(0, 20))

        features_frame = ctk.CTkFrame(inner, fg_color="#0d1117", corner_radius=10)
        features_frame.pack(padx=30, fill="x", pady=(0, 20))

        for icon, text in [
            ("🤖", "多 AI 模型支持 (OpenAI / Claude / Gemini)"),
            ("💬", "多渠道集成 (钉钉 / 飞书 / Discord)"),
            ("⚡", "技能扩展系统"),
            ("🌐", "Web 管理控制台"),
        ]:
            row = ctk.CTkFrame(features_frame, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(row, text=icon, font=ctk.CTkFont(size=14), width=24).pack(side="left")
            ctk.CTkLabel(
                row, text=text, font=ctk.CTkFont(size=13),
                text_color=CLR_TEXT, anchor="w",
            ).pack(side="left", padx=8)

        return frame

    def _build_options_page(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self._content, fg_color="transparent")

        ctk.CTkLabel(
            frame,
            text="安装选项",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(pady=(24, 16), padx=30, anchor="w")

        # Install dir
        dir_card = ctk.CTkFrame(frame, fg_color=CLR_CARD, corner_radius=10)
        dir_card.pack(fill="x", padx=24, pady=(0, 12))

        ctk.CTkLabel(
            dir_card, text="安装位置",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(anchor="w", padx=16, pady=(14, 4))

        ctk.CTkLabel(
            dir_card,
            text="CoPaw 将安装到以下目录（可自定义）",
            font=ctk.CTkFont(size=12),
            text_color=CLR_MUTED,
        ).pack(anchor="w", padx=16)

        dir_row = ctk.CTkFrame(dir_card, fg_color="transparent")
        dir_row.pack(fill="x", padx=16, pady=12)

        self._dir_entry = ctk.CTkEntry(
            dir_row,
            textvariable=self._install_dir,
            width=440, height=36,
            font=ctk.CTkFont(size=13),
            fg_color="#0d1117",
            border_color=CLR_BLUE,
        )
        self._dir_entry.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            dir_row, text="浏览…", width=80, height=36,
            fg_color="#374151", hover_color="#4b5563",
            command=self._browse_dir,
        ).pack(side="left")

        self._dir_warn_lbl = ctk.CTkLabel(
            dir_card, text="", font=ctk.CTkFont(size=11), text_color=CLR_YELLOW
        )
        self._dir_warn_lbl.pack(anchor="w", padx=16, pady=(0, 10))

        # Shortcut
        sc_card = ctk.CTkFrame(frame, fg_color=CLR_CARD, corner_radius=10)
        sc_card.pack(fill="x", padx=24, pady=(0, 12))

        ctk.CTkLabel(
            sc_card, text="快捷方式",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(anchor="w", padx=16, pady=(14, 4))

        ctk.CTkCheckBox(
            sc_card,
            text="在桌面创建 CoPaw Manager 快捷方式",
            variable=self._create_desktop,
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=16, pady=(0, 14))

        # Disk space note
        ctk.CTkLabel(
            frame,
            text="ℹ  安装需要约 2-4 GB 磁盘空间（含 Python 环境及依赖）",
            font=ctk.CTkFont(size=12),
            text_color=CLR_MUTED,
        ).pack(padx=24, anchor="w")

        return frame

    def _build_progress_page(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self._content, fg_color="transparent")

        ctk.CTkLabel(
            frame, text="正在安装 CoPaw…",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(pady=(20, 12), padx=24, anchor="w")

        self._progress_bar = ctk.CTkProgressBar(frame, height=18, corner_radius=9)
        self._progress_bar.pack(fill="x", padx=24, pady=(0, 4))
        self._progress_bar.set(0)

        self._progress_lbl = ctk.CTkLabel(
            frame, text="准备安装…",
            font=ctk.CTkFont(size=13), text_color=CLR_MUTED,
        )
        self._progress_lbl.pack(anchor="w", padx=24, pady=(0, 8))

        self._progress_log = ctk.CTkTextbox(
            frame, height=280,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#0d1117", text_color="#d1d5db",
        )
        self._progress_log.pack(fill="x", padx=24, pady=(0, 12))

        return frame

    def _build_finish_page(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self._content, fg_color="transparent")

        inner = ctk.CTkFrame(frame, fg_color=CLR_CARD, corner_radius=16)
        inner.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.88, relheight=0.82)

        self._finish_icon_lbl = ctk.CTkLabel(
            inner, text="✅", font=ctk.CTkFont(size=52),
        )
        self._finish_icon_lbl.pack(pady=(28, 8))

        self._finish_title_lbl = ctk.CTkLabel(
            inner, text="安装完成！",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=CLR_GREEN,
        )
        self._finish_title_lbl.pack(pady=(0, 8))

        self._finish_desc_lbl = ctk.CTkLabel(
            inner,
            text="CoPaw 已成功安装。\n下一步请配置 LLM 提供商（如 OpenAI / Claude）才能使用完整功能。",
            font=ctk.CTkFont(size=13),
            text_color=CLR_MUTED,
            justify="center",
        )
        self._finish_desc_lbl.pack(pady=(0, 16))

        self._launch_manager_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            inner,
            text="立即启动 CoPaw Manager",
            variable=self._launch_manager_var,
            font=ctk.CTkFont(size=13),
        ).pack(pady=(0, 20))

        ctk.CTkButton(
            inner, text="完成",
            width=140, height=42,
            fg_color=CLR_GREEN, hover_color="#16a34a",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_finish,
        ).pack()

        return frame

    # ── Validation & helpers ───────────────────────────────────────────────

    def _validate_options(self) -> bool:
        d = self._install_dir.get().strip()
        if not d:
            self._dir_warn_lbl.configure(text="⚠ 请输入安装路径")
            return False
        try:
            p = Path(d)
            if p.exists() and not p.is_dir():
                self._dir_warn_lbl.configure(text="⚠ 所选路径不是目录")
                return False
        except Exception:
            self._dir_warn_lbl.configure(text="⚠ 无效路径")
            return False
        self._dir_warn_lbl.configure(text="")
        return True

    def _browse_dir(self):
        d = filedialog.askdirectory(
            title="选择安装位置",
            initialdir=self._install_dir.get() or str(Path.home()),
        )
        if d:
            self._install_dir.set(d)

    def _show_error_msg(self, msg: str):
        dlg = ctk.CTkToplevel(self)
        dlg.title("错误")
        dlg.geometry("400x160")
        dlg.grab_set()
        ctk.CTkLabel(dlg, text="❌  " + msg, font=ctk.CTkFont(size=13), wraplength=360).pack(pady=30)
        ctk.CTkButton(dlg, text="确定", width=80, command=dlg.destroy).pack()

    # ── Install logic ──────────────────────────────────────────────────────

    def _start_install(self):
        from installer.core.installer import Installer

        install_dir = self._install_dir.get().strip()
        create_sc = self._create_desktop.get()

        # Find source dir
        source_dir = self._find_source_dir()

        self._installer = Installer(
            install_dir=install_dir,
            create_desktop_sc=create_sc,
            log_cb=self._append_install_log,
            progress_cb=self._update_install_progress,
            source_dir=source_dir,
        )

        threading.Thread(target=self._run_install, daemon=True).start()

    def _find_source_dir(self) -> Optional[str]:
        """Find bundled CoPaw source directory."""
        import sys as _sys
        if getattr(_sys, "frozen", False):
            bundle_dir = Path(_sys._MEIPASS)
            src = bundle_dir / "CoPaw-source"
            if src.exists():
                return str(src)
        # Development: look for local source
        dev_src = Path(__file__).parent.parent.parent / "source" / "CoPaw-0.0.3"
        if dev_src.exists():
            return str(dev_src)
        return None

    def _run_install(self):
        ok = self._installer.run()
        self.after(0, lambda: self._on_install_done(ok))

    def _append_install_log(self, msg: str):
        self.after(0, lambda m=msg: self._do_append_log(m))

    def _do_append_log(self, msg: str):
        if hasattr(self, "_progress_log"):
            self._progress_log.configure(state="normal")
            self._progress_log.insert("end", msg + "\n")
            self._progress_log.configure(state="disabled")
            self._progress_log.see("end")

    def _update_install_progress(self, pct: float, step: str):
        self.after(0, lambda p=pct, s=step: self._do_update_progress(p, s))

    def _do_update_progress(self, pct: float, step: str):
        if hasattr(self, "_progress_bar"):
            if pct < 0:
                self._progress_bar.configure(progress_color=CLR_RED)
            else:
                self._progress_bar.set(pct / 100)
            self._progress_lbl.configure(text=step)

    def _on_install_done(self, ok: bool):
        if ok:
            self._btn_next.configure(state="normal", text="完成", command=self._on_finish)
            self._btn_cancel.configure(state="disabled")
            self._btn_back.configure(state="disabled")
            self._show_page(3)  # finish page
        else:
            self._btn_next.configure(state="disabled", text="安装失败")
            self._btn_cancel.configure(text="关闭", state="normal")
            if hasattr(self, "_finish_icon_lbl"):
                self._finish_icon_lbl.configure(text="❌")
                self._finish_title_lbl.configure(text="安装失败", text_color=CLR_RED)
                self._finish_desc_lbl.configure(
                    text="安装过程中遇到错误，请查看日志了解详情。"
                )

    def _on_finish(self):
        if self._launch_manager_var.get():
            install_dir = self._install_dir.get().strip()
            manager_exe = Path(install_dir) / "copaw-manager" / "copaw-manager.exe"
            if manager_exe.exists():
                subprocess.Popen(
                    [str(manager_exe)],
                    stdin=subprocess.DEVNULL,
                    cwd=str(manager_exe.parent),
                    creationflags=subprocess.DETACHED_PROCESS if sys.platform == "win32" else 0,
                )
        self.destroy()
