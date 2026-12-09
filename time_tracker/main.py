import sys
from tkinter import messagebox
from typing import Any, cast

import customtkinter as ctk
from PIL import Image, ImageTk

from time_tracker.database import DBManager
from time_tracker.resources import resource_path

if sys.platform == "win32":
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "com.open.timetracker"
        )
    except Exception:
        pass


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


ASSETS_DIR = resource_path("assets")
ICON_PNG = ASSETS_DIR / "icon.png"
ICON_ICO = ASSETS_DIR / "icon.ico"


class TimerCard(ctk.CTkFrame):
    def __init__(self, master, timer_data, db_manager, on_remove):
        super().__init__(master)
        self.timer_id = timer_data["id"]
        self.client_id = timer_data["client_id"]
        self.client_label = f"{timer_data['client_name']} ({timer_data['client_tag']})"
        self.db = db_manager
        self.on_remove = on_remove
        self.is_running = timer_data["start_timestamp"] is not None
        self._tick_id = None

        self.label_name = ctk.CTkLabel(
            self,
            text=self.client_label,
            font=("Arial", 14, "bold"),
            anchor="w",
        )

        self.time_frame = ctk.CTkFrame(self, fg_color="transparent")

        self.label_time = ctk.CTkLabel(
            self.time_frame, text="0.00 min", font=("Courier New", 18, "bold")
        )
        self.label_time.pack(side="top")

        self.label_hours = ctk.CTkLabel(
            self.time_frame,
            text="0.00 hours",
            font=("Arial", 10),
            text_color="gray",
        )
        self.label_hours.pack(side="top")

        btn_text = "Stop" if self.is_running else "Start"
        self.btn_toggle = ctk.CTkButton(
            self,
            text=btn_text,
            command=self.toggle_timer,
            width=60,
        )

        self.btn_reset = ctk.CTkButton(
            self,
            text="Reset",
            command=self.reset_timer,
            width=60,
            fg_color="darkred",
        )

        self.btn_remove = ctk.CTkButton(
            self,
            text="×",
            command=self.remove_client,
            width=28,
            fg_color="transparent",
            hover_color="darkred",
        )

        # Pack the fixed controls first so a long client name is what gets
        # clipped, never the buttons.
        self.btn_remove.pack(side="right", padx=(0, 5))
        self.btn_reset.pack(side="right", padx=5)
        self.btn_toggle.pack(side="right", padx=5)
        self.time_frame.pack(side="right", padx=10)
        self.label_name.pack(side="left", padx=10, fill="x", expand=True)

        self.update_display()

    def _set_running(self, running):
        self.is_running = running
        self.btn_toggle.configure(text="Stop" if running else "Start")
        self.update_display()

    def toggle_timer(self):
        if self.is_running:
            self.db.stop_timer(self.timer_id)
        else:
            self.db.start_timer(self.timer_id)
        self._set_running(not self.is_running)

    def reset_timer(self):
        self.db.reset_timer(self.timer_id)
        self._set_running(False)

    def remove_client(self):
        if messagebox.askyesno(
            "Remove client",
            f"Remove {self.client_label}? Its timer will be cleared.",
            default=messagebox.NO,
            parent=self.winfo_toplevel(),
        ):
            self.db.delete_client(self.client_id)
            self._cancel_tick()
            self.pack_forget()
            self.on_remove(self)

    def _cancel_tick(self):
        if self._tick_id is not None:
            self.after_cancel(self._tick_id)
            self._tick_id = None

    def update_display(self):
        self._cancel_tick()
        total_min = self.db.get_total_minutes(self.timer_id)
        self.label_time.configure(text=f"{total_min:.2f} min")
        self.label_hours.configure(text=f"{total_min / 60.0:.2f} hours")
        if self.is_running:
            self._tick_id = self.after(1000, self.update_display)

    def destroy(self):
        self._cancel_tick()
        super().destroy()


class TimeTrackerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Open Time Tracker")
        self.geometry("600x800")
        self.db = DBManager()
        self.timer_cards = []
        self._icon_ref = None

        self._setup_icon()

        self.grid_columnconfigure(0, weight=1)

        self.add_frame = ctk.CTkFrame(self)
        self.add_frame.pack(pady=20, padx=20, fill="x")

        self.entry_name = ctk.CTkEntry(self.add_frame, placeholder_text="Client Name")
        self.entry_name.pack(side="left", padx=5, expand=True, fill="x")

        self.entry_tag = ctk.CTkEntry(
            self.add_frame,
            placeholder_text="Tag (e.g. ACME-01)",
        )
        self.entry_tag.pack(side="left", padx=5, expand=True, fill="x")

        self.btn_add = ctk.CTkButton(
            self.add_frame,
            text="Add Client",
            command=self.add_client,
        )
        self.btn_add.pack(side="left", padx=5)

        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text="Active Timers")
        self.scroll_frame.pack(pady=20, padx=20, fill="both", expand=True)

        self.refresh_timers()

    def _setup_icon(self):
        if ICON_PNG.exists():
            try:
                image = Image.open(ICON_PNG)
                self._icon_ref = ImageTk.PhotoImage(image)
                self.iconphoto(True, cast(Any, self._icon_ref))
            except Exception:
                pass

        if sys.platform == "win32" and ICON_ICO.exists():
            try:
                self.iconbitmap(default=str(ICON_ICO))
            except Exception:
                pass

        if sys.platform == "darwin" and ICON_PNG.exists():
            try:
                import AppKit

                appkit = cast(Any, AppKit)
                ns_image = appkit.NSImage.alloc().initByReferencingFile_(str(ICON_PNG))
                appkit.NSApplication.sharedApplication().setApplicationIconImage_(
                    ns_image
                )
            except Exception:
                pass

    def add_client(self):
        name = self.entry_name.get().strip()
        tag = self.entry_tag.get().strip()
        if not name or not tag:
            return

        self.db.add_client(name, tag)
        self.entry_name.delete(0, "end")
        self.entry_tag.delete(0, "end")
        self.refresh_timers()

    def remove_card(self, card):
        self.timer_cards.remove(card)
        # Destroy after CTkButton's 100 ms click animation has run, so it never
        # fires on a destroyed button. Other cards are left untouched.
        self.after(200, card.destroy)

    def refresh_timers(self):
        for card in self.timer_cards:
            card.destroy()
        self.timer_cards = []

        for timer in self.db.get_timers():
            card = TimerCard(self.scroll_frame, timer, self.db, self.remove_card)
            card.pack(pady=10, padx=10, fill="x")
            self.timer_cards.append(card)


def main():
    app = TimeTrackerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
