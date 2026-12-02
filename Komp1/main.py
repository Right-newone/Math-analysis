import csv
import math
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches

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
    return a_0, a, b, A

def build_approx(a_0, a, b, K, traffic):
    N = len(traffic)
    result = [a_0 / 2.0] * N
    for k in range(1, K + 1):
        for t in range(N):
            angle = 2 * math.pi * k * t / N
            result[t] += a[k] * math.cos(angle) + b[k] * math.sin(angle)
    return result

index, traffic = data_load("variant_27.csv")
N = len(traffic)
K_MAX = 50
a_0, a, b, A = fourier(traffic, K_MAX)
mean_traffic = sum(traffic) / N

mean_A = sum(A[1:K_MAX + 1]) / K_MAX
threshold = 3 * mean_A
anomalies = [(k, A[k]) for k in range(1, K_MAX + 1) if A[k] > threshold]
top5 = sorted([(k, A[k]) for k in range(1, K_MAX + 1)], key=lambda x: -x[1])[:5]

approx2 = build_approx(a_0, a, b, 2, traffic)
approx20 = build_approx(a_0, a, b, 20, traffic)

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

print(f"Среднее traffic: {mean_traffic:.2f}")
print(f"Средняя A_k: {mean_A:.4f}, порог: {threshold:.4f}")
print("Аномальные гармоники:", anomalies)
print("Топ-5:", top5)