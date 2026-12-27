import json
import os
import shutil
import subprocess
import sys
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

APP_NAME = "NEON NOTES"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "NeonNotes"
ATTACH_DIR = APP_DIR / "attachments"
DATA_FILE = APP_DIR / "notes.json"

BG = "#070d1b"
SIDEBAR = "#0b1529"
PANEL = "#101d35"
PANEL2 = "#142440"
BORDER = "#24395d"
TEXT = "#edf4ff"
MUTED = "#9db0d0"
ACCENT = "#00c8f5"
ACCENT2 = "#1677ff"
COLORS = ["#00b894", "#7c3aed", "#e0a800", "#0788e8", "#d63384", "#536f9c", "#f08c00"]

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def open_path(path):
    try:
        if sys.platform == "win32":
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as exc:
        messagebox.showerror("打开失败", str(exc))

class NeonNotes:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1250x780")
        self.root.minsize(980, 620)
        self.root.configure(bg=BG)
        APP_DIR.mkdir(parents=True, exist_ok=True)
        ATTACH_DIR.mkdir(parents=True, exist_ok=True)
        self.notes = self.load_notes()
        self.selected_id = None
        self.save_job = None
        self.filter_mode = "全部"
        self.category_filter = None
        self.current_color = COLORS[3]
        self.floating = None
        self._style()
        self._build()
        self.refresh_list()
        if self.notes:
            self.select_note(self.notes[0]["id"])
        else:
            self.new_note()

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2,
                        foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL2)],
                  foreground=[("readonly", TEXT)])
        style.configure("Vertical.TScrollbar", background=PANEL2, troughcolor=BG,
                        arrowcolor=MUTED, bordercolor=BG)

    def load_notes(self):
        if DATA_FILE.exists():
            try:
                data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    for n in data:
                        n.setdefault("attachments", [])
                        n.setdefault("tags", "")
                        n.setdefault("category", "未分类")
                        n.setdefault("color", COLORS[3])
                        n.setdefault("pinned", False)
                        n.setdefault("note_type", "notebook")
                        n.setdefault("tasks", [])
                        for task in n.get("tasks", []):
                            task.setdefault("id", str(uuid.uuid4()))
                            task.setdefault("done", False)
                    return data
            except Exception:
                messagebox.showwarning("数据提示", "便签数据文件无法读取，将创建新的数据文件。")
        return []

    def persist(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(self.notes, ensure_ascii=False, indent=2), encoding="utf-8")

    def _button(self, parent, text, command, bg=ACCENT2, fg="white", padx=12):
        return tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                         activebackground=ACCENT, activeforeground="#04101d",
                         relief="flat", bd=0, padx=padx, pady=8,
                         font=("Microsoft YaHei UI", 9, "bold"), cursor="hand2")

    def _build(self):
        self.sidebar = tk.Frame(self.root, bg=SIDEBAR, width=205)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        logo = tk.Frame(self.sidebar, bg=SIDEBAR)
        logo.pack(fill="x", padx=18, pady=(24, 26))
        tk.Label(logo, text="◈", fg=ACCENT, bg=SIDEBAR, font=("Segoe UI", 30, "bold")).pack(side="left")
        tk.Label(logo, text="NEON\nNOTES", fg=TEXT, bg=SIDEBAR,
                 font=("Segoe UI", 15, "bold"), justify="left").pack(side="left", padx=8)

        self.nav_buttons = {}
        for label, mode in [("▦  全部便签", "全部"), ("⚑  已置顶", "已置顶"), ("▧  图片与附件", "附件")]:
            b = tk.Button(self.sidebar, text=label, anchor="w", command=lambda m=mode: self.set_filter(m),
                          bg="#123c70" if mode == "全部" else SIDEBAR, fg=ACCENT if mode == "全部" else TEXT,
                          activebackground="#123c70", activeforeground=ACCENT, relief="flat",
                          padx=18, pady=12, font=("Microsoft YaHei UI", 10), cursor="hand2")
            b.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[mode] = b

        tk.Frame(self.sidebar, bg=BORDER, height=1).pack(fill="x", padx=18, pady=18)
        cat_head = tk.Frame(self.sidebar, bg=SIDEBAR)
        cat_head.pack(fill="x", padx=18)
        tk.Label(cat_head, text="分类", fg=MUTED, bg=SIDEBAR, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
        self._button(cat_head, "+", self.add_category, bg="#17345b", padx=9).pack(side="right")

        self.category_box = tk.Frame(self.sidebar, bg=SIDEBAR)
        self.category_box.pack(fill="x", padx=10, pady=8)
        self._button(self.sidebar, "⚙  打开数据文件夹", lambda: open_path(APP_DIR),
                     bg="#142440", fg=MUTED).pack(side="bottom", fill="x", padx=12, pady=14)

        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        top = tk.Frame(self.main, bg=BG)
        top.pack(fill="x", padx=24, pady=(22, 14))
        tk.Label(top, text="全部便签", fg=TEXT, bg=BG, font=("Microsoft YaHei UI", 20, "bold")).pack(side="left")
        self._button(top, "＋ 新建便签", self.new_note, bg=ACCENT).pack(side="right")

        searchrow = tk.Frame(self.main, bg=BG)
        searchrow.pack(fill="x", padx=24, pady=(0, 12))
        self.search_var = tk.StringVar()
        search = tk.Entry(searchrow, textvariable=self.search_var, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                          relief="flat", font=("Microsoft YaHei UI", 11))
        search.pack(side="left", fill="x", expand=True, ipady=10, padx=(0, 10))
        search.insert(0, "搜索便签标题、内容、标签…")
        search.bind("<FocusIn>", lambda e: search.delete(0, "end") if search.get().startswith("搜索便签") else None)
        self.search_var.trace_add("write", lambda *_: self.refresh_list())
        self._button(searchrow, "导出当前便签", self.export_selected, bg="#17345b").pack(side="right", padx=(0, 8))
        self._button(searchrow, "备份全部", self.backup_all, bg="#17345b").pack(side="right")

        self.content = tk.Frame(self.main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.list_frame = tk.Frame(self.content, bg=BG)
        self.list_frame.pack(side="left", fill="both", expand=True)
        self.editor = tk.Frame(self.content, bg=PANEL, width=330, highlightbackground=BORDER, highlightthickness=1)
        self.editor.pack(side="right", fill="y", padx=(16, 0))
        self.editor.pack_propagate(False)
        self._build_editor()

    def _build_editor(self):
        header = tk.Frame(self.editor, bg=PANEL)
        header.pack(fill="x", padx=16, pady=(16, 12))
        tk.Label(header, text="✎  编辑便签", fg=TEXT, bg=PANEL,
                 font=("Microsoft YaHei UI", 13, "bold")).pack(side="left")
        self.status = tk.Label(header, text="已自动保存", fg="#25c28a", bg=PANEL, font=("Microsoft YaHei UI", 8))
        self.status.pack(side="right")

        self.title_var = tk.StringVar()
        self.title_entry = tk.Entry(self.editor, textvariable=self.title_var, bg="#0b172b", fg=TEXT,
                                    insertbackground=TEXT, relief="flat", font=("Microsoft YaHei UI", 12))
        self.title_entry.pack(fill="x", padx=16, pady=(0, 10), ipady=9)
        self.title_entry.bind("<KeyRelease>", self.schedule_save)

        self.body = tk.Text(self.editor, bg="#0b172b", fg=TEXT, insertbackground=TEXT,
                            relief="flat", wrap="word", font=("Microsoft YaHei UI", 10),
                            padx=12, pady=12, height=12, undo=True)
        self.body.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.body.bind("<KeyRelease>", self.schedule_save)

        # 待办事项编辑区：任务以独立数据保存，不混入普通正文。
        self.todo_panel = tk.Frame(self.editor, bg="#0b172b")
        self.todo_list_host = tk.Frame(self.todo_panel, bg="#0b172b")
        self.todo_list_host.pack(fill="both", expand=True, padx=4, pady=(4, 8))
        add_row = tk.Frame(self.todo_panel, bg="#0b172b")
        add_row.pack(fill="x", padx=4, pady=(0, 4))
        self.task_entry_var = tk.StringVar()
        self.task_entry = tk.Entry(add_row, textvariable=self.task_entry_var,
                                   bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                                   relief="flat", font=("Microsoft YaHei UI", 9))
        self.task_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.task_entry.bind("<Return>", self.add_task)
        self._button(add_row, "＋ 添加", self.add_task, bg="#17345b", padx=8).pack(side="right", padx=(6, 0))
        self.todo_hint = tk.Label(self.todo_panel, text="勾选完成的事项会自动移至底部",
                                  fg=MUTED, bg="#0b172b", font=("Microsoft YaHei UI", 8))
        self.todo_hint.pack(anchor="w", padx=6, pady=(0, 4))
        self.todo_panel.pack_forget()

        self.color_label = tk.Label(self.editor, text="便签颜色", fg=MUTED, bg=PANEL)
        self.color_label.pack(anchor="w", padx=16)
        palette = tk.Frame(self.editor, bg=PANEL)
        palette.pack(fill="x", padx=16, pady=8)
        self.color_buttons = []
        for color in COLORS:
            btn = tk.Button(palette, bg=color, activebackground=color, width=2, relief="flat",
                            command=lambda c=color: self.set_color(c), cursor="hand2")
            btn.pack(side="left", padx=(0, 7))
            self.color_buttons.append((color, btn))

        tk.Label(self.editor, text="分类", fg=MUTED, bg=PANEL).pack(anchor="w", padx=16, pady=(4, 3))
        self.category_var = tk.StringVar(value="未分类")
        self.category_combo = ttk.Combobox(self.editor, textvariable=self.category_var,
                                           values=["未分类", "工作", "生活", "学习", "灵感"], state="normal")
        self.category_combo.pack(fill="x", padx=16)
        self.category_combo.bind("<<ComboboxSelected>>", self.schedule_save)
        self.category_combo.bind("<KeyRelease>", self.schedule_save)

        tk.Label(self.editor, text="标签（用逗号分隔）", fg=MUTED, bg=PANEL).pack(anchor="w", padx=16, pady=(10, 3))
        self.tags_var = tk.StringVar()
        self.tags_entry = tk.Entry(self.editor, textvariable=self.tags_var, bg="#0b172b", fg=TEXT,
                                   insertbackground=TEXT, relief="flat")
        self.tags_entry.pack(fill="x", padx=16, ipady=7)
        self.tags_entry.bind("<KeyRelease>", self.schedule_save)

        attachrow = tk.Frame(self.editor, bg=PANEL)
        attachrow.pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(attachrow, text="附件", fg=MUTED, bg=PANEL).pack(side="left")
        self._button(attachrow, "＋ 添加文件", self.add_attachment, bg="#17345b", padx=8).pack(side="right")
        self.attach_list = tk.Frame(self.editor, bg=PANEL)
        self.attach_list.pack(fill="x", padx=16)

        actions = tk.Frame(self.editor, bg=PANEL)
        actions.pack(fill="x", padx=16, pady=14)
        self._button(actions, "⚑ 置顶", self.toggle_pin, bg="#17345b", padx=8).pack(side="left")
        self._button(actions, "桌面悬浮", self.float_note, bg="#17345b", padx=8).pack(side="left", padx=6)
        self._button(actions, "删除", self.delete_note, bg="#6d2540", padx=8).pack(side="right")

    def categories(self):
        cats = {"未分类", "工作", "生活", "学习", "灵感"}
        cats.update(n.get("category", "未分类") for n in self.notes)
        return sorted(cats)

    def refresh_categories(self):
        for w in self.category_box.winfo_children():
            w.destroy()
        for cat in self.categories():
            count = sum(1 for n in self.notes if n.get("category") == cat)
            b = tk.Button(self.category_box, text=f"●  {cat}  ({count})", anchor="w",
                          command=lambda c=cat: self.set_category_filter(c),
                          bg=SIDEBAR, fg=TEXT, activebackground="#142440", activeforeground=ACCENT,
                          relief="flat", padx=12, pady=7, font=("Microsoft YaHei UI", 9))
            b.pack(fill="x", pady=1)
        self.category_combo["values"] = self.categories()

    def set_filter(self, mode):
        self.filter_mode = mode
        self.category_filter = None
        for m, b in self.nav_buttons.items():
            b.configure(bg="#123c70" if m == mode else SIDEBAR, fg=ACCENT if m == mode else TEXT)
        self.refresh_list()

    def set_category_filter(self, cat):
        self.category_filter = cat
        self.filter_mode = "全部"
        self.refresh_list()

    def filtered_notes(self):
        q = self.search_var.get().strip().lower()
        if q.startswith("搜索便签"):
            q = ""
        result = []
        for n in self.notes:
            if self.filter_mode == "已置顶" and not n.get("pinned"):
                continue
            if self.filter_mode == "附件" and not n.get("attachments"):
                continue
            if self.category_filter and n.get("category") != self.category_filter:
                continue
            task_text = " ".join(t.get("text", "") for t in n.get("tasks", []))
            hay = " ".join([n.get("title", ""), n.get("body", ""), task_text,
                            n.get("tags", ""), n.get("category", "")]).lower()
            if q and q not in hay:
                continue
            result.append(n)
        return sorted(result, key=lambda x: (not x.get("pinned", False), x.get("updated", "")), reverse=False)

    def refresh_list(self):
        if not hasattr(self, "list_frame"):
            return
        for w in self.list_frame.winfo_children():
            w.destroy()
        self.refresh_categories()
        notes = self.filtered_notes()
        if not notes:
            tk.Label(self.list_frame, text="这里还没有便签\n点击右上角「新建便签」开始记录",
                     fg=MUTED, bg=BG, font=("Microsoft YaHei UI", 12), justify="center").pack(expand=True)
            return
        canvas = tk.Canvas(self.list_frame, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(self.list_frame, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=BG)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for i, note in enumerate(notes):
            card = tk.Frame(inner, bg=PANEL2, highlightbackground=note.get("color", ACCENT2), highlightthickness=2)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0, 12), pady=(0, 12))
            inner.grid_columnconfigure(i % 2, weight=1, uniform="cards")
            card.bind("<Button-1>", lambda e, nid=note["id"]: self.select_note(nid))
            title = (("⚑ " if note.get("pinned") else "") + (note.get("title") or "无标题"))
            tk.Label(card, text=title, fg=TEXT, bg=PANEL2, font=("Microsoft YaHei UI", 11, "bold"),
                     anchor="w").pack(fill="x", padx=13, pady=(12, 6))
            preview = note.get("body", "").replace("\n", " ")
            tk.Label(card, text=preview[:125] + ("…" if len(preview) > 125 else ""),
                     fg=MUTED, bg=PANEL2, justify="left", anchor="nw", wraplength=240,
                     font=("Microsoft YaHei UI", 9), height=4).pack(fill="x", padx=13)
            meta = f"{note.get('category','未分类')}  ·  {note.get('updated','')}"
            tk.Label(card, text=meta, fg=note.get("color", ACCENT), bg=PANEL2,
                     font=("Microsoft YaHei UI", 8)).pack(anchor="w", padx=13, pady=(8, 12))
            for child in card.winfo_children():
                child.bind("<Button-1>", lambda e, nid=note["id"]: self.select_note(nid))

    def current_note(self):
        return next((n for n in self.notes if n["id"] == self.selected_id), None)

    def select_note(self, note_id):
        self.flush_save()
        note = next((n for n in self.notes if n["id"] == note_id), None)
        if not note:
            return
        self.selected_id = note_id
        self.title_var.set(note.get("title", ""))
        self.body.delete("1.0", "end")
        self.body.insert("1.0", note.get("body", ""))
        self.show_note_editor(note.get("note_type", "notebook"))
        self.render_tasks()
        self.tags_var.set(note.get("tags", ""))
        self.category_var.set(note.get("category", "未分类"))
        self.current_color = note.get("color", COLORS[3])
        self.render_attachments()
        self.status.configure(text="已自动保存", fg="#25c28a")

    def choose_note_type(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("新建便签")
        dialog.configure(bg=PANEL)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.geometry("330x190")
        tk.Label(dialog, text="选择便签类型", fg=TEXT, bg=PANEL,
                 font=("Microsoft YaHei UI", 14, "bold")).pack(pady=(22, 16))
        choice = {"value": None}
        row = tk.Frame(dialog, bg=PANEL)
        row.pack(fill="x", padx=22)
        def choose(value):
            choice["value"] = value
            dialog.destroy()
        self._button(row, "▤  记事本", lambda: choose("notebook"),
                     bg=ACCENT2, padx=16).pack(side="left", expand=True, fill="x", padx=(0, 8))
        self._button(row, "☑  待办", lambda: choose("todo"),
                     bg="#087f68", padx=16).pack(side="left", expand=True, fill="x")
        self._button(dialog, "取消", lambda: choose(None),
                     bg="#263750", fg=MUTED, padx=12).pack(pady=14)
        self.root.wait_window(dialog)
        return choice["value"]

    def new_note(self, note_type=None):
        self.flush_save()
        if note_type is None:
            note_type = self.choose_note_type()
        if note_type not in ("notebook", "todo"):
            return
        note = {"id": str(uuid.uuid4()), "title": "新便签", "body": "", "tags": "",
                "category": "未分类", "color": COLORS[3], "pinned": False,
                "attachments": [], "note_type": note_type, "tasks": [],
                "created": now_text(), "updated": now_text()}
        self.notes.insert(0, note)
        self.persist()
        self.refresh_list()
        self.select_note(note["id"])
        self.title_entry.focus_set()
        self.title_entry.selection_range(0, "end")

    def show_note_editor(self, note_type):
        if note_type == "todo":
            self.body.pack_forget()
            self.todo_panel.pack(fill="both", expand=True, padx=16, pady=(0, 12),
                                 before=self.color_label)
            self.task_entry_var.set("")
        else:
            self.todo_panel.pack_forget()
            self.body.pack(fill="both", expand=True, padx=16, pady=(0, 12),
                           before=self.color_label)

    def render_tasks(self):
        for widget in self.todo_list_host.winfo_children():
            widget.destroy()
        note = self.current_note()
        if not note or note.get("note_type", "notebook") != "todo":
            return
        tasks = note.setdefault("tasks", [])
        ordered = [t for t in tasks if not t.get("done")] + [t for t in tasks if t.get("done")]
        if not ordered:
            tk.Label(self.todo_list_host, text="还没有待办事项\n在下方输入内容并按回车添加",
                     fg=MUTED, bg="#0b172b", justify="center",
                     font=("Microsoft YaHei UI", 9)).pack(expand=True, pady=24)
            return
        for task in ordered:
            row = tk.Frame(self.todo_list_host, bg="#0b172b")
            row.pack(fill="x", pady=3)
            var = tk.BooleanVar(value=bool(task.get("done")))
            cb = tk.Checkbutton(row, variable=var, command=lambda tid=task["id"], v=var: self.toggle_task(tid, v.get()),
                                bg="#0b172b", activebackground="#0b172b",
                                selectcolor=PANEL2, fg=TEXT, activeforeground=TEXT,
                                relief="flat", bd=0, cursor="hand2")
            cb.pack(side="left")
            color = "#65748c" if task.get("done") else TEXT
            label = tk.Label(row, text=task.get("text", ""), fg=color, bg="#0b172b",
                             anchor="w", justify="left", wraplength=205,
                             font=("Microsoft YaHei UI", 9),
                             )
            label.pack(side="left", fill="x", expand=True, padx=(3, 4))
            if task.get("done"):
                label.configure(font=("Microsoft YaHei UI", 9, "overstrike"))
                tk.Button(row, text="删除", command=lambda tid=task["id"]: self.delete_task(tid),
                          bg="#55243b", fg="#ff9bb3", activebackground="#74304d",
                          relief="flat", bd=0, padx=7, pady=3,
                          font=("Microsoft YaHei UI", 8), cursor="hand2").pack(side="right")

    def add_task(self, event=None):
        note = self.current_note()
        if not note or note.get("note_type", "notebook") != "todo":
            return
        value = self.task_entry_var.get().strip()
        if not value:
            return
        note.setdefault("tasks", []).append({"id": str(uuid.uuid4()), "text": value, "done": False})
        self.task_entry_var.set("")
        note["updated"] = now_text()
        self.persist()
        self.render_tasks()
        self.refresh_list()
        self.task_entry.focus_set()

    def toggle_task(self, task_id, done):
        note = self.current_note()
        if not note:
            return
        for task in note.get("tasks", []):
            if task.get("id") == task_id:
                task["done"] = bool(done)
                break
        note["updated"] = now_text()
        self.persist()
        self.render_tasks()
        self.refresh_list()

    def delete_task(self, task_id):
        note = self.current_note()
        if not note:
            return
        note["tasks"] = [t for t in note.get("tasks", []) if t.get("id") != task_id]
        note["updated"] = now_text()
        self.persist()
        self.render_tasks()
        self.refresh_list()

    def schedule_save(self, event=None):
        if self.save_job:
            self.root.after_cancel(self.save_job)
        self.status.configure(text="正在保存…", fg="#e0a800")
        self.save_job = self.root.after(650, self.flush_save)

    def flush_save(self):
        if self.save_job:
            try:
                self.root.after_cancel(self.save_job)
            except Exception:
                pass
            self.save_job = None
        note = self.current_note()
        if not note:
            return
        note["title"] = self.title_var.get().strip() or "无标题"
        if note.get("note_type", "notebook") == "notebook":
            note["body"] = self.body.get("1.0", "end-1c")
        note["tags"] = self.tags_var.get().strip()
        note["category"] = self.category_var.get().strip() or "未分类"
        note["color"] = self.current_color
        note["updated"] = now_text()
        self.persist()
        self.status.configure(text="✓ 已自动保存", fg="#25c28a")
        self.refresh_list()

    def set_color(self, color):
        self.current_color = color
        self.flush_save()

    def toggle_pin(self):
        note = self.current_note()
        if note:
            note["pinned"] = not note.get("pinned", False)
            self.flush_save()
            self.refresh_list()

    def delete_note(self):
        note = self.current_note()
        if not note:
            return
        if not messagebox.askyesno("删除便签", "确定删除这条便签吗？此操作不可撤销。"):
            return
        self.notes = [n for n in self.notes if n["id"] != self.selected_id]
        self.selected_id = None
        self.persist()
        self.refresh_list()
        if self.notes:
            self.select_note(self.notes[0]["id"])
        else:
            self.new_note()

    def add_category(self):
        cat = simpledialog.askstring("新增分类", "请输入分类名称：", parent=self.root)
        if cat and cat.strip():
            self.category_var.set(cat.strip())
            self.schedule_save()

    def add_attachment(self):
        note = self.current_note()
        if not note:
            return
        paths = filedialog.askopenfilenames(title="选择图片或附件")
        if not paths:
            return
        target_dir = ATTACH_DIR / note["id"]
        target_dir.mkdir(parents=True, exist_ok=True)
        for src in paths:
            srcp = Path(src)
            dest = target_dir / (uuid.uuid4().hex[:8] + "_" + srcp.name)
            shutil.copy2(srcp, dest)
            note.setdefault("attachments", []).append({"name": srcp.name, "path": str(dest)})
        self.flush_save()
        self.render_attachments()

    def render_attachments(self):
        for w in self.attach_list.winfo_children():
            w.destroy()
        note = self.current_note()
        if not note:
            return
        for item in note.get("attachments", []):
            row = tk.Frame(self.attach_list, bg="#0b172b")
            row.pack(fill="x", pady=2)
            name = item.get("name", "附件")
            lbl = tk.Label(row, text="📎 " + name[:28], fg=TEXT, bg="#0b172b",
                           anchor="w", font=("Microsoft YaHei UI", 8), cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True, padx=6, pady=6)
            lbl.bind("<Double-Button-1>", lambda e, p=item.get("path", ""): open_path(p) if Path(p).exists() else None)
            tk.Button(row, text="×", command=lambda it=item: self.remove_attachment(it),
                      bg="#0b172b", fg="#ff809c", relief="flat").pack(side="right")

    def remove_attachment(self, item):
        note = self.current_note()
        if note:
            note["attachments"] = [x for x in note.get("attachments", []) if x != item]
            self.flush_save()
            self.render_attachments()

    def float_note(self):
        note = self.current_note()
        if not note:
            return
        self.flush_save()
        if self.floating and self.floating.winfo_exists():
            self.floating.destroy()
        win = tk.Toplevel(self.root)
        self.floating = win
        win.title("NEON NOTE · 悬浮便签")
        win.geometry("330x300+80+80")
        win.attributes("-topmost", True)
        win.configure(bg=PANEL)
        tk.Label(win, text=note.get("title", "无标题"), bg=PANEL, fg=TEXT,
                 font=("Microsoft YaHei UI", 12, "bold")).pack(anchor="w", padx=12, pady=(12, 6))
        t = tk.Text(win, bg="#0b172b", fg=TEXT, relief="flat", wrap="word",
                    font=("Microsoft YaHei UI", 10), padx=10, pady=10)
        t.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        if note.get("note_type", "notebook") == "todo":
            tasks = note.get("tasks", [])
            # Use real line breaks and ASCII checkbox markers for broad Windows font compatibility.
            ordered_tasks = ([x for x in tasks if not x.get("done")] +
                             [x for x in tasks if x.get("done")])
            content = "\n".join(("[✓] " if x.get("done") else "[ ] ") + x.get("text", "")
                                  for x in ordered_tasks)
        else:
            content = note.get("body", "")
        t.insert("1.0", content)
        t.configure(state="disabled")

    def export_selected(self):
        self.flush_save()
        note = self.current_note()
        if not note:
            messagebox.showinfo("导出", "请先选择一条便签。")
            return
        safe = "".join(c for c in note.get("title", "便签") if c not in r'\\/:*?"<>|')[:40] or "便签"
        path = filedialog.asksaveasfilename(defaultextension=".md", initialfile=safe + ".md",
                    filetypes=[("Markdown", "*.md"), ("文本文件", "*.txt")])
        if not path:
            return
        content = f"# {note.get('title','无标题')}\n\n{note.get('body','')}\n\n分类：{note.get('category','未分类')}\n标签：{note.get('tags','')}\n"
        Path(path).write_text(content, encoding="utf-8")
        messagebox.showinfo("导出完成", "便签已导出。")

    def backup_all(self):
        self.flush_save()
        path = filedialog.asksaveasfilename(defaultextension=".zip", initialfile="NeonNotes_Backup.zip",
                    filetypes=[("ZIP 备份", "*.zip")])
        if not path:
            return
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            if DATA_FILE.exists():
                z.write(DATA_FILE, "notes.json")
            if ATTACH_DIR.exists():
                for f in ATTACH_DIR.rglob("*"):
                    if f.is_file():
                        z.write(f, str(Path("attachments") / f.relative_to(ATTACH_DIR)))
        messagebox.showinfo("备份完成", "便签数据和附件已打包备份。")

if __name__ == "__main__":
    root = tk.Tk()
    app = NeonNotes(root)
    root.mainloop()
