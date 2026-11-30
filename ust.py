import ctypes
import json
import tkinter as tk
from tkinter import filedialog


class TaskNode:
    """Manages each Task & Sub-task row along with its hierarchy data."""
    def __init__(self, app, parent_frame, text, is_subtask=False, parent_list=None):
        self.app = app
        self.parent_frame = parent_frame
        self.text = text
        self.is_subtask = is_subtask
        self.done = False
        self.subtask_nodes = []

        self.parent_list = parent_list
        if self.parent_list is not None:
            self.parent_list.append(self)

        self.frame = tk.Frame(parent_frame, bg=app.bg_main)
        self.frame.pack(fill=tk.X, pady=1)

        self.main_row = tk.Frame(self.frame, bg=app.bg_main)
        self.main_row.pack(fill=tk.X)

        self.sub_frame = tk.Frame(self.frame, bg=app.bg_main)
        self.sub_frame.pack(fill=tk.X, padx=(22, 0))

        self.sub_input_bg = None
        self.setup_ui()

    def setup_ui(self):
        # 1. Drag Handle (Reorder tasks)
        self.lbl_drag = tk.Label(
            self.main_row, text="≡", font=("Segoe UI", 12),
            fg=self.app.fg_icon, bg=self.app.bg_main, cursor="fleur"
        )
        self.lbl_drag.is_drag_handle = True
        self.lbl_drag.pack(side=tk.LEFT, padx=(4, 0))

        self.lbl_drag.bind("<Button-1>", self.drag_start)
        self.lbl_drag.bind("<B1-Motion>", self.drag_motion)
        self.lbl_drag.bind("<ButtonRelease-1>", self.drag_stop)
        self.bind_hover(self.lbl_drag)

        # 2. Collapse / Expand Toggle (Main tasks only)
        if not self.is_subtask:
            self.is_expanded = True
            self.btn_toggle = tk.Label(
                self.main_row, text="▼", font=("Segoe UI", 9),
                fg=self.app.fg_icon, bg=self.app.bg_main, cursor="hand2"
            )
            self.btn_toggle.pack(side=tk.LEFT, padx=(2, 0))
            self.btn_toggle.bind("<Button-1>", self.toggle_collapse)
            self.bind_hover(self.btn_toggle)
        else:
            tk.Label(self.main_row, text=" ", font=("Segoe UI", 9), bg=self.app.bg_main).pack(side=tk.LEFT, padx=(6, 0))

        # 3. Status Bullet
        bullet = "▪" if self.is_subtask else "○"
        font_size = 10 if self.is_subtask else 12
        self.lbl_status = tk.Label(
            self.main_row, text=bullet, font=("Segoe UI", font_size),
            fg=self.app.fg_muted, bg=self.app.bg_main
        )
        self.lbl_status.pack(side=tk.LEFT, padx=(2, 6))

        # 4. Task Text
        font_weight = "normal" if self.is_subtask else "bold"
        self.lbl_text = tk.Label(
            self.main_row, text=self.text, font=("Segoe UI", 10, font_weight),
            fg=self.app.fg_cyan, bg=self.app.bg_main, anchor="w"
        )
        self.lbl_text.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        # 5. Action Icons (Add Sub-task & Edit)
        self.tools_frame = tk.Frame(self.main_row, bg=self.app.bg_main)
        self.tools_frame.pack(side=tk.RIGHT, padx=4)

        if not self.is_subtask:
            self.btn_add_sub = tk.Label(
                self.tools_frame, text="+", font=("Segoe UI", 11, "bold"),
                fg=self.app.fg_icon, bg=self.app.bg_main, cursor="hand2"
            )
            self.btn_add_sub.pack(side=tk.LEFT, padx=4)
            self.btn_add_sub.bind("<Button-1>", lambda e: self.open_subtask_input())
            self.bind_hover(self.btn_add_sub)

        self.btn_edit = tk.Label(
            self.tools_frame, text="✎", font=("Segoe UI", 10),
            fg=self.app.fg_icon, bg=self.app.bg_main, cursor="hand2"
        )
        self.btn_edit.pack(side=tk.LEFT, padx=2)
        self.btn_edit.bind("<Button-1>", lambda e: self.enable_edit_mode())
        self.bind_hover(self.btn_edit)

        # Left-click to toggle completion, Right-click to delete
        for w in [self.main_row, self.lbl_status, self.lbl_text]:
            w.bind("<Button-1>", self.toggle_done)
            w.bind("<Button-3>", self.delete_self)

    def toggle_collapse(self, event=None):
        if self.is_expanded:
            self.sub_frame.pack_forget()
            self.btn_toggle.config(text="▶")
            self.is_expanded = False
        else:
            self.sub_frame.pack(fill=tk.X, padx=(22, 0))
            self.btn_toggle.config(text="▼")
            self.is_expanded = True
        self.app.update_window_size()

    def drag_start(self, event):
        self.app.drag_mode = "task_drag"
        self._set_bg(self.app.bg_input)

    def drag_motion(self, event):
        if self.app.drag_mode != "task_drag":
            return
        my_idx = self.parent_list.index(self)
        mouse_y = event.y_root

        target_idx = my_idx
        for i, node in enumerate(self.parent_list):
            node_y = node.frame.winfo_rooty()
            node_h = node.frame.winfo_height()
            if node_y < mouse_y < node_y + node_h:
                target_idx = i
                break

        if target_idx != my_idx:
            self.parent_list.pop(my_idx)
            self.parent_list.insert(target_idx, self)

            for node in self.parent_list:
                node.frame.pack_forget()
            for node in self.parent_list:
                node.frame.pack(fill=tk.X, pady=1)

    def drag_stop(self, event):
        self.app.drag_mode = None
        self._set_bg(self.app.bg_main)

    def _set_bg(self, color):
        self.frame.config(bg=color)
        self.main_row.config(bg=color)
        self.lbl_drag.config(bg=color)
        if hasattr(self, "btn_toggle"):
            self.btn_toggle.config(bg=color)
        self.lbl_status.config(bg=color)
        self.lbl_text.config(bg=color)
        self.tools_frame.config(bg=color)
        if hasattr(self, "btn_add_sub"):
            self.btn_add_sub.config(bg=color)
        self.btn_edit.config(bg=color)

    def bind_hover(self, widget):
        widget.bind("<Enter>", lambda e: widget.config(fg=self.app.fg_cyan))
        widget.bind("<Leave>", lambda e: widget.config(fg=self.app.fg_icon))

    def toggle_done(self, event=None, force_state=None):
        font_weight = "normal" if self.is_subtask else "bold"
        if force_state is not None:
            self.done = not force_state

        if not self.done:
            self.lbl_text.config(fg=self.app.fg_muted, font=("Segoe UI", 10, f"{font_weight} overstrike"))
            self.lbl_status.config(text="●" if not self.is_subtask else "■", fg=self.app.fg_muted)
            self.done = True
        else:
            self.lbl_text.config(fg=self.app.fg_cyan, font=("Segoe UI", 10, font_weight))
            self.lbl_status.config(text="○" if not self.is_subtask else "▪", fg=self.app.fg_muted)
            self.done = False

    def enable_edit_mode(self):
        self.lbl_text.pack_forget()
        self.tools_frame.pack_forget()

        self.entry_edit = tk.Entry(
            self.main_row, font=("Segoe UI", 10), fg=self.app.fg_cyan,
            bg=self.app.bg_input, insertbackground=self.app.fg_cyan, bd=0, highlightthickness=0
        )
        self.entry_edit.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, ipady=2)
        self.entry_edit.insert(0, self.text)
        self.entry_edit.focus_set()

        self.entry_edit.bind("<Return>", self.save_edit)
        self.entry_edit.bind("<FocusOut>", self.save_edit)

    def save_edit(self, event=None):
        new_text = self.entry_edit.get().strip()
        if new_text:
            self.text = new_text
            self.lbl_text.config(text=self.text)

        self.entry_edit.destroy()
        self.lbl_text.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.tools_frame.pack(side=tk.RIGHT, padx=4)
        self.app.update_window_size()

    def open_subtask_input(self):
        if not self.is_expanded:
            self.toggle_collapse()

        if self.sub_input_bg is not None:
            return

        self.sub_input_bg = tk.Frame(self.sub_frame, bg=self.app.bg_input)
        self.sub_input_bg.pack(fill=tk.X, pady=2, ipady=2)

        placeholder = "- Type sub-task & Enter..."
        ent = tk.Entry(
            self.sub_input_bg, font=("Segoe UI", 9), fg=self.app.fg_cyan,
            bg=self.app.bg_input, insertbackground=self.app.fg_cyan, bd=0, highlightthickness=0
        )
        ent.pack(fill=tk.X, padx=8)
        ent.insert(0, placeholder)

        def on_in(e):
            if ent.get() == placeholder:
                ent.delete(0, tk.END)

        def on_out(e):
            if self.sub_input_bg:
                self.sub_input_bg.destroy()
                self.sub_input_bg = None
                self.app.update_window_size()

        def save_sub(e):
            txt = ent.get().strip()
            self.sub_input_bg.destroy()
            self.sub_input_bg = None
            if txt and txt != placeholder:
                TaskNode(self.app, self.sub_frame, txt, is_subtask=True, parent_list=self.subtask_nodes)
            self.app.update_window_size()

        ent.bind("<FocusIn>", on_in)
        ent.bind("<FocusOut>", on_out)
        ent.bind("<Return>", save_sub)
        ent.focus_set()
        self.app.update_window_size()
        self.app.scroll_to_bottom()

    def delete_self(self, event=None):
        self.frame.destroy()
        if self.parent_list is not None and self in self.parent_list:
            self.parent_list.remove(self)
        self.app.update_window_size()
        return "break"


class UltimateToDoList:
    def __init__(self, root):
        self.root = root
        self.root.title("Minimalist To-Do List")
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        self.bg_main = "#121212"
        self.bg_input = "#1e1e1e"
        self.fg_cyan = "#00bcd4"
        self.fg_muted = "#555555"
        self.fg_icon = "#444444"
        self.root.config(bg=self.bg_main)

        self.MIN_WIDTH = 220
        self.MIN_HEIGHT = 54
        self.auto_resize = True
        self.drag_mode = None
        self.task_nodes = []

        # Dedicated Top Window Drag Bar
        self.drag_bar = tk.Frame(self.root, bg=self.bg_main, cursor="fleur", height=16)
        self.drag_bar.pack(fill=tk.X, padx=8, pady=(6, 0))

        self.lbl_win_grip = tk.Label(
            self.drag_bar, text="•••", font=("Segoe UI", 8, "bold"),
            fg=self.fg_icon, bg=self.bg_main, cursor="fleur"
        )
        self.lbl_win_grip.pack(expand=True)
        self.bind_hover(self.lbl_win_grip)

        # Top Input & Export/Import Bar
        self.top_bar = tk.Frame(self.root, bg=self.bg_main)
        self.top_bar.pack(fill=tk.X, padx=8, pady=(2, 4))

        self.input_bg = tk.Frame(self.top_bar, bg=self.bg_input)
        self.input_bg.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=2)

        self.placeholder_main = "➕ New Task (Enter)"
        self.entry = tk.Entry(
            self.input_bg, font=("Segoe UI", 10, "bold"), fg=self.fg_cyan,
            bg=self.bg_input, insertbackground=self.fg_cyan, bd=0, highlightthickness=0, justify="center"
        )
        self.entry.pack(fill=tk.X, padx=10, pady=(5, 2))

        self.entry.bind("<FocusIn>", self.on_entry_focus)
        self.entry.bind("<FocusOut>", self.on_entry_focus_out)
        self.entry.bind("<Return>", self.add_main_task)

        self.btn_import = tk.Label(self.top_bar, text="↓", font=("Segoe UI", 13, "bold"), fg=self.fg_icon, bg=self.bg_main, cursor="hand2")
        self.btn_import.pack(side=tk.LEFT, padx=(6, 2))
        self.btn_import.bind("<Button-1>", self.import_data)
        self.bind_hover(self.btn_import)

        self.btn_export = tk.Label(self.top_bar, text="↑", font=("Segoe UI", 13, "bold"), fg=self.fg_icon, bg=self.bg_main, cursor="hand2")
        self.btn_export.pack(side=tk.LEFT, padx=2)
        self.btn_export.bind("<Button-1>", self.export_data)
        self.bind_hover(self.btn_export)

        # Scrollable Task Area
        self.canvas = tk.Canvas(self.root, bg=self.bg_main, highlightthickness=0, bd=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=4)

        self.task_frame = tk.Frame(self.canvas, bg=self.bg_main)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.task_frame, anchor="nw")

        self.task_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
        self.root.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        # Global Window Drag, Resize, and Close Events
        self.root.bind_all("<Motion>", self.on_mouse_move)
        self.root.bind_all("<ButtonPress-1>", self.on_mouse_down)
        self.root.bind_all("<B1-Motion>", self.on_mouse_drag)
        self.root.bind_all("<ButtonRelease-1>", self.on_mouse_up)
        self.root.bind_all("<Button-3>", lambda e: self.root.destroy())

        self.root.geometry("280x105")
        self.root.eval("tk::PlaceWindow . center")
        self._apply_windows_rounded_corners()

        self.root.update_idletasks()
        self.entry.insert(0, self.placeholder_main)

    def bind_hover(self, widget):
        widget.bind("<Enter>", lambda e: widget.config(fg=self.fg_cyan))
        widget.bind("<Leave>", lambda e: widget.config(fg=self.fg_icon))

    def _apply_windows_rounded_corners(self):
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
        except Exception:
            pass

    def export_data(self, event=None):
        filepath = filedialog.asksaveasfilename(
            title="Save Tasks ( .json )", defaultextension=".json", filetypes=[("JSON Files", "*.json")]
        )
        if not filepath:
            return

        data = []
        for task in self.task_nodes:
            task_dict = {
                "text": task.text,
                "done": task.done,
                "subtasks": [{"text": st.text, "done": st.done} for st in task.subtask_nodes]
            }
            data.append(task_dict)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

    def import_data(self, event=None):
        filepath = filedialog.askopenfilename(
            title="Open Tasks ( .json )", filetypes=[("JSON Files", "*.json")]
        )
        if not filepath:
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            for node in self.task_nodes.copy():
                node.delete_self()

            for t_data in data:
                main_node = TaskNode(self, self.task_frame, t_data["text"], is_subtask=False, parent_list=self.task_nodes)
                if t_data.get("done"):
                    main_node.toggle_done(force_state=True)

                for st_data in t_data.get("subtasks", []):
                    sub_node = TaskNode(self, main_node.sub_frame, st_data["text"], is_subtask=True, parent_list=main_node.subtask_nodes)
                    if st_data.get("done"):
                        sub_node.toggle_done(force_state=True)

            self.auto_resize = True
            self.update_window_size()
        except Exception:
            pass

    def _get_edge_zone(self, event):
        rx, ry = event.x_root - self.root.winfo_rootx(), event.y_root - self.root.winfo_rooty()
        w, h, m = self.root.winfo_width(), self.root.winfo_height(), 5
        on_l, on_r, on_t, on_b = rx <= m, rx >= w - m, ry <= m, ry >= h - m
        if on_t and on_l:
            return "tl"
        if on_t and on_r:
            return "tr"
        if on_b and on_l:
            return "bl"
        if on_b and on_r:
            return "br"
        if on_t:
            return "t"
        if on_b:
            return "b"
        if on_l:
            return "l"
        if on_r:
            return "r"
        return None

    def on_mouse_move(self, event):
        if self.drag_mode:
            return
        z = self._get_edge_zone(event)
        if z in ("l", "r"):
            self.root.config(cursor="size_we")
        elif z in ("t", "b"):
            self.root.config(cursor="size_ns")
        elif z in ("tl", "br"):
            self.root.config(cursor="size_nw_se")
        elif z in ("tr", "bl"):
            self.root.config(cursor="size_ne_sw")
        elif event.widget in (self.drag_bar, self.lbl_win_grip):
            self.root.config(cursor="fleur")
        else:
            self.root.config(cursor="")

    def on_mouse_down(self, event):
        if getattr(event.widget, "is_drag_handle", False):
            self.drag_mode = "task_drag"
            return

        z = self._get_edge_zone(event)
        self.start_x, self.start_y = event.x_root, event.y_root
        self.start_wx, self.start_wy = self.root.winfo_x(), self.root.winfo_y()
        self.start_w, self.start_h = self.root.winfo_width(), self.root.winfo_height()

        if z:
            self.drag_mode = z
        elif event.widget in (self.drag_bar, self.lbl_win_grip, self.top_bar, self.canvas, self.task_frame):
            self.drag_mode = "move"

    def on_mouse_drag(self, event):
        if not self.drag_mode or self.drag_mode == "task_drag":
            return

        dx, dy = event.x_root - self.start_x, event.y_root - self.start_y
        if self.drag_mode == "move":
            self.root.geometry(f"+{self.start_wx + dx}+{self.start_wy + dy}")
            return

        new_w, new_h = self.start_w, self.start_h
        new_x, new_y = self.start_wx, self.start_wy
        if "b" in self.drag_mode:
            new_h = max(self.MIN_HEIGHT, self.start_h + dy)
            self.auto_resize = False
        if "t" in self.drag_mode:
            new_h = max(self.MIN_HEIGHT, self.start_h - dy)
            new_y = self.start_wy + (self.start_h - new_h)
            self.auto_resize = False
        if "r" in self.drag_mode:
            new_w = max(self.MIN_WIDTH, self.start_w + dx)
        if "l" in self.drag_mode:
            new_w = max(self.MIN_WIDTH, self.start_w - dx)
            new_x = self.start_wx + (self.start_w - new_w)
        self.root.geometry(f"{new_w}x{new_h}+{new_x}+{new_y}")

    def on_mouse_up(self, event):
        self.drag_mode = None

    def on_entry_focus(self, event):
        if self.entry.get() == self.placeholder_main:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=self.fg_cyan)

    def on_entry_focus_out(self, event):
        if not self.entry.get().strip():
            self.entry.insert(0, self.placeholder_main)
            self.entry.config(fg=self.fg_muted)

    def update_window_size(self):
        if self.auto_resize:
            self.root.update_idletasks()
            th = self.drag_bar.winfo_height() + self.top_bar.winfo_height() + self.task_frame.winfo_reqheight() + 20
            self.root.geometry(f"{self.root.winfo_width()}x{max(self.MIN_HEIGHT, th)}")

    def scroll_to_bottom(self):
        self.root.after(50, lambda: self.canvas.yview_moveto(1.0))

    def add_main_task(self, event):
        txt = self.entry.get().strip()
        if txt and txt != self.placeholder_main:
            TaskNode(self, self.task_frame, txt, is_subtask=False, parent_list=self.task_nodes)
            self.entry.delete(0, tk.END)
            self.update_window_size()
            self.scroll_to_bottom()


if __name__ == "__main__":
    root = tk.Tk()
    app = UltimateToDoList(root)
    root.mainloop()