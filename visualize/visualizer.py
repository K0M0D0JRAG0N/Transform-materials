import ctypes
import os
import sys
import csv
import math
import random
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
from scipy.signal import lfilter
import matplotlib

matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

plt.rcParams["mathtext.fontset"] = "cm"
plt.rcParams["font.family"] = "serif"


def resource_path(relative_path):
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, relative_path)


class FilterStruct(ctypes.Structure):
    _fields_ = [
        ("L", ctypes.c_int),
        ("M", ctypes.c_int),
        ("K", ctypes.c_int),
        ("b", ctypes.POINTER(ctypes.c_double)),
        ("a", ctypes.POINTER(ctypes.c_double)),
    ]


class DF2StateStruct(ctypes.Structure):
    _fields_ = [
        ("K", ctypes.c_int),
        ("w", ctypes.POINTER(ctypes.c_double)),
    ]


class TransposedDF2StateStruct(ctypes.Structure):
    _fields_ = [
        ("K", ctypes.c_int),
        ("s", ctypes.POINTER(ctypes.c_double)),
    ]


class DSPBackend:
    def __init__(self, dll_name="dsp_filter.dll"):
        dll_path = resource_path(dll_name)
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"Không tìm thấy {dll_name} tại: {dll_path}")

        self.lib = ctypes.CDLL(dll_path)

        self.lib.filter_init.argtypes = [
            ctypes.POINTER(FilterStruct),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double),
        ]
        self.lib.filter_init.restype = ctypes.c_int

        self.lib.df2_state_init.argtypes = [ctypes.POINTER(DF2StateStruct), ctypes.c_int]
        self.lib.df2_state_init.restype = ctypes.c_int
        self.lib.df2_state_reset.argtypes = [ctypes.POINTER(DF2StateStruct)]
        self.lib.df2_state_free.argtypes = [ctypes.POINTER(DF2StateStruct)]
        self.lib.df2_process_sample.argtypes = [
            ctypes.POINTER(FilterStruct),
            ctypes.POINTER(DF2StateStruct),
            ctypes.c_double,
            ctypes.POINTER(ctypes.c_double),
        ]
        self.lib.df2_process_sample.restype = ctypes.c_int

        self.lib.transposed_df2_state_init.argtypes = [
            ctypes.POINTER(TransposedDF2StateStruct),
            ctypes.c_int,
        ]
        self.lib.transposed_df2_state_init.restype = ctypes.c_int
        self.lib.transposed_df2_state_reset.argtypes = [
            ctypes.POINTER(TransposedDF2StateStruct)
        ]
        self.lib.transposed_df2_state_free.argtypes = [
            ctypes.POINTER(TransposedDF2StateStruct)
        ]
        self.lib.transposed_df2_process_sample.argtypes = [
            ctypes.POINTER(FilterStruct),
            ctypes.POINTER(TransposedDF2StateStruct),
            ctypes.c_double,
            ctypes.POINTER(ctypes.c_double),
        ]
        self.lib.transposed_df2_process_sample.restype = ctypes.c_int

    def run_simulation(self, L, M, b_list, a_list, x_list, method):
        K_max = max(L, M)
        pad_len = K_max + 2

        b_padded = [float(v) for v in b_list] + [0.0] * (pad_len - len(b_list))
        a_padded = [float(v) for v in a_list] + [0.0] * (pad_len - len(a_list))

        b_arr = (ctypes.c_double * pad_len)(*b_padded)
        a_arr = (ctypes.c_double * pad_len)(*a_padded)

        flt = FilterStruct()
        flt._keepalive = (b_arr, a_arr)

        if self.lib.filter_init(ctypes.byref(flt), L, M, b_arr, a_arr) != 0:
            raise RuntimeError("filter_init() trong DLL thất bại.")

        K = flt.K
        N = len(x_list)

        df2_state = DF2StateStruct()
        tf_state = TransposedDF2StateStruct()

        run_df = method in ("df", "both")
        run_tf = method in ("tf", "both")

        if run_df:
            if self.lib.df2_state_init(ctypes.byref(df2_state), K) != 0:
                raise RuntimeError("df2_state_init() thất bại.")
            self.lib.df2_state_reset(ctypes.byref(df2_state))

        if run_tf:
            if self.lib.transposed_df2_state_init(ctypes.byref(tf_state), K) != 0:
                if run_df:
                    self.lib.df2_state_free(ctypes.byref(df2_state))
                raise RuntimeError("transposed_df2_state_init() thất bại.")
            self.lib.transposed_df2_state_reset(ctypes.byref(tf_state))

        df2_history = []
        tf_history = []

        try:
            for n in range(N):
                x_val = float(x_list[n])

                if run_df:
                    y_df = ctypes.c_double(0.0)
                    rc = self.lib.df2_process_sample(
                        ctypes.byref(flt), ctypes.byref(df2_state), x_val, ctypes.byref(y_df)
                    )
                    if rc != 0:
                        raise RuntimeError(f"Lỗi df2_process_sample tại n = {n}")
                    w_snap = [float(df2_state.w[i]) for i in range(K)] if K > 0 else []
                    df2_history.append({"n": n, "x": x_val, "y": float(y_df.value), "states": w_snap})

                if run_tf:
                    y_tf = ctypes.c_double(0.0)
                    rc = self.lib.transposed_df2_process_sample(
                        ctypes.byref(flt), ctypes.byref(tf_state), x_val, ctypes.byref(y_tf)
                    )
                    if rc != 0:
                        raise RuntimeError(f"Lỗi transposed_df2_process_sample tại n = {n}")
                    s_snap = [float(tf_state.s[i]) for i in range(K)] if K > 0 else []
                    tf_history.append({"n": n, "x": x_val, "y": float(y_tf.value), "states": s_snap})
        finally:
            if run_df:
                self.lib.df2_state_free(ctypes.byref(df2_state))
            if run_tf:
                self.lib.transposed_df2_state_free(ctypes.byref(tf_state))

        return K, df2_history, tf_history


class ResultsWindow(tk.Toplevel):
    def __init__(self, parent, data_pack):
        super().__init__(parent)
        self.parent_app = parent
        self.data = data_pack
        self.N = len(data_pack["x"])
        self.K = data_pack["K"]
        self.method = data_pack["method"]
        self.current_n = self.N - 1

        self.title("DSP Filter Results & Real-time Step Visualizer")
        self.geometry("1260x740")
        self.minsize(1080, 640)
        self.configure(bg="#f4f6f9")
        try:
            self.iconbitmap(resource_path("app.ico"))
        except Exception:
            pass

        self._build_ui()
        self._run_scipy_once()
        self._update_display(self.current_n)

    def _build_ui(self):
        self.columnconfigure(0, weight=4, minsize=430)
        self.columnconfigure(1, weight=7)
        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)

        left_panel = tk.Frame(self, bg="#f4f6f9", bd=1, relief="solid")
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=(8, 4))
        left_panel.rowconfigure(0, weight=1)
        left_panel.rowconfigure(1, weight=1)
        left_panel.rowconfigure(2, weight=0)
        left_panel.columnconfigure(0, weight=1)

        df_frame = tk.LabelFrame(
            left_panel, text=" Df transform (Direct Form II) ",
            font=("Times New Roman", 12, "bold"), bg="#f4f6f9", fg="#1a2530"
        )
        df_frame.grid(row=0, column=0, sticky="nsew", padx=6, pady=(6, 3))
        self.df_tree = self._create_state_table(df_frame, state_prefix="w")

        tf_frame = tk.LabelFrame(
            left_panel, text=" Tf transform (Transposed Form II) ",
            font=("Times New Roman", 12, "bold"), bg="#f4f6f9", fg="#1a2530"
        )
        tf_frame.grid(row=1, column=0, sticky="nsew", padx=6, pady=3)
        self.tf_tree = self._create_state_table(tf_frame, state_prefix="s")

        nav_frame = tk.Frame(left_panel, bg="#e9edf2", bd=1, relief="groove", pady=8)
        nav_frame.grid(row=2, column=0, sticky="ew", padx=6, pady=(3, 6))

        tk.Label(
            nav_frame, text="Sample n:", font=("Times New Roman", 12, "bold"), bg="#e9edf2"
        ).pack(side="left", padx=(12, 6))

        self.n_var = tk.StringVar(value=str(self.current_n))
        self.n_entry = tk.Entry(
            nav_frame, textvariable=self.n_var, width=6,
            font=("Consolas", 12, "bold"), justify="center", bd=2, relief="sunken"
        )
        self.n_entry.pack(side="left", padx=4)
        self.n_entry.bind("<Return>", self._on_n_entered)
        self.n_entry.bind("<FocusOut>", self._on_n_entered)

        btn_cfg = dict(font=("Segoe UI Symbol", 11, "bold"), width=4, bg="white", cursor="hand2")
        tk.Button(nav_frame, text="|◀", command=self._go_first, **btn_cfg).pack(side="left", padx=(10, 2))
        tk.Button(nav_frame, text="◀", command=self._go_prev, **btn_cfg).pack(side="left", padx=2)
        tk.Button(nav_frame, text="▶", command=self._go_next, **btn_cfg).pack(side="left", padx=2)
        tk.Button(nav_frame, text="▶|", command=self._go_last, **btn_cfg).pack(side="left", padx=2)

        self.n_info_lbl = tk.Label(
            nav_frame, text=f"(0 .. {self.N - 1})",
            font=("Times New Roman", 11, "italic"), bg="#e9edf2", fg="#444"
        )
        self.n_info_lbl.pack(side="left", padx=8)

        plot_frame = tk.LabelFrame(
            self, text=" PLOTS: ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        plot_frame.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=(8, 4))

        self.fig = Figure(figsize=(7.2, 5.2), dpi=100)
        self.ax_in = self.fig.add_subplot(211)
        self.ax_out = self.fig.add_subplot(212)
        self.fig.subplots_adjust(hspace=0.38, left=0.11, right=0.96, top=0.92, bottom=0.11)

        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)

        scipy_frame = tk.Frame(self, bg="black", bd=2, relief="sunken")
        scipy_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 8))

        self.scipy_text = tk.Text(
            scipy_frame, height=5, bg="#0c0c0c", fg="#e6e6e6",
            font=("Consolas", 10, "bold"), bd=0, padx=10, pady=6
        )
        scipy_scroll = ttk.Scrollbar(scipy_frame, orient="vertical", command=self.scipy_text.yview)
        self.scipy_text.configure(yscrollcommand=scipy_scroll.set)
        self.scipy_text.pack(side="left", fill="both", expand=True)
        scipy_scroll.pack(side="right", fill="y")

    def _create_state_table(self, parent, state_prefix):
        container = tk.Frame(parent, bg="white")
        container.pack(fill="both", expand=True, padx=4, pady=4)

        cols = ["n", f"{state_prefix}(n)", "y(n)"]
        tree = ttk.Treeview(container, columns=cols, show="headings", height=7)
        tree.heading("n", text="n")
        st_header = f"{state_prefix}[0..{self.K - 1}](n)" if self.K > 0 else f"{state_prefix}(n)"
        tree.heading(f"{state_prefix}(n)", text=st_header)
        tree.heading("y(n)", text="y(n)")

        tree.column("n", width=48, anchor="center", stretch=False)
        tree.column(f"{state_prefix}(n)", width=210, anchor="w", stretch=True)
        tree.column("y(n)", width=110, anchor="e", stretch=False)

        vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        return tree

    def _run_scipy_once(self):
        b = np.array(self.data["b"], dtype=float)
        a = np.array(self.data["a"], dtype=float)
        x = np.array(self.data["x"], dtype=float)

        y_scipy = lfilter(b, a, x)
        self.y_scipy = y_scipy

        lines = ["===== SO SANH VOI SCIPY (TOAN BO CHUOI N MAU) ====="]
        tol = 1e-8
        passed = True

        df_hist = self.data["df2_history"]
        tf_hist = self.data["tf_history"]

        if df_hist:
            y_df2 = np.array([row["y"] for row in df_hist])
            err_df2 = np.max(np.abs(y_df2 - y_scipy))
            lines.append(f"DF-II vs SciPy:       {err_df2:.12e}")
            if err_df2 >= tol:
                passed = False

        if tf_hist:
            y_tf = np.array([row["y"] for row in tf_hist])
            err_tf = np.max(np.abs(y_tf - y_scipy))
            lines.append(f"Transposed vs SciPy:  {err_tf:.12e}")
            if err_tf >= tol:
                passed = False

        if df_hist and tf_hist:
            y_df2 = np.array([row["y"] for row in df_hist])
            y_tf = np.array([row["y"] for row in tf_hist])
            err_struct = np.max(np.abs(y_df2 - y_tf))
            lines.append(f"DF-II vs Transposed:  {err_struct:.12e}")
            if err_struct >= tol:
                passed = False

        status = "DAT" if passed else "CAN KIEM TRA"
        lines.append(f"Ket qua: {status}")

        self.scipy_text.configure(state="normal")
        self.scipy_text.delete("1.0", "end")
        self.scipy_text.insert("end", "\n".join(lines))
        self.scipy_text.configure(state="disabled")

    def _on_n_entered(self, event=None):
        raw = self.n_var.get().strip()
        try:
            val = int(raw)
        except ValueError:
            self.parent_app.log_msg("Invalid number syntax for sample n -> reset to 0.")
            val = 0

        if val >= self.N:
            self.parent_app.log_msg(f"Sample n={val} vượt quá giới hạn (N-1={self.N - 1}) -> tự động đặt về {self.N - 1}.")
            val = self.N - 1
        elif val < 0:
            self.parent_app.log_msg(f"Sample n={val} < 0 -> tự động đặt về 0.")
            val = 0

        self._update_display(val)

    def _go_first(self):
        self._update_display(0)

    def _go_prev(self):
        if self.current_n > 0:
            self._update_display(self.current_n - 1)

    def _go_next(self):
        if self.current_n < self.N - 1:
            self._update_display(self.current_n + 1)

    def _go_last(self):
        self._update_display(self.N - 1)

    def _update_display(self, target_n):
        self.current_n = target_n
        self.n_var.set(str(target_n))

        for item in self.df_tree.get_children():
            self.df_tree.delete(item)
        df_hist = self.data["df2_history"]
        if df_hist:
            for row in df_hist[: target_n + 1]:
                st_str = "[" + ", ".join(f"{v:.4g}" for v in row["states"]) + "]"
                self.df_tree.insert("", "end", values=(row["n"], st_str, f"{row['y']:.6f}"))
            children = self.df_tree.get_children()
            if children:
                self.df_tree.selection_set(children[-1])
                self.df_tree.see(children[-1])

        for item in self.tf_tree.get_children():
            self.tf_tree.delete(item)
        tf_hist = self.data["tf_history"]
        if tf_hist:
            for row in tf_hist[: target_n + 1]:
                st_str = "[" + ", ".join(f"{v:.4g}" for v in row["states"]) + "]"
                self.tf_tree.insert("", "end", values=(row["n"], st_str, f"{row['y']:.6f}"))
            children = self.tf_tree.get_children()
            if children:
                self.tf_tree.selection_set(children[-1])
                self.tf_tree.see(children[-1])

        n_slice = list(range(target_n + 1))
        x_slice = self.data["x"][: target_n + 1]

        self.ax_in.clear()
        self.ax_in.stem(n_slice, x_slice, basefmt="k-")
        self.ax_in.set_title(f"Input Signal $x(n)$  [0 .. {target_n}]", fontsize=11)
        self.ax_in.set_ylabel("$x(n)$", fontsize=11)
        self.ax_in.set_xlim(-0.5, max(self.N - 0.5, 1))
        self.ax_in.grid(True, linestyle="--", alpha=0.5)

        self.ax_out.clear()
        if df_hist:
            y_df_slice = [r["y"] for r in df_hist[: target_n + 1]]
            self.ax_out.plot(n_slice, y_df_slice, "o-", label="Direct Form II", linewidth=1.6)
        if tf_hist:
            y_tf_slice = [r["y"] for r in tf_hist[: target_n + 1]]
            self.ax_out.plot(n_slice, y_tf_slice, "s--", label="Transposed Form II", linewidth=1.6)
        self.ax_out.plot(
            n_slice, self.y_scipy[: target_n + 1], "^:", label="SciPy Reference", alpha=0.8
        )

        self.ax_out.set_title(f"Output Signal $y(n)$  [0 .. {target_n}]", fontsize=11)
        self.ax_out.set_xlabel("Sample $n$", fontsize=11)
        self.ax_out.set_ylabel("$y(n)$", fontsize=11)
        self.ax_out.set_xlim(-0.5, max(self.N - 0.5, 1))
        self.ax_out.legend(loc="best", fontsize=9)
        self.ax_out.grid(True, linestyle="--", alpha=0.5)

        self.canvas.draw()


class MainFilterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Digital Filter Sample-by-Sample API & Visualizer")
        self.geometry("1120x520")
        self.minsize(1020, 480)
        self.configure(bg="#eef1f5")
        try:
            self.iconbitmap(resource_path("app.ico"))
        except Exception:
            pass

        try:
            self.backend = DSPBackend("dsp_filter.dll")
        except Exception as e:
            messagebox.showerror("Lỗi tải DLL", str(e))
            self.destroy()
            return

        self.L = 2
        self.M = 2
        self.b_coeffs = [0.2, 0.3, 0.1]
        self.a_coeffs = [1.0, -0.4, 0.12]
        self.b_idx = 0
        self.a_idx = 0

        self.N = 10
        self.x_samples = [1.0] + [0.0] * 9
        self.x_idx = 0

        self._build_ui()
        self._refresh_transfer_function()
        self._update_signal_params_ui()
        self._regenerate_signal_preview()
        self.log_msg("System ready. Loaded dsp_filter.dll successfully.")

    def _build_ui(self):
        self.columnconfigure(0, weight=4, minsize=350)
        self.columnconfigure(1, weight=4, minsize=360)
        self.columnconfigure(2, weight=4, minsize=350)
        self.rowconfigure(0, weight=1)

        col1 = tk.Frame(self, bg="#eef1f5")
        col1.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        col1.rowconfigure(0, weight=3)
        col1.rowconfigure(1, weight=3)
        col1.rowconfigure(2, weight=4)
        col1.columnconfigure(0, weight=1)

        flt_box = tk.LabelFrame(
            col1, text=" FILTER ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        flt_box.grid(row=0, column=0, sticky="nsew", pady=(0, 4))

        tk.Label(flt_box, text="L:", font=("Times New Roman", 12, "bold italic"), bg="white").grid(
            row=0, column=0, padx=(10, 4), pady=10, sticky="e"
        )
        self.L_var = tk.StringVar(value=str(self.L))
        L_ent = tk.Entry(flt_box, textvariable=self.L_var, width=5, font=("Consolas", 11), justify="center")
        L_ent.grid(row=0, column=1, padx=4, pady=10)
        L_ent.bind("<Return>", self._on_L_changed)
        L_ent.bind("<FocusOut>", self._on_L_changed)

        tk.Label(flt_box, text="b", font=("Times New Roman", 12, "bold italic"), bg="white").grid(
            row=0, column=2, padx=(14, 2)
        )
        self.b_idx_var = tk.StringVar(value="0")
        b_idx_ent = tk.Entry(flt_box, textvariable=self.b_idx_var, width=4, font=("Consolas", 11), justify="center")
        b_idx_ent.grid(row=0, column=3)
        b_idx_ent.bind("<Return>", self._on_b_idx_changed)
        b_idx_ent.bind("<FocusOut>", self._on_b_idx_changed)

        btn_b_frame = tk.Frame(flt_box, bg="white")
        btn_b_frame.grid(row=0, column=4, padx=2)
        tk.Button(btn_b_frame, text="▲", font=("Arial", 7), width=2, command=lambda: self._step_b_idx(1)).pack()
        tk.Button(btn_b_frame, text="▼", font=("Arial", 7), width=2, command=lambda: self._step_b_idx(-1)).pack()

        tk.Label(flt_box, text=":", font=("Times New Roman", 12, "bold"), bg="white").grid(row=0, column=5)
        self.b_val_var = tk.StringVar(value=str(self.b_coeffs[0]))
        b_val_ent = tk.Entry(flt_box, textvariable=self.b_val_var, width=10, font=("Consolas", 11))
        b_val_ent.grid(row=0, column=6, padx=(4, 10))
        b_val_ent.bind("<Return>", self._on_b_val_changed)
        b_val_ent.bind("<FocusOut>", self._on_b_val_changed)

        tk.Label(flt_box, text="M:", font=("Times New Roman", 12, "bold italic"), bg="white").grid(
            row=1, column=0, padx=(10, 4), pady=8, sticky="e"
        )
        self.M_var = tk.StringVar(value=str(self.M))
        M_ent = tk.Entry(flt_box, textvariable=self.M_var, width=5, font=("Consolas", 11), justify="center")
        M_ent.grid(row=1, column=1, padx=4, pady=8)
        M_ent.bind("<Return>", self._on_M_changed)
        M_ent.bind("<FocusOut>", self._on_M_changed)

        tk.Label(flt_box, text="a", font=("Times New Roman", 12, "bold italic"), bg="white").grid(
            row=1, column=2, padx=(14, 2)
        )
        self.a_idx_var = tk.StringVar(value="0")
        a_idx_ent = tk.Entry(flt_box, textvariable=self.a_idx_var, width=4, font=("Consolas", 11), justify="center")
        a_idx_ent.grid(row=1, column=3)
        a_idx_ent.bind("<Return>", self._on_a_idx_changed)
        a_idx_ent.bind("<FocusOut>", self._on_a_idx_changed)

        btn_a_frame = tk.Frame(flt_box, bg="white")
        btn_a_frame.grid(row=1, column=4, padx=2)
        tk.Button(btn_a_frame, text="▲", font=("Arial", 7), width=2, command=lambda: self._step_a_idx(1)).pack()
        tk.Button(btn_a_frame, text="▼", font=("Arial", 7), width=2, command=lambda: self._step_a_idx(-1)).pack()

        tk.Label(flt_box, text=":", font=("Times New Roman", 12, "bold"), bg="white").grid(row=1, column=5)
        self.a_val_var = tk.StringVar(value=str(self.a_coeffs[0]))
        a_val_ent = tk.Entry(flt_box, textvariable=self.a_val_var, width=10, font=("Consolas", 11))
        a_val_ent.grid(row=1, column=6, padx=(4, 10))
        a_val_ent.bind("<Return>", self._on_a_val_changed)
        a_val_ent.bind("<FocusOut>", self._on_a_val_changed)

        preset_fr = tk.Frame(flt_box, bg="white")
        preset_fr.grid(row=2, column=0, columnspan=7, pady=(4, 6))
        tk.Button(
            preset_fr, text="Preset: Biquad (K=2)", font=("Times New Roman", 10),
            command=self._load_preset_biquad
        ).pack(side="left", padx=4)
        tk.Button(
            preset_fr, text="Preset: Higher Order (K=3)", font=("Times New Roman", 10),
            command=self._load_preset_higher
        ).pack(side="left", padx=4)

        mth_box = tk.LabelFrame(
            col1, text=" METHOD ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        mth_box.grid(row=1, column=0, sticky="nsew", pady=4)
        self.method_var = tk.StringVar(value="both")
        for text, val in [
            ("Df transform (Direct Form II)", "df"),
            ("Tf transform (Transposed Form II)", "tf"),
            ("Both (Run both structures)", "both"),
        ]:
            tk.Radiobutton(
                mth_box, text=text, variable=self.method_var, value=val,
                font=("Times New Roman", 11), bg="white", anchor="w"
            ).pack(fill="x", padx=16, pady=3)

        hz_box = tk.LabelFrame(
            col1, text=" Transfer Function H(z) ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        hz_box.grid(row=2, column=0, sticky="nsew", pady=(4, 0))

        self.hz_canvas = tk.Canvas(hz_box, height=78, bg="white", highlightthickness=0)
        hz_scroll = ttk.Scrollbar(hz_box, orient="horizontal", command=self.hz_canvas.xview)
        self.hz_canvas.configure(xscrollcommand=hz_scroll.set)
        self.hz_canvas.pack(fill="both", expand=True, padx=6, pady=(4, 0))
        hz_scroll.pack(fill="x", padx=6, pady=(0, 6))

        col2 = tk.Frame(self, bg="#eef1f5")
        col2.grid(row=0, column=1, sticky="nsew", padx=4, pady=8)
        col2.rowconfigure(0, weight=4)
        col2.rowconfigure(1, weight=1)
        col2.columnconfigure(0, weight=1)

        sig_box = tk.LabelFrame(
            col2, text=" INPUT SIGNAL ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        sig_box.grid(row=0, column=0, sticky="nsew", pady=(0, 4))
        sig_box.columnconfigure(0, weight=1)
        sig_box.columnconfigure(1, weight=1)

        radio_fr = tk.Frame(sig_box, bg="white")
        radio_fr.grid(row=0, column=0, sticky="nw", padx=10, pady=8)
        self.sig_type_var = tk.StringVar(value="pulse")
        for label, val in [
            ("Pulse", "pulse"),
            ("Step", "step"),
            ("Sine", "sine"),
            ("Noise", "noise"),
            ("Manual", "manual"),
        ]:
            tk.Radiobutton(
                radio_fr, text=label, variable=self.sig_type_var, value=val,
                font=("Times New Roman", 11), bg="white", anchor="w",
                command=self._on_sig_type_changed
            ).pack(fill="x", pady=3)

        param_fr = tk.Frame(sig_box, bg="white")
        param_fr.grid(row=0, column=1, sticky="ne", padx=10, pady=8)

        n_row = tk.Frame(param_fr, bg="white")
        n_row.pack(fill="x", pady=(0, 8))
        tk.Label(n_row, text="N:", font=("Times New Roman", 12, "bold italic"), bg="white").pack(side="left")
        self.N_var = tk.StringVar(value=str(self.N))
        N_ent = tk.Entry(n_row, textvariable=self.N_var, width=7, font=("Consolas", 11), justify="center")
        N_ent.pack(side="left", padx=6)
        N_ent.bind("<Return>", self._on_N_changed)
        N_ent.bind("<FocusOut>", self._on_N_changed)

        self.dyn_param_frame = tk.Frame(param_fr, bg="white")
        self.dyn_param_frame.pack(fill="x")

        self.amp_var = tk.StringVar(value="1.0")
        self.freq_var = tk.StringVar(value="50.0")
        self.fs_var = tk.StringVar(value="1000.0")

        man_fr = tk.Frame(sig_box, bg="#f8fafc", bd=1, relief="groove")
        man_fr.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 8))

        tk.Label(man_fr, text="x", font=("Times New Roman", 12, "bold italic"), bg="#f8fafc").pack(
            side="left", padx=(8, 2), pady=6
        )
        self.x_idx_var = tk.StringVar(value="0")
        x_idx_ent = tk.Entry(man_fr, textvariable=self.x_idx_var, width=4, font=("Consolas", 11), justify="center")
        x_idx_ent.pack(side="left", pady=6)
        x_idx_ent.bind("<Return>", self._on_x_idx_changed)
        x_idx_ent.bind("<FocusOut>", self._on_x_idx_changed)

        btn_x_fr = tk.Frame(man_fr, bg="#f8fafc")
        btn_x_fr.pack(side="left", padx=2, pady=4)
        tk.Button(btn_x_fr, text="▲", font=("Arial", 7), width=2, command=lambda: self._step_x_idx(1)).pack()
        tk.Button(btn_x_fr, text="▼", font=("Arial", 7), width=2, command=lambda: self._step_x_idx(-1)).pack()

        tk.Label(man_fr, text=":", font=("Times New Roman", 12, "bold"), bg="#f8fafc").pack(side="left")
        self.x_val_var = tk.StringVar(value="1.0")
        self.x_val_ent = tk.Entry(man_fr, textvariable=self.x_val_var, width=12, font=("Consolas", 11))
        self.x_val_ent.pack(side="left", padx=6, pady=6)
        self.x_val_ent.bind("<Return>", self._on_x_val_changed)
        self.x_val_ent.bind("<FocusOut>", self._on_x_val_changed)

        opt_box = tk.LabelFrame(
            col2, text=" OPTIONS ", font=("Times New Roman", 11, "bold"),
            bg="white", fg="#1a2530"
        )
        opt_box.grid(row=1, column=0, sticky="nsew", pady=(4, 0))
        self.debug_var = tk.BooleanVar(value=True)
        self.csv_var = tk.BooleanVar(value=False)

        tk.Checkbutton(
            opt_box, text="Enable debug (in chi tiết từng nhịp vào Logs)",
            variable=self.debug_var, font=("Times New Roman", 11), bg="white", anchor="w"
        ).pack(fill="x", padx=12, pady=(4, 2))
        tk.Checkbutton(
            opt_box, text="Export CSV (coefficients.csv, df2_output.csv, tf_output.csv)",
            variable=self.csv_var, font=("Times New Roman", 11), bg="white", anchor="w"
        ).pack(fill="x", padx=12, pady=(2, 6))

        col3 = tk.Frame(self, bg="#eef1f5")
        col3.grid(row=0, column=2, sticky="nsew", padx=(4, 8), pady=8)
        col3.rowconfigure(0, weight=4)
        col3.rowconfigure(1, weight=4)
        col3.rowconfigure(2, weight=0)
        col3.columnconfigure(0, weight=1)

        in_tbl_box = tk.LabelFrame(
            col3, text=" INPUT ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        in_tbl_box.grid(row=0, column=0, sticky="nsew", pady=(0, 4))

        self.in_tree = ttk.Treeview(in_tbl_box, columns=("n", "x"), show="headings", height=6)
        self.in_tree.heading("n", text="n")
        self.in_tree.heading("x", text="x[n]")
        self.in_tree.column("n", width=65, anchor="center", stretch=False)
        self.in_tree.column("x", width=220, anchor="e", stretch=True)

        in_vsb = ttk.Scrollbar(in_tbl_box, orient="vertical", command=self.in_tree.yview)
        self.in_tree.configure(yscrollcommand=in_vsb.set)
        self.in_tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        in_vsb.pack(side="right", fill="y", padx=(0, 6), pady=6)

        log_box = tk.LabelFrame(
            col3, text=" LOGS ", font=("Times New Roman", 12, "bold"),
            bg="white", fg="#1a2530"
        )
        log_box.grid(row=1, column=0, sticky="nsew", pady=4)

        self.log_text = tk.Text(
            log_box, height=7, width=38, bg="#fcfcfc", fg="#111",
            font=("Consolas", 10), wrap="none", state="disabled"
        )
        log_vsb = ttk.Scrollbar(log_box, orient="vertical", command=self.log_text.yview)
        log_hsb = ttk.Scrollbar(log_box, orient="horizontal", command=self.log_text.xview)
        self.log_text.configure(yscrollcommand=log_vsb.set, xscrollcommand=log_hsb.set)

        self.log_text.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(4, 0))
        log_vsb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(4, 0))
        log_hsb.grid(row=1, column=0, sticky="ew", padx=(6, 0), pady=(0, 4))
        log_box.rowconfigure(0, weight=1)
        log_box.columnconfigure(0, weight=1)

        gen_btn = tk.Button(
            col3, text="GENERATE", font=("Times New Roman", 15, "bold"),
            bg="#1f6feb", fg="white", activebackground="#1158c7", activeforeground="white",
            cursor="hand2", height=2, command=self._on_generate
        )
        gen_btn.grid(row=2, column=0, sticky="ew", pady=(6, 0))

    def log_msg(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _parse_non_neg_int(self, raw_str, name="n"):
        try:
            val = int(raw_str.strip())
        except ValueError:
            self.log_msg(f"[Error] {name}: invalid number syntax -> set to 0")
            return 0
        if val < 0:
            self.log_msg(f"[Error] {name} must be >= 0 -> set to 0")
            return 0
        return val

    def _parse_float(self, raw_str, name="value"):
        try:
            val = float(raw_str.strip())
            if math.isnan(val) or math.isinf(val):
                raise ValueError
            return val
        except ValueError:
            self.log_msg(f"[Error] {name}: invalid number syntax -> set to 0")
            return 0.0

    def _on_L_changed(self, event=None):
        val = self._parse_non_neg_int(self.L_var.get(), "L")
        self.L = val
        self.L_var.set(str(val))
        if len(self.b_coeffs) <= val:
            self.b_coeffs.extend([0.0] * (val + 1 - len(self.b_coeffs)))
        else:
            self.b_coeffs = self.b_coeffs[: val + 1]
        if self.b_idx > val:
            self.b_idx = val
            self.b_idx_var.set(str(val))
        self.b_val_var.set(str(self.b_coeffs[self.b_idx]))
        self._refresh_transfer_function()

    def _on_M_changed(self, event=None):
        val = self._parse_non_neg_int(self.M_var.get(), "M")
        self.M = val
        self.M_var.set(str(val))
        if len(self.a_coeffs) <= val:
            self.a_coeffs.extend([0.0] * (val + 1 - len(self.a_coeffs)))
        else:
            self.a_coeffs = self.a_coeffs[: val + 1]
        if self.a_idx > val:
            self.a_idx = val
            self.a_idx_var.set(str(val))
        self.a_val_var.set(str(self.a_coeffs[self.a_idx]))
        self._refresh_transfer_function()

    def _on_b_idx_changed(self, event=None):
        idx = self._parse_non_neg_int(self.b_idx_var.get(), "b index")
        if idx > self.L:
            self.log_msg(f"[Warning] b index ({idx}) > L ({self.L}) -> clamped to {self.L}")
            idx = self.L
        self.b_idx = idx
        self.b_idx_var.set(str(idx))
        self.b_val_var.set(str(self.b_coeffs[idx]))

    def _step_b_idx(self, delta):
        new_idx = max(0, min(self.L, self.b_idx + delta))
        self.b_idx = new_idx
        self.b_idx_var.set(str(new_idx))
        self.b_val_var.set(str(self.b_coeffs[new_idx]))

    def _on_b_val_changed(self, event=None):
        val = self._parse_float(self.b_val_var.get(), f"b[{self.b_idx}]")
        self.b_coeffs[self.b_idx] = val
        self.b_val_var.set(str(val))
        self._refresh_transfer_function()

    def _on_a_idx_changed(self, event=None):
        idx = self._parse_non_neg_int(self.a_idx_var.get(), "a index")
        if idx > self.M:
            self.log_msg(f"[Warning] a index ({idx}) > M ({self.M}) -> clamped to {self.M}")
            idx = self.M
        self.a_idx = idx
        self.a_idx_var.set(str(idx))
        self.a_val_var.set(str(self.a_coeffs[idx]))

    def _step_a_idx(self, delta):
        new_idx = max(0, min(self.M, self.a_idx + delta))
        self.a_idx = new_idx
        self.a_idx_var.set(str(new_idx))
        self.a_val_var.set(str(self.a_coeffs[new_idx]))

    def _on_a_val_changed(self, event=None):
        val = self._parse_float(self.a_val_var.get(), f"a[{self.a_idx}]")
        if self.a_idx == 0 and abs(val) < 1e-15:
            self.log_msg("[Error] a[0] cannot be 0 (division by zero) -> reset to 1.0")
            val = 1.0
        self.a_coeffs[self.a_idx] = val
        self.a_val_var.set(str(val))
        self._refresh_transfer_function()

    def _load_preset_biquad(self):
        self.L, self.M = 2, 2
        self.b_coeffs = [0.2, 0.3, 0.1]
        self.a_coeffs = [1.0, -0.4, 0.12]
        self._sync_filter_fields("Loaded Biquad preset (L=2, M=2).")

    def _load_preset_higher(self):
        self.L, self.M = 3, 3
        self.b_coeffs = [0.1, 0.2, 0.3, 0.1]
        self.a_coeffs = [1.0, -0.5, 0.2, -0.05]
        self._sync_filter_fields("Loaded Higher Order preset (L=3, M=3).")

    def _sync_filter_fields(self, msg):
        self.L_var.set(str(self.L))
        self.M_var.set(str(self.M))
        self.b_idx = 0
        self.a_idx = 0
        self.b_idx_var.set("0")
        self.a_idx_var.set("0")
        self.b_val_var.set(str(self.b_coeffs[0]))
        self.a_val_var.set(str(self.a_coeffs[0]))
        self._refresh_transfer_function()
        self.log_msg(msg)

    def _refresh_transfer_function(self):
        def fmt_poly(coeffs):
            terms = []
            for k, c in enumerate(coeffs):
                sign = "+" if c >= 0 else "-"
                mag = f"{abs(c):g}"
                if k == 0:
                    terms.append(f"{c:g}")
                elif k == 1:
                    terms.append(f" {sign} {mag}z⁻¹")
                else:
                    terms.append(f" {sign} {mag}z⁻{k}")
            return "".join(terms) if terms else "0"

        num_str = fmt_poly(self.b_coeffs)
        den_str = fmt_poly(self.a_coeffs)

        self.hz_canvas.delete("all")
        font_math = ("Times New Roman", 12, "italic")
        self.hz_canvas.create_text(12, 38, text="H(z) =", anchor="w", font=("Times New Roman", 13, "bold italic"))

        t_num = self.hz_canvas.create_text(74, 22, text=num_str, anchor="w", font=font_math)
        t_den = self.hz_canvas.create_text(74, 54, text=den_str, anchor="w", font=font_math)

        b1 = self.hz_canvas.bbox(t_num)
        b2 = self.hz_canvas.bbox(t_den)
        max_x = max(b1[2] if b1 else 160, b2[2] if b2 else 160) + 12
        self.hz_canvas.create_line(70, 38, max_x, 38, width=1.4, fill="black")
        self.hz_canvas.configure(scrollregion=(0, 0, max_x + 20, 76))

    def _update_signal_params_ui(self):
        for w in self.dyn_param_frame.winfo_children():
            w.destroy()

        stype = self.sig_type_var.get()
        if stype == "sine":
            for lbl_txt, var in [("A:", self.amp_var), ("f (Hz):", self.freq_var), ("fs (Hz):", self.fs_var)]:
                row = tk.Frame(self.dyn_param_frame, bg="white")
                row.pack(fill="x", pady=2)
                tk.Label(row, text=lbl_txt, width=7, anchor="e", font=("Times New Roman", 11, "italic"), bg="white").pack(side="left")
                ent = tk.Entry(row, textvariable=var, width=8, font=("Consolas", 10))
                ent.pack(side="left", padx=4)
                ent.bind("<Return>", lambda e: self._regenerate_signal_preview())
                ent.bind("<FocusOut>", lambda e: self._regenerate_signal_preview())
        elif stype == "noise":
            row = tk.Frame(self.dyn_param_frame, bg="white")
            row.pack(fill="x", pady=2)
            tk.Label(row, text="A:", width=7, anchor="e", font=("Times New Roman", 11, "italic"), bg="white").pack(side="left")
            ent = tk.Entry(row, textvariable=self.amp_var, width=8, font=("Consolas", 10))
            ent.pack(side="left", padx=4)
            ent.bind("<Return>", lambda e: self._regenerate_signal_preview())
            ent.bind("<FocusOut>", lambda e: self._regenerate_signal_preview())
        else:
            tk.Label(
                self.dyn_param_frame, text="(Không cần tham số phụ)",
                font=("Times New Roman", 10, "italic"), fg="#777", bg="white"
            ).pack(pady=8)

    def _on_sig_type_changed(self):
        self._update_signal_params_ui()
        self._regenerate_signal_preview()

    def _on_N_changed(self, event=None):
        try:
            val = int(self.N_var.get().strip())
        except ValueError:
            self.log_msg("[Error] N: invalid number syntax -> set to 1")
            val = 1
        if val <= 0:
            self.log_msg("[Error] N must be > 0 -> set to 1")
            val = 1
        self.N = val
        self.N_var.set(str(val))
        if self.x_idx >= val:
            self.x_idx = val - 1
            self.x_idx_var.set(str(self.x_idx))
        self._regenerate_signal_preview()

    def _regenerate_signal_preview(self):
        stype = self.sig_type_var.get()
        N = self.N

        if stype == "pulse":
            self.x_samples = [1.0 if n == 0 else 0.0 for n in range(N)]
        elif stype == "step":
            self.x_samples = [1.0 for _ in range(N)]
        elif stype == "sine":
            A = self._parse_float(self.amp_var.get(), "Amplitude A")
            f = self._parse_float(self.freq_var.get(), "Frequency f")
            fs = self._parse_float(self.fs_var.get(), "Sampling rate fs")
            if fs <= 0 or f < 0 or f > fs / 2.0:
                self.log_msg("[Error] Tan so khong hop le (yeu cau 0 <= f <= fs/2, fs > 0)!")
                self.x_samples = [0.0 for _ in range(N)]
            else:
                self.x_samples = [A * math.sin(2.0 * math.pi * f * n / fs) for n in range(N)]
        elif stype == "noise":
            A = self._parse_float(self.amp_var.get(), "Noise Amplitude A")
            if A < 0:
                self.log_msg("[Error] Bien do nhieu A phai >= 0 -> set to 0")
                A = 0.0
            self.x_samples = [A * random.uniform(-1.0, 1.0) for _ in range(N)]
        elif stype == "manual":
            if len(self.x_samples) < N:
                self.x_samples.extend([0.0] * (N - len(self.x_samples)))
            else:
                self.x_samples = self.x_samples[:N]

        self.x_val_var.set(f"{self.x_samples[self.x_idx]:g}")
        self._refresh_input_table()

    def _on_x_idx_changed(self, event=None):
        idx = self._parse_non_neg_int(self.x_idx_var.get(), "x index")
        if idx >= self.N:
            self.log_msg(f"[Warning] x index ({idx}) >= N ({self.N}) -> clamped to {self.N - 1}")
            idx = self.N - 1
        self.x_idx = idx
        self.x_idx_var.set(str(idx))
        self.x_val_var.set(f"{self.x_samples[idx]:g}")

    def _step_x_idx(self, delta):
        new_idx = max(0, min(self.N - 1, self.x_idx + delta))
        self.x_idx = new_idx
        self.x_idx_var.set(str(new_idx))
        self.x_val_var.set(f"{self.x_samples[new_idx]:g}")

    def _on_x_val_changed(self, event=None):
        val = self._parse_float(self.x_val_var.get(), f"x[{self.x_idx}]")
        self.x_samples[self.x_idx] = val
        self.x_val_var.set(f"{val:g}")
        self.sig_type_var.set("manual")
        self._update_signal_params_ui()
        self._refresh_input_table()

    def _refresh_input_table(self):
        for item in self.in_tree.get_children():
            self.in_tree.delete(item)
        for n, val in enumerate(self.x_samples):
            self.in_tree.insert("", "end", values=(n, f"{val:.6f}"))

    def _export_csv_files(self, K, df2_hist, tf_hist):
        with open("coefficients.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["k", "b", "a"])
            for i in range(K + 1):
                b_str = f"{self.b_coeffs[i]:.10g}" if i <= self.L else ""
                a_str = f"{self.a_coeffs[i]:.10g}" if i <= self.M else ""
                writer.writerow([i, b_str, a_str])
        self.log_msg("Da luu he so: coefficients.csv")

        if df2_hist:
            with open("df2_output.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["n", "x", "y"] + [f"w{i}" for i in range(K)])
                for r in df2_hist:
                    writer.writerow([r["n"], f"{r['x']:.10g}", f"{r['y']:.10g}"] + [f"{v:.10g}" for v in r["states"]])
            self.log_msg("Da xuat du lieu: df2_output.csv")

        if tf_hist:
            with open("tf_output.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["n", "x", "y"] + [f"s{i}" for i in range(K)])
                for r in tf_hist:
                    writer.writerow([r["n"], f"{r['x']:.10g}", f"{r['y']:.10g}"] + [f"{v:.10g}" for v in r["states"]])
            self.log_msg("Da xuat du lieu: tf_output.csv")

    def _on_generate(self):
        self._on_L_changed()
        self._on_M_changed()
        self._on_N_changed()

        if abs(self.a_coeffs[0]) < 1e-15:
            self.log_msg("[Error] Khoi tao bo loc that bai: a[0] = 0!")
            return

        method = self.method_var.get()
        try:
            K, df2_hist, tf_hist = self.backend.run_simulation(
                self.L, self.M, self.b_coeffs, self.a_coeffs, self.x_samples, method
            )
        except Exception as e:
            self.log_msg(f"[Error] {e}")
            return

        self.log_msg(f"===== THONG TIN BO LOC: L={self.L}, M={self.M}, K={K} =====")

        if self.debug_var.get():
            if df2_hist:
                self.log_msg("===== DIRECT FORM II (DEBUG) =====")
                for r in df2_hist:
                    st = "  ".join(f"w[{i}]={v:.4f}" for i, v in enumerate(r["states"]))
                    self.log_msg(f"n={r['n']} | x={r['x']:.4f} | y={r['y']:.4f} | {st}")
            if tf_hist:
                self.log_msg("===== TRANSPOSED FORM II (DEBUG) =====")
                for r in tf_hist:
                    st = "  ".join(f"s[{i}]={v:.4f}" for i, v in enumerate(r["states"]))
                    self.log_msg(f"n={r['n']} | x={r['x']:.4f} | y={r['y']:.4f} | {st}")
        else:
            if df2_hist:
                ys = ", ".join(f"{r['y']:.4f}" for r in df2_hist)
                self.log_msg(f"DF-II y(n) = [{ys}]")
            if tf_hist:
                ys = ", ".join(f"{r['y']:.4f}" for r in tf_hist)
                self.log_msg(f"TF-II y(n) = [{ys}]")

        if self.csv_var.get():
            self._export_csv_files(K, df2_hist, tf_hist)

        data_pack = {
            "L": self.L,
            "M": self.M,
            "K": K,
            "b": list(self.b_coeffs),
            "a": list(self.a_coeffs),
            "x": list(self.x_samples),
            "method": method,
            "df2_history": df2_hist,
            "tf_history": tf_hist,
        }
        res_win = ResultsWindow(self, data_pack)
        res_win.lift()
        res_win.focus_force()


if __name__ == "__main__":
    app = MainFilterApp()
    app.lift()
    app.mainloop()