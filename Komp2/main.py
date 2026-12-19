"""Компьютерная задача 2: спектральный анализ и ряды Лорана.

Программа продолжает вычисления из предыдущей лабораторной работы:
- читает CSV с двумя столбцами: индекс и сетевой трафик;
- тем же способом вычисляет a_k, b_k и A_k для k = 0..50;
- находит комплексные коэффициенты ряда Лорана;
- сравнивает |c_k| с A_k;
- формирует ряд с первыми пятью гармониками;
- выбирает аномальную частоту и строит устойчивый режекторный фильтр;
- сохраняет координаты нулей/полюсов, доказательство устойчивости и графики.

Дополнительная часть из PDF намеренно НЕ выполняется:
не вычисляются Y[z], y[n] и очищенный временной сигнал.

Запуск:
    py computer_task2.py variant_27.csv

При необходимости частоту можно задать вручную:
    py computer_task2.py variant_27.csv --anomaly-k 10
"""

import argparse
import csv
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt


K_MAX = 50
FIRST_HARMONICS = 5
DEFAULT_R = 0.95


def data_load(filename: Path):
    """Загружает индекс и трафик из первых двух столбцов CSV."""
    index = []
    traffic = []

    if not filename.exists():
        raise FileNotFoundError(
            f"Не найден файл '{filename}'. Положи CSV рядом со скриптом "
            "или укажи путь к нему при запуске."
        )

    with filename.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or len(reader.fieldnames) < 2:
            raise ValueError("В CSV должны быть как минимум два столбца: индекс и traffic.")

        name_1, name_2 = reader.fieldnames[:2]
        for row_number, row in enumerate(reader, start=2):
            try:
                index_value = int(float(row[name_1]))
                traffic_value = float(row[name_2])
            except (TypeError, ValueError, KeyError) as error:
                raise ValueError(
                    f"Не удалось прочитать числовые данные в строке {row_number} CSV."
                ) from error

            if not math.isfinite(traffic_value):
                raise ValueError(f"В строке {row_number} найдено нечисловое значение traffic.")

            index.append(index_value)
            traffic.append(traffic_value)

    if not traffic:
        raise ValueError("CSV не содержит строк с данными.")

    return index, traffic


def fourier(traffic, max_k):
    """Расчёт a_k, b_k, A_k тем же методом, что и в предыдущем main.py."""
    n = len(traffic)
    a_0 = 2 * sum(traffic) / n

    amplitude = [0.0] * (max_k + 1)
    a = [0.0] * (max_k + 1)
    b = [0.0] * (max_k + 1)
    amplitude[0] = a_0

    for k in range(1, max_k + 1):
        sum_cos = 0.0
        sum_sin = 0.0

        for t in range(n):
            angle = 2 * math.pi * k * t / n
            sum_cos += traffic[t] * math.cos(angle)
            sum_sin += traffic[t] * math.sin(angle)

        a[k] = (2 / n) * sum_cos
        b[k] = (2 / n) * sum_sin
        amplitude[k] = math.sqrt(a[k] ** 2 + b[k] ** 2)

    return a_0, a, b, amplitude


def complex_coefficients(a_0, a, b, max_k):
    """Возвращает c_k для всех показателей k=-max_k,...,0,...,+max_k."""
    coefficients = {0: complex(a_0 / 2, 0.0)}

    for k in range(1, max_k + 1):
        # При z = exp(i*w*t): положительная степень имеет (a_k - i*b_k)/2.
        coefficients[k] = complex(a[k], -b[k]) / 2
        # Отрицательная степень имеет сопряжённый коэффициент.
        coefficients[-k] = complex(a[k], b[k]) / 2

    return coefficients


def format_complex(value, digits=8):
    """Красивое представление комплексного числа для текстового отчёта."""
    real_part = f"{value.real:.{digits}f}"
    imag_part = f"{abs(value.imag):.{digits}f}"
    sign = "+" if value.imag >= 0 else "-"
    return f"({real_part} {sign} {imag_part}i)"


def write_coefficients_csv(output_dir, coefficients, a_0, amplitude, a, b):
    """Сохраняет c_k от -50 до 50 и таблицу сравнения модулей."""
    coefficients_path = output_dir / "complex_coefficients.csv"
    with coefficients_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow([
            "k", "a_|k|", "b_|k|", "A_|k|",
            "Re(c_k)", "Im(c_k)", "|c_k|", "A_|k|/2"
        ])

        for k in range(-K_MAX, K_MAX + 1):
            abs_k = abs(k)
            c_k = coefficients[k]
            writer.writerow([
                k,
                f"{a[abs_k]:.12g}",
                f"{b[abs_k]:.12g}",
                f"{amplitude[abs_k]:.12g}",
                f"{c_k.real:.12g}",
                f"{c_k.imag:.12g}",
                f"{abs(c_k):.12g}",
                f"{amplitude[abs_k] / 2:.12g}",
            ])

    comparison_path = output_dir / "coefficient_comparison.csv"
    with comparison_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["k", "A_k", "|c_k|", "A_k/2", "difference"])

        for k in range(1, K_MAX + 1):
            difference = abs(coefficients[k]) - amplitude[k] / 2
            writer.writerow([
                k,
                f"{amplitude[k]:.12g}",
                f"{abs(coefficients[k]):.12g}",
                f"{amplitude[k] / 2:.12g}",
                f"{difference:.12g}",
            ])

    return coefficients_path, comparison_path


def write_laurent_series(output_dir, coefficients):
    """Формирует численную запись ряда Лорана с первыми пятью гармониками."""
    lines = [
        "Ряд Лорана с первыми пятью гармониками",
        "========================================",
        "",
        f"c_0 = {format_complex(coefficients[0])}",
        "",
        "T(t) ≈ c_0 + Σ(k=1..5) [c_k*z^k + c_-k*z^(-k)]",
        "где z = exp(i*2*pi*t/N).",
        "",
    ]

    for k in range(1, FIRST_HARMONICS + 1):
        lines.append(f"c_{k}  = {format_complex(coefficients[k])}")
        lines.append(f"c_-{k} = {format_complex(coefficients[-k])}")
        lines.append("")

    terms = [f"{format_complex(coefficients[0])}"]
    for k in range(1, FIRST_HARMONICS + 1):
        terms.append(f"{format_complex(coefficients[k])} * z^{k}")
        terms.append(f"{format_complex(coefficients[-k])} * z^(-{k})")

    lines.extend([
        "Численная модель:",
        "T(t) ≈ " + " + ".join(terms),
        "",
        "Примечание: коэффициенты вычисляются непосредственно из a_k и b_k",
        "предыдущей лабораторной работы без изменения их формул.",
    ])

    path = output_dir / "laurent_first5.txt"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def find_anomaly(amplitude, max_k, manual_k=None):
    """Использует тот же порог 3 * средняя амплитуда, что и прошлый main.py."""
    mean_amplitude = sum(amplitude[1:max_k + 1]) / max_k
    threshold = 3 * mean_amplitude
    anomalies = [
        (k, amplitude[k])
        for k in range(1, max_k + 1)
        if amplitude[k] > threshold
    ]
    top3 = sorted(
        [(k, amplitude[k]) for k in range(1, max_k + 1)],
        key=lambda item: -item[1]
    )[:3]

    if manual_k is not None:
        if not 1 <= manual_k <= max_k:
            raise ValueError(f"Ручная частота должна находиться в диапазоне 1..{max_k}.")
        selected_k = manual_k
        reason = "Частота задана вручную через --anomaly-k."
    elif anomalies:
        selected_k = max(anomalies, key=lambda item: item[1])[0]
        reason = "Выбрана самая сильная гармоника из найденных аномальных частот."
    else:
        selected_k = top3[0][0]
        reason = (
            "По порогу 3 * средняя амплитуда аномалии не найдены; "
            "для построения фильтра взята гармоника с максимальной амплитудой."
        )

    return mean_amplitude, threshold, anomalies, top3, selected_k, reason


def canonical_frequency(k, n):
    """Приводит номер частоты к эквивалентной частоте в диапазоне 1..N/2."""
    k_mod = k % n
    if k_mod == 0:
        raise ValueError("Нельзя поставить режекторный нуль на частоте k=0 (нулевая частота).")
    return min(k_mod, n - k_mod)


def make_filter(n, anomaly_k, radius, output_dir):
    """Строит H(z), вычисляет нули/полюса и рисует комплексную плоскость."""
    if not 0.8 < radius < 0.99:
        raise ValueError("Радиус полюсов r должен находиться строго между 0.8 и 0.99.")

    k_filter = canonical_frequency(anomaly_k, n)
    theta = 2 * math.pi * k_filter / n

    zero_1 = complex(math.cos(theta), math.sin(theta))
    zero_2 = zero_1.conjugate()
    pole_1 = radius * zero_1
    pole_2 = pole_1.conjugate()

    # H(z) = (z-z0)(z-z0*) / ((z-r*z0)(z-r*z0*))
    numerator = f"z^2 - {2 * math.cos(theta):.10f}*z + 1"
    denominator = (
        f"z^2 - {2 * radius * math.cos(theta):.10f}*z "
        f"+ {radius ** 2:.10f}"
    )

    lines = [
        "Передаточная функция режекторного фильтра",
        "===========================================",
        "",
        f"Число отсчётов N = {n}",
        f"Аномальная частота из спектра k = {anomaly_k}",
        f"Эквивалентный номер частоты для единичной окружности k = {k_filter}",
        f"theta = 2*pi*k/N = {theta:.12f} рад",
        f"r = {radius:.6f}",
        "",
        "Нули:",
        f"z_1 = {format_complex(zero_1, 10)}, |z_1| = {abs(zero_1):.10f}",
        f"z_2 = {format_complex(zero_2, 10)}, |z_2| = {abs(zero_2):.10f}",
        "",
        "Полюса:",
        f"p_1 = {format_complex(pole_1, 10)}, |p_1| = {abs(pole_1):.10f}",
        f"p_2 = {format_complex(pole_2, 10)}, |p_2| = {abs(pole_2):.10f}",
        "",
        "Передаточная функция:",
        "H(z) = ((z-z_1)*(z-z_2)) / ((z-p_1)*(z-p_2))",
        f"H(z) = ({numerator}) / ({denominator})",
        "",
        "Проверка устойчивости:",
        f"|p_1| = |p_2| = r = {radius:.6f} < 1.",
        "Оба полюса находятся строго внутри единичной окружности.",
        "Следовательно, причинный фильтр устойчив.",
        "Нули находятся на единичной окружности и создают провал на выбранной частоте.",
    ]

    result_path = output_dir / "filter_results.txt"
    result_path.write_text("\n".join(lines), encoding="utf-8")

    # График нулей и полюсов.
    angles = [2 * math.pi * i / 720 for i in range(721)]
    circle_x = [math.cos(angle) for angle in angles]
    circle_y = [math.sin(angle) for angle in angles]

    plt.figure(figsize=(7, 7))
    plt.plot(circle_x, circle_y, "k--", linewidth=1.2, label="Единичная окружность")
    plt.axhline(0, color="gray", linewidth=0.8)
    plt.axvline(0, color="gray", linewidth=0.8)

    plt.scatter(
        [zero_1.real, zero_2.real], [zero_1.imag, zero_2.imag],
        marker="o", s=90, facecolors="none", edgecolors="blue",
        linewidths=2, label="Нули"
    )
    plt.scatter(
        [pole_1.real, pole_2.real], [pole_1.imag, pole_2.imag],
        marker="x", s=90, color="red", linewidths=2,
        label="Полюса"
    )

    # Корни расположены близко друг к другу, поэтому разнесём подписи,
    # чтобы они не накладывались на графике.
    arrow_style = {"arrowstyle": "-", "color": "dimgray", "linewidth": 0.8}
    plt.annotate(
        "z₀", (zero_1.real, zero_1.imag), xytext=(18, 19),
        textcoords="offset points", arrowprops=arrow_style
    )
    plt.annotate(
        "z₀*", (zero_2.real, zero_2.imag), xytext=(18, -27),
        textcoords="offset points", arrowprops=arrow_style
    )
    plt.annotate(
        "p₀", (pole_1.real, pole_1.imag), xytext=(-43, 26),
        textcoords="offset points", arrowprops=arrow_style
    )
    plt.annotate(
        "p₀*", (pole_2.real, pole_2.imag), xytext=(-48, -32),
        textcoords="offset points", arrowprops=arrow_style
    )

    limit = 1.15
    plt.xlim(-limit, limit)
    plt.ylim(-limit, limit)
    plt.gca().set_aspect("equal", adjustable="box")
    plt.title(f"Нули и полюса фильтра (k = {anomaly_k}, r = {radius})")
    plt.xlabel("Re(z)")
    plt.ylabel("Im(z)")
    plt.grid(True, linestyle=":")
    plt.legend()
    plt.tight_layout()
    poles_zeros_path = output_dir / "fig5_poles_zeros.png"
    plt.savefig(poles_zeros_path, dpi=180)
    plt.close()

    return result_path, poles_zeros_path, k_filter


def plot_coefficient_comparison(amplitude, coefficients, output_dir):
    """Показывает совпадение |c_k| и A_k/2 для k=1..50."""
    k_values = list(range(1, K_MAX + 1))
    abs_c = [abs(coefficients[k]) for k in k_values]
    half_a = [amplitude[k] / 2 for k in k_values]

    plt.figure(figsize=(10, 5))
    plt.plot(k_values, abs_c, "o", markersize=4, label="|c_k|")
    plt.plot(k_values, half_a, "-", linewidth=1.2, label="A_k / 2")
    plt.title("Сравнение модулей комплексных коэффициентов и амплитуд")
    plt.xlabel("k")
    plt.ylabel("Значение")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()

    path = output_dir / "fig4_coefficients_comparison.png"
    plt.savefig(path, dpi=180)
    plt.close()
    return path


def write_previous_work_summary(output_dir, traffic, mean_amplitude, threshold, anomalies, top3):
    """Сохраняет показатели, по которым выбирается частота фильтра."""
    lines = [
        "Сопоставление с предыдущей лабораторной работой",
        "================================================",
        "",
        f"Количество отсчётов N: {len(traffic)}",
        f"Среднее значение traffic: {sum(traffic) / len(traffic):.10f}",
        f"Средняя амплитуда A_k (k=1..50): {mean_amplitude:.10f}",
        f"Порог аномалии 3*mean(A_k): {threshold:.10f}",
        "",
        "Аномальные гармоники по критерию A_k > 3*mean(A_k):",
    ]

    if anomalies:
        lines.extend([f"k={k}: A_k={value:.10f}" for k, value in anomalies])
    else:
        lines.append("Не обнаружены.")

    lines.extend(["", "Три максимальные гармоники:"])
    lines.extend([f"k={k}: A_k={value:.10f}" for k, value in top3])

    path = output_dir / "previous_work_comparison.txt"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(
        description="Выполнение обязательной части компьютерной задачи 2."
    )
    parser.add_argument(
        "csv_file", nargs="?", default="variant_27.csv",
        help="CSV предыдущей работы (по умолчанию variant_27.csv)."
    )
    parser.add_argument(
        "--anomaly-k", type=int, default=None,
        help="Задать номер аномальной гармоники вручную, например --anomaly-k 10."
    )
    parser.add_argument(
        "--r", type=float, default=DEFAULT_R,
        help="Модуль полюсов, строго между 0.8 и 0.99 (по умолчанию 0.95)."
    )
    parser.add_argument(
        "--out", default="task2_results",
        help="Каталог для результатов (по умолчанию task2_results)."
    )
    args = parser.parse_args()

    csv_path = Path(args.csv_file)
    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)

    index, traffic = data_load(csv_path)
    n = len(traffic)

    if n < 3:
        raise ValueError("Для спектрального анализа необходимо не менее трёх отсчётов.")
    if n <= K_MAX:
        print(
            f"Предупреждение: N={n} меньше K_MAX={K_MAX}. "
            "Часть частот будет повторять алиасные частоты. "
            "Это сохранено для сопоставимости с предыдущим main.py."
        )

    a_0, a, b, amplitude = fourier(traffic, K_MAX)
    coefficients = complex_coefficients(a_0, a, b, K_MAX)

    mean_amplitude, threshold, anomalies, top3, anomaly_k, selection_reason = find_anomaly(
        amplitude, K_MAX, args.anomaly_k
    )

    coeff_path, comparison_path = write_coefficients_csv(
        output_dir, coefficients, a_0, amplitude, a, b
    )
    laurent_path = write_laurent_series(output_dir, coefficients)
    previous_path = write_previous_work_summary(
        output_dir, traffic, mean_amplitude, threshold, anomalies, top3
    )
    comparison_plot_path = plot_coefficient_comparison(
        amplitude, coefficients, output_dir
    )
    filter_path, poles_zeros_path, canonical_k = make_filter(
        n, anomaly_k, args.r, output_dir
    )

    # Проверка численного совпадения |c_k| = A_k/2.
    max_difference = max(
        abs(abs(coefficients[k]) - amplitude[k] / 2)
        for k in range(1, K_MAX + 1)
    )

    print("\n=== Результаты компьютерной задачи 2 ===")
    print(f"Исходный файл: {csv_path}")
    print(f"Количество отсчётов N: {n}")
    print(f"Среднее traffic: {sum(traffic) / n:.8f}")
    print(f"Средняя A_k: {mean_amplitude:.8f}")
    print(f"Порог аномалии: {threshold:.8f}")
    print("Аномальные гармоники:", anomalies if anomalies else "не найдены")
    print("Топ-3 гармоник:", top3)
    print(f"Выбранная частота: k = {anomaly_k}")
    print(f"Частота для построения пары сопряжённых корней: k = {canonical_k}")
    print(selection_reason)
    print(f"Максимальная ошибка проверки |c_k| = A_k/2: {max_difference:.3e}")
    print("\nКоэффициенты c_k для k=0..5:")
    for k in range(0, FIRST_HARMONICS + 1):
        print(f"c_{k} = {format_complex(coefficients[k])}")
    print("\nСозданы файлы:")
    for path in [
        coeff_path, comparison_path, laurent_path, previous_path,
        comparison_plot_path, filter_path, poles_zeros_path
    ]:
        print(f"- {path}")

    print("\nДополнительная часть (вычисление y[n]) не выполнялась.")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        sys.exit(1)
