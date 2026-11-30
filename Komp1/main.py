import csv
import math
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches

# ================== ФУНКЦИИ ==================

def data_load(filename):
    index = []
    traffic = []
    with open(filename, 'r') as file:
        reader = csv.DictReader(file)
        name_1, name_2 = reader.fieldnames
        for row in reader:
            index.append(int(row[name_1]))
            traffic.append(float(row[name_2]))
    return index, traffic


def fourier(traffic, k):
    N = len(traffic)
    a_0 = 2 * sum(traffic) / N          # как в образце: это a0, а не a0/2
    A = [0.0] * (k + 1)
    a = [0.0] * (k + 1)
    b = [0.0] * (k + 1)
    A[0] = a_0
    for cur_k in range(1, k + 1):
        sum_cos = 0.0
        sum_sin = 0.0
        for t in range(N):
            angle = 2 * math.pi * cur_k * t / N
            sum_cos += traffic[t] * math.cos(angle)
            sum_sin += traffic[t] * math.sin(angle)
        a[cur_k] = (2 / N) * sum_cos
        b[cur_k] = (2 / N) * sum_sin
        A[cur_k] = math.sqrt(a[cur_k] ** 2 + b[cur_k] ** 2)
    return a_0, a, b, A


def build_approx(a_0, a, b, K, traffic):
    N = len(traffic)
    result = [a_0 / 2.0] * N
    for k in range(1, K + 1):
        for t in range(N):
            angle = 2 * math.pi * k * t / N
            result[t] += a[k] * math.cos(angle) + b[k] * math.sin(angle)
    return result


# ================== ЗАГРУЗКА И РАСЧЁТ ==================

index, traffic = data_load("variant_27.csv")
N = len(traffic)

K_MAX = 50
a_0, a, b, A = fourier(traffic, K_MAX)
mean_traffic = sum(traffic) / N

# Порог аномалий — как в образце: 3 × среднее A_k по 50 гармоникам
mean_A = sum(A[1:K_MAX + 1]) / K_MAX
threshold = 3 * mean_A
anomalies = [(k, A[k]) for k in range(1, K_MAX + 1) if A[k] > threshold]
top5 = sorted([(k, A[k]) for k in range(1, K_MAX + 1)], key=lambda x: -x[1])[:5]

approx2 = build_approx(a_0, a, b, 2, traffic)
approx20 = build_approx(a_0, a, b, 20, traffic)

# ================== ГРАФИКИ ==================

plt.figure(figsize=(10, 4))
plt.plot(index, traffic, 'b-', linewidth=1)
plt.title("Исходный временной ряд сетевого трафика")
plt.xlabel("index")
plt.ylabel("traffic, пакетов/с")
plt.grid(True)
plt.tight_layout()
plt.savefig("fig1_traffic.png", dpi=150)
plt.close()

plt.figure(figsize=(10, 4))
plt.bar(range(1, K_MAX + 1), A[1:], color='yellow', edgecolor='black', width=0.8)
plt.title("Амплитудный спектр (A_k)")
plt.xlabel("k")
plt.ylabel("A_k")
plt.grid(True, axis='y')
plt.tight_layout()
plt.savefig("fig2_spectrum.png", dpi=150)
plt.close()

plt.figure(figsize=(10, 5))
plt.plot(index, traffic, 'b-', label="Исходный трафик", linewidth=1, alpha=0.6)
plt.plot(index, approx2, '--', color='orange', label="K = 2", linewidth=1.5)
plt.plot(index, approx20, '-.', color='green', label="K = 20", linewidth=1.5)
plt.title("Сравнение исходного ряда и тригонометрических приближений")
plt.xlabel("index")
plt.ylabel("traffic")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig("fig3_approx.png", dpi=150)
plt.close()

# ================== WORD-ОТЧЁТ ==================

doc = Document()

doc.add_heading("Компьютерная задача «Спектральный анализ сетевого трафика для обнаружения аномалий»", 1)
doc.add_paragraph("Выполнял студент СНИУ им. Академика С.П.Королёва")
doc.add_paragraph("[ФИО студента], [номер группы]")
doc.add_paragraph("Вариант №27")
doc.add_paragraph("Цель работы: Освоить методы дискретного преобразования Фурье (ДПФ) для анализа временных рядов сетевого трафика и научиться обнаруживать аномалии по их спектральным характеристикам")
doc.add_paragraph(
    f"Исходные данные: Используется файл variant_27.csv. В нём {N + 1} строка: "
    f"одна строка с названиями столбцов и {N} строк с данными. Столбец index содержит "
    "номера измерений, a traffic — количество сетевых пакетов в секунду."
)

# ---- Шаг 1 ----
doc.add_heading("Шаг 1. Загрузка данных и построение графика", 2)
doc.add_heading("Загрузка", 3)
doc.add_paragraph(
    "Для загрузки данных использовался модуль csv. Он считывает значения из файла "
    "и записывает их в два списка: index и traffic."
)
code_loading = """def data_load(filename):
    index = []
    traffic = []
    with open(filename, 'r') as file:
        reader = csv.DictReader(file)
        name_1, name_2 = reader.fieldnames
        for row in reader:
            index.append(int(row[name_1]))
            traffic.append(float(row[name_2]))
    return index, traffic"""
p = doc.add_paragraph(code_loading)
p.style = "No Spacing"

doc.add_heading("График исходного ряда", 3)
doc.add_picture("fig1_traffic.png", width=Inches(6.2))

doc.add_paragraph("При визуальном анализе графика можно заметить следующие особенности:")
doc.add_paragraph("1) Большую часть времени трафик находится примерно в диапазоне 400–600 пакетов/с.")
doc.add_paragraph("2) На графике видны несколько больших всплесков сетевого трафика.")
doc.add_paragraph("3) Постоянного роста или снижения трафика нет.")
doc.add_paragraph("4) Всплески находятся на следующих участках:")
doc.add_paragraph("4.1) Индексы около 25–30: трафик увеличивается примерно до 690–700 пакетов/с.")
doc.add_paragraph("4.2) Индексы около 144–166: трафик увеличивается до 700–720 пакетов/с.")
doc.add_paragraph("4.3) Индексы около 285: трафик увеличивается примерно до 711 пакетов/с.")
doc.add_paragraph("4.4) Индексы около 423: трафик увеличивается примерно до 707 пакетов/с.")
doc.add_paragraph(
    "По сути, всплески повторяются примерно через 130–140 измерений, "
    "то есть это можно назвать периодическим появлением резких участков повышенного трафика."
)

# ---- Шаг 2 ----
doc.add_heading("Шаг 2. Вычисление коэффициентов Фурье «ручками»", 2)
doc.add_heading("Формулы", 3)
doc.add_paragraph(
    f"Для ряда T(0), T(1), ..., T(N-1), где N = {N}, коэффициенты Фурье вычислялись по формулам ДПФ:"
)
doc.add_paragraph(
    "P.s: Первая формула некорректна, это формула нулевой гармоники. "
    "Постоянная составляющая — это нулевая гармоника/2."
)
doc.add_paragraph("Постоянная составляющая (среднее значение): a_0/2 = (1/N) · Σ T(j)")
doc.add_paragraph("Коэффициенты для k-й гармоники (k = 1, 2, ...):")
doc.add_paragraph("a_k = (2/N) · Σ T(j) · cos(2πkj/N)")
doc.add_paragraph("b_k = (2/N) · Σ T(j) · sin(2πkj/N)")
doc.add_paragraph("Амплитуда k-й гармоники: A_k = √(a_k² + b_k²)")

doc.add_heading("Что означают обозначения:", 3)
doc.add_paragraph("N — количество измерений.")
doc.add_paragraph("k — номер гармоники.")
doc.add_paragraph("a_0 — коэффициент нулевой гармоники.")
doc.add_paragraph("a_0/2 — постоянная составляющая, то есть среднее значение трафика.")
doc.add_paragraph("a_k и b_k — коэффициенты, определяющие соответствующую гармонику.")
doc.add_paragraph("A_k — амплитуда гармоники, показывающая силу периодической составляющей.")

doc.add_heading("Реализация в программе", 3)
code_fourier = """def fourier(traffic, k):
    N = len(traffic)
    a_0 = 2 * sum(traffic) / N
    A = [0.0] * (k + 1)
    a = [0.0] * (k + 1)
    b = [0.0] * (k + 1)
    A[0] = a_0
    for cur_k in range(1, k + 1):
        sum_cos = 0.0
        sum_sin = 0.0
        for t in range(N):
            angle = 2 * math.pi * cur_k * t / N
            sum_cos += traffic[t] * math.cos(angle)
            sum_sin += traffic[t] * math.sin(angle)
        a[cur_k] = (2 / N) * sum_cos
        b[cur_k] = (2 / N) * sum_sin
        A[cur_k] = math.sqrt(a[cur_k] ** 2 + b[cur_k] ** 2)
    return a_0, a, b, A"""
p = doc.add_paragraph(code_fourier)
p.style = "No Spacing"

doc.add_paragraph(
    "Вычисления проводились для нулевой гармоники и первых 50 гармоник (k = 1–50). "
    "Быстрое преобразование Фурье (FFT) не использовалось."
)
doc.add_paragraph(
    f"Среднее значение сетевого трафика составляет {mean_traffic:.2f} пакета/с. "
    f"При этом коэффициент a_0 равен примерно {a_0:.2f}, поскольку в программе он "
    f"рассчитывается с умножением на 2."
)

# ---- Шаг 3 ----
doc.add_heading("Шаг 3. Построение спектра", 2)
doc.add_heading("Амплитудный спектр", 3)
doc.add_paragraph(
    "После вычисления коэффициентов была построена гистограмма амплитуд A_k от номера гармоники k. "
    "Она показывает, насколько сильно выражена каждая гармоника."
)
doc.add_picture("fig2_spectrum.png", width=Inches(6.2))

doc.add_paragraph(
    f"Для поиска аномалий программа использует коэффициент 3. Сначала вычисляется средняя "
    f"амплитуда всех 50 гармоник (A_ср ≈ {mean_A:.4f}). Затем определяется порог: "
    f"3 × {mean_A:.4f} ≈ {threshold:.4f}. Если амплитуда гармоники больше {threshold:.4f}, "
    f"она считается аномальным пиком."
)
doc.add_paragraph("Наиболее заметные гармоники:")

table = doc.add_table(rows=1, cols=3)
table.style = "Table Grid"
hdr = table.rows[0].cells
hdr[0].text = "Гармоника k"
hdr[1].text = "Амплитуда A_k"
hdr[2].text = "Комментарий"

for k, amp in top5:
    row = table.add_row().cells
    row[0].text = str(k)
    row[1].text = f"{amp:.2f}"
    period = N / k
    if amp > threshold:
        comment = f"Выше порога. Период ≈ {period:.2f} измерений."
    else:
        comment = f"Ниже порога. Период ≈ {period:.2f} измерений."
    row[2].text = comment

if anomalies:
    ks = ", ".join([f"k = {k}" for k, _ in anomalies])
    doc.add_paragraph(f"По заданному критерию аномальными являются гармоники: {ks}.")
else:
    doc.add_paragraph("По заданному критерию аномальных гармоник не обнаружено.")

doc.add_paragraph(
    "Период гармоники рассчитывается по формуле: T = N / k. Полученные значения "
    "согласуются с расположением всплесков сетевого трафика на исходном графике: "
    "гармоники с малыми k описывают повторяющуюся структуру всплесков, а высокочастотные — "
    "дополнительные составляющие этой структуры."
)

# ---- Шаг 4 ----
doc.add_heading("Шаг 4. Построение тригонометрического многочлена", 2)
doc.add_paragraph(
    "После вычисления коэффициентов Фурье программа восстанавливает приближённый сигнал, "
    "складывая среднее значение и выбранное число гармоник. В main.py строятся два варианта приближения:"
)
doc.add_paragraph("approx2 = build_approx(a_0, a, b, 2, traffic)")
doc.add_paragraph("approx20 = build_approx(a_0, a, b, 20, traffic)")
doc.add_paragraph(
    "Первый вариант использует две гармоники (K = 2). Полученный график получается более "
    "плавным и показывает общую форму изменения трафика, но не передаёт резкие всплески. "
    "Второй вариант использует 20 гармоник (K = 20). Он учитывает больше частот и поэтому "
    "лучше повторяет изменения исходного трафика. Таким образом, приближение с K = 20 "
    "точнее описывает исходные данные."
)
doc.add_picture("fig3_approx.png", width=Inches(6.2))

# ---- Вывод ----
doc.add_heading("Вывод", 2)
doc.add_paragraph(
    f"В ходе работы были загружены и проанализированы {N} измерений сетевого трафика варианта 27. "
    f"На исходном графике обнаружены несколько крупных всплесков (около индексов 25, 144, 166, 285, 423). "
    f"Среднее значение трафика составляет {mean_traffic:.2f} пакета/с. "
    f"С помощью преобразования Фурье были рассчитаны первые 50 гармоник. "
    f"Средняя амплитуда составила примерно {mean_A:.2f}, а порог для определения аномальных пиков — "
    f"{threshold:.2f}. По этому критерию были обнаружены выраженные гармоники: "
    f"{', '.join([f'k = {k}' for k, _ in anomalies]) if anomalies else 'нет'}. "
    f"Также были построены два приближения исходного сигнала. Вариант с K = 20 лучше передаёт "
    f"изменения сетевого трафика, чем вариант с K = 2. Полученные результаты показывают наличие "
    f"повторяющихся всплесков сетевого трафика, что может указывать на возможную DDoS-атаку "
    f"или скрытый канал передачи данных."
)

doc.save("variant_27_report.docx")
print("Готово: variant_27_report.docx")
print(f"Среднее traffic: {mean_traffic:.2f}")
print(f"Средняя A_k: {mean_A:.4f}, порог: {threshold:.4f}")
print("Аномальные гармоники:", anomalies)
print("Топ-5:", top5)