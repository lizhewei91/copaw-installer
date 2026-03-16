# -*- coding: utf-8 -*-
"""Standalone CoPaw uninstall window."""
from __future__ import annotations

import threading
from pathlib import Path

import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

CLR_BG = "#0f172a"
CLR_CARD = "#1e293b"
CLR_GREEN = "#22c55e"
CLR_RED = "#ef4444"
CLR_TEXT = "#f1f5f9"
CLR_MUTED = "#64748b"
CLR_YELLOW = "#f59e0b"


class UninstallWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("CoPaw 卸载程序")
        self.geometry("560x480")
        self.resizable(False, False)
        self.configure(fg_color=CLR_BG)

        from installer.core.detect import get_install_info
        self._install_info = get_install_info()
        self._install_dir = (
            self._install_info.get("install_dir", str(Path.home() / ".copaw"))
            if self._install_info
            else str(Path.home() / ".copaw")
        )

        self._build_header()
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.pack(fill="both", expand=True, padx=24, pady=16)

        if not self._install_info:
            self._build_not_found()
        else:
            self._build_confirm()

    # ── Header ─────────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=CLR_CARD, corner_radius=0, height=64)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)
        ctk.CTkLabel(
            hdr,
            text="🗑  CoPaw 卸载程序",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=CLR_TEXT,
        ).pack(side="left", padx=24, pady=16)

    # ── Not installed ───────────────────────────────────────────────────────

    def _build_not_found(self):
        ctk.CTkLabel(
            self._content,
            text="❌  未检测到 CoPaw 安装",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=CLR_RED,
        ).pack(pady=(60, 12))
        ctk.CTkLabel(
            self._content,
            text="未找到 CoPaw 的安装记录。\n如需手动清理，请删除 ~/.copaw 目录。",
            font=ctk.CTkFont(size=13),
            text_color=CLR_MUTED,
            justify="center",
        ).pack()
        ctk.CTkButton(
            self._content, text="关闭", width=100, command=self.destroy
        ).pack(pady=24)

    # ── Confirm page ────────────────────────────────────────────────────────

    def _build_confirm(self):
        card = ctk.CTkFrame(self._content, fg_color=CLR_CARD, corner_radius=12)
        card.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(
            card,
            text="⚠  即将卸载 CoPaw",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=CLR_YELLOW,
        ).pack(pady=(20, 8), padx=20)

        ctk.CTkLabel(
            card,
            text=f"安装位置：{self._install_dir}",
            font=ctk.CTkFont(size=13),
            text_color=CLR_MUTED,
        ).pack(pady=(0, 8), padx=20)

        ctk.CTkLabel(
            card,
            text="卸载将删除：Python 虚拟环境、管理工具、桌面快捷方式及应用数据。\n此操作不可撤销！",
            font=ctk.CTkFont(size=12),
            text_color=CLR_MUTED,
            justify="center",
            wraplength=480,
        ).pack(pady=(0, 20), padx=20)

        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(pady=(0, 20))

        ctk.CTkButton(
            btn_frame, text="取消", width=100,
            fg_color="#374151", hover_color="#4b5563",
            command=self.destroy,
        ).pack(side="left", padx=8)

        self._start_btn = ctk.CTkButton(
            btn_frame, text="开始卸载", width=130,
            fg_color=CLR_RED, hover_color="#b91c1c",
            font=ctk.CTkFont(weight="bold"),
            command=self._start_uninstall,
        )
        self._start_btn.pack(side="left", padx=8)

        # Progress section (hidden until uninstall starts)
        self._progress_frame = ctk.CTkFrame(self._content, fg_color="transparent")

        self._progress_bar = ctk.CTkProgressBar(self._progress_frame, height=14)
        self._progress_bar.pack(fill="x", pady=(0, 4))
        self._progress_bar.set(0)

        self._step_lbl = ctk.CTkLabel(
            self._progress_frame, text="",
            font=ctk.CTkFont(size=13), text_color=CLR_MUTED,
        )
        self._step_lbl.pack(anchor="w", pady=(0, 8))

        self._log_box = ctk.CTkTextbox(
            self._progress_frame, height=180,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#0d1117", text_color="#d1d5db",
        )
        self._log_box.pack(fill="x")

        self._close_btn = ctk.CTkButton(
            self._progress_frame, text="关闭", width=100,
            state="disabled",
            command=self.destroy,
        )
        self._close_btn.pack(pady=(12, 0))

    # ── Uninstall logic ─────────────────────────────────────────────────────

    def _start_uninstall(self):
        self._start_btn.configure(state="disabled")
        self._progress_frame.pack(fill="x")
        threading.Thread(target=self._run_uninstall, daemon=True).start()

    def _run_uninstall(self):
        from installer.core.uninstaller import Uninstaller

        def log_cb(msg):
            self.after(0, lambda m=msg: self._append_log(m))

        def prog_cb(pct, step):
            self.after(0, lambda p=pct, s=step: self._update_progress(p, s))

        u = Uninstaller(self._install_dir, log_cb=log_cb, progress_cb=prog_cb)
        ok = u.run()
        self.after(0, lambda: self._on_done(ok))

    def _append_log(self, msg: str):
        self._log_box.configure(state="normal")
        self._log_box.insert("end", msg + "\n")
        self._log_box.configure(state="disabled")
        self._log_box.see("end")

    def _update_progress(self, pct: float, step: str):
        if pct >= 0:
            self._progress_bar.set(pct / 100)
        self._step_lbl.configure(text=step)

    def _on_done(self, ok: bool):
        if ok:
            self._step_lbl.configure(text="✅ 卸载完成", text_color=CLR_GREEN)
        else:
            self._step_lbl.configure(text="❌ 卸载遇到问题，请手动清理", text_color=CLR_RED)
        self._close_btn.configure(state="normal")
