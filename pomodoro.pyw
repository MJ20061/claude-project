"""
Desktop Pomodoro Timer
Run: pythonw pomodoro.pyw
"""

import tkinter as tk
from tkinter import ttk
import winsound
import threading
import json
import os

# ── Config ────────────────────────────────────────────
WORK_MINUTES = 25
SHORT_BREAK_MINUTES = 5
LONG_BREAK_MINUTES = 15
SESSIONS_BEFORE_LONG_BREAK = 4
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.pomodoro_history.json')

# ── Themes ────────────────────────────────────────────
THEMES = {
    '莫兰迪暖色': {
        'bg_main': '#E8DDD4', 'bg_timer': '#DCD1C6',
        'fg_title': '#4A3F35', 'fg_body': '#6B5E4F', 'fg_dim': '#9B8D7D',
        'accent_green': '#8B9E8B', 'accent_amber': '#C4A35A',
        'accent_red': '#C27A6A', 'accent_blue': '#7B8FA1',
        'dot_empty': '#D5CCC2', 'dot_fill': '#B8936E',
        'btn_text': '#FFFFFF',
    },
    '经典深色': {
        'bg_main': '#2C3E50', 'bg_timer': '#34495E',
        'fg_title': '#ECF0F1', 'fg_body': '#BDC3C7', 'fg_dim': '#95A5A6',
        'accent_green': '#27AE60', 'accent_amber': '#F39C12',
        'accent_red': '#E74C3C', 'accent_blue': '#3498DB',
        'dot_empty': '#7F8C8D', 'dot_fill': '#F1C40F',
        'btn_text': '#FFFFFF',
    },
    '樱花柔粉': {
        'bg_main': '#F5ECEC', 'bg_timer': '#EDDBDB',
        'fg_title': '#5D4E4E', 'fg_body': '#7B6B6B', 'fg_dim': '#A89595',
        'accent_green': '#C49DA4', 'accent_amber': '#D4A574',
        'accent_red': '#C47A7A', 'accent_blue': '#9B9BAF',
        'dot_empty': '#E5D5D5', 'dot_fill': '#C48282',
        'btn_text': '#FFFFFF',
    },
    '薄荷清新': {
        'bg_main': '#E8EDE4', 'bg_timer': '#D8E0D2',
        'fg_title': '#3D4A38', 'fg_body': '#5A6B52', 'fg_dim': '#879B7D',
        'accent_green': '#7B9E7B', 'accent_amber': '#B8A75A',
        'accent_red': '#C27A6A', 'accent_blue': '#7B8FA1',
        'dot_empty': '#CDD8C5', 'dot_fill': '#8B9E7B',
        'btn_text': '#FFFFFF',
    },
    '极简素白': {
        'bg_main': '#F5F5F5', 'bg_timer': '#EAEAEA',
        'fg_title': '#333333', 'fg_body': '#666666', 'fg_dim': '#999999',
        'accent_green': '#6BAA6B', 'accent_amber': '#C9A23A',
        'accent_red': '#C96B6B', 'accent_blue': '#6B8EAA',
        'dot_empty': '#DDDDDD', 'dot_fill': '#888888',
        'btn_text': '#FFFFFF',
    },
}


class PomodoroApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('番茄钟')
        self.root.resizable(False, False)
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

        # State
        self.mode = 'idle'
        self.previous_mode = None
        self.remaining = WORK_MINUTES * 60
        self.session = 0
        self._timer_id = None
        self.total_focus_seconds = 0
        self.theme_name = '莫兰迪暖色'

        # Load history
        self._load_history()

        # Theme
        self.t = THEMES[self.theme_name]
        self.root.configure(bg=self.t['bg_main'])

        # Widget refs for theme updates
        self._themed_widgets = []

        self._build_ui()
        self._update_display()
        self._center_window()

    # ── Persistence ───────────────────────────────────
    def _load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.total_focus_seconds = data.get('total_focus_seconds', 0)
            except Exception:
                self.total_focus_seconds = 0

    def _save_history(self):
        try:
            with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
                json.dump({'total_focus_seconds': self.total_focus_seconds}, f)
        except Exception:
            pass

    # ── UI Construction ──────────────────────────────
    def _build_ui(self):
        t = self.t
        main = tk.Frame(self.root, bg=t['bg_main'], padx=32, pady=20)
        main.pack()
        self._add_themed(main)

        # Theme selector row
        theme_row = tk.Frame(main, bg=t['bg_main'])
        theme_row.pack(pady=(0, 12))
        self._add_themed(theme_row)

        tk.Label(theme_row, text='主题', font=('Microsoft YaHei', 9),
                 fg=t['fg_dim'], bg=t['bg_main']).pack(side=tk.LEFT, padx=(0, 6))
        self._add_themed(theme_row.winfo_children()[-1])

        self.combo_theme = ttk.Combobox(theme_row, values=list(THEMES.keys()),
                                         state='readonly', width=10)
        self.combo_theme.set(self.theme_name)
        self.combo_theme.bind('<<ComboboxSelected>>', lambda e: self._on_theme_change())
        self.combo_theme.pack(side=tk.LEFT)

        # Title
        self.lbl_title = tk.Label(main, text='🍅 番茄钟', font=('Microsoft YaHei', 18, 'bold'),
                                   fg=t['fg_title'], bg=t['bg_main'])
        self.lbl_title.pack(pady=(0, 14))
        self._add_themed(self.lbl_title)

        # Timer
        self.lbl_timer = tk.Label(main, text='25:00', font=('Consolas', 56, 'bold'),
                                   fg=t['fg_title'], bg=t['bg_timer'], padx=48, pady=22)
        self.lbl_timer.pack(pady=4)
        self._add_themed(self.lbl_timer)

        # Progress dots
        dot_frame = tk.Frame(main, bg=t['bg_main'])
        dot_frame.pack(pady=8)
        self._add_themed(dot_frame)
        self._dots = []
        for i in range(SESSIONS_BEFORE_LONG_BREAK):
            d = tk.Label(dot_frame, text='●', font=('Segoe UI', 14),
                         fg=t['dot_empty'], bg=t['bg_main'])
            d.pack(side=tk.LEFT, padx=3)
            self._dots.append(d)
            self._add_themed(d)

        # Mode label
        self.lbl_mode = tk.Label(main, text='准备开始', font=('Microsoft YaHei', 12, 'bold'),
                                  fg=t['fg_body'], bg=t['bg_main'])
        self.lbl_mode.pack(pady=2)
        self._add_themed(self.lbl_mode)

        # Session info
        self.lbl_session = tk.Label(main, text='', font=('Microsoft YaHei', 9),
                                     fg=t['fg_dim'], bg=t['bg_main'])
        self.lbl_session.pack(pady=(0, 2))
        self._add_themed(self.lbl_session)

        # Cumulative time
        self.lbl_cumulative = tk.Label(main, text=self._format_cumulative(),
                                        font=('Microsoft YaHei', 9, 'bold'),
                                        fg=t['accent_red'], bg=t['bg_main'])
        self.lbl_cumulative.pack(pady=(0, 14))
        self._add_themed(self.lbl_cumulative)

        # Buttons
        btn_frame = tk.Frame(main, bg=t['bg_main'])
        btn_frame.pack(pady=6)
        self._add_themed(btn_frame)

        btn_style = {
            'font': ('Microsoft YaHei', 11, 'bold'),
            'fg': t['btn_text'],
            'relief': tk.FLAT,
            'padx': 20,
            'pady': 7,
            'cursor': 'hand2',
        }

        self.btn_start = tk.Button(btn_frame, text='▶  开始', bg=t['accent_green'],
                                    activebackground=t['accent_green'],
                                    activeforeground=t['btn_text'],
                                    command=self.start, **btn_style)
        self.btn_start.pack(side=tk.LEFT, padx=4)
        self._add_themed(self.btn_start)

        self.btn_pause = tk.Button(btn_frame, text='⏸  暂停', bg=t['accent_amber'],
                                    activebackground=t['accent_amber'],
                                    activeforeground=t['btn_text'],
                                    command=self.pause, state=tk.DISABLED, **btn_style)
        self.btn_pause.pack(side=tk.LEFT, padx=4)
        self._add_themed(self.btn_pause)

        self.btn_reset = tk.Button(btn_frame, text='↺  重置', bg=t['accent_red'],
                                    activebackground=t['accent_red'],
                                    activeforeground=t['btn_text'],
                                    command=self.reset, **btn_style)
        self.btn_reset.pack(side=tk.LEFT, padx=4)
        self._add_themed(self.btn_reset)

        # Always-on-top
        self.var_top = tk.BooleanVar(value=False)
        cb = tk.Checkbutton(main, text='窗口置顶', variable=self.var_top,
                             font=('Microsoft YaHei', 9), fg=t['fg_dim'], bg=t['bg_main'],
                             selectcolor=t['bg_main'], activebackground=t['bg_main'],
                             activeforeground=t['fg_title'], command=self._toggle_top)
        cb.pack(pady=(12, 0))
        self._add_themed(cb)

    def _add_themed(self, widget):
        """Register a widget for theme color updates."""
        self._themed_widgets.append(widget)

    # ── Theme ─────────────────────────────────────────
    def _on_theme_change(self):
        new_theme = self.combo_theme.get()
        if new_theme == self.theme_name:
            return
        self.theme_name = new_theme
        self.t = THEMES[self.theme_name]
        self._apply_theme()

    def _apply_theme(self):
        t = self.t
        self.root.configure(bg=t['bg_main'])

        for w in self._themed_widgets:
            try:
                w_class = w.winfo_class()

                if w is self.lbl_timer:
                    w.configure(bg=t['bg_timer'], fg=t['fg_title'])
                elif w is self.lbl_title:
                    w.configure(bg=t['bg_main'], fg=t['fg_title'])
                elif w is self.lbl_mode:
                    pass  # handled by _update_display below
                elif w is self.lbl_cumulative:
                    w.configure(bg=t['bg_main'], fg=t['accent_red'])
                elif w is self.lbl_session:
                    w.configure(bg=t['bg_main'], fg=t['fg_dim'])
                elif w in self._dots:
                    pass  # handled by _update_display below
                elif w_class == 'Button':
                    text = w.cget('text')
                    if '开始' in text:
                        w.configure(bg=t['accent_green'], activebackground=t['accent_green'],
                                    fg=t['btn_text'], activeforeground=t['btn_text'])
                    elif '暂停' in text:
                        w.configure(bg=t['accent_amber'], activebackground=t['accent_amber'],
                                    fg=t['btn_text'], activeforeground=t['btn_text'])
                    elif '重置' in text:
                        w.configure(bg=t['accent_red'], activebackground=t['accent_red'],
                                    fg=t['btn_text'], activeforeground=t['btn_text'])
                elif w_class == 'Checkbutton':
                    w.configure(fg=t['fg_dim'], bg=t['bg_main'],
                                selectcolor=t['bg_main'], activebackground=t['bg_main'],
                                activeforeground=t['fg_title'])
                elif w_class in ('Frame',):
                    w.configure(bg=t['bg_main'])
                elif w_class == 'Label':
                    w.configure(bg=t['bg_main'], fg=t['fg_body'])
            except Exception:
                pass

        self._update_display()

    # ── Window Management ────────────────────────────
    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_reqwidth()
        h = self.root.winfo_reqheight()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f'{w}x{h}+{x}+{y}')

    def _toggle_top(self):
        self.root.attributes('-topmost', self.var_top.get())

    def on_close(self):
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
        self._save_history()
        self.root.destroy()

    # ── Timer Logic ──────────────────────────────────
    def start(self):
        if self.mode == 'idle':
            self.session += 1
            self.mode = 'work'
            self.remaining = WORK_MINUTES * 60
        elif self.mode == 'paused':
            self.mode = self.previous_mode
            self.previous_mode = None
        else:
            return

        self._update_buttons(running=True)
        self._update_display()
        self._schedule_tick()

    def pause(self):
        if self.mode in ('work', 'short_break', 'long_break'):
            if self._timer_id:
                self.root.after_cancel(self._timer_id)
                self._timer_id = None
            self.previous_mode = self.mode
            self.mode = 'paused'
            self._update_buttons(running=False)
            self._update_display()

    def reset(self):
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self.mode = 'idle'
        self.previous_mode = None
        self.remaining = WORK_MINUTES * 60
        self.session = 0
        self._update_buttons(running=False)
        self._update_display()

    def _schedule_tick(self):
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
        self._timer_id = self.root.after(1000, self._tick)

    def _tick(self):
        if self.mode in ('paused', 'idle'):
            return

        self.remaining -= 1
        self._update_display()
        self._update_title()

        if self.remaining <= 0:
            self._on_session_end()
        else:
            self._schedule_tick()

    def _on_session_end(self):
        self._timer_id = None

        # Record completed work session
        if self.mode == 'work':
            self.total_focus_seconds += WORK_MINUTES * 60
            self._save_history()

        self._notify()

        if self.mode == 'work':
            if self.session >= SESSIONS_BEFORE_LONG_BREAK:
                self.mode = 'long_break'
                self.remaining = LONG_BREAK_MINUTES * 60
                self.session = 0
            else:
                self.mode = 'short_break'
                self.remaining = SHORT_BREAK_MINUTES * 60
        elif self.mode in ('short_break', 'long_break'):
            self.mode = 'idle'
            self.remaining = WORK_MINUTES * 60

        self._update_buttons(running=(self.mode not in ('idle', 'paused')))
        self._update_display()

        if self.mode != 'idle':
            self._schedule_tick()

    # ── Display ──────────────────────────────────────
    def _format_cumulative(self):
        hours, remainder = divmod(self.total_focus_seconds, 3600)
        minutes = remainder // 60
        if hours > 0:
            return f'累计专注: {hours}h {minutes}m'
        return f'累计专注: {minutes}m'

    def _update_display(self):
        t = self.t
        m, s = divmod(self.remaining, 60)
        self.lbl_timer.config(text=f'{m:02d}:{s:02d}')

        # Mode label
        mode_text = {
            'idle': '准备开始',
            'work': '工作中',
            'short_break': '短休息',
            'long_break': '长休息',
            'paused': '已暂停',
        }
        mode_color = {
            'idle': t['fg_dim'],
            'work': t['accent_red'],
            'short_break': t['accent_green'],
            'long_break': t['accent_blue'],
            'paused': t['accent_amber'],
        }
        self.lbl_mode.config(text=mode_text[self.mode], fg=mode_color[self.mode])

        # Session counter
        if self.mode == 'idle' and self.session == 0:
            self.lbl_session.config(text='')
        elif self.mode == 'long_break':
            self.lbl_session.config(text=f'已完成 {SESSIONS_BEFORE_LONG_BREAK} 个番茄，进入长休息')
        else:
            self.lbl_session.config(
                text=f'第 {self.session}/{SESSIONS_BEFORE_LONG_BREAK} 个番茄'
            )

        # Dots
        for i in range(SESSIONS_BEFORE_LONG_BREAK):
            if i < self.session:
                self._dots[i].config(fg=t['dot_fill'])
            else:
                self._dots[i].config(fg=t['dot_empty'])

        # Cumulative time
        self.lbl_cumulative.config(text=self._format_cumulative(), fg=t['accent_red'])

        self._update_title()

    def _update_title(self):
        m, s = divmod(self.remaining, 60)
        if self.mode in ('idle', 'paused'):
            self.root.title('番茄钟')
        else:
            mode_abbr = {'work': '工作', 'short_break': '短休', 'long_break': '长休'}
            self.root.title(f'{mode_abbr[self.mode]} {m:02d}:{s:02d} - 番茄钟')

    def _update_buttons(self, running):
        if running:
            self.btn_start.config(state=tk.DISABLED)
            self.btn_pause.config(state=tk.NORMAL)
        else:
            self.btn_start.config(state=tk.NORMAL)
            self.btn_pause.config(state=tk.DISABLED)

    # ── Notification ─────────────────────────────────
    def _notify(self):
        def play():
            if self.mode == 'work':
                for freq in (800, 1000, 1200):
                    winsound.Beep(freq, 200)
            elif self.mode == 'short_break':
                winsound.Beep(600, 300)
                winsound.Beep(800, 300)
            else:
                winsound.Beep(800, 600)

        threading.Thread(target=play, daemon=True).start()
        self._flash_window()

    def _flash_window(self):
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.after(200, lambda: self.root.attributes('-topmost', self.var_top.get()))


def main():
    app = PomodoroApp()
    app.root.mainloop()


if __name__ == '__main__':
    main()
