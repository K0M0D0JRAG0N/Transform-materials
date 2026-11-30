
import csv
import os
import matplotlib.pyplot as plt
from scipy.signal import lfilter

# Thu muc chua du lieu
RESULTS_DIR = "Results"
PLOT_DIR = os.path.join(RESULTS_DIR, "Plots")

os.makedirs(PLOT_DIR, exist_ok=True)

# Cac bo loc va tin hieu can ve
test_cases = [
    ("Biquad", "biquad", "impulse"),
    ("Biquad", "biquad", "step"),
    ("Biquad", "biquad", "sine"),
    ("Biquad", "biquad", "noise"),

    ("Higher_Order", "higher_order", "impulse"),
    ("Higher_Order", "higher_order", "step"),
    ("Higher_Order", "higher_order", "sine"),
    ("Higher_Order", "higher_order", "noise")
]


# Doc file CSV
def read_csv(filename):
    data = []

    with open(filename, "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            data.append(row)

    return data


# Ve tung truong hop kiem thu
for folder, prefix, signal in test_cases:

    # Tao ten file
    base_name = prefix + "_" + signal

    folder_path = os.path.join(RESULTS_DIR, folder)

    coefficient_file = os.path.join(
        folder_path, base_name + "_coefficients.csv"
    )

    df2_file = os.path.join(
        folder_path, base_name + "_df2.csv"
    )

    tf_file = os.path.join(
        folder_path, base_name + "_tf.csv"
    )

    # Doc du lieu
    coefficients = read_csv(coefficient_file)
    df2_data = read_csv(df2_file)
    tf_data = read_csv(tf_file)

    # Lay he so bo loc
    b = []
    a = []

    for row in coefficients:
        if row["b"] != "":
            b.append(float(row["b"]))

        if row["a"] != "":
            a.append(float(row["a"]))

    # Lay tin hieu dau vao va dau ra
    n = [int(row["n"]) for row in df2_data]

    x = [float(row["x"]) for row in df2_data]

    y_df2 = [float(row["y"]) for row in df2_data]

    y_tf = [float(row["y"]) for row in tf_data]

    # Tinh dau ra tham chieu SciPy
    y_scipy = lfilter(b, a, x)

    # Tao hinh gom 2 do thi
    fig, ax = plt.subplots(2, 1, figsize=(10, 7))

    # Do thi tin hieu dau vao
    ax[0].stem(n, x)
    ax[0].set_title("Input Signal")
    ax[0].set_xlabel("Sample n")
    ax[0].set_ylabel("x(n)")
    ax[0].grid(True)

    # Do thi so sanh dau ra
    ax[1].plot(n, y_df2, "o-", label="Direct Form II")
    ax[1].plot(n, y_tf, "s--", label="Transposed Form II")
    ax[1].plot(n, y_scipy, "^:", label="SciPy")

    ax[1].set_title("Output Comparison")
    ax[1].set_xlabel("Sample n")
    ax[1].set_ylabel("y(n)")
    ax[1].legend()
    ax[1].grid(True)

    # Tieu de chung
    fig.suptitle(
        prefix.upper() + " - " + signal.upper(),
        fontsize=14
    )

    plt.tight_layout()

    # Luu hinh
    output_file = os.path.join(
        PLOT_DIR, base_name + ".png"
    )

    plt.savefig(output_file, dpi=300)

    plt.close()

    print("Da luu:", output_file)


print("\nDa hoan thanh ve 8 do thi!")
