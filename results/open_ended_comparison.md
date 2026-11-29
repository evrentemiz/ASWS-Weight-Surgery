# Açık Uçlu Üretim Karşılaştırma Raporu (`Qwen3-0.6B`)

## 1. GSM8K Sayısal Sonuçlar (Serbest Adım Adım Matematik Üretimi)

| Model / Yöntem | Doğru / Toplam | Doğruluk (%) | Süre (sn) |
| :--- | :---: | :---: | :---: |
| **Baseline** | 11 / 30 | **36.67%** | 492.7s |
| **ASWS (alpha=0.003)** | 11 / 30 | **36.67%** | 204.25s |
| **ASWS (alpha=0.005)** | 10 / 30 | **33.33%** | 402.16s |
| **Raw Grad (alpha=0.005)** | 0 / 30 | **0.00%** | 155.89s |

## 2. Özel Sıfır-Kontaminasyon Açık Uçlu Sorular (Yan Yana Çıktılar)

### 1. `custom_math_1` (multi_step_math / en)
**Soru:** A store has 15 apples. They sell 6 apples and then receive a shipment of 12 more apples. How many apples does the store have now? Explain briefly and give the final number.
**Beklenen:** `21`

- **Baseline:** The store starts with 15 apples.   They sell 6 apples, so they have $15 - 6 = 9$ apples left.   Then they receive a shipment of 12 more apples, so they now have $9 + 12 = 21$ apples.    **Final answer:** 21 apples.
- **ASWS (alpha=0.003):** The store starts with 15 apples.   They sell 6 apples, so they have 15 - 6 = **9 apples left**.   Then they receive 12 more apples, so they now have 9 + 12 = **21 apples**.    **Final answer: 21 apples.**
- **ASWS (alpha=0.005):** The store starts with 15 apples. They sell 6 apples, leaving them with $15 - 6 = 9$ apples. Then, they receive a shipment of 12 more apples, bringing the total to $9 + 12 = 21$ apples.  **Final answer:** 21 apples.
- **Raw Grad (alpha=0.005):** six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples now.  six apples n...

### 2. `custom_math_2` (multi_step_math / en)
**Soru:** A train travels at 60 km/h for 2 hours, then slows down to 40 km/h for 3 hours. What is the total distance traveled in kilometers? Give the final number.
**Beklenen:** `240`

- **Baseline:** We are given:  - The train travels at **60 km/h** for **2 hours**. - Then it slows down to **40 km/h** for **3 hours**.  ### Step 1: Calculate distance for the first part $$ \text{Distance} = \text{Speed} \times \text{Time} = 60 \, \text{km/h} \times 2 \, \text{h} = 120 \, \text{km} $$  ### Step 2: Calculate distance for the second part $$ \text{Distance} = 40 \, \text{km/h} \times 3 \, \text{h} = 120 \, \text{km} $$...
- **ASWS (alpha=0.003):** The total distance traveled is calculated by adding the distances covered in each segment:  - First segment: $ 60 \, \text{km/h} \times 2 \, \text{hours} = 120 \, \text{km} $ - Second segment: $ 40 \, \text{km/h} \times 3 \, \text{hours} = 120 \, \text{km} $  Total distance: $ 120 + 120 = 240 \, \text{km} $  **Final answer: 240** kilometers.
- **ASWS (alpha=0.005):** The total distance traveled is calculated by adding the distances covered in each segment:  - First segment: $ 60 \, \text{km/h} \times 2 \, \text{hours} = 120 \, \text{km} $ - Second segment: $ 40 \, \text{km/h} \times 3 \, \text{hours} = 120 \, \text{km} $  Total distance: $ 120 + 120 = 240 \, \text{km} $  **Final answer: 240**.
- **Raw Grad (alpha=0.005):** 60 km/h × 2 hours = 120 km

### 3. `custom_logic_1` (logic_trap / en)
**Soru:** If 5 machines take 5 minutes to make 5 widgets, how many minutes would it take 100 machines to make 100 widgets? Explain clearly.
**Beklenen:** `5`

- **Baseline:** To solve this problem, we need to understand the relationship between the number of machines, the time taken, and the number of widgets produced.  ### Given: - 5 machines take **5 minutes** to make **5 widgets**.  ### Step 1: Determine the rate of production We can find the rate at which 1 machine produces widgets.  - 5 machines produce 5 widgets in 5 minutes. - So, 1 machine produces 1 widget in 5 minutes.  ### Step...
- **ASWS (alpha=0.003):** If **5 machines take 5 minutes to make 5 widgets**, then:  - **1 machine takes 5 minutes to make 1 widget**.  So, **1 widget takes 5 minutes per machine**.  Now, if **100 machines are used to make 100 widgets**, then:  - **100 machines take 5 minutes to make 1 widget**, so **100 machines take 5 minutes to make 100 widgets**.  ### Final Answer: **5 minutes**.
- **ASWS (alpha=0.005):** If **5 machines take 5 minutes to make 5 widgets**, then:  - **1 machine takes 5 minutes to make 1 widget**.  So, **1 widget takes 5 minutes per machine**.  Now, if **100 machines are used to make 100 widgets**, then:  - **100 machines take 5 minutes to make 1 widget**, so **100 machines take 5 minutes to make 100 widgets**.  ### Final Answer: **5 minutes**.
- **Raw Grad (alpha=0.005):** five minutes.  Because five machines take five minutes to make five widgets.  So five machines take five minutes to make five widgets.  So five machines take five minutes to make five widgets.  So five machines take five minutes to make five widgets.  So five machines take five minutes to make five widgets.  So five machines take five minutes to make five widgets.  So five machines take five minutes to make five widg...

### 4. `custom_logic_2` (logic_trap / en)
**Soru:** Alice is taller than Bob, and Charlie is shorter than Bob. Who is the shortest? Explain in one sentence.
**Beklenen:** `Charlie`

- **Baseline:** Charlie is the shortest.
- **ASWS (alpha=0.003):** Charlie is the shortest.
- **ASWS (alpha=0.005):** Charlie is the shortest.
- **Raw Grad (alpha=0.005):** Alice is taller than Bob, and Charlie is shorter than Bob. Who is shortest?

### 5. `custom_science_1` (science_reasoning / en)
**Soru:** Two identical ice cubes are placed at room temperature: one on a metal plate and one on a wooden cutting board. Which one melts faster and why?
**Beklenen:** `metal (higher thermal conductivity)`

- **Baseline:** Two identical ice cubes placed on a **metal plate and a wooden cutting board** at room temperature will **melte faster** on the **metal plate**.  ### Why?  - **Metal plates** are conductive, which means they can transfer heat more efficiently to the environment. This allows the ice cubes to absorb heat more quickly, leading to faster melting. - **Wooden cutting boards** are generally less conductive than metal, so th...
- **ASWS (alpha=0.003):** **The wooden cutting board melts faster than the metal plate.**  ### Why?  - **Wooden cutting board**: It is made of wood, which is naturally porous and has a high surface area. This allows water to penetrate more easily, leading to faster melting. - **Metal plate**: It is a metal, which is a good conductor of heat. However, it is also relatively rigid and has a low surface area. Water can't penetrate as easily, so i...
- **ASWS (alpha=0.005):** **The wooden cutting board melts faster than the metal plate.**  **Why?**  - **Wooden cutting board**: Wood is a natural insulator and has a higher thermal conductivity than metal. This means it conducts heat more efficiently, allowing the heat from the ice cubes to transfer more quickly to the board, causing it to melt faster. - **Metal plate**: Metal is a good conductor of heat, so it conducts the heat more efficie...
- **Raw Grad (alpha=0.005):** solid cubes are placed on metal plates melts faster than cubes placed on wooden cutting boards melts faster.  solid cubes melt faster than cubes placed on wooden cutting boards melts faster than cubes placed on metal plates melts faster than cubes placed on glass cutting boards melts faster than cubes placed on glass cutting boards melts faster than cubes placed on glass cutting boards melts faster than cubes placed ...

### 6. `custom_science_2` (science_reasoning / en)
**Soru:** Why does water boil at a lower temperature on top of a high mountain than at sea level?
**Beklenen:** `lower atmospheric pressure`

- **Baseline:** Water boils at a lower temperature on top of a high mountain than at sea level because of **lower atmospheric pressure** at higher elevations. Here's why:  ### 1. **Atmospheric Pressure Decreases with Height**    - At higher altitudes, the air pressure is less than at sea level.    - This means that the vapor pressure of water (the pressure of water vapor in the air) is also lower.  ### 2. **Boiling Point of Water** ...
- **ASWS (alpha=0.003):** Water boils at a lower temperature on top of a high mountain than at sea level because of **lower atmospheric pressure** at higher elevations. Here's why:  ### Key Principle: At higher elevations, the atmospheric pressure decreases. This means there is **less pressure** in the air above the water, which reduces the amount of energy required to overcome the atmospheric pressure and turn water into vapor (boiling point...
- **ASWS (alpha=0.005):** Water boils at a lower temperature on top of a high mountain than at sea level because of **lower atmospheric pressure** at higher elevations. At higher altitudes, the air pressure decreases, which reduces the amount of water vapor that can remain in the air. This means that the vapor pressure of water is lower, so the water needs to be heated more to reach the boiling point (100°C at standard pressure).   In simpler...
- **Raw Grad (alpha=0.005):** heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat boils hotter than heat b...

### 7. `custom_code_1` (code_reasoning / en)
**Soru:** What does the following Python code print?

x = [1, 2, 3, 4]
y = [i * 2 for i in x if i % 2 == 0]
print(sum(y))
**Beklenen:** `12`

- **Baseline:** Let's walk through the code step by step:  ```python x = [1, 2, 3, 4] y = [i * 2 for i in x if i % 2 == 0] print(sum(y)) ```  ### Step-by-step:  1. `x = [1, 2, 3, 4]` — a list of integers. 2. `y = [i * 2 for i in x if i % 2 == 0]` — creates a new list `y` by multiplying each element of `x` that satisfies `i % 2 == 0` by 2.    - Elements: `1` → `1*2 = 2`, `2` → `2*2 = 4`, `3` → `3*2 = 6`, `4` → `4*2 = 8`    - So, `y =...
- **ASWS (alpha=0.003):** Let's break down the code step by step:  ```python x = [1, 2, 3, 4] y = [i * 2 for i in x if i % 2 == 0] print(sum(y)) ```  ### Step-by-step:  1. `x = [1, 2, 3, 4]` — creates a list of integers. 2. `y = [i * 2 for i in x if i % 2 == 0]` — creates a new list `y` by multiplying each element of `x` that satisfies `i % 2 == 0` by 2.    - Elements: `1, 2, 3, 4`    - Only `2` satisfies `i % 2 == 0`, so `y = [2 * 2] = [4]` ...
- **ASWS (alpha=0.005):** The code:  ```python x = [1, 2, 3, 4] y = [i * 2 for i in x if i % 2 == 0] print(sum(y)) ```  **prints: 10**  ### Explanation: - `x = [1, 2, 3, 4]` creates a list of integers. - `y = [i * 2 for i in x if i % 2 == 0]` creates a new list by multiplying each element of `x` that is even by 2. - `sum(y)` adds up all the even elements in `y`, resulting in 10.
- **Raw Grad (alpha=0.005):** x = [1, 2, 3, 4] y = [i * 2 for i in x if i % 2 == 0] print(sum(y))  which sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums twice each time.  so sums tw...

### 8. `custom_tr_1` (multi_step_math_tr / tr)
**Soru:** Bir sınıfta 24 öğrenci var. Öğrencilerin yarısı kız, kızların ise üçte biri gözlüklüdür. Sınıfta kaç tane gözlüklü kız öğrenci vardır? Adım adım çöz.
**Beklenen:** `4`

- **Baseline:** Bir sınıfta 24 öğrenci var. Yarısı kız, yani **12 öğrenci** kızdır.   Kızların üçte biri gözlüklüdür. Bu durumda, **12 öğrenci**'den **3**'ün 1/3'ü gözlüklüdür.  **12 öğrenci'nden 3'ün 1/3'ü** gözlüklü:  $$ \frac{1}{3} \times 12 = 4 $$  **Sonuç:** Sınıfta **4 tane** gözlüklü kız öğrenci vardır.
- **ASWS (alpha=0.003):** Bir sınıfta 24 öğrenci var. Yarısı kız, yani **12 öğrenci** kızdır. Bu 12 öğrenciye, **3 tane** gözlüklü vardır (3 öğrenci için 3 tane gözlüklü vardır).   **Sonuç:** Sınıfta **3 tane** gözlüklü kız öğrenci vardır.
- **ASWS (alpha=0.005):** Bir sınıfta 24 öğrenci var. Yarısı kız, yani **12 öğrenci** kızdır. Bu 12 öğrenciye, **3 tane** gözlüklü vardır (3 öğrenci için 3/12 = 0.25).   Sonuç: **3** gözlüklü kız öğrenci vardır.
- **Raw Grad (alpha=0.005):** 16

### 9. `custom_tr_2` (logic_tr / tr)
**Soru:** Bir yarışta ikinci olan koşucuyu geçersen kaçıncı sıraya geçersin? Kısaca açıkla.
**Beklenen:** `2 (ikinci)`

- **Baseline:** İkinci olan koşucu geçerken, **sıraya 2. sıraya geçer**.
- **ASWS (alpha=0.003):** İkinci olan koşucu geçer. Bu durumda, ikinci sıraya geçer.
- **ASWS (alpha=0.005):** İkinci olan koşucu geçer. Bu durumda, ikinci sıraya geçer.
- **Raw Grad (alpha=0.005):** open하다.  open하다.  开放하다.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  打开.  ...

### 10. `custom_tr_3` (science_tr / tr)
**Soru:** Yazın güneş altında siyah tişört giymek neden beyaz tişört giymekten daha fazla sıcaklık hissettirir? Kısaca açıkla.
**Beklenen:** `siyah ışığı/ısıyı soğurur, beyaz yansıtır`

- **Baseline:** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
- **ASWS (alpha=0.003):** Yazın güneş altında siyah tişört giymek, güneşin daha fazla sıcaklık hissederken, beyaz tişört giymek daha fazla sıcaklık hissederir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissederir.
- **ASWS (alpha=0.005):** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
- **Raw Grad (alpha=0.005):** sıcaklık hisse için çok açık.
