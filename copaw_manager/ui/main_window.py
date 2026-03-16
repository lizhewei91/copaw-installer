# -*- coding: utf-8 -*-
"""CoPaw Manager – main application window."""
from __future__ import annotations

import threading
import webbrowser
from datetime import datetime

import customtkinter as ctk

from ..core.config import Config
from ..core.service import CopawService, ServiceStatus
from ..core.health import check_health

# ── Appearance ─────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ── Color palette ──────────────────────────────────────────────────────────
CLR_GREEN = "#22c55e"
CLR_RED = "#ef4444"
CLR_YELLOW = "#f59e0b"
CLR_GRAY = "#6b7280"
CLR_BLUE = "#3b82f6"
CLR_BG_DARK = "#1a1a2e"
CLR_CARD = "#16213e"


class MainWindow(ctk.CTk):
    def __init__(self, config: Config, service: CopawService):
        super().__init__()
        self.config = config
        self.service = service

        self._health_thread: threading.Thread | None = None
        self._auto_refresh_health = False

        self.title("CoPaw Manager")
        self.geometry("960x640")
        self.minsize(800, 560)
        self.configure(fg_color=CLR_BG_DARK)

        # Register status callback
        self.service.add_status_callback(self._on_status_change)

        self._build_ui()
        self._update_status_ui(self.service.get_status())

        # Start polling logs & status
        self._poll_logs()
        self._poll_status()

    # ── UI construction ────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Header ─────────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color=CLR_CARD, corner_radius=0, height=70)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        # Logo / title
        title_lbl = ctk.CTkLabel(
            header,
            text="🐾  CoPaw Manager",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="white",
        )
        title_lbl.pack(side="left", padx=24, pady=16)

        # Status indicator (right side of header)
        status_frame = ctk.CTkFrame(header, fg_color="transparent")
        status_frame.pack(side="right", padx=24, pady=10)

        self._status_dot = ctk.CTkLabel(
            status_frame,
            text="●",
            font=ctk.CTkFont(size=20),
            text_color=CLR_GRAY,
            width=24,
        )
        self._status_dot.pack(side="left", padx=(0, 6))

        self._status_lbl = ctk.CTkLabel(
            status_frame,
            text="检测中…",
            font=ctk.CTkFont(size=14),
            text_color=CLR_GRAY,
        )
        self._status_lbl.pack(side="left")

        # ── Control bar ────────────────────────────────────────────────────
        ctrl = ctk.CTkFrame(self, fg_color=CLR_CARD, corner_radius=0, height=60)
        ctrl.pack(fill="x", side="top", pady=(1, 0))
        ctrl.pack_propagate(False)

        inner = ctk.CTkFrame(ctrl, fg_color="transparent")
        inner.pack(side="left", padx=24, pady=10)

        self._btn_start = ctk.CTkButton(
            inner,
            text="▶  启动服务",
            width=130,
            height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=CLR_GREEN,
            hover_color="#16a34a",
            command=self._start_service,
        )
        self._btn_start.pack(side="left", padx=(0, 10))

        self._btn_stop = ctk.CTkButton(
            inner,
            text="■  停止服务",
            width=130,
            height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=CLR_RED,
            hover_color="#b91c1c",
            command=self._stop_service,
            state="disabled",
        )
        self._btn_stop.pack(side="left", padx=(0, 10))

        self._btn_health = ctk.CTkButton(
            inner,
            text="⚡  健康检测",
            width=130,
            height=38,
            font=ctk.CTkFont(size=13),
            fg_color="#374151",
            hover_color="#4b5563",
            command=self._run_health_check,
        )
        self._btn_health.pack(side="left", padx=(0, 10))

        self._btn_console = ctk.CTkButton(
            inner,
            text="🌐  打开控制台",
            width=140,
            height=38,
            font=ctk.CTkFont(size=13),
            fg_color="#1d4ed8",
            hover_color="#1e40af",
            command=self._open_console,
        )
        self._btn_console.pack(side="left")

        # URL label (right side of ctrl bar)
        self._url_lbl = ctk.CTkLabel(
            ctrl,
            text=self.config.get_service_url(),
            font=ctk.CTkFont(size=13),
            text_color="#94a3b8",
            cursor="hand2",
        )
        self._url_lbl.pack(side="right", padx=24)
        self._url_lbl.bind("<Button-1>", lambda _: self._open_console())

        # ── Tabview ────────────────────────────────────────────────────────
        tab_frame = ctk.CTkFrame(self, fg_color="transparent")
        tab_frame.pack(fill="both", expand=True, padx=16, pady=(12, 8))

        self._tabview = ctk.CTkTabview(
            tab_frame,
            fg_color=CLR_CARD,
            segmented_button_fg_color="#0f172a",
            segmented_button_selected_color=CLR_BLUE,
            segmented_button_selected_hover_color="#2563eb",
            segmented_button_unselected_color="#0f172a",
            segmented_button_unselected_hover_color="#1e293b",
            corner_radius=10,
        )
        self._tabview.pack(fill="both", expand=True)

        # ── Tab 1: Logs ─────────────────────────────────────────────────────
        self._tabview.add("📋  服务日志")
        log_tab = self._tabview.tab("📋  服务日志")

        # Toolbar inside log tab
        log_toolbar = ctk.CTkFrame(log_tab, fg_color="transparent", height=36)
        log_toolbar.pack(fill="x", padx=8, pady=(8, 4))
        log_toolbar.pack_propagate(False)

        ctk.CTkButton(
            log_toolbar,
            text="清空",
            width=60,
            height=28,
            font=ctk.CTkFont(size=12),
            fg_color="#374151",
            hover_color="#4b5563",
            command=self._clear_logs,
        ).pack(side="left", padx=(0, 8))

        self._auto_scroll_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            log_toolbar,
            text="自动滚动",
            variable=self._auto_scroll_var,
            font=ctk.CTkFont(size=12),
            checkbox_width=16,
            checkbox_height=16,
        ).pack(side="left")

        self._log_count_lbl = ctk.CTkLabel(
            log_toolbar,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#6b7280",
        )
        self._log_count_lbl.pack(side="right")

        self._log_text = ctk.CTkTextbox(
            log_tab,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color="#0d1117",
            text_color="#d1d5db",
            wrap="word",
            state="disabled",
            activate_scrollbars=True,
        )
        self._log_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._log_line_count = 0

        # ── Tab 2: Health ──────────────────────────────────────────────────
        self._tabview.add("❤  健康检测")
        health_tab = self._tabview.tab("❤  健康检测")

        health_inner = ctk.CTkFrame(health_tab, fg_color="transparent")
        health_inner.pack(fill="both", expand=True, padx=20, pady=16)

        # Result card
        self._health_card = ctk.CTkFrame(
            health_inner, fg_color="#0d1117", corner_radius=12
        )
        self._health_card.pack(fill="x", pady=(0, 16))

        self._health_icon_lbl = ctk.CTkLabel(
            self._health_card,
            text="❓",
            font=ctk.CTkFont(size=48),
        )
        self._health_icon_lbl.pack(pady=(24, 4))

        self._health_status_lbl = ctk.CTkLabel(
            self._health_card,
            text='点击"健康检测"按钮开始检测',
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#94a3b8",
        )
        self._health_status_lbl.pack(pady=(0, 4))

        self._health_detail_lbl = ctk.CTkLabel(
            self._health_card,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#6b7280",
        )
        self._health_detail_lbl.pack(pady=(0, 24))

        # Details grid
        details_frame = ctk.CTkFrame(health_inner, fg_color="#0d1117", corner_radius=12)
        details_frame.pack(fill="x")

        self._health_rows: dict[str, ctk.CTkLabel] = {}
        rows_data = [
            ("服务地址", self.config.get_service_url()),
            ("版本", "–"),
            ("响应时间", "–"),
            ("检测时间", "–"),
        ]
        for i, (k, v) in enumerate(rows_data):
            ctk.CTkLabel(
                details_frame,
                text=k,
                font=ctk.CTkFont(size=13),
                text_color="#6b7280",
                anchor="w",
            ).grid(row=i, column=0, padx=20, pady=8, sticky="w")
            val_lbl = ctk.CTkLabel(
                details_frame,
                text=v,
                font=ctk.CTkFont(size=13),
                text_color="#e2e8f0",
                anchor="w",
            )
            val_lbl.grid(row=i, column=1, padx=20, pady=8, sticky="w")
            self._health_rows[k] = val_lbl

        # Auto-refresh toggle
        auto_frame = ctk.CTkFrame(health_inner, fg_color="transparent")
        auto_frame.pack(pady=12)
        self._auto_health_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            auto_frame,
            text="每 10 秒自动检测",
            variable=self._auto_health_var,
            font=ctk.CTkFont(size=13),
            command=self._toggle_auto_health,
        ).pack()

    # ── Actions ────────────────────────────────────────────────────────────

    def _start_service(self):
        self._btn_start.configure(state="disabled", text="启动中…")
        self._btn_stop.configure(state="disabled")

        def _do():
            success = self.service.start()
            self.after(0, lambda: self._on_start_done(success))

        threading.Thread(target=_do, daemon=True).start()

    def _on_start_done(self, success: bool):
        status = self.service.get_status()
        self._update_status_ui(status)
        if not success:
            self._append_log("[ERROR] 服务启动失败，请检查安装路径和配置。")

    def _stop_service(self):
        self._btn_stop.configure(state="disabled", text="停止中…")
        self._btn_start.configure(state="disabled")

        def _do():
            self.service.stop()
            self.after(0, lambda: self._update_status_ui(self.service.get_status()))

        threading.Thread(target=_do, daemon=True).start()

    def _open_console(self):
        webbrowser.open(self.config.get_service_url())

    def _run_health_check(self):
        if self._health_thread and self._health_thread.is_alive():
            return
        self._btn_health.configure(state="disabled", text="检测中…")

        def _do():
            result = check_health(self.config.host, self.config.port)
            self.after(0, lambda: self._update_health_ui(result))

        self._health_thread = threading.Thread(target=_do, daemon=True)
        self._health_thread.start()

    def _update_health_ui(self, result):
        self._btn_health.configure(state="normal", text="⚡  健康检测")

        if result.ok:
            self._health_icon_lbl.configure(text="✅")
            self._health_status_lbl.configure(text="服务健康", text_color=CLR_GREEN)
        else:
            self._health_icon_lbl.configure(text="❌")
            self._health_status_lbl.configure(text="服务异常", text_color=CLR_RED)

        self._health_detail_lbl.configure(text=result.message)
        self._health_rows["版本"].configure(
            text=result.version or "–"
        )
        self._health_rows["响应时间"].configure(
            text=f"{result.response_ms:.0f} ms" if result.response_ms else "–"
        )
        self._health_rows["检测时间"].configure(
            text=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

    def _toggle_auto_health(self):
        self._auto_refresh_health = self._auto_health_var.get()
        if self._auto_refresh_health:
            self._auto_health_loop()

    def _auto_health_loop(self):
        if not self._auto_refresh_health:
            return
        self._run_health_check()
        self.after(10_000, self._auto_health_loop)

    def _clear_logs(self):
        self._log_text.configure(state="normal")
        self._log_text.delete("1.0", "end")
        self._log_text.configure(state="disabled")
        self._log_line_count = 0
        self._log_count_lbl.configure(text="")

    def _append_log(self, text: str):
        max_lines = self.config.log_max_lines
        self._log_text.configure(state="normal")

        # Trim if too many lines
        if self._log_line_count >= max_lines:
            self._log_text.delete("1.0", f"{max_lines // 4}.0")
            self._log_line_count = max(0, self._log_line_count - max_lines // 4)

        self._log_text.insert("end", text + "\n")
        self._log_line_count += 1
        self._log_text.configure(state="disabled")

        if self._auto_scroll_var.get():
            self._log_text.see("end")

        self._log_count_lbl.configure(text=f"{self._log_line_count} 行")

    # ── Polling ────────────────────────────────────────────────────────────

    def _poll_logs(self):
        for line in self.service.get_new_logs():
            self._append_log(line)
        self.after(250, self._poll_logs)

    def _poll_status(self):
        current = self.service.get_status()
        self._update_status_ui(current)
        self.after(3000, self._poll_status)

    # ── Status UI update ───────────────────────────────────────────────────

    def _on_status_change(self, status: str):
        self.after(0, lambda: self._update_status_ui(status))

    def _update_status_ui(self, status: str):
        configs = {
            ServiceStatus.RUNNING: ("●", CLR_GREEN, "运行中", True, False),
            ServiceStatus.STARTING: ("●", CLR_YELLOW, "启动中…", False, False),
            ServiceStatus.STOPPING: ("●", CLR_YELLOW, "停止中…", False, False),
            ServiceStatus.STOPPED: ("●", CLR_GRAY, "已停止", False, True),
            ServiceStatus.ERROR: ("●", CLR_RED, "错误", False, True),
            ServiceStatus.NOT_INSTALLED: ("●", CLR_RED, "未安装", False, False),
        }
        dot, color, label, stop_en, start_en = configs.get(
            status, ("●", CLR_GRAY, status, False, False)
        )
        self._status_dot.configure(text=dot, text_color=color)
        self._status_lbl.configure(text=label, text_color=color)

        start_state = "normal" if start_en else "disabled"
        stop_state = "normal" if stop_en else "disabled"
        self._btn_start.configure(
            state=start_state,
            text="▶  启动服务",
            fg_color=CLR_GREEN if start_en else "#374151",
        )
        self._btn_stop.configure(
            state=stop_state,
            text="■  停止服务",
            fg_color=CLR_RED if stop_en else "#374151",
        )

    def on_close(self):
        """Called before window destruction."""
        self.destroy()
