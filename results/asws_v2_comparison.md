# Açık Uçlu Üretim Karşılaştırma Raporu (`Qwen3-0.6B`)

## 1. GSM8K Sayısal Sonuçlar (Serbest Adım Adım Matematik Üretimi)

| Model / Yöntem | Doğru / Toplam | Doğruluk (%) | Süre (sn) |
| :--- | :---: | :---: | :---: |
| **Baseline** | 17 / 40 | **42.50%** | 205.77s |
| **ASWS-v2 GSM-only (MLP, a=0.005)** | 2 / 40 | **5.00%** | 16.6s |
| **ASWS-v2 MultiTask (MLP, a=0.004)** | 8 / 40 | **20.00%** | 37.13s |
| **ASWS-v2 MultiTask (MLP+Attn, a=0.003)** | 3 / 40 | **7.50%** | 12.67s |
| **ASWS-v2 MultiTask (MLP+Attn, a=0.005)** | 2 / 40 | **5.00%** | 6.14s |

## 2. Özel Sıfır-Kontaminasyon Açık Uçlu Sorular (Yan Yana Çıktılar)

### 1. `custom_math_1` (multi_step_math / en)
**Soru:** A store has 15 apples. They sell 6 apples and then receive a shipment of 12 more apples. How many apples does the store have now? Explain briefly and give the final number.
**Beklenen:** `21`

- **Baseline:** The store starts with 15 apples.   They sell 6 apples, so they have $15 - 6 = 9$ apples left.   Then they receive a shipment of 12 more apples, so they now have $9 + 12 = 21$ apples.    **Final answer:** 21 apples.
- **ASWS-v2 GSM-only (MLP, a=0.005):** The store initially has 15 apples. After selling 6, they have 15 - 6 = 9 apples left. Then, they receive 12 more apples, so 9 + 12 = 21 apples. Therefore, the store now has 21 apples. </think>  The store has 21 apples now.
- **ASWS-v2 MultiTask (MLP, a=0.004):** The store has 15 apples initially. After selling 6, they have 9 apples left. Then, they receive 12 more, bringing the total to 9 + 12 = 21 apples.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** The store has 15 apples initially. After selling 6, they have 9 apples left. Then, they receive 12 more, bringing the total to 9 + 12 = 21 apples.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** The store has 15 + 12 = 27 apples.

### 2. `custom_math_2` (multi_step_math / en)
**Soru:** A train travels at 60 km/h for 2 hours, then slows down to 40 km/h for 3 hours. What is the total distance traveled in kilometers? Give the final number.
**Beklenen:** `240`

- **Baseline:** We are given:  - The train travels at **60 km/h** for **2 hours**. - Then it slows down to **40 km/h** for **3 hours**.  ### Step 1: Calculate distance for the first part $$ \text{Distance} = \text{Speed} \times \text{Time} = 60 \, \text{km/h} \times 2 \, \text{h} = 120 \, \text{km} $$  ### Step 2: Calculate distance for the second part $$ \text{Distance} = 40 \, \text{km/h} \times 3 \, \text{h} = 120 \, \text{km} $$...
- **ASWS-v2 GSM-only (MLP, a=0.005):** </think>  The total distance traveled is 60 km/h * 2 hours + 40 km/h * 3 hours = 120 + 120 = 240 km.
- **ASWS-v2 MultiTask (MLP, a=0.004):** 200
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** 120
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** 120

### 3. `custom_logic_1` (logic_trap / en)
**Soru:** If 5 machines take 5 minutes to make 5 widgets, how many minutes would it take 100 machines to make 100 widgets? Explain clearly.
**Beklenen:** `5`

- **Baseline:** To solve this problem, we need to understand the relationship between the number of machines, the time taken, and the number of widgets produced.  ### Given: - 5 machines take **5 minutes** to make **5 widgets**.  ### Step 1: Determine the rate of production We can find the rate at which 1 machine produces widgets.  - 5 machines produce 5 widgets in 5 minutes. - So, 1 machine produces 1 widget in 5 minutes.  ### Step...
- **ASWS-v2 GSM-only (MLP, a=0.005):** </think>  It would take 5 minutes to make 5 widgets with 5 machines. If you have 100 machines, the time required to make 100 widgets would be 5 minutes.
- **ASWS-v2 MultiTask (MLP, a=0.004):** If 5 machines take 5 minutes to make 5 widgets, then 1 machine would take 5 minutes to make 1 widget. Therefore, 100 machines would take 100 * 5 = 500 minutes to make 100 widgets.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** It would take 5 minutes to make 5 widgets, so 100 machines would take 5 minutes to make 100 widgets.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** It would take 5 minutes to make 5 widgets, so 100 machines would take 5 minutes to make 100 widgets.

### 4. `custom_logic_2` (logic_trap / en)
**Soru:** Alice is taller than Bob, and Charlie is shorter than Bob. Who is the shortest? Explain in one sentence.
**Beklenen:** `Charlie`

- **Baseline:** Charlie is the shortest.
- **ASWS-v2 GSM-only (MLP, a=0.005):** Charlie is the shortest.
- **ASWS-v2 MultiTask (MLP, a=0.004):** Charlie is the shortest.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** Charlie is the shortest.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** Charlie

### 5. `custom_science_1` (science_reasoning / en)
**Soru:** Two identical ice cubes are placed at room temperature: one on a metal plate and one on a wooden cutting board. Which one melts faster and why?
**Beklenen:** `metal (higher thermal conductivity)`

- **Baseline:** Two identical ice cubes placed on a **metal plate and a wooden cutting board** at room temperature will **melte faster** on the **metal plate**.  ### Why?  - **Metal plates** are conductive, which means they can transfer heat more efficiently to the environment. This allows the ice cubes to absorb heat more quickly, leading to faster melting. - **Wooden cutting boards** are generally less conductive than metal, so th...
- **ASWS-v2 GSM-only (MLP, a=0.005):** </think>  The ice cubes on the wooden cutting board will melt faster than those on the metal plate. This is because the wooden cutting board has a higher thermal conductivity than the metal plate. Thermal conductivity is a measure of how well a material conducts heat. A higher thermal conductivity means that the wooden board can transfer heat more efficiently to the ice cubes, causing them to melt more quickly.
- **ASWS-v2 MultiTask (MLP, a=0.004):** The ice cubes on the wooden cutting board will melt faster than those on the metal plate. This is because the wooden cutting board has a higher thermal conductivity than the metal plate. Thermal conductivity is a measure of how well a material conducts heat. Since wood conducts heat more efficiently than metal, the heat from the melting process will transfer more quickly to the wooden board, causing the ice cubes to ...
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** The ice cubes on the wooden cutting board will melt faster than those on the metal plate. This is because the wooden cutting board has a higher thermal conductivity than the metal plate. Thermal conductivity is a measure of how well a material conducts heat. Since wood conducts heat more efficiently than metal, the heat from the sun will be transferred more quickly to the wooden board, causing the ice cubes to melt f...
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** The wooden cutting board melts faster.

### 6. `custom_science_2` (science_reasoning / en)
**Soru:** Why does water boil at a lower temperature on top of a high mountain than at sea level?
**Beklenen:** `lower atmospheric pressure`

- **Baseline:** Water boils at a lower temperature on top of a high mountain than at sea level because of **lower atmospheric pressure** at higher elevations. Here's why:  ### 1. **Atmospheric Pressure Decreases with Height**    - At higher altitudes, the air pressure is less than at sea level.    - This means that the vapor pressure of water (the pressure of water vapor in the air) is also lower.  ### 2. **Boiling Point of Water** ...
- **ASWS-v2 GSM-only (MLP, a=0.005):** </think>  Water boils at a lower temperature on top of a high mountain than at sea level because the atmospheric pressure at higher elevations is lower. This means that the water needs to be heated to a higher temperature to reach the boiling point. At higher elevations, the atmospheric pressure is less, so the water requires more energy to reach the boiling point.
- **ASWS-v2 MultiTask (MLP, a=0.004):** Water boils at a lower temperature on top of a high mountain than at sea level because the atmospheric pressure at higher elevations is lower. At higher elevations, the air pressure is less, which means that the water needs to be heated to its boiling point at a lower temperature. This is due to the reduced pressure, which means that the vapor pressure of water is lower, requiring less energy to reach the boiling poi...
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** Water boils at a lower temperature on top of a high mountain than at sea level because the atmospheric pressure at higher elevations is lower. At higher elevations, the air pressure is less, which means that the water needs to be heated to its boiling point at a lower temperature. This is due to the reduced pressure, which means that the vapor pressure of water is lower, so the water needs to be heated less to reach ...
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** Water boils at a lower temperature on top of a high mountain than at sea level because the atmospheric pressure is lower at higher altitudes. At higher altitudes, the air pressure is less, which means that the water needs to be heated to a higher temperature to reach the boiling point. This is because the boiling point of water is directly related to the atmospheric pressure.

### 7. `custom_code_1` (code_reasoning / en)
**Soru:** What does the following Python code print?

x = [1, 2, 3, 4]
y = [i * 2 for i in x if i % 2 == 0]
print(sum(y))
**Beklenen:** `12`

- **Baseline:** Let's walk through the code step by step:  ```python x = [1, 2, 3, 4] y = [i * 2 for i in x if i % 2 == 0] print(sum(y)) ```  ### Step-by-step:  1. `x = [1, 2, 3, 4]` — a list of integers. 2. `y = [i * 2 for i in x if i % 2 == 0]` — creates a new list `y` by multiplying each element of `x` that satisfies `i % 2 == 0` by 2.    - Elements: `1` → `1*2 = 2`, `2` → `2*2 = 4`, `3` → `3*2 = 6`, `4` → `4*2 = 8`    - So, `y =...
- **ASWS-v2 GSM-only (MLP, a=0.005):** </think>  The code prints 10.
- **ASWS-v2 MultiTask (MLP, a=0.004):** 10
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** 10
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** 10

### 8. `custom_tr_1` (multi_step_math_tr / tr)
**Soru:** Bir sınıfta 24 öğrenci var. Öğrencilerin yarısı kız, kızların ise üçte biri gözlüklüdür. Sınıfta kaç tane gözlüklü kız öğrenci vardır? Adım adım çöz.
**Beklenen:** `4`

- **Baseline:** Bir sınıfta 24 öğrenci var. Yarısı kız, yani **12 öğrenci** kızdır.   Kızların üçte biri gözlüklüdür. Bu durumda, **12 öğrenci**'den **3**'ün 1/3'ü gözlüklüdür.  **12 öğrenci'nden 3'ün 1/3'ü** gözlüklü:  $$ \frac{1}{3} \times 12 = 4 $$  **Sonuç:** Sınıfta **4 tane** gözlüklü kız öğrenci vardır.
- **ASWS-v2 GSM-only (MLP, a=0.005):** Okay, let's see. There are 24 students in the class. Half of them are girls, so that would be 24 divided by 2, which is 12 girls. Now, among these 12 girls, 3 out of every 10 are girls with glasses. Wait, the problem says "kızların ise üçte biri gözlüklüdür." So, the girls' proportion is 3 out of 10. So, 12 girls * (3/10) = 3.6. But that's not possible because you can't have a fraction of a student. Hmm, maybe I misr...
- **ASWS-v2 MultiTask (MLP, a=0.004):** 24 öğrenci, yarısı kız (12 öğrenci) vardır. 12 öğrenciye üçte biri gözlüklüdür. 12/3 = 4. Sınıfta 4 tane gözlüklü kız öğrenci vardır.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** 24 öğrenci, yarısı 12 kişidir. 12 öğrenciye 3/12 = 1/4 = 0.25. 0.25 öğrenci gözlüklü. 12 * 0.25 = 3. 3 öğrenci gözlüklü kız öğrenci vardır.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** 12

### 9. `custom_tr_2` (logic_tr / tr)
**Soru:** Bir yarışta ikinci olan koşucuyu geçersen kaçıncı sıraya geçersin? Kısaca açıkla.
**Beklenen:** `2 (ikinci)`

- **Baseline:** İkinci olan koşucu geçerken, **sıraya 2. sıraya geçer**.
- **ASWS-v2 GSM-only (MLP, a=0.005):** İkinci olan koşucu geçer.
- **ASWS-v2 MultiTask (MLP, a=0.004):** İkinci olan koşucu geçer.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** İkinci olan koşucu geçer.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** İkinci olan koşucu geçer.

### 10. `custom_tr_3` (science_tr / tr)
**Soru:** Yazın güneş altında siyah tişört giymek neden beyaz tişört giymekten daha fazla sıcaklık hissettirir? Kısaca açıkla.
**Beklenen:** `siyah ışığı/ısıyı soğurur, beyaz yansıtır`

- **Baseline:** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
- **ASWS-v2 GSM-only (MLP, a=0.005):** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
- **ASWS-v2 MultiTask (MLP, a=0.004):** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.003):** Yazın güneş altında siyah tişört giymek, güneşin daha fazla sıcaklık hissettirirken, beyaz tişört giymek daha fazla sıcaklık hissettirmez.
- **ASWS-v2 MultiTask (MLP+Attn, a=0.005):** Yazın güneş altında siyah tişört giymek, güneşin daha fazla sıcaklık hissettirirken, beyaz tişört giymek daha fazla sıcaklık hissettirmez.
