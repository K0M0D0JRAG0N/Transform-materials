
import csv
import numpy as np
from scipy.signal import lfilter

# Doc file CSV
def read_csv(filename):
    with open(filename, "r") as file:
        return list(csv.DictReader(file))


# Doc he so bo loc
def read_coefficients(filename):
    rows = read_csv(filename)

    b = [float(row["b"]) for row in rows]
    a = [float(row["a"]) for row in rows]

    return np.array(b), np.array(a)


# Doc tin hieu vao va dau ra
def read_output(filename):
    rows = read_csv(filename)

    x = np.array([float(row["x"]) for row in rows])
    y = np.array([float(row["y"]) for row in rows])

    return x, y


# Danh sach bo loc va tin hieu can kiem thu
filters = [
    ("Biquad", "biquad"),
    ("Higher_Order", "higher_order")
]

signals = ["impulse", "step", "sine", "noise"]

print("===== SO SANH VOI SCIPY =====")

for folder, prefix in filters:
    for signal in signals:

        # Tao ten file
        base = f"{prefix}_{signal}"

        coeff_file = f"Results/{folder}/{base}_coefficients.csv"
        df2_file = f"Results/{folder}/{base}_df2.csv"
        tf_file = f"Results/{folder}/{base}_tf.csv"

        # Doc he so
        b, a = read_coefficients(coeff_file)

        # Doc ket qua C
        x_df2, y_df2 = read_output(df2_file)
        x_tf, y_tf = read_output(tf_file)

        # Kiem tra hai file co cung tin hieu dau vao
        if not np.allclose(x_df2, x_tf, atol=1e-12):
            print(f"{base}: INPUT KHONG KHOP")
            continue

        # Tinh dau ra tham chieu bang SciPy
        y_scipy = lfilter(b, a, x_df2)

        # Tinh sai so
        error_df2 = np.max(np.abs(y_df2 - y_scipy))
        error_tf = np.max(np.abs(y_tf - y_scipy))
        error_structures = np.max(np.abs(y_df2 - y_tf))

        # In ket qua
        print(f"\n{base}")
        print(f"DF-II vs SciPy:       {error_df2:.12e}")
        print(f"Transposed vs SciPy:  {error_tf:.12e}")
        print(f"DF-II vs Transposed:  {error_structures:.12e}")

        # Danh gia
        tolerance = 1e-8

        if (error_df2 < tolerance and
            error_tf < tolerance and
            error_structures < tolerance):
            print("Ket qua: DAT")
        else:
            print("Ket qua: CAN KIEM TRA")
