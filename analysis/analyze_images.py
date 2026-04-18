# John Andres | 1859353
# AUMAT 395
#
# Script to analyze cipher image quality
# Calculates entropy, chi-squared, correlation, MSE, and PSNR.
#
# I dont fully understand MSE & PSNR, but it was talked about in a few of the papers
# and felt necessary.
#
# CREDIT:
# Thank you Dr. Ha Tran for the directed study and guidance in this class.
# Additional credit goes to Rosanna Heise for knowledge of low-level primitive types such as uint8.
# I also used Anthropic's Claude Sonnet 4.6 for consultation and clarification on many subjects of this code.
#
# Libraries: NumPy, Matplotlib, Pillow, SciPy, scikit-image
#
# Reference: Shannon entropy — https://en.wikipedia.org/wiki/Entropy
# Reference: Chi-squared test — https://en.wikipedia.org/wiki/Chi-squared_test
# Reference: Pearson correlation — https://en.wikipedia.org/wiki/Pearson_correlation_coefficient
# Reference: MSE and PSNR — https://en.wikipedia.org/wiki/Peak_signal-to-noise_ratio
# Reference: scikit-image metrics docs — https://scikit-image.org/docs/stable/api/skimage.metrics.html
# Reference: SciPy stats docs — https://docs.scipy.org/doc/scipy/reference/stats.html

import sys
import argparse
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from scipy.stats import chisquare, pearsonr
from skimage.measure import shannon_entropy as skimage_entropy
from skimage.metrics import (
    mean_squared_error as skimage_mse,
    peak_signal_noise_ratio as skimage_psnr,
)


def load_image_as_grayscale_matrix(file_path):
    image_object = Image.open(file_path).convert("L")
    return np.array(image_object, dtype=np.float32)


def load_image_as_red_green_blue_matrix(file_path):
    image_object = Image.open(file_path).convert("RGB")
    return np.array(image_object, dtype=np.uint8)


def calculate_adjacent_pixel_correlation_coefficient(
    grayscale_image_array, direction="horizontal", maximum_sample_size=5000
):
    float_array = grayscale_image_array.astype(np.float32)

    if direction == "horizontal":
        current_pixel_values = float_array[:, :-1].flatten()
        neighbor_pixel_values = float_array[:, 1:].flatten()
    elif direction == "vertical":
        current_pixel_values = float_array[:-1, :].flatten()
        neighbor_pixel_values = float_array[1:, :].flatten()
    else:
        current_pixel_values = float_array[:-1, :-1].flatten()
        neighbor_pixel_values = float_array[1:, 1:].flatten()

    if len(current_pixel_values) > maximum_sample_size:
        random_indices = np.random.choice(
            len(current_pixel_values), maximum_sample_size, replace=False
        )
        current_pixel_values = current_pixel_values[random_indices]
        neighbor_pixel_values = neighbor_pixel_values[random_indices]

    correlation_coefficient, _ = pearsonr(current_pixel_values, neighbor_pixel_values)
    return float(correlation_coefficient)


def compute_all_image_metrics(grayscale_image_array, original_grayscale_image=None):
    # Chi-squared: compare observed byte frequencies against a perfectly uniform distribution
    observed_byte_counts, _ = np.histogram(
        grayscale_image_array.flatten(), bins=256, range=(0, 256)
    )
    chi_squared_statistic, _ = chisquare(observed_byte_counts)

    mse_value = (
        float(skimage_mse(original_grayscale_image, grayscale_image_array))
        if original_grayscale_image is not None
        else None
    )
    psnr_value = (
        float(
            skimage_psnr(
                original_grayscale_image, grayscale_image_array, data_range=255
            )
        )
        if original_grayscale_image is not None
        else None
    )

    return {
        "entropy": float(
            skimage_entropy(grayscale_image_array.astype(np.uint8), base=2)
        ),
        "chi": float(chi_squared_statistic),
        "corr_h": calculate_adjacent_pixel_correlation_coefficient(
            grayscale_image_array, "horizontal"
        ),
        "corr_v": calculate_adjacent_pixel_correlation_coefficient(
            grayscale_image_array, "vertical"
        ),
        "mse": mse_value,
        "psnr": psnr_value,
    }


def draw_red_green_blue_histogram(axis_object, rgb_image_array, plot_title):
    axis_object.hist(
        rgb_image_array[:, :, 0].flatten(),
        bins=256,
        range=(0, 255),
        color="red",
        alpha=0.5,
        label="R",
    )
    axis_object.hist(
        rgb_image_array[:, :, 1].flatten(),
        bins=256,
        range=(0, 255),
        color="green",
        alpha=0.5,
        label="G",
    )
    axis_object.hist(
        rgb_image_array[:, :, 2].flatten(),
        bins=256,
        range=(0, 255),
        color="blue",
        alpha=0.5,
        label="B",
    )
    axis_object.set_title(f"Histogram - {plot_title}")
    axis_object.set_xlabel("Pixel value")
    axis_object.set_ylabel("Count")
    axis_object.legend(fontsize=7)


def draw_adjacent_pixel_scatter_plot(
    axis_object, grayscale_image_array, plot_title, plot_color, direction="horizontal"
):
    float_array = grayscale_image_array.astype(np.float32)

    if direction == "horizontal":
        current_pixel_values = float_array[:, :-1].flatten()
        neighbor_pixel_values = float_array[:, 1:].flatten()
    else:
        current_pixel_values = float_array[:-1, :].flatten()
        neighbor_pixel_values = float_array[1:, :].flatten()

    random_indices = np.random.choice(
        len(current_pixel_values), min(2000, len(current_pixel_values)), replace=False
    )
    correlation_coefficient, _ = pearsonr(
        current_pixel_values[:5000], neighbor_pixel_values[:5000]
    )

    axis_object.scatter(
        current_pixel_values[random_indices],
        neighbor_pixel_values[random_indices],
        s=1,
        alpha=0.3,
        color=plot_color,
    )
    axis_object.set_title(
        f"Correlation - {plot_title}\nr = {correlation_coefficient:.4f}"
    )
    axis_object.set_xlabel("Pixel i")
    axis_object.set_ylabel("Pixel i+1")


def draw_entropy_bar_chart(axis_object, bar_labels, entropy_values, bar_colors):
    bars = axis_object.bar(bar_labels, entropy_values, color=bar_colors, width=0.45)
    axis_object.axhline(
        8.0, color="gray", linestyle="--", linewidth=1, label="Ideal (8.0)"
    )
    axis_object.set_title("Shannon Entropy")
    axis_object.set_ylabel("bits / pixel")
    axis_object.set_ylim(0, 8.8)
    axis_object.legend(fontsize=7)
    for bar, val in zip(bars, entropy_values):
        axis_object.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.05,
            f"{val:.3f}",
            ha="center",
            va="bottom",
            fontsize=8,
        )


def draw_chi_squared_bar_chart(axis_object, bar_labels, chi_squared_values, bar_colors):
    axis_object.bar(bar_labels, chi_squared_values, color=bar_colors, width=0.45)
    axis_object.set_title("Chi-Squared (lower = more uniform)")
    axis_object.set_ylabel("chi^2")


def draw_metrics_summary_table(axis_object, column_headers, table_data_rows):
    axis_object.axis("off")
    table = axis_object.table(
        cellText=table_data_rows,
        colLabels=column_headers,
        cellLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    axis_object.set_title("Metrics Summary")


def fmt(value, decimal_places=4):
    return f"{value:.{decimal_places}f}" if value is not None else "N/A"


def analyze_single_image(
    original_image_path, encrypted_image_path, encrypted_label="RC4 Drop-256"
):
    original_rgb_image = load_image_as_red_green_blue_matrix(original_image_path)
    encrypted_rgb_image = load_image_as_red_green_blue_matrix(encrypted_image_path)
    original_grayscale_image = original_rgb_image.mean(axis=2).astype(np.float32)
    encrypted_grayscale_image = encrypted_rgb_image.mean(axis=2).astype(np.float32)

    original_metrics = compute_all_image_metrics(original_grayscale_image)
    encrypted_metrics = compute_all_image_metrics(
        encrypted_grayscale_image, original_grayscale_image=original_grayscale_image
    )

    figure, axes = plt.subplots(3, 3, figsize=(14, 9))
    figure.suptitle(
        f"Cipher Analysis - {encrypted_label}", fontsize=13, fontweight="bold"
    )
    figure.subplots_adjust(hspace=0.5, wspace=0.4)

    axes[0][0].imshow(original_rgb_image)
    axes[0][0].set_title("Original")
    axes[0][0].axis("off")
    axes[0][1].imshow(encrypted_rgb_image)
    axes[0][1].set_title(encrypted_label)
    axes[0][1].axis("off")
    draw_metrics_summary_table(
        axes[0][2],
        ["Metric", "Value"],
        [
            ["Entropy", fmt(encrypted_metrics["entropy"])],
            ["Chi-squared", fmt(encrypted_metrics["chi"], 0)],
            ["Corr (H)", fmt(encrypted_metrics["corr_h"])],
            ["Corr (V)", fmt(encrypted_metrics["corr_v"])],
            ["MSE", fmt(encrypted_metrics["mse"], 1)],  # MSE: Average pixel difference
            [
                "PSNR",
                fmt(encrypted_metrics["psnr"], 2),
            ],  # PSNR: Signal-to-noise ratio in dB
        ],
    )

    draw_red_green_blue_histogram(axes[1][0], original_rgb_image, "Original")
    draw_red_green_blue_histogram(axes[1][1], encrypted_rgb_image, encrypted_label)
    draw_entropy_bar_chart(
        axes[1][2],
        ["Original", encrypted_label],
        [original_metrics["entropy"], encrypted_metrics["entropy"]],
        ["blue", "red"],
    )

    draw_adjacent_pixel_scatter_plot(
        axes[2][0], original_grayscale_image, "Original", "blue"
    )
    draw_adjacent_pixel_scatter_plot(
        axes[2][1], encrypted_grayscale_image, encrypted_label, "red"
    )
    draw_chi_squared_bar_chart(
        axes[2][2],
        ["Original", encrypted_label],
        [original_metrics["chi"], encrypted_metrics["chi"]],
        ["blue", "red"],
    )

    plt.savefig("single_analysis_output.png", dpi=300, bbox_inches="tight")
    print("Saved single_analysis_output.png")


def analyze_two_encrypted_images(
    original_image_path,
    encrypted_image_one_path,
    encrypted_image_two_path,
    label_one="RC4 Drop-256",
    label_two="AES-128-CTR",
):
    original_rgb_image = load_image_as_red_green_blue_matrix(original_image_path)
    encrypted_one_rgb = load_image_as_red_green_blue_matrix(encrypted_image_one_path)
    encrypted_two_rgb = load_image_as_red_green_blue_matrix(encrypted_image_two_path)
    original_gray = original_rgb_image.mean(axis=2).astype(np.float32)
    encrypted_one_gray = encrypted_one_rgb.mean(axis=2).astype(np.float32)
    encrypted_two_gray = encrypted_two_rgb.mean(axis=2).astype(np.float32)

    original_metrics = compute_all_image_metrics(original_gray)
    encrypted_one_metrics = compute_all_image_metrics(
        encrypted_one_gray, original_grayscale_image=original_gray
    )
    encrypted_two_metrics = compute_all_image_metrics(
        encrypted_two_gray, original_grayscale_image=original_gray
    )

    figure, axes = plt.subplots(3, 4, figsize=(16, 10))
    figure.suptitle(
        f"Cipher Comparison: {label_one} vs {label_two}", fontsize=13, fontweight="bold"
    )
    figure.subplots_adjust(hspace=0.5, wspace=0.4)

    axes[0][0].imshow(original_rgb_image)
    axes[0][0].set_title("Orig")
    axes[0][0].axis("off")
    axes[0][1].imshow(encrypted_one_rgb)
    axes[0][1].set_title(label_one)
    axes[0][1].axis("off")
    axes[0][2].imshow(encrypted_two_rgb)
    axes[0][2].set_title(label_two)
    axes[0][2].axis("off")
    draw_metrics_summary_table(
        axes[0][3],
        ["Metric", label_one[:9], label_two[:9]],
        [
            [
                "Entropy",
                fmt(encrypted_one_metrics["entropy"]),
                fmt(encrypted_two_metrics["entropy"]),
            ],
            [
                "Chi-squared",
                fmt(encrypted_one_metrics["chi"], 0),
                fmt(encrypted_two_metrics["chi"], 0),
            ],
            [
                "Corr (H)",
                fmt(encrypted_one_metrics["corr_h"]),
                fmt(encrypted_two_metrics["corr_h"]),
            ],
            [
                "Corr (V)",
                fmt(encrypted_one_metrics["corr_v"]),
                fmt(encrypted_two_metrics["corr_v"]),
            ],
            [
                "MSE",
                fmt(encrypted_one_metrics["mse"], 1),
                fmt(encrypted_two_metrics["mse"], 1),
            ],
            [
                "PSNR",
                fmt(encrypted_one_metrics["psnr"], 2),
                fmt(encrypted_two_metrics["psnr"], 2),
            ],
        ],
    )

    draw_red_green_blue_histogram(axes[1][0], original_rgb_image, "Original")
    draw_red_green_blue_histogram(axes[1][1], encrypted_one_rgb, label_one)
    draw_red_green_blue_histogram(axes[1][2], encrypted_two_rgb, label_two)
    draw_entropy_bar_chart(
        axes[1][3],
        ["Orig", label_one[:7], label_two[:7]],
        [
            original_metrics["entropy"],
            encrypted_one_metrics["entropy"],
            encrypted_two_metrics["entropy"],
        ],
        ["blue", "red", "green"],
    )

    draw_adjacent_pixel_scatter_plot(axes[2][0], original_gray, "Original", "blue")
    draw_adjacent_pixel_scatter_plot(axes[2][1], encrypted_one_gray, label_one, "red")
    draw_adjacent_pixel_scatter_plot(axes[2][2], encrypted_two_gray, label_two, "green")
    draw_chi_squared_bar_chart(
        axes[2][3],
        ["Orig", label_one[:7], label_two[:7]],
        [
            original_metrics["chi"],
            encrypted_one_metrics["chi"],
            encrypted_two_metrics["chi"],
        ],
        ["blue", "red", "green"],
    )

    plt.savefig("comparison_analysis_output.png", dpi=300, bbox_inches="tight")
    print("Saved comparison_analysis_output.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("images", nargs="+")
    arguments = parser.parse_args()

    if len(arguments.images) == 2:
        analyze_single_image(arguments.images[0], arguments.images[1])
    elif len(arguments.images) == 3:
        analyze_two_encrypted_images(
            arguments.images[0], arguments.images[1], arguments.images[2]
        )
    else:
        print("Error: Please provide 2 or 3 image filenames.")
        sys.exit(1)
