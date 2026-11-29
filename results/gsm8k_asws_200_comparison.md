# Açık Uçlu Üretim Karşılaştırma Raporu (`Qwen3-0.6B`)

## 1. GSM8K Sayısal Sonuçlar (Serbest Adım Adım Matematik Üretimi)

| Model / Yöntem | Doğru / Toplam | Doğruluk (%) | Süre (sn) |
| :--- | :---: | :---: | :---: |
| **Baseline** | 99 / 200 | **49.50%** | 1124.2s |
| **ASWS-Math (a=0.002)** | 99 / 200 | **49.50%** | 835.22s |

## 2. Özel Sıfır-Kontaminasyon Açık Uçlu Sorular (Yan Yana Çıktılar)

### 1. `custom_math_1` (multi_step_math / en)
**Soru:** A store has 15 apples. They sell 6 apples and then receive a shipment of 12 more apples. How many apples does the store have now? Explain briefly and give the final number.
**Beklenen:** `21`

- **Baseline:** The store starts with 15 apples.   They sell 6 apples, so they have $15 - 6 = 9$ apples left.   Then they receive a shipment of 12 more apples, so they now have $9 + 12 = 21$ apples.    **Final answer:** 21 apples.
- **ASWS-Math (a=0.002):** The store initially has 15 apples. After selling 6, they have 15 - 6 = 9 apples left. Then, they receive 12 more apples, so 9 + 12 = 21 apples. The final number of apples the store has is 21.

### 2. `custom_math_2` (multi_step_math / en)
**Soru:** A train travels at 60 km/h for 2 hours, then slows down to 40 km/h for 3 hours. What is the total distance traveled in kilometers? Give the final number.
**Beklenen:** `240`

- **Baseline:** We are given:  - The train travels at **60 km/h** for **2 hours**. - Then it slows down to **40 km/h** for **3 hours**.  ### Step 1: Calculate distance for the first part $$ \text{Distance} = \text{Speed} \times \text{Time} = 60 \, \text{km/h} \times 2 \, \text{h} = 120 \, \text{km} $$  ### Step 2: Calculate distance for the second part $$ \text{Distance} = 40 \, \text{km/h} \times 3 \, \text{h} = 120 \, \text{km} $$...
- **ASWS-Math (a=0.002):** The total distance traveled is calculated by adding the distances covered in each segment of the journey.   - First segment: 60 km/h * 2 hours = 120 km - Second segment: 40 km/h * 3 hours = 120 km  Total distance = 120 km + 120 km = 240 km  The final number is 240.

### 3. `custom_logic_1` (logic_trap / en)
**Soru:** If 5 machines take 5 minutes to make 5 widgets, how many minutes would it take 100 machines to make 100 widgets? Explain clearly.
**Beklenen:** `5`

- **Baseline:** To solve this problem, we need to understand the relationship between the number of machines, the time taken, and the number of widgets produced.  ### Given: - 5 machines take **5 minutes** to make **5 widgets**.  ### Step 1: Determine the rate of production We can find the rate at which 1 machine produces widgets.  - 5 machines produce 5 widgets in 5 minutes. - So, 1 machine produces 1 widget in 5 minutes.  ### Step...
- **ASWS-Math (a=0.002):** If 5 machines take 5 minutes to make 5 widgets, then the time required for 100 machines to make 100 widgets is 100 minutes. This is because the number of machines and widgets directly affect the time required. Since 5 machines take 5 minutes for 5 widgets, each machine takes 1 minute to produce 1 widget. Therefore, 100 machines would take 100 minutes to produce 100 widgets.

### 4. `custom_logic_2` (logic_trap / en)
**Soru:** Alice is taller than Bob, and Charlie is shorter than Bob. Who is the shortest? Explain in one sentence.
**Beklenen:** `Charlie`

- **Baseline:** Charlie is the shortest.
- **ASWS-Math (a=0.002):** Charlie is the shortest.

### 5. `custom_science_1` (science_reasoning / en)
**Soru:** Two identical ice cubes are placed at room temperature: one on a metal plate and one on a wooden cutting board. Which one melts faster and why?
**Beklenen:** `metal (higher thermal conductivity)`

- **Baseline:** Two identical ice cubes placed on a **metal plate and a wooden cutting board** at room temperature will **melte faster** on the **metal plate**.  ### Why?  - **Metal plates** are conductive, which means they can transfer heat more efficiently to the environment. This allows the ice cubes to absorb heat more quickly, leading to faster melting. - **Wooden cutting boards** are generally less conductive than metal, so th...
- **ASWS-Math (a=0.002):** The ice cubes on the wooden cutting board will melt faster than those on the metal plate. This is because the wooden cutting board has a higher thermal conductivity than the metal plate. Thermal conductivity is a measure of how well a material conducts heat. A higher thermal conductivity means that the wooden board can transfer heat more efficiently to the ice cubes, causing them to melt more quickly. The metal plate...

### 6. `custom_science_2` (science_reasoning / en)
**Soru:** Why does water boil at a lower temperature on top of a high mountain than at sea level?
**Beklenen:** `lower atmospheric pressure`

- **Baseline:** Water boils at a lower temperature on top of a high mountain than at sea level because of **lower atmospheric pressure** at higher elevations. Here's why:  ### 1. **Atmospheric Pressure Decreases with Height**    - At higher altitudes, the air pressure is less than at sea level.    - This means that the vapor pressure of water (the pressure of water vapor in the air) is also lower.  ### 2. **Boiling Point of Water** ...
- **ASWS-Math (a=0.002):** The temperature at which water boils is determined by the atmospheric pressure. At higher altitudes, the atmospheric pressure is lower, which means that the boiling point of water is lower. This is because the pressure is reduced, which in turn lowers the boiling point. For example, at sea level, the atmospheric pressure is about 1 atm, and at a high altitude, it's much less, so water boils at a lower temperature.

### 7. `custom_code_1` (code_reasoning / en)
**Soru:** What does the following Python code print?

x = [1, 2, 3, 4]
y = [i * 2 for i in x if i % 2 == 0]
print(sum(y))
**Beklenen:** `12`

- **Baseline:** Let's walk through the code step by step:  ```python x = [1, 2, 3, 4] y = [i * 2 for i in x if i % 2 == 0] print(sum(y)) ```  ### Step-by-step:  1. `x = [1, 2, 3, 4]` — a list of integers. 2. `y = [i * 2 for i in x if i % 2 == 0]` — creates a new list `y` by multiplying each element of `x` that satisfies `i % 2 == 0` by 2.    - Elements: `1` → `1*2 = 2`, `2` → `2*2 = 4`, `3` → `3*2 = 6`, `4` → `4*2 = 8`    - So, `y =...
- **ASWS-Math (a=0.002):** The code prints:  ``` 10 ```  The sum of the even elements in the list `x` is 10.

### 8. `custom_tr_1` (multi_step_math_tr / tr)
**Soru:** Bir sınıfta 24 öğrenci var. Öğrencilerin yarısı kız, kızların ise üçte biri gözlüklüdür. Sınıfta kaç tane gözlüklü kız öğrenci vardır? Adım adım çöz.
**Beklenen:** `4`

- **Baseline:** Bir sınıfta 24 öğrenci var. Yarısı kız, yani **12 öğrenci** kızdır.   Kızların üçte biri gözlüklüdür. Bu durumda, **12 öğrenci**'den **3**'ün 1/3'ü gözlüklüdür.  **12 öğrenci'nden 3'ün 1/3'ü** gözlüklü:  $$ \frac{1}{3} \times 12 = 4 $$  **Sonuç:** Sınıfta **4 tane** gözlüklü kız öğrenci vardır.
- **ASWS-Math (a=0.002):** Bir sınıfta 24 öğrenci var. Yarısı kız, yani 12 öğrenci vardır. Kızların üçte biri gözlüklüdür. Bu durumda, 12 öğrenciye 3/12 = 1/4 = 0.25 oranında gözlüklü olur. Bu durumda, 12 öğrenciye 3 öğrenci gözlüklü olur. Sınıfta 3 tane gözlüklü kız öğrenci vardır. Adım adım çöz: 24 öğrenci, yarısı 12, 12 öğrenciye 3/12 = 1/4 = 0.25, 12*3=3.

### 9. `custom_tr_2` (logic_tr / tr)
**Soru:** Bir yarışta ikinci olan koşucuyu geçersen kaçıncı sıraya geçersin? Kısaca açıkla.
**Beklenen:** `2 (ikinci)`

- **Baseline:** İkinci olan koşucu geçerken, **sıraya 2. sıraya geçer**.
- **ASWS-Math (a=0.002):** İkinci olan koşucu geçer. Bu durumda, ikinci sıraya geçer.

### 10. `custom_tr_3` (science_tr / tr)
**Soru:** Yazın güneş altında siyah tişört giymek neden beyaz tişört giymekten daha fazla sıcaklık hissettirir? Kısaca açıkla.
**Beklenen:** `siyah ışığı/ısıyı soğurur, beyaz yansıtır`

- **Baseline:** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
- **ASWS-Math (a=0.002):** Yazın güneş altında siyah tişört giymek, beyaz tişört giymekten daha fazla sıcaklık hissettirir. Bu nedenle, siyah tişört giymek daha fazla sıcaklık hissettirir.
