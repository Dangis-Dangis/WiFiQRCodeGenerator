"""
Desktop WiFi QR generator (Tkinter, Windows-focused).
Run from repo root: python desktop/wifi_qr_generator.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from shared.core import (
    GRID_LAYOUTS,
    HAS_REPORTLAB,
    create_qr_image,
    generate_print_pdf,
    generate_wifi_string,
    get_current_ssid,
    get_profile_details,
    get_wifi_profiles,
    open_file,
    output_dir,
    render_print_preview_thumbnail,
    send_to_printer,
)


def _resource_path(relative_path: str) -> str:
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)


def _licenses_path() -> str:
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, "THIRD_PARTY_LICENSES.txt")
    return str(_ROOT / "THIRD_PARTY_LICENSES.txt")


class WiFiQRGenerator:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("WiFi QR Code Generator")
        self.root.geometry("920x700")
        self.root.minsize(820, 580)
        self.root.resizable(True, True)

        icon_path = _resource_path(os.path.join("assets", "icon.ico"))
        if os.path.exists(icon_path):
            self.root.iconbitmap(icon_path)

        self.ssid_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.security_var = tk.StringVar(value="WPA")
        self.hidden_var = tk.BooleanVar()

        self.copies_var = tk.IntVar(value=4)
        self.orientation_var = tk.StringVar(value="portrait")
        self.include_ssid_var = tk.BooleanVar(value=True)
        self.include_password_var = tk.BooleanVar(value=True)
        self.include_security_var = tk.BooleanVar(value=False)
        self.include_instruction_var = tk.BooleanVar(value=True)
        self.instruction_text_var = tk.StringVar(value="Scan to connect to WiFi")
        self.cut_lines_var = tk.BooleanVar(value=False)

        self.current_qr_image = None
        self._network_cache: dict[str, dict] = {}
        self._auto_filled = False
        self._qr_update_job = None
        self._preview_photo = None

        self.setup_ui()

    def setup_ui(self) -> None:
        # Grid keeps header / body / footer in separate rows so the footer is never squeezed off-screen.
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        header = ttk.Frame(self.root)
        header.grid(row=0, column=0, sticky=tk.EW, padx=12, pady=(14, 8))
        tk.Label(
            header,
            text="WiFi QR Code Generator",
            font=("Segoe UI", 22, "bold"),
        ).pack(anchor=tk.CENTER)

        content = ttk.Frame(self.root)
        content.grid(row=1, column=0, sticky=tk.NSEW, padx=12, pady=(0, 6))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        left_col = ttk.Frame(content)
        left_col.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 8))
        left_col.rowconfigure(1, weight=1, minsize=240)
        left_col.columnconfigure(0, weight=1)

        footer = ttk.Frame(self.root)
        footer.grid(row=2, column=0, sticky=tk.EW, padx=12, pady=(4, 14))
        ttk.Label(footer, text="\u00a9 2026 Dan O'Donovan  \u00b7").pack(side=tk.LEFT, pady=(2, 0))
        about_link = ttk.Label(footer, text="License & Attribution", cursor="hand2")
        about_link.pack(side=tk.LEFT, padx=(6, 0), pady=(2, 0))
        about_link.bind("<Button-1>", lambda e: self._show_about())

        network = ttk.LabelFrame(left_col, text="Network", padding=8)
        network.grid(row=0, column=0, sticky=tk.EW, pady=(0, 8))

        self._build_left_panel(network)
        self._build_qr_column(left_col)

        print_frame = ttk.LabelFrame(content, text="Print layout", padding=8)
        print_frame.grid(row=0, column=1, sticky=tk.NSEW)
        print_frame.columnconfigure(1, weight=1)
        self._build_print_panel(print_frame)

        self.ssid_var.trace_add("write", self._schedule_qr_update)
        self.password_var.trace_add("write", self._schedule_qr_update)
        self.security_var.trace_add("write", self._schedule_qr_update)
        self.hidden_var.trace_add("write", self._schedule_qr_update)

        self._refresh_networks()
        self.root.after_idle(self._render_qr_preview)

    def _build_left_panel(self, parent: ttk.Frame) -> None:
        r = 0

        ttk.Label(parent, text="Saved Windows profile:").grid(row=r, column=0, sticky=tk.W, pady=(0, 2))
        r += 1

        picker = ttk.Frame(parent)
        picker.grid(row=r, column=0, sticky=tk.W, pady=(0, 2))
        r += 1
        self.network_combo = ttk.Combobox(picker, state="readonly", width=28)
        self.network_combo.pack(side=tk.LEFT, padx=(0, 5))
        self.network_combo.bind("<<ComboboxSelected>>", self._on_network_selected)
        ttk.Button(picker, text="\u21bb", width=3, command=self._refresh_networks).pack(side=tk.LEFT)

        self.banner_label = ttk.Label(parent, text="", foreground="#2e7d32", wraplength=360, justify=tk.LEFT)
        self.banner_label.grid(row=r, column=0, sticky=tk.W)
        r += 1

        ttk.Label(parent, text="Uses netsh WLAN profiles on Windows.", foreground="gray").grid(
            row=r, column=0, sticky=tk.W, pady=(0, 8)
        )
        r += 1

        ttk.Label(parent, text="SSID:").grid(row=r, column=0, sticky=tk.W, pady=(4, 2))
        r += 1
        ssid_row = ttk.Frame(parent)
        ssid_row.grid(row=r, column=0, sticky=tk.W, pady=(0, 2))
        r += 1
        self.ssid_entry = ttk.Entry(ssid_row, textvariable=self.ssid_var, width=28)
        self.ssid_entry.pack(side=tk.LEFT)
        self.ssid_status = ttk.Label(ssid_row, text="", foreground="gray")
        self.ssid_status.pack(side=tk.LEFT, padx=(5, 0))
        self.ssid_edit_btn = ttk.Button(ssid_row, text="Edit", width=4, command=lambda: self._unlock_field("ssid"))
        self.ssid_edit_btn.pack(side=tk.LEFT, padx=(3, 0))
        self.ssid_edit_btn.pack_forget()

        ttk.Label(parent, text="Password:").grid(row=r, column=0, sticky=tk.W, pady=(6, 2))
        r += 1
        pass_row = ttk.Frame(parent)
        pass_row.grid(row=r, column=0, sticky=tk.W, pady=(0, 2))
        r += 1
        self.password_entry = ttk.Entry(pass_row, textvariable=self.password_var, width=28, show="*")
        self.password_entry.pack(side=tk.LEFT)
        self.password_status = ttk.Label(pass_row, text="", foreground="gray")
        self.password_status.pack(side=tk.LEFT, padx=(5, 0))
        self.password_edit_btn = ttk.Button(
            pass_row, text="Edit", width=4, command=lambda: self._unlock_field("password")
        )
        self.password_edit_btn.pack(side=tk.LEFT, padx=(3, 0))
        self.password_edit_btn.pack_forget()

        self._show_pass_var = tk.BooleanVar()
        ttk.Checkbutton(
            parent,
            text="Show password",
            variable=self._show_pass_var,
            command=lambda: self.password_entry.config(show="" if self._show_pass_var.get() else "*"),
        ).grid(row=r, column=0, sticky=tk.W, pady=2)
        r += 1

        ttk.Label(parent, text="Security:").grid(row=r, column=0, sticky=tk.W, pady=(6, 2))
        r += 1
        sec_row = ttk.Frame(parent)
        sec_row.grid(row=r, column=0, sticky=tk.W, pady=(0, 2))
        r += 1
        self.security_radios = []
        for text, val in [("WPA/WPA2", "WPA"), ("WEP", "WEP"), ("Open", "nopass")]:
            rb = ttk.Radiobutton(sec_row, text=text, variable=self.security_var, value=val)
            rb.pack(side=tk.LEFT, padx=(0, 8))
            self.security_radios.append(rb)
        self.security_status = ttk.Label(sec_row, text="", foreground="gray")
        self.security_status.pack(side=tk.LEFT, padx=(3, 0))
        self.security_edit_btn = ttk.Button(
            sec_row, text="Edit", width=4, command=lambda: self._unlock_field("security")
        )
        self.security_edit_btn.pack(side=tk.LEFT, padx=(3, 0))
        self.security_edit_btn.pack_forget()

        hidden_row = ttk.Frame(parent)
        hidden_row.grid(row=r, column=0, sticky=tk.W, pady=(4, 0))
        r += 1
        self.hidden_check = ttk.Checkbutton(hidden_row, text="Hidden network", variable=self.hidden_var)
        self.hidden_check.pack(side=tk.LEFT)
        self.hidden_status = ttk.Label(hidden_row, text="", foreground="gray")
        self.hidden_status.pack(side=tk.LEFT, padx=(5, 0))
        self.hidden_edit_btn = ttk.Button(
            hidden_row, text="Edit", width=4, command=lambda: self._unlock_field("hidden")
        )
        self.hidden_edit_btn.pack(side=tk.LEFT, padx=(3, 0))
        self.hidden_edit_btn.pack_forget()

    def _build_qr_column(self, left_col: ttk.Frame) -> None:
        """Network row 0; QR preview (row 1) with Save top-right and canvas below."""
        qr_frame = ttk.LabelFrame(left_col, text="QR preview", padding=8)
        qr_frame.grid(row=1, column=0, sticky=tk.NSEW, pady=(0, 8))
        qr_frame.columnconfigure(0, weight=1)
        qr_frame.rowconfigure(1, weight=1)

        save_bar = ttk.Frame(qr_frame)
        save_bar.grid(row=0, column=0, sticky=tk.EW)
        self.save_btn = ttk.Button(save_bar, text="Save image", command=self.save_qr, state=tk.DISABLED)
        self.save_btn.pack(side=tk.RIGHT, pady=(0, 6))

        self._qr_canvas = tk.Canvas(qr_frame, bg="white", highlightthickness=0, bd=0)
        self._qr_canvas.grid(row=1, column=0, sticky=tk.NSEW)
        self._qr_canvas.bind("<Configure>", self._on_qr_canvas_configure)

    def _build_print_panel(self, print_frame: ttk.Frame) -> None:
        ttk.Label(print_frame, text="Copies per page:").grid(row=0, column=0, sticky=tk.W, pady=2)
        copies_f = ttk.Frame(print_frame)
        copies_f.grid(row=0, column=1, sticky=tk.W, padx=(8, 0), pady=2)
        for n in GRID_LAYOUTS:
            ttk.Radiobutton(
                copies_f,
                text=str(n),
                variable=self.copies_var,
                value=n,
                command=self._update_print_preview,
            ).pack(side=tk.LEFT, padx=3)

        ttk.Label(print_frame, text="Orientation:").grid(row=1, column=0, sticky=tk.W, pady=2)
        orient_f = ttk.Frame(print_frame)
        orient_f.grid(row=1, column=1, sticky=tk.W, padx=(8, 0), pady=2)
        ttk.Radiobutton(
            orient_f, text="Portrait", variable=self.orientation_var, value="portrait", command=self._update_print_preview
        ).pack(side=tk.LEFT, padx=3)
        ttk.Radiobutton(
            orient_f, text="Landscape", variable=self.orientation_var, value="landscape", command=self._update_print_preview
        ).pack(side=tk.LEFT, padx=3)

        ttk.Label(print_frame, text="Include:").grid(row=2, column=0, sticky=tk.NW, pady=2)
        inc_f = ttk.Frame(print_frame)
        inc_f.grid(row=2, column=1, sticky=tk.W, padx=(8, 0), pady=2)
        ttk.Checkbutton(inc_f, text="SSID", variable=self.include_ssid_var, command=self._update_print_preview).pack(
            anchor=tk.W
        )
        ttk.Checkbutton(inc_f, text="Password", variable=self.include_password_var, command=self._update_print_preview).pack(
            anchor=tk.W
        )
        ttk.Checkbutton(inc_f, text="Security", variable=self.include_security_var, command=self._update_print_preview).pack(
            anchor=tk.W
        )

        instr_row = ttk.Frame(print_frame)
        instr_row.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=2)
        ttk.Checkbutton(
            instr_row, text="Instruction:", variable=self.include_instruction_var, command=self._on_instruction_toggle
        ).pack(side=tk.LEFT)
        self.instruction_entry = ttk.Entry(instr_row, textvariable=self.instruction_text_var, width=30)
        self.instruction_entry.pack(side=tk.LEFT, padx=(5, 0))

        ttk.Checkbutton(print_frame, text="Cut lines", variable=self.cut_lines_var, command=self._update_print_preview).grid(
            row=4, column=0, columnspan=2, sticky=tk.W, pady=2
        )

        bottom = ttk.Frame(print_frame)
        bottom.grid(row=5, column=0, columnspan=2, sticky=tk.EW, pady=(8, 0))

        self.print_preview_label = tk.Label(bottom, bg="white", highlightthickness=1, highlightbackground="#ccc")
        self.print_preview_label.pack(side=tk.LEFT, padx=(0, 12))

        btn_col = ttk.Frame(bottom)
        btn_col.pack(side=tk.LEFT, anchor=tk.N)
        ttk.Button(btn_col, text="Generate PDF", command=self._generate_pdf).pack(fill=tk.X, pady=(0, 5))
        ttk.Button(btn_col, text="Print directly", command=self._print_directly).pack(fill=tk.X)

        self._update_print_preview()

    def _schedule_qr_update(self, *_args) -> None:
        if self._qr_update_job:
            self.root.after_cancel(self._qr_update_job)
        self._qr_update_job = self.root.after(400, self._auto_generate_qr)

    def _on_qr_canvas_configure(self, event=None) -> None:
        self._render_qr_preview()

    def _sync_save_button_state(self) -> None:
        """Enabled only when a QR image is present in the preview (not the placeholder)."""
        self.save_btn.config(state=tk.NORMAL if self.current_qr_image is not None else tk.DISABLED)

    def _draw_qr_placeholder(self) -> None:
        self._qr_canvas.delete("all")
        self._qr_canvas.update_idletasks()
        cw = self._qr_canvas.winfo_width()
        ch = self._qr_canvas.winfo_height()
        if cw < 8 or ch < 8:
            return
        self._qr_canvas.create_text(
            cw // 2,
            ch // 2,
            text="Enter network details\nto generate QR code",
            fill="#888",
            font=("Segoe UI", 10),
            justify=tk.CENTER,
        )

    def _render_qr_preview(self) -> None:
        self._qr_canvas.delete("all")
        if self.current_qr_image is None:
            self._draw_qr_placeholder()
            self._sync_save_button_state()
            return
        self._qr_canvas.update_idletasks()
        cw = self._qr_canvas.winfo_width()
        ch = self._qr_canvas.winfo_height()
        if cw < 12 or ch < 12:
            self.root.after(30, self._render_qr_preview)
            return
        # Fit the full square inside the canvas — never force a minimum edge larger than the viewport
        # (max(..., 64) caused a 64px-tall image to be drawn in a ~30px-tall canvas → vertical clipping).
        margin = 16
        avail_w = cw - 2 * margin
        avail_h = ch - 2 * margin
        size = min(avail_w, avail_h)
        if size < 8:
            self.root.after(30, self._render_qr_preview)
            return
        img_resized = self.current_qr_image.resize((size, size), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img_resized)
        self._qr_canvas.image = photo
        self._qr_canvas.create_image(cw // 2, ch // 2, image=photo, anchor=tk.CENTER)
        self._sync_save_button_state()

    def _auto_generate_qr(self) -> None:
        self._qr_update_job = None
        ssid = self.ssid_var.get().strip()
        if not ssid:
            self.current_qr_image = None
            self._render_qr_preview()
            return
        try:
            wifi_string = generate_wifi_string(
                ssid,
                self.password_var.get(),
                self.security_var.get(),
                self.hidden_var.get(),
            )
            self.current_qr_image = create_qr_image(wifi_string)
            self._render_qr_preview()
        except Exception:
            self.current_qr_image = None
            self._render_qr_preview()

    def _refresh_networks(self) -> None:
        profiles = get_wifi_profiles()
        current = get_current_ssid()
        self._network_cache.clear()
        display_values = []
        if current and current in profiles:
            display_values.append(f"{current} (connected)")
            profiles = [p for p in profiles if p != current]
        display_values.extend(profiles)
        if display_values:
            self.network_combo["values"] = display_values
            self.network_combo.config(state="readonly")
            self.network_combo.set("")
        else:
            self.network_combo["values"] = ["(no saved networks found)"]
            self.network_combo.config(state="disabled")
            self.network_combo.set("(no saved networks found)")

    def _on_network_selected(self, event=None) -> None:
        selection = self.network_combo.get()
        if not selection or selection == "(no saved networks found)":
            return
        ssid = selection.replace(" (connected)", "")
        if ssid not in self._network_cache:
            self._network_cache[ssid] = get_profile_details(ssid)
        details = self._network_cache[ssid]
        self.ssid_var.set(ssid)
        self.security_var.set(details["security"])
        self.hidden_var.set(details["hidden"])
        has_password = details["password"] is not None
        if has_password:
            self.password_var.set(details["password"])
        self._auto_filled = True
        self._set_fields_locked(True, password_available=has_password)
        self._update_banner(ssid, details)

    def _set_fields_locked(self, locked: bool, password_available: bool = True) -> None:
        state = "disabled" if locked else "normal"
        self.ssid_entry.config(state=state)
        for rb in self.security_radios:
            rb.config(state=state)
        self.hidden_check.config(state=state)
        if locked:
            sec_map = {"WPA": "WPA/WPA2", "WEP": "WEP", "nopass": "Open"}
            sec_label = sec_map.get(self.security_var.get(), self.security_var.get())
            hidden_label = "hidden" if self.hidden_var.get() else "not hidden"
            self.ssid_status.config(text="(auto-filled)")
            self.security_status.config(text=f"(auto: {sec_label})")
            self.hidden_status.config(text=f"(auto: {hidden_label})")
            for btn in [self.ssid_edit_btn, self.security_edit_btn, self.hidden_edit_btn]:
                btn.pack_forget()
                btn.pack(side=tk.LEFT, padx=(3, 0))
            if password_available:
                self.password_entry.config(state="disabled")
                self.password_status.config(text="(from profile)")
                self.password_edit_btn.pack_forget()
                self.password_edit_btn.pack(side=tk.LEFT, padx=(3, 0))
            else:
                self.password_entry.config(state="normal")
                self.password_status.config(text="(not saved — enter manually)")
                self.password_edit_btn.pack_forget()
        else:
            self.password_entry.config(state="normal")
            self.ssid_status.config(text="")
            self.password_status.config(text="")
            self.security_status.config(text="")
            self.hidden_status.config(text="")
            self.banner_label.config(text="")
            for btn in [self.ssid_edit_btn, self.password_edit_btn, self.security_edit_btn, self.hidden_edit_btn]:
                btn.pack_forget()

    def _unlock_field(self, field_name: str) -> None:
        if field_name == "ssid":
            self.ssid_entry.config(state="normal")
            self.ssid_status.config(text="(edited)")
            self.ssid_edit_btn.pack_forget()
        elif field_name == "password":
            self.password_entry.config(state="normal")
            self.password_status.config(text="(edited)")
            self.password_edit_btn.pack_forget()
        elif field_name == "security":
            for rb in self.security_radios:
                rb.config(state="normal")
            self.security_status.config(text="(edited)")
            self.security_edit_btn.pack_forget()
        elif field_name == "hidden":
            self.hidden_check.config(state="normal")
            self.hidden_status.config(text="(edited)")
            self.hidden_edit_btn.pack_forget()

    def _update_banner(self, ssid: str, details: dict) -> None:
        sec_map = {"WPA": "WPA/WPA2", "WEP": "WEP", "nopass": "Open"}
        parts = [
            ssid,
            sec_map.get(details["security"], details["security"]),
            "Password saved" if details["password"] is not None else "Password not saved",
            "Hidden" if details["hidden"] else "Visible",
        ]
        self.banner_label.config(text="  |  ".join(parts))

    def save_qr(self) -> None:
        if self.current_qr_image is None:
            messagebox.showwarning("Warning", "No QR code to save. Enter network details first.")
            return
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("PDF files", "*.pdf"),
                ("All files", "*.*"),
            ],
            initialdir=output_dir(),
            initialfile=f"wifi_qr_{self.ssid_var.get().strip()}.png",
        )
        if filename:
            try:
                if filename.lower().endswith(".pdf"):
                    rgb_img = self.current_qr_image.convert("RGB")
                    rgb_img.save(filename, "PDF", resolution=300.0)
                else:
                    self.current_qr_image.save(filename)
                messagebox.showinfo("Success", f"QR code saved to:\n{filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file: {e}")

    def _update_print_preview(self) -> None:
        img = render_print_preview_thumbnail(
            self.copies_var.get(),
            self.orientation_var.get(),
            self.include_ssid_var.get(),
            self.include_password_var.get(),
            self.include_security_var.get(),
            self.include_instruction_var.get(),
            self.cut_lines_var.get(),
            size=(200, 260),
        )
        self._preview_photo = ImageTk.PhotoImage(img)
        self.print_preview_label.config(image=self._preview_photo)

    def _on_instruction_toggle(self) -> None:
        self.instruction_entry.config(state=tk.NORMAL if self.include_instruction_var.get() else tk.DISABLED)
        self._update_print_preview()

    def _gather_print_settings(self) -> dict:
        return {
            "copies": self.copies_var.get(),
            "orientation": self.orientation_var.get(),
            "include_ssid": self.include_ssid_var.get(),
            "include_password": self.include_password_var.get(),
            "include_security": self.include_security_var.get(),
            "include_instruction": self.include_instruction_var.get(),
            "instruction_text": self.instruction_text_var.get().strip(),
            "cut_lines": self.cut_lines_var.get(),
        }

    def _generate_pdf(self) -> None:
        if self.current_qr_image is None:
            messagebox.showwarning("Warning", "No QR code generated. Enter network details first.")
            return
        if not HAS_REPORTLAB:
            messagebox.showerror(
                "Missing dependency",
                "The 'reportlab' package is required.\n\nInstall with: pip install reportlab",
            )
            return
        try:
            pdf_path = generate_print_pdf(
                ssid=self.ssid_var.get(),
                password=self.password_var.get(),
                security=self.security_var.get(),
                qr_image=self.current_qr_image,
                settings=self._gather_print_settings(),
                out_dir=output_dir(),
            )
            open_file(pdf_path)
            messagebox.showinfo(
                "PDF generated",
                f"Print-ready PDF created:\n{pdf_path}\n\nOpened in your default PDF viewer.",
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate PDF: {e}")

    def _print_directly(self) -> None:
        if self.current_qr_image is None:
            messagebox.showwarning("Warning", "No QR code generated. Enter network details first.")
            return
        if not HAS_REPORTLAB:
            messagebox.showerror(
                "Missing dependency",
                "The 'reportlab' package is required.\n\nInstall with: pip install reportlab",
            )
            return
        try:
            pdf_path = generate_print_pdf(
                ssid=self.ssid_var.get(),
                password=self.password_var.get(),
                security=self.security_var.get(),
                qr_image=self.current_qr_image,
                settings=self._gather_print_settings(),
                out_dir=output_dir(),
            )
            send_to_printer(pdf_path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to print: {e}")

    def _show_about(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title("About")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="WiFi QR Code Generator").pack(pady=(0, 4))
        ttk.Label(frame, text="\u00a9 2026 Dan O'Donovan").pack()
        ttk.Label(frame, text="MIT License", foreground="gray").pack(pady=(2, 8))

        ttk.Label(frame, text="Third-party: qrcode, Pillow, ReportLab", foreground="gray").pack(pady=(0, 8))

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X, pady=(4, 0))

        lic = _licenses_path()
        if os.path.exists(lic):
            ttk.Button(btn_row, text="View licenses", command=lambda: open_file(lic)).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(btn_row, text="Close", command=dlg.destroy).pack(side=tk.RIGHT)

        dlg.update_idletasks()
        w = dlg.winfo_width()
        h = dlg.winfo_height()
        x = self.root.winfo_x() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - h) // 2
        dlg.geometry(f"+{x}+{y}")


def main() -> None:
    root = tk.Tk()
    WiFiQRGenerator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
