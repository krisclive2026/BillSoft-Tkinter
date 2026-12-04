"""
BillSoft 2.0 — Tkinter version
Build: pyinstaller billsoft.spec
"""

import sys, os, json, hashlib, hmac, uuid, socket, time, datetime, base64
import math
import html

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
try:
    import win32print
    HAS_WIN32PRINT = True
except ImportError:
    HAS_WIN32PRINT = False

import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from licensing import LicenseManager

# ── Paths ─────────────────────────────────────────────
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(os.path.abspath(__file__)).parent


def resource_path(filename: str) -> Path:
    """Return correct path for bundled resources (PyInstaller --onefile support)."""
    if hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / filename
    return BASE_DIR / filename


APPDATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "KriscSoft"
APP_DIR = APPDATA_DIR / ".kriscbillsoft"
APP_DIR.mkdir(parents=True, exist_ok=True)
lic = LicenseManager(
    product_id="BILLSOFT",
    display_name="BillSoft 2.0",
    data_dir=str(APP_DIR),
    accepted_product_ids=("ALL-PRODUCTS",),
    accept_legacy=False,
    secret_tag="billsoft"
) # chars per line for 58mm printer (use 48 for 80mm)

SHOP_NAME = "Abudhabi for Men"


PRINTER_NAME = None
PAPER_WIDTH = 32

ITEMS = ["TSHIRT", "PANT1", "PANT2", "PANT3", "PANT4"]

# ── Colors ────────────────────────────────────────────
BG_MAIN = "#e8f4f8"
BG_DARK = "#0f172a"
BG_CARD = "#1e1e2e"
PURPLE = "#7c3aed"
GREEN = "#2E7D32"
GREEN_LT = "#4CAF50"
CRIMSON = "#dc143c"
FG = "#f1f5f9"
FG_LABEL = "#94a3b8"
AMBER = "#f59e0b"


# ══════════════════════════════════════════════════════


# ══════════════════════════════════════════════════════
#  License Overlay Window
# ══════════════════════════════════════════════════════


class LicenseOverlay(tk.Toplevel):
    def __init__(self, parent, status, on_activated=None):
        super().__init__(parent)

        self.parent = parent
        self.on_activated = on_activated
        self.machine_id = status.get("machine_id", "")
        self.system_code = lic.system_code(self.machine_id)
        self.is_renewal = bool(status.get("expired", False))
        self.expiry_date = status.get("expiry", "")

        self.title("BillSoft 2.0 - License Activation")
        self.resizable(True, True)
        self.state("zoomed")
        self.transient(None)
        self.deiconify()
        self.lift()
        self.focus_force()
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._close_app)

        # NAVY HEADER
        header = tk.Frame(self, bg="#17365d", height=125)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="BILLSOFT 2.0",
            font=("Segoe UI", 14, "bold"),
            bg="#17365d",
            fg="#93c5fd"
        ).pack(pady=(20, 3))

        tk.Label(
            header,
            text=(
                "License Renewal"
                if self.is_renewal
                else "Software License Activation"
            ),
            font=("Segoe UI", 25, "bold"),
            bg="#17365d",
            fg="white"
        ).pack()

        # MAIN CONTENT
        content = tk.Frame(self, bg="#ffffff")
        content.pack(fill="both", expand=True, padx=30, pady=22)

        tk.Label(
            content,
            text=(
                f"Your BillSoft license expired on {self.expiry_date}. "
                "Please renew your license to continue."
                if self.is_renewal
                else status.get("message", "No license found. Please activate.")
            ),
            font=("Segoe UI", 10),
            bg="#ffffff",
            fg="#475569",
            wraplength=650
        ).pack(pady=(12, 18))

        def section_label(text):
            tk.Label(
                content,
                text=text,
                font=("Segoe UI", 11, "bold"),
                bg="#ffffff",
                fg="#17365d"
            ).pack(anchor="w", padx=35, pady=(8, 5))

        def make_row(value, copy_command):
            frame = tk.Frame(content, bg="#ffffff")
            frame.pack(fill="x", padx=35)

            entry = tk.Entry(
                frame,
                font=("Consolas", 11),
                relief="solid",
                bd=1,
                bg="#f1f5f9",
                fg="#1e293b"
            )
            entry.pack(side="left", fill="x", expand=True, ipady=7)
            entry.insert(0, value)
            entry.config(state="readonly")

            copy_button = tk.Button(
                frame,
                text="Copy",
                command=copy_command,
                bg="#2563eb",
                fg="white",
                activebackground="#1d4ed8",
                activeforeground="white",
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                padx=18,
                pady=6,
                cursor="hand2"
            )

            def show_copied():
                copy_command()
                copy_button.config(
                    text="Copied!",
                    bg="#15803d"
                )
                copy_button.after(
                    2000,
                    lambda: copy_button.config(
                        text="Copy",
                        bg="#2563eb"
                    )
                )

            copy_button.config(command=show_copied)
            copy_button.pack(side="left", padx=(10, 0))

            return entry


        # SYSTEM CODE
        section_label("System Code")
        self.system_entry = make_row(
            self.system_code,
            lambda: self._copy(self.system_code)
        )

        # SECURITY CODE
        section_label("Security Code")

        self.security_entry = tk.Entry(
            content,
            font=("Segoe UI", 12),
            relief="solid",
            bd=1,
            bg="#f8fafc"
        )
        self.security_entry.pack(fill="x", padx=35, ipady=8)

        self.verify_button = tk.Button(
            content,
            text="VERIFY SECURITY CODE",
            command=self._verify_security_code,
            bg="#2563eb",
            fg="white",
            activebackground="#1d4ed8",
            activeforeground="white",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=25,
            pady=10,
            cursor="hand2"
        )
        self.verify_button.pack(pady=12)

        # LICENSE KEY
        section_label("License Key")

        self.key_entry = tk.Entry(
            content,
            font=("Segoe UI", 11),
            relief="solid",
            bd=1,
            bg="#f8fafc"
        )
        self.key_entry.pack(fill="x", padx=35, ipady=8)
        self.key_entry.config(state="disabled")

        self.activate_button = tk.Button(
            content,
            text="RENEW BILLSOFT" if self.is_renewal else "ACTIVATE BILLSOFT",
            command=self._activate,
            bg="#15803d",
            fg="white",
            activebackground="#166534",
            activeforeground="white",
            font=("Segoe UI", 12, "bold"),
            relief="flat",
            padx=35,
            pady=11,
            state="disabled",
            cursor="hand2"
        )
        self.activate_button.pack(pady=17)

        self.status_label = tk.Label(
            content,
            text="Verify your Security Code before entering the license key.",
            font=("Segoe UI", 9),
            bg="#ffffff",
            fg="#64748b",
            wraplength=620
        )
        self.status_label.pack(pady=(0, 10))

        if lic.otp_is_verified():
            self._enable_activation()

    def _copy(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)
        self.update()
        self.status_label.config(
            text="Copied successfully.",
            fg="#15803d"
        )

    def _verify_security_code(self):
        entered = self.security_entry.get().strip()

        if not entered:
            self.status_label.config(
                text="Please enter the Security Code.",
                fg="#dc2626"
            )
            return

        ok, message = lic.verify_otp(entered, self.machine_id)

        if ok:
            self._enable_activation()
            self.status_label.config(text=message, fg="#15803d")
        else:
            self.status_label.config(text=message, fg="#dc2626")

    def _enable_activation(self):
        self.key_entry.config(state="normal")
        self.activate_button.config(state="normal")

    def _activate(self):
        if not lic.otp_is_verified():
            self.status_label.config(
                text="Please verify the Security Code first.",
                fg="#dc2626"
            )
            return

        key = self.key_entry.get().strip()

        if not key:
            self.status_label.config(
                text="Please enter your license key.",
                fg="#dc2626"
            )
            return

        success, message = lic.activate_license(
            self.machine_id,
            key
        )

        if success:
            messagebox.showinfo("BillSoft", message, parent=self)
            self.after(800, self._done)
        else:
            self.status_label.config(text=message, fg="#dc2626")

    def _done(self):
        self.grab_release()
        self.destroy()

        if self.on_activated:
            self.on_activated()

    def _close_app(self):
        self.parent.destroy()


# ══════════════════════════════════════════════════════
#  Main Billing App
# ══════════════════════════════════════════════════════
class BillSoftApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BillSoft 2.0")
        self.configure(bg=BG_MAIN)
        self._set_app_icon()
        self.resizable(True, True)
        self.minsize(1000, 650)
        self._set_initial_window_size()
        self.total_amount = 0.0
        self.bill_rows = []
        self.session_count = lic.startup()

        self.withdraw()  # Hide billing window initially

        self._build_ui()
        self.after(100, self._check_license)

    def _set_initial_window_size(self):
        """Open the app larger and centered, without forcing full screen."""
        width, height = 1180, 760
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width = min(width, max(1000, screen_w - 80))
        height = min(height, max(650, screen_h - 100))
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _set_app_icon(self):
        """Set the window/taskbar icon from bundled resources."""
        log_path = APP_DIR / "icon_debug.log"

        def log(msg):
            try:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(msg + "\n")
            except Exception:
                pass

        ico_path = resource_path("BillSoft.ico")
        log(f"BASE_DIR={BASE_DIR}")
        log(f"_MEIPASS={getattr(sys, '_MEIPASS', None)}")
        log(f"ico_path={ico_path}  exists={ico_path.exists()}")

        if os.name == "nt" and ico_path.exists():
            try:
                self.iconbitmap(default=str(ico_path))
                log("iconbitmap succeeded")
                return
            except Exception as e:
                log(f"iconbitmap failed: {e}")

        png_path = resource_path("icon.png")
        log(f"png_path={png_path}  exists={png_path.exists()}  HAS_PIL={HAS_PIL}")
        if HAS_PIL and png_path.exists():
            try:
                img = Image.open(png_path)
                self._icon_img = ImageTk.PhotoImage(img)
                self.iconphoto(True, self._icon_img)
                log("iconphoto succeeded")
            except Exception as e:
                log(f"iconphoto failed: {e}")

    def _check_license(self):
        d = lic.check_license_status()

        if d.get("valid"):
            self.deiconify()
            self.after(100, lambda: self.state("zoomed"))
            self._show_status_bar(d)
        else:
            LicenseOverlay(
                self,
                d,
                on_activated=self._on_activated
            )
    def _on_activated(self):
        self._check_license()

   
    
    
    def _show_status_bar(self, d=None):
        if d is None:
            d = lic.check_license_status()

        days_left = d.get("days_left", 0)
        expiry = d.get("expiry") or "Unknown"

        warn = ""
        if expiry != "Unknown" and 0 <= days_left <= 7:
            warn = f"  ⚠️ Expires in {days_left} days!"
            self.status_bar.config(bg="#78350f", fg="#fde68a")
            self.cookie_label.config(bg="#78350f")
        else:
            self.status_bar.config(bg="#064e3b", fg="#6ee7b7")
            self.cookie_label.config(bg="#064e3b")

        self.status_var.set(
            f"🔒 BillSoft 2.0 | License Expiry: {expiry}{warn}"
        )

        self.cookie_var.set(
            f"KriscSoft © BillSoftV2.0 2026 all rights reserved  |  "
            f"Application Launch Count: {self.session_count}"
        )

        self.cookie_label.pack(fill="x", side="bottom")
        self.status_bar.pack(fill="x", side="bottom")



    def _build_ui(self):
        self.status_var = tk.StringVar()
        self.status_bar = tk.Label(self, textvariable=self.status_var,
                                   bg="#064e3b", fg="#6ee7b7",
                                   font=("Segoe UI", 9), anchor="center", padx=14)
        self.cookie_var = tk.StringVar()
        self.cookie_label = tk.Label(self, textvariable=self.cookie_var,
                                     bg="#064e3b", fg="#94a3b8",
                                     font=("Segoe UI", 8), anchor="center")

        hdr = tk.Frame(self, bg="#2BC0E4", pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="BILL SOFT 2.0", bg="#2BC0E4", fg="#4b0082",
                 font=("Segoe UI", 25, "bold")).pack()

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=18)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self._build_form(body)
        self._build_bill(body)

    def _build_form(self, parent):
        f = tk.Frame(parent, bg=BG_MAIN)
        f.grid(row=0, column=0, sticky="nsew", padx=(0, 18))

        tr = tk.Frame(f, bg=BG_MAIN)
        tr.pack(anchor="e", pady=(0, 10))
        try:
            self._paynow_lbl = tk.Label(tr, bg=BG_MAIN)
            self._paynow_lbl.pack(side="left", padx=(0, 8))
            self._animate_gif(self._paynow_lbl, str(resource_path("PAYNOW.gif")))
        except Exception:
            pass
        tk.Label(tr, text="Total  ₹", bg=BG_MAIN, fg="#333",
                 font=("Segoe UI", 19, "bold")).pack(side="left")
        self.show_total = tk.Entry(tr, font=("Courier New", 52, "bold"),
                                   fg=CRIMSON, bg="white", width=9,
                                   state="readonly", justify="right",
                                   readonlybackground="white", bd=2)
        self.show_total.pack(side="left", ipady=5)

        dr = tk.Frame(f, bg=BG_MAIN)
        dr.pack(anchor="e", pady=(0, 22))
        tk.Label(dr, text="Discount  ₹", bg=BG_MAIN, fg="#333",
                 font=("Segoe UI", 17, "bold")).pack(side="left")
        self.discount_var = tk.StringVar(value="0")
        tk.Entry(dr, textvariable=self.discount_var,
                 font=("Courier New", 36, "bold"), fg="green",
                 bg="white", width=8, justify="right", bd=2).pack(side="left", ipady=4)
        self.discount_var.trace_add("write", lambda *_: self._apply_discount())

        # Use the same three grid columns for labels and input boxes.
        # This keeps Item, Qty and Price directly above their own fields.
        fields = tk.Frame(f, bg=BG_MAIN)
        fields.pack(fill="x", pady=(0, 4))
        fields.columnconfigure(0, weight=5, uniform="billing_fields")
        fields.columnconfigure(1, weight=2, uniform="billing_fields")
        fields.columnconfigure(2, weight=3, uniform="billing_fields")

        item_heading = tk.Frame(fields, bg=BG_MAIN)
        item_heading.grid(row=0, column=0, sticky="w", padx=(0, 8))
        tk.Label(item_heading, text="Item", bg=BG_MAIN, fg="#333",
                 font=("Segoe UI", 15, "bold"), anchor="w").pack(side="left")
        try:
            self._arr5_lbl = tk.Label(item_heading, bg=BG_MAIN)
            self._arr5_lbl.pack(side="left", padx=(8, 0))
            self._animate_gif(self._arr5_lbl, str(resource_path("arr5.gif")))
        except Exception:
            tk.Label(item_heading, text=" ▶", bg=BG_MAIN, fg="#333",
                     font=("Segoe UI", 14, "bold")).pack(side="left", padx=(8, 0))

        tk.Label(fields, text="Qty", bg=BG_MAIN, fg="#333",
                 font=("Segoe UI", 15, "bold"), anchor="center").grid(
                     row=0, column=1, sticky="ew", padx=(0, 8))
        tk.Label(fields, text="Price", bg=BG_MAIN, fg="#333",
                 font=("Segoe UI", 15, "bold"), anchor="center").grid(
                     row=0, column=2, sticky="ew")

        self.item_var = tk.StringVar()
        self._item_cb = ttk.Combobox(fields, textvariable=self.item_var,
                                     values=ITEMS, font=("Segoe UI", 16), width=20)
        self._item_cb.grid(row=1, column=0, sticky="ew", ipady=9, padx=(0, 8))
        self._item_cb.bind("<Return>", lambda e: self._add_item())

        self.qty_var = tk.StringVar(value="1")
        tk.Entry(fields, textvariable=self.qty_var, font=("Segoe UI", 16),
                 width=7, justify="center", bd=2).grid(
                     row=1, column=1, sticky="ew", ipady=9, padx=(0, 8))

        self.price_var = tk.StringVar(value="0")
        tk.Entry(fields, textvariable=self.price_var, font=("Segoe UI", 16),
                 width=9, justify="right", bd=2).grid(
                     row=1, column=2, sticky="ew", ipady=9)

        br = tk.Frame(f, bg=BG_MAIN)
        br.pack(pady=22)
        for text, cmd, bg1, bg2 in [
            ("  Add  ", self._add_item, GREEN_LT, GREEN),
            (" Reset ", self._reset_bill, "#e53935", "#b71c1c"),
        ]:
            tk.Button(br, text=text, command=cmd,
                      bg=bg1, fg="white", activebackground=bg2,
                      activeforeground="white",
                      font=("Segoe UI", 10, "bold"), bd=0, relief="flat",
                      cursor="hand2", padx=15, pady=9).pack(side="left", padx=8)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCombobox", font=("Segoe UI", 15))
        self._update_total_display()
        self.after(200, self._item_cb.focus_set)

   
    def _build_bill(self, parent):
        outer = tk.Frame(parent, bg="white", bd=1, relief="solid")
        outer.grid(row=0, column=1, sticky="nsew")
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)
        tk.Label(outer, text=f"🧾  {SHOP_NAME}", bg="white", fg="#333",
                 font=("Segoe UI", 15, "bold")).pack(pady=(16, 4))

        self.bill_date_var = tk.StringVar(
            value=datetime.datetime.now().strftime("%d-%m-%Y %H:%M")
        )
        tk.Label(outer, textvariable=self.bill_date_var,
                 bg="white", fg="#555", font=("Segoe UI", 10)).pack()

        # Three fixed columns for headings and bill items
        table = tk.Frame(outer, bg="white")
        table.pack(fill="x", padx=12, pady=(10, 0))

        table.columnconfigure(0, weight=5, uniform="bill_columns")
        table.columnconfigure(1, weight=2, uniform="bill_columns")
        table.columnconfigure(2, weight=3, uniform="bill_columns")

        header = tk.Frame(table, bg="#f0f0f0")
        header.grid(row=0, column=0, columnspan=3, sticky="ew")

        header.columnconfigure(0, weight=5, uniform="bill_columns")
        header.columnconfigure(1, weight=2, uniform="bill_columns")
        header.columnconfigure(2, weight=3, uniform="bill_columns")

        tk.Label(header, text="Item", bg="#f0f0f0", fg="#333",
                 font=("Segoe UI", 15, "bold"),
                 anchor="w").grid(row=0, column=0, sticky="ew", padx=4)

        tk.Label(header, text="Qty", bg="#f0f0f0", fg="#333",
                 font=("Segoe UI", 15, "bold"),
                 anchor="center").grid(row=0, column=1, sticky="ew", padx=4)

        tk.Label(header, text="Price", bg="#f0f0f0", fg="#333",
                 font=("Segoe UI", 15, "bold"),
                 anchor="e").grid(row=0, column=2, sticky="ew", padx=4)

        ttk.Separator(outer, orient="horizontal").pack(fill="x", padx=12)

        self.bill_frame = tk.Frame(table, bg="white")
        self.bill_frame.grid(row=1, column=0, columnspan=3, sticky="ew")

        self.bill_frame.columnconfigure(0, weight=5, uniform="bill_columns")
        self.bill_frame.columnconfigure(1, weight=2, uniform="bill_columns")
        self.bill_frame.columnconfigure(2, weight=3, uniform="bill_columns")

        
        # Fixed bottom section
        bottom = tk.Frame(outer, bg="white")
        bottom.pack(side="bottom", fill="x", padx=12, pady=(0, 14))

        ttk.Separator(bottom, orient="horizontal").pack(fill="x")

        tot_row = tk.Frame(bottom, bg="white")
        tot_row.pack(fill="x", pady=7)

        tk.Label(
            tot_row, text="Grand Total",
            bg="white", fg="#333",
            font=("Segoe UI", 12, "bold"),
            width=16, anchor="w"
        ).pack(side="left")

        self.grand_total_var = tk.StringVar(value="0.00")

        tk.Label(
            tot_row, textvariable=self.grand_total_var,
            bg="white", fg="#333",
            font=("Courier New", 13, "bold"),
            anchor="e"
        ).pack(side="right")

        ttk.Separator(bottom, orient="horizontal").pack(fill="x")

        tk.Label(
        bottom, text="Thank you! Visit again.",
        bg="white", fg="#555",
        font=("Segoe UI", 10)
        ).pack(pady=9)

        tk.Button(
            bottom, text="🖨️  Print",
            command=self._print,
            bg="#1565c0", fg="white",
            font=("Segoe UI", 13, "bold"),
            bd=0, relief="flat", cursor="hand2",
            pady=11
        ).pack(fill="x")



    # ── GIF animation ──────────────────────────────────
    def _animate_gif(self, label, path, frame=0):
        """Animate a GIF on a tk.Label using Pillow if available."""
        if not HAS_PIL:
            img = tk.PhotoImage(file=path)
            factor = max(1, img.width() // 80)
            img = img.subsample(factor, factor)
            label._img = img
            label.config(image=img)
            return
        if not hasattr(label, "_gif_frames"):
            img = Image.open(path)
            frames = []
            try:
                while True:
                    frame_img = img.copy().convert("RGBA").resize((80, 90), Image.LANCZOS)
                    frames.append(ImageTk.PhotoImage(frame_img))
                    img.seek(img.tell() + 1)
            except EOFError:
                pass
            label._gif_frames = frames
            label._gif_delays = []
            img.seek(0)
            try:
                while True:
                    label._gif_delays.append(img.info.get("duration", 100))
                    img.seek(img.tell() + 1)
            except EOFError:
                pass
        frames = label._gif_frames
        if not frames:
            return
        frame = frame % len(frames)
        label.config(image=frames[frame])
        delay = label._gif_delays[frame] if label._gif_delays else 100
        label.after(delay, lambda: self._animate_gif(label, path, frame + 1))

    # ── Billing calculations ───────────────────────────
    def _add_item(self):
        name = self.item_var.get().strip().upper()
        try:
            qty = int(self.qty_var.get())
            price = float(self.price_var.get())
        except (ValueError, TypeError):
            messagebox.showerror("Invalid Input", "Enter a whole-number quantity and a valid price.")
            return

        if not name or qty <= 0 or not math.isfinite(price) or price < 0:
            messagebox.showerror("Invalid Input", "Enter a valid item name, quantity and non-negative price.")
            return

        line_total = round(qty * price, 2)
        self.total_amount = round(self.total_amount + line_total, 2)
        self.bill_rows.append((name, qty, line_total))
        self._refresh_bill()
        self.item_var.set("")
        self.qty_var.set("1")
        self.price_var.set("0")
        self._item_cb.focus_set()

    
    def _refresh_bill(self):
        for widget in self.bill_frame.winfo_children():
            widget.destroy()

        for row_index, (name, qty, total) in enumerate(self.bill_rows):
            tk.Label(
                self.bill_frame, text=name,
                bg="white", fg="#333",
                font=("Courier New", 10),
                anchor="w"
            ).grid(row=row_index, column=0, sticky="ew", padx=4)

            tk.Label(
                self.bill_frame, text=str(qty),
                bg="white", fg="#333",
                font=("Courier New", 10),
                anchor="center"
            ).grid(row=row_index, column=1, sticky="ew", padx=4)

            tk.Label(
                self.bill_frame, text=f"{total:.2f}",
                bg="white", fg="#333",
                font=("Courier New", 10),
                anchor="e"
            ).grid(row=row_index, column=2, sticky="ew", padx=4)

        self._apply_discount()


    def _read_discount(self, show_error=False):
        raw = self.discount_var.get().strip()
        if raw == "":
            value = 0.0
        else:
            try:
                value = float(raw)
            except (ValueError, TypeError):
                if show_error:
                    messagebox.showerror("Invalid Discount", "Enter a valid discount amount in rupees.")
                return None

        if not math.isfinite(value) or value < 0:
            if show_error:
                messagebox.showerror("Invalid Discount", "Discount cannot be negative. Enter 0 or a positive amount.")
            return None
        if value > self.total_amount:
            if show_error:
                messagebox.showerror(
                    "Invalid Discount",
                    f"Discount (₹{value:.2f}) cannot be greater than the bill subtotal (₹{self.total_amount:.2f})."
                )
            return None
        return round(value, 2)

    def _apply_discount(self):
        """Update the live total while the user types; final validation happens before preview."""
        try:
            raw = self.discount_var.get().strip()
            disc = float(raw) if raw else 0.0
            if not math.isfinite(disc) or disc < 0:
                disc = 0.0
        except (ValueError, TypeError):
            # Incomplete typing such as a blank field or a decimal point
            # should not trigger a popup while the user is editing.
            disc = 0.0

        # Keep the live amount within a sensible range. The preview/print
        # action will show an error if the entered discount exceeds subtotal.
        disc = min(disc, self.total_amount)
        net = round(self.total_amount - disc, 2)
        self.grand_total_var.set(f"{net:.2f}")
        self._update_total_display(net)

    def _update_total_display(self, value=0.0):
        self.show_total.config(state="normal")
        self.show_total.delete(0, "end")
        self.show_total.insert(0, f"{value:.2f}")
        self.show_total.config(state="readonly")

    def _reset_bill(self):
        self.total_amount = 0.0
        self.bill_rows.clear()
        self._refresh_bill()
        self.discount_var.set("0")
        self._update_total_display(0)
        self._item_cb.focus_set()

    def _make_bill_snapshot(self):
        discount = self._read_discount(show_error=True)
        if discount is None:
            return None
        if not self.bill_rows:
            messagebox.showwarning("Empty Bill", "Add items before printing.")
            return None

        now = datetime.datetime.now()
        return {
            "shop": SHOP_NAME,
            "date": now.strftime("%d-%m-%Y %H:%M"),
            "rows": list(self.bill_rows),
            "subtotal": round(self.total_amount, 2),
            "discount": discount,
            "total": round(self.total_amount - discount, 2),
        }

    # ── Bill preview and printing ──────────────────────
    def _format_receipt_text(self, bill):
        width = PAPER_WIDTH
        lines = [
            bill["shop"].center(width),
            ("Date: " + bill["date"]).center(width),
            "-" * width,
            f"{'Item':<14}{'Qty':>4}{'Price':>{width-18}}",
            "-" * width,
        ]
        for name, qty, line_total in bill["rows"]:
            lines.append(f"{name[:14]:<14}{qty:>4}{line_total:>{width-18}.2f}")
        lines.extend([
            "-" * width,
            f"{'Subtotal':<{width-10}}{bill['subtotal']:>10.2f}",
            f"{'Discount':<{width-10}}{bill['discount']:>10.2f}",
            "=" * width,
            f"{'GRAND TOTAL':<{width-10}}{bill['total']:>10.2f}",
            "-" * width,
            "",
            "Thank you! Visit again.".center(width),
        ])
        return "\n".join(lines)

    def _print(self):
        bill = self._make_bill_snapshot()
        if bill is None:
            return

        preview = tk.Toplevel(self)
        preview.title("BillSoft — Bill Preview")
        preview.configure(bg="#e8edf3")
        preview.resizable(True, True)
        preview.transient(self)
        preview.geometry("460x650")
        preview.minsize(400, 520)

        outer = tk.Frame(preview, bg="#e8edf3", padx=18, pady=14)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text="BILL PREVIEW", bg="#e8edf3", fg="#1e293b",
                 font=("Segoe UI", 17, "bold")).pack(pady=(0, 10))

        receipt_frame = tk.Frame(outer, bg="white", bd=1, relief="solid")
        receipt_frame.pack(fill="both", expand=True)
        receipt = tk.Text(receipt_frame, wrap="none", bg="white", fg="#111827",
                          font=("Courier New", 11), padx=14, pady=14,
                          bd=0, relief="flat")
        scrollbar = ttk.Scrollbar(receipt_frame, orient="vertical", command=receipt.yview)
        receipt.configure(yscrollcommand=scrollbar.set)
        receipt.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        receipt.insert("1.0", self._format_receipt_text(bill))
        receipt.config(state="disabled")

        buttons = tk.Frame(outer, bg="#e8edf3")
        buttons.pack(fill="x", pady=(14, 0))

        def cancel_preview():
            try:
                preview.grab_release()
            except tk.TclError:
                pass
            preview.destroy()

        def confirm_print():
            try:
                if HAS_WIN32PRINT:
                    try:
                        self._print_thermal(bill)
                        messagebox.showinfo("Print", "Bill sent to the printer.", parent=preview)
                        cancel_preview()
                        return
                    except Exception as exc:
                        messagebox.showwarning(
                            "Thermal Printer Unavailable",
                            f"Could not print through the thermal printer:\n{exc}\n\nOpening browser print instead.",
                            parent=preview
                        )
                self._print_html_fallback(bill)
                cancel_preview()
            except Exception as exc:
                messagebox.showerror("Print Error", f"Unable to prepare the bill for printing:\n{exc}", parent=preview)

        tk.Button(buttons, text="Print", command=confirm_print,
                  bg="#1565c0", fg="white", activebackground="#0d47a1",
                  activeforeground="white", font=("Segoe UI", 12, "bold"),
                  bd=0, cursor="hand2", padx=28, pady=10).pack(side="left", expand=True, fill="x", padx=(0, 6))
        tk.Button(buttons, text="Cancel", command=cancel_preview,
                  bg="#64748b", fg="white", activebackground="#475569",
                  activeforeground="white", font=("Segoe UI", 12, "bold"),
                  bd=0, cursor="hand2", padx=28, pady=10).pack(side="left", expand=True, fill="x", padx=(6, 0))

        preview.protocol("WM_DELETE_WINDOW", cancel_preview)
        preview.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - preview.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - preview.winfo_height()) // 2
        preview.geometry(f"+{max(0, x)}+{max(0, y)}")
        preview.grab_set()
        preview.focus_force()

    # ── ESC/POS thermal printing ───────────────────────
    ESC = b"\x1b"
    GS = b"\x1d"

    def _escpos_bytes(self, bill=None):
        """Build raw ESC/POS command bytes from a bill snapshot."""
        if bill is None:
            bill = self._make_bill_snapshot()
            if bill is None:
                raise ValueError("Bill details are invalid.")

        width = PAPER_WIDTH
        discount = bill["discount"]
        net = bill["total"]
        date_str = bill["date"]

        buf = bytearray()
        buf += self.ESC + b"@"                       # initialize printer
        buf += self.ESC + b"a" + b"\x01"              # center align
        buf += self.ESC + b"!" + b"\x30"              # double width+height
        buf += (bill["shop"] + "\n").encode("ascii", "replace")
        buf += self.ESC + b"!" + b"\x00"
        buf += (f"Date: {date_str}\n").encode("ascii", "replace")
        buf += ("-" * width + "\n").encode("ascii")

        buf += self.ESC + b"a" + b"\x00"
        buf += f"{'Item':<14}{'Qty':>4}{'Price':>{width-18}}\n".encode("ascii")
        buf += ("-" * width + "\n").encode("ascii")
        for name, qty, line_total in bill["rows"]:
            line = f"{name[:14]:<14}{qty:>4}{line_total:>{width-18}.2f}\n"
            buf += line.encode("ascii", "replace")

        buf += ("-" * width + "\n").encode("ascii")
        buf += f"{'Subtotal':<{width-10}}{bill['subtotal']:>10.2f}\n".encode("ascii")
        buf += f"{'Discount':<{width-10}}{discount:>10.2f}\n".encode("ascii")
        buf += self.ESC + b"!" + b"\x10"
        buf += f"{'TOTAL':<{width-10}}{net:>10.2f}\n".encode("ascii")
        buf += self.ESC + b"!" + b"\x00"
        buf += ("-" * width + "\n").encode("ascii")
        buf += self.ESC + b"a" + b"\x01"
        buf += b"Thank you! Visit again.\n"
        buf += b"\n\n\n"
        buf += self.GS + b"V" + b"\x41" + b"\x10"
        return bytes(buf)

    def _print_thermal(self, bill):
        """Send the selected bill snapshot to the Windows thermal printer."""
        if not HAS_WIN32PRINT:
            raise RuntimeError("Windows printer support (pywin32) is not installed.")
        data = self._escpos_bytes(bill)
        printer_name = PRINTER_NAME or win32print.GetDefaultPrinter()
        printer_handle = win32print.OpenPrinter(printer_name)
        try:
            job = win32print.StartDocPrinter(
                printer_handle, 1, ("BillSoft Receipt", None, "RAW")
            )
            try:
                win32print.StartPagePrinter(printer_handle)
                win32print.WritePrinter(printer_handle, data)
                win32print.EndPagePrinter(printer_handle)
            finally:
                win32print.EndDocPrinter(printer_handle)
        finally:
            win32print.ClosePrinter(printer_handle)

    def _print_html_fallback(self, bill):
        """Open a browser print page using the same snapshot shown in preview."""
        import tempfile
        import webbrowser

        rows_html = "".join(
            f"<tr><td>{html.escape(str(name))}</td><td>{qty}</td><td>{line_total:.2f}</td></tr>"
            for name, qty, line_total in bill["rows"]
        )
        safe_shop = html.escape(bill["shop"])
        html_doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>BillSoft Receipt</title><style>
@page{{size:58mm auto;margin:3mm;}}
body{{font-family:monospace;margin:0;padding:10px;color:#000;}}
#bill{{width:58mm;margin:auto;}}
h3,p{{text-align:center;margin:4px 0;}}
table{{width:100%;border-collapse:collapse;font-size:12px;}}
th,td{{border-bottom:1px dashed #000;padding:3px;text-align:left;}}
tfoot td{{font-weight:bold;border-top:1px solid #000;}}
</style></head><body>
<div id="bill">
<h3>{safe_shop}</h3><p>Date: {html.escape(bill["date"])}</p>
<table><thead><tr><th>Item</th><th>Qty</th><th>Price</th></tr></thead>
<tbody>{rows_html}</tbody>
<tfoot>
<tr><td colspan="2">Subtotal</td><td>{bill["subtotal"]:.2f}</td></tr>
<tr><td colspan="2">Discount</td><td>{bill["discount"]:.2f}</td></tr>
<tr><td colspan="2">Total</td><td>{bill["total"]:.2f}</td></tr>
</tfoot></table>
<p>Thank you! Visit again.</p>
</div>
<script>window.onload=function(){{window.print();}}</script>
</body></html>"""

        with tempfile.NamedTemporaryFile(delete=False, suffix=".html",
                                         mode="w", encoding="utf-8") as tmp:
            tmp.write(html_doc)
            filename = tmp.name
        webbrowser.open(Path(filename).as_uri())


def main():
    app = BillSoftApp()
    app.mainloop()


if __name__ == "__main__":
    main()
