# MediTrace Demo Test Cases

Curated test inputs and verified expected outputs for live demos (with `USE_REAL_LLM=False` using **RxNav RxNorm** for drug validation, **OpenFDA Drug Labels** for prescribing warnings, and **OpenFDA FAERS** for adverse event reports).

> **Note:** OpenFDA adverse event counts and product labels update over time as FDA publishes new data, so top reactions or severity tiers may evolve slightly on future runs. All inputs below use drug names of 5+ letters so the local extractor (`extract_drugs_deterministic`) captures them cleanly.

---

## 1. 🔴 Major Risk Cases (`## See a doctor today`)

| Input (Copy-Paste) | Expected Risk Level | Expected Evidence Source | Expected Highlights |
| :--- | :--- | :--- | :--- |
| `Sildenafil, Nitroglycerin` | 🔴 Major | `OpenFDA Label & OpenFDA FAERS` | Nitroglycerin FDA label contraindication for PDE-5 inhibitors (`sildenafil`); FAERS reactions include *Dyspnoea, Chest Pain, Pyrexia*. |
| `Clarithromycin, Simvastatin` | 🔴 Major | `OpenFDA Label & OpenFDA FAERS` | Clarithromycin FDA label contraindication; FAERS reactions include *Drug Interaction, Rhabdomyolysis, Drug Ineffective*. |
| `Fluoxetine, Tramadol` | 🔴 Major | `OpenFDA Label & OpenFDA FAERS` | Fluoxetine FDA label warnings/cautions match; FAERS reactions include *Headache, Acute Kidney Injury, Drug Interaction*. |
| `Spironolactone, Lisinopril` | 🔴 Major | `OpenFDA Label & OpenFDA FAERS` | Spironolactone FDA label drug interactions (serum potassium monitoring with ACE inhibitors); FAERS reactions include *Acute Kidney Injury, Chronic Kidney Disease, Fatigue*. |
| `Omeprazole, Clopidogrel` | 🔴 Major | `OpenFDA Label & OpenFDA FAERS` | Omeprazole FDA label drug interactions (CYP2C19 substrate `clopidogrel`); FAERS reactions include *Chronic Kidney Disease, Dyspnoea, Acute Kidney Injury*. |
| `Amlodipine, Simvastatin` | 🔴 Major | `OpenFDA Label & OpenFDA FAERS` | Amlodipine FDA label drug interactions (*Do not exceed doses greater than 20 mg daily of simvastatin*); FAERS reactions include *Fatigue, Diarrhoea, Nausea*. |
| `Gabapentin, Alprazolam` | 🔴 Major | `OpenFDA FAERS` | Serious reaction keyword (`kidney`) detected in FAERS (*Fatigue, Chronic Kidney Disease, Pain*). |

---

## 2. 🟡 Moderate Risk Cases (`## Watch out for`)

### With Official FDA Label + FAERS Evidence
| Input (Copy-Paste) | Expected Risk Level | Expected Evidence Source | Expected Highlights |
| :--- | :--- | :--- | :--- |
| `Fluconazole, Amiodarone` | 🟡 Moderate | `OpenFDA Label & OpenFDA FAERS` | Fluconazole FDA label drug interactions (QT prolongation with amiodarone); FAERS reactions include *Drug Interaction, Atrial Fibrillation, Pneumonia*. |
| `Allopurinol, Azathioprine` | 🟡 Moderate | `OpenFDA Label & OpenFDA FAERS` | Allopurinol FDA label drug interactions (*Reduce mercaptopurine or azathioprine dose*); FAERS reactions include *Off Label Use, Drug Ineffective, Drug Interaction*. |
| `Lithium, Furosemide` | 🟡 Moderate | `OpenFDA Label & OpenFDA FAERS` | Furosemide FDA label drug interactions (diuretics reduce lithium renal clearance); FAERS reactions include *Drug Interaction, Toxicity To Various Agents, Acute Kidney Injury*. |
| `Metronidazole, Warfarin` | 🟡 Moderate | `OpenFDA Label & OpenFDA FAERS` | Metronidazole FDA label drug interactions (potentiates anticoagulant effect of warfarin); FAERS reactions include *Nausea, Abdominal Pain, Sepsis*. |

### FAERS Co-Report Signal Only (Unproven Causation)
| Input (Copy-Paste) | Expected Risk Level | Expected Evidence Source | Expected Highlights |
| :--- | :--- | :--- | :--- |
| `Levothyroxine, Cetirizine` | 🟡 Moderate | `OpenFDA FAERS` | No FDA label interaction; FAERS reports exist without proven causation (*Fatigue, Diarrhoea, Nausea*). |
| `Montelukast, Loratadine` | 🟡 Moderate | `OpenFDA FAERS` | No FDA label interaction; FAERS reports exist without proven causation (*Dyspnoea, Drug Ineffective, Fatigue*). |
| `Finasteride, Famotidine` | 🟡 Moderate | `OpenFDA FAERS` | Serious keyword (`death`, low frequency) in FAERS (*Fatigue, Diarrhoea, Death*). |
| `Tamsulosin, Rosuvastatin` | 🟡 Moderate | `OpenFDA FAERS` | No FDA label interaction; FAERS reports exist without proven causation (*Fatigue, Dyspnoea, Off Label Use*). |
| `Buspirone, Albuterol` | 🟡 Moderate | `OpenFDA FAERS` | No FDA label interaction; FAERS reports exist without proven causation (*Dyspnoea, Fatigue, Nausea*). |

---

## 3. 🟢 Safe Cases (`## What looks safe`)

| Input (Copy-Paste) | Expected Risk Level | Expected Outcome |
| :--- | :--- | :--- |
| `Metformin, Lumasiran` | 🟢 Safe | Both validated via RxNav (`2` medications checked); `0` label interactions and `0` FAERS co-reports → renders **Everything looks safe**. |
| `Cetirizine, Lumasiran` | 🟢 Safe | Both validated via RxNav (`2` medications checked); `0` label interactions and `0` FAERS co-reports → renders **Everything looks safe**. |

---

## 4. Multi-Drug Stress Test

* **Input:** `Amiodarone, Digoxin, Furosemide, Potassium`
* **Expected Overall Risk Level:** 🔴 Major (`6` interaction cards across all 6 pairs)
* **Expected Breakdown:**
  * **Major (`4` pairs):**
    * `Amiodarone & Digoxin` (`OpenFDA Label & OpenFDA FAERS`) — Amiodarone FDA label negative chronotropes warning + *Atrial Fibrillation, Dyspnoea, Dizziness*
    * `Furosemide & Potassium` (`OpenFDA Label & OpenFDA FAERS`) — Furosemide FDA label serum potassium / creatinine warning + *Dyspnoea, Fatigue, Diarrhoea*
    * `Amiodarone & Furosemide` (`OpenFDA FAERS`) — Serious keyword (`kidney`) + *Dyspnoea, Atrial Fibrillation, Acute Kidney Injury*
    * `Amiodarone & Potassium` (`OpenFDA FAERS`) — Serious keyword (`death`) + *Dyspnoea, Nausea, Atrial Fibrillation*
  * **Moderate (`2` pairs):**
    * `Digoxin & Potassium` (`OpenFDA Label & OpenFDA FAERS`) — Digoxin FDA label interaction match + *Dyspnoea, Nausea, Diarrhoea*
    * `Digoxin & Furosemide` (`OpenFDA FAERS`) — FAERS co-reports (*Dyspnoea, Atrial Fibrillation, Fatigue*)

---

## 5. Edge Cases & Fail-Safe Demos

| Scenario | How to Trigger | Expected Result |
| :--- | :--- | :--- |
| **Non-drug filtering** | `Metformin, Pizza` | RxNav filters out `pizza`; checks only `Metformin` (`0` pairs) → 🟢 Safe. |
| **Invalid / empty input** | `12345` or `,,,` | Returns prompt asking for valid medication names (`I could not detect any valid medications...`). |
| **Offline / API outage** | Run `python scratch_test_offline.py` | ⚪ Incomplete — renders `⚠️ Analysis Incomplete` instead of falsely marking medications as safe. |
