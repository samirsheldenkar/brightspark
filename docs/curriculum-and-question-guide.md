# BrightSpark 11+ — Year 4 Curriculum Alignment & Item-by-Item Question Guide

This guide documents all **32 Year 4 skills** (plus the statutory **Multiplication Tables Check** preset) implemented in BrightSpark 11+, detailing what each question type tests across Levels 1–3, which misconceptions it diagnoses, and how it maps directly to the **UK Department for Education (DfE) Key Stage 2 National Curriculum**, **GL Assessment 11+**, and the **ISEB Common Pre-Tests**.

---

## 1. Curriculum Philosophy & 11+ Exam Context

### Why Year 4 Matters for the 11+
In England, most grammar-school **GL Assessment 11+** exams are sat in **September of Year 6** (the very start of the school year), and **ISEB Common Pre-Tests** for independent senior schools are typically sat in **Autumn/Winter of Year 6**. Consequently, both exam boards test National Curriculum Maths and English up to the **end of Year 5** (not Year 6), alongside Verbal Reasoning (VR) and Non-Verbal / Spatial Reasoning (NVR) which are not taught in state primary schools.

Year 4 is therefore the **foundation year**:
1. **Complete mastery of the DfE Year 4 Programme of Study** in Maths (including rapid recall of all $12 \times 12$ times tables for the statutory June Year 4 Multiplication Tables Check) and Lower Key Stage 2 (Years 3–4) English.
2. **Early, calm fluency in core VR & NVR mechanics** (word logic, hidden words, alphabet shifts, number sequences, 2D shape rules, reflections, and chiral rotations) before introducing speed pressure in Year 5.

### The Curriculum Ceiling Rule
BrightSpark enforces an automated **Curriculum Ceiling Rule** in its question validator (`backend/app/generators/base.py`):
- **Level 1 (Foundation)** and **Level 2 (Secure Year 4)** strictly remain inside the statutory Year 4 / Lower KS2 curriculum — never leaking Year 5/6 material even during anti-repeat spillover.
- **Level 3 (11+ Stretch)** deepens Year 4 concepts into multi-step 11+ problem solving and, where explicitly appropriate, introduces a small number of clearly labelled **`Year 5 Stretch`** items (`metadata.stretch_year: "Y5"`), visually badged in the UI and Parent Attempt Replay so parents always know when a child is working above Year 4 expectations.

### Coverage Summary (32 Year 4 Skills + MTC)

| Subject | Skills | Interaction Types | Content Volume / Generation |
| :--- | :---: | :--- | :--- |
| **Mathematics** | 12 + MTC preset | 7 `numeric`, 5 `mcq` (5-option) | 100% procedural seeded generators + programmatic SVGs |
| **English** | 8 | 8 `mcq` (4–5 options; fixed A–E for Spot the Mistake) | 219 curated language items + 8 original UK passages (64 comprehension Qs) |
| **Verbal Reasoning** | 6 | 6 `mcq` (5-option) | Procedural codes/sequences + curated word groups, 45 compound pairs (+151 compound allow-list), 48 boundary-verified hidden words |
| **Non-Verbal & Spatial** | 6 | 6 `mcq` (5-option SVG) | 100% procedural SVG generators with symmetry-normalized uniqueness |

---

## 2. Mathematics (12 Year 4 Skills + DfE MTC Preset)

All 12 skills map onto the **DfE Year 4 Mathematics Programme of Study** (Number & Place Value, Addition & Subtraction, Multiplication & Division, Fractions & Decimals, Measurement, Geometry — Properties of Shapes, Geometry — Position & Direction, Statistics) and prepare directly for GL Assessment Maths and ISEB Common Pre-Tests Mathematics.

### Special Preset: DfE Year 4 Multiplication Tables Check (MTC)
- **Trigger:** Subject card **MTC Tables (`25 × 6s`)** on the Home screen (`preset: "mtc"`, locked to `maths.times_tables_inverse`).
- **Format:** **25 unique multiplication facts** from the `2 × 2` to `12 × 12` tables (pure multiplication, regardless of current mastery level), **6 seconds per item** (+ 2s server network grace), **3-second pause** between items, auto-focused numeric input, blank/late answers logged as `mtc_time_out`.
- **Curriculum Reference:** Directly mirrors the statutory Standards and Testing Agency (STA) *Year 4 Multiplication Tables Check Assessment Framework* (25 questions, 6s answer window, 3s pause, sat on-screen in June of Year 4).

---

### 2.1 `maths.times_tables_inverse` — Times Tables & Inverse Division
- **Interaction:** `numeric` (plus fixed 3-option `<`, `=`, `>` `mcq` for relational comparisons) | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Core tables (`2, 3, 4, 5, 10 × 2..10`) — direct multiplication and exact inverse division.
  - **L2:** Full upper tables (`6..12 × 3..12`) — multiplication, exact division, missing-factor equations (`? × a = c`), and **relational `<, =, >` expression comparisons** without calculating (repeated addition vs. near-multiples like `8+8+8+8+8 □ 8×6−8`, `× 0`, `× 1`, and distributive splits).
  - **L3:** Mental 2-digit × 1-digit partitioning (`12..39 × 3..8`), **multiplying three numbers together** via associative pairing (`4 × 7 × 5`), **2-digit ÷ 1-digit exact division** (`84 ÷ 4`), relational `<, =, >` comparisons, and missing-divisor equations (`c ÷ ? = a`).
- **Diagnostic Tags:** `off_by_one_table`, `wrong_operation_add_sub`, `multiply_by_zero_error`, `relational_comparison_error`, `mtc_time_out` (in MTC mode), `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Multiplication & Division* ("recall multiplication and division facts for multiplication tables up to 12 × 12"; "use place value, known and derived facts to multiply and divide mentally, including: multiplying by 0 and 1; dividing by 1; multiplying together three numbers").

### 2.2 `maths.place_value_rounding` — Place Value & Rounding
- **Interaction:** `mcq` (5 options) | **Visuals:** **Number Line SVG** with evenly spaced tick pointers, two anchor values, and point `P` | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Rounding 3- and 4-digit numbers (`120–4,890`) to the nearest `10` or `100`, **number lines** (deducing step sizes of `10, 50, 100`), and **1,000 more / less**.
  - **L2:** Rounding 4-digit numbers (`1,200–9,499`) to the nearest `1,000`, **number lines to 10,000** (unlabelled intervals of `250, 500, 1,000`, e.g., `3,500 ... P ... 9,500`), **flexible partitioning** (`4,320 = 3,000 + ? + 20`), and **Roman numerals up to 100** (`I` to `C`, including subtractive pairs `IV, IX, XL, XC`).
  - **L3:** Counting backwards through zero with **negative temperature contexts**, **negative-crossing number lines**, and **5-digit place value** (`10,000–99,999`, tagged **`Year 5 Stretch`**).
- **Diagnostic Tags:** `rounded_wrong_direction`, `rounded_wrong_place`, `number_line_interval_error`, `roman_numeral_order`, `wrong_operation_add_sub`, `column_regrouping_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Number & Place Value* ("find 1,000 more or less than a given number"; "identify, represent and estimate numbers using different representations"; "round any number to the nearest 10, 100 or 1,000"; "read Roman numerals to 100 (I to C)"; "count backwards through zero to include negative numbers").

### 2.3 `maths.fractions_of_amounts` — Fractions of Amounts
- **Interaction:** `numeric` | **Exam Boards:** GL, ISEB
- **Level Progression:** Answer-first construction guarantees clean integer solutions.
  - **L1:** Unit fractions (`1/2, 1/3, 1/4, 1/5, 1/10`) of whole quantities.
  - **L2:** Non-unit fractions (`2/3` up to `9/10`) of whole quantities.
  - **L3:** Two-step **remaining-fraction word problems** (e.g., *"gives 3/8 of 48 stickers away — how many left?"*).
- **Diagnostic Tags:** `unit_fraction_only`, `inverted_fraction_step`, `forgot_second_step`, `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Fractions* ("solve problems involving increasingly harder fractions to calculate quantities, and fractions to divide quantities, including non-unit fractions where the answer is a whole number"). Two-step remainder fraction problems appear regularly on GL Maths papers.

### 2.4 `maths.elapsed_time` — Elapsed Time & Clocks
- **Interaction:** `mcq` (5 options) | **Visuals:** **Analogue Clock Face SVG** (hour & minute hands) | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** **Reading analogue clocks** to the nearest 5 minutes (with morning/afternoon `am`/`pm` conversion) and 12-hour forward duration in 5–15 minute steps.
  - **L2:** **Converting analogue clocks to 24-hour digital time** (afternoon/evening) and multi-hour journeys crossing the hour boundary and **am/pm midday transitions**.
  - **L3:** **24-hour timetable** multi-leg journeys (`leg 1 + stop + leg 2`).
- **Diagnostic Tags:** `analogue_clock_hand_error`, `base_100_time_error` (treating 1 hour as 100 minutes), `elapsed_time_direction`, `am_pm_confusion`, `forgot_second_step`.
- **Curriculum & 11+ Link:** DfE Y4 *Measurement* ("read, write and convert time between analogue and digital 12- and 24-hour clocks"; "solve problems involving converting from hours to minutes"). Timetable and clock-conversion questions are among the highest-frequency 11+ Maths items.

### 2.5 `maths.perimeter_area` — Perimeter & Area
- **Interaction:** `numeric` (`cm` / `cm²` unit badge) | **Visuals:** Programmatic rectangle, 1 cm² rectilinear grid, and L-shape SVGs | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Perimeter of labelled rectangles and **area by counting 1 cm² squares** on a grid (including notched rectilinear shapes).
  - **L2:** Missing rectangle side from perimeter (`half-perimeter − length`) and **L-shaped rectilinear perimeter** requiring deduction of two unlabelled inner edges.
  - **L3 (`Year 5 Stretch`):** Formula-based rectangle area (`length × width`), missing side from area (`area ÷ length`), and compound **L-shape area** by splitting into two rectangles.
- **Diagnostic Tags:** `perimeter_area_confusion`, `forgot_all_four_sides`, `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Measurement* ("measure and calculate the perimeter of a rectilinear figure in centimetres and metres"; "find the area of rectilinear shapes by counting squares"). Formula-based compound area is explicitly deferred to Level 3 with a `Year 5 Stretch` tag per DfE Year 5 Measurement.

### 2.6 `maths.money_word_problems` — UK Money Word Problems
- **Interaction:** `numeric` (`£` prefix; accepts `£2.45`, `2.45`, or `245p`) | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Mixed `£` and `p` two-item total and change from a £5 note.
  - **L2:** Multi-item shopping (`qty × unit price + extra item`) and change from a £10 note.
  - **L3:** Multi-buy **pack vs. single-item unit-price savings** across multiple packs.
- **Diagnostic Tags:** `money_pounds_pence_error`, `forgot_second_step`, `wrong_change_subtraction`, `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Measurement* ("estimate, compare and calculate different measures, including money in pounds and pence"). Multi-buy value comparisons are classic GL & ISEB 11+ worded problems.

### 2.7 `maths.four_operations` — Four Operations & Correspondence
- **Interaction:** `numeric` (plus 5-option `mcq` for reversed-`=` missing-number facts) | **Visuals:** White Rose / Atom style **Bar Model SVG** (part–whole, equal-parts & three-part) | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Formal **4-digit column addition/subtraction**, **mental & 1-step contextual subtraction** of multiples of 10 (`178 − 50`, `626 − 50`), **reversed-equals missing-number facts** (`30 = 90 − ?`, `80 = ? + 30`), **part–whole bar models**, and **factor pairs** (`f1 × ? = n`).
  - **L2:** **3-digit × 1-digit short multiplication**, **mental addition/subtraction using rounding & compensation** (`347 + 199`, `512 − 99`), **equal-parts multiplicative bar models**, **3-digit reversed-equals equations** (`240 = 610 − ?`), **inverse-operation checks**, and **missing-digit column puzzles** (`□`).
  - **L3:** **Correspondence / combination problems** (e.g., *"5 hats × 4 scarves = 20 outfits"*), **three-part two-step bar models**, and two-step hall-seating problems (`rows × per_row ± extra`).
- **Diagnostic Tags:** `column_regrouping_error`, `reversed_equals_error`, `bar_model_part_whole_error`, `compensation_adjustment_error`, `forgot_second_step`, `wrong_operation_add_sub`, `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Addition & Subtraction* (up to 4 digits, inverse checks, two-step problems) and *Multiplication & Division* ("recognise and use factor pairs", "multiply two-digit and three-digit numbers by a one-digit number using formal written layout", "solve integer scaling problems and harder correspondence problems").

### 2.8 `maths.fractions_decimals` — Fractions & Decimals
- **Interaction:** `mcq` (5 options) | **Visuals:** Two-row **Fraction Wall SVG** | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Equivalent fractions using a fraction-wall SVG (`a/b = ?/d`), plus **bidirectional fraction ↔ decimal conversion** for tenths (`1/10–9/10`), hundredths (`1/100–99/100`), and key Year 4 facts (`1/4 = 0.25`, `1/2 = 0.5`, `3/4 = 0.75`) with plausible simple-fraction & place-value distractors.
  - **L2:** Adding & subtracting **same-denominator fractions**, **subtracting a fraction from 1 whole** (`1 − 3/8 = 5/8`), and **dividing 1- or 2-digit numbers by 10 and 100** into tenths/hundredths.
  - **L3:** Comparing 2-decimal-place numbers (targeting `3.39 > 3.4`), **making 1 whole with hundredths** (`0.63 + ? = 1`, targeting `0.47`), rounding 1-decimal-place numbers to the nearest whole number, and **decimal money addition & change** with regrouping across `£1.00`.
- **Diagnostic Tags:** `equivalent_fraction_error`, `decimal_place_value_error`, `decimal_bond_to_one_error`, `column_regrouping_error`, `money_pounds_pence_error`, `wrong_change_subtraction`, `wrong_operation_add_sub`.
- **Curriculum & 11+ Link:** DfE Y4 *Fractions (including Decimals)* — covers every statutory Year 4 bullet (equivalent fraction families, add/subtract same denominator, tenths/hundredths, ÷10 and ÷100, decimal equivalents of ¼, ½, ¾, bonds to 1 whole, round 1dp, compare up to 2dp, solve simple measure and money problems involving fractions and decimals to 2dp).

### 2.9 `maths.measures_conversion` — Measures & Unit Conversion
- **Interaction:** `numeric` (unit-tolerant grading) | **Visuals:** **Measuring Jug Scale SVG** | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Bidirectional whole-number metric conversions (`km ↔ m`, `m ↔ cm`, `cm ↔ mm`, `kg ↔ g`, `l ↔ ml`).
  - **L2:** **Reading calibrated measuring-jug scales** (interpolating minor tick intervals) and **time-unit conversions** (`hours → minutes`, `minutes → seconds`, `weeks + days → days`).
  - **L3:** Two-step measure problems (`ribbon cut in cm`, `glasses poured in ml`, `parcel mass removed in g`) and **mixed-unit comparisons** (e.g., `2 m 45 cm` vs `2,180 cm` difference).
- **Diagnostic Tags:** `wrong_unit_conversion_factor`, `scale_interval_misread`, `forgot_second_step`, `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Measurement* ("convert between different units of measure [for example, kilometre to metre; hour to minute]"). Reading unlabelled minor scale divisions is a high-yield GL/ISEB Maths skill.

### 2.10 `maths.shape_angles_symmetry` — Shapes, Angles & Symmetry
- **Interaction:** `mcq` (5 options — text or SVG grid options) | **Visuals:** Rotated polygons with equal-side tick marks & right-angle squares, single/triple angle diagrams with randomised arm lengths, 6×4 mirror-line symmetry completion grids | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Classify **triangles** (`Equilateral`, `Isosceles`, `Right-angled`, `Scalene` — mathematically exclusive distractor sets) and **quadrilaterals** (`Square`, `Rectangle`, `Rhombus`, `Parallelogram`, `Trapezium`) in varied orientations using the *"most exact name"* convention.
  - **L2:** Classify **acute, right, and obtuse angles** (presented at rotated base orientations) and **order three angles P, Q, R from smallest to largest** where arm lengths are deliberately randomised so learners compare turn size rather than line length.
  - **L3:** Count **lines of symmetry** in rotated 2D shapes (`0` to `6`, testing classic traps like rectangle diagonals = NOT symmetry lines) and **complete a symmetrical shaded pattern** across a dotted vertical mirror line (SVG option cards).
- **Diagnostic Tags:** `shape_property_confusion`, `angle_type_confusion`, `angle_size_order_error`, `symmetry_line_miscount`, `translated_not_reflected`, `wrong_mirror_axis`.
- **Curriculum & 11+ Link:** DfE Y4 *Geometry — Properties of Shapes* (every statutory Year 4 objective: classify quadrilaterals & triangles, identify acute/obtuse angles and compare/order up to two right angles, identify lines of symmetry in shapes in different orientations, complete a simple symmetric figure with respect to a specific line of symmetry).

### 2.11 `maths.coordinates_translation` — Coordinates & Translation
- **Interaction:** `mcq` (5 options; fixed `P–T` order for point location) | **Visuals:** 0–6 first-quadrant **Coordinate Grid SVG** | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Read coordinates `(x, y)` of a plotted point `P` AND reverse task: identify which labelled point (`P, Q, R, S, T`) lies at `(x, y)` (with `(y, x)` always placed as a swapped-axis trap).
  - **L2:** **Translate** a point left/right and up/down on the grid and find its new coordinates.
  - **L3:** Find the **missing 4th vertex `D`** to complete an axis-aligned rectangle from three plotted corners `A, B, C`.
- **Diagnostic Tags:** `swapped_xy_coordinates`, `wrong_translation_direction`, `scale_interval_misread`.
- **Curriculum & 11+ Link:** DfE Y4 *Geometry — Position & Direction* ("describe positions on a 2-D grid as coordinates in the first quadrant"; "describe movements between positions as translations of a given unit to the left/right and up/down"; "plot specified points and draw sides to complete a given polygon").

### 2.12 `maths.data_handling` — Charts, Tables & Time Graphs
- **Interaction:** `numeric` | **Visuals:** **Pictogram SVG** (with whole & half circles + key), **Bar Chart SVG**, **Two-Way Table SVG**, and **Continuous Time Graph SVG** | **Exam Boards:** GL, ISEB
- **Level Progression:**
  - **L1:** Read a **pictogram** (keys of `2`, `4`, or `10`, including half-circle symbols) or read a **bar chart** (scale steps of `2` or `5`).
  - **L2:** **Two-way tables** (row totals, column differences, two-day sums) and **bar chart comparison / sum / difference** questions (scale steps of `4`, `5`, or `10`).
  - **L3:** **Continuous time graphs** (temperature over the day) — reading peak values, total rise, and rise/drop between two specific times.
- **Diagnostic Tags:** `scale_interval_misread`, `wrong_operation_add_sub`, `numeric_calculation_error`.
- **Curriculum & 11+ Link:** DfE Y4 *Statistics* ("interpret and present discrete and continuous data using appropriate graphical methods, including bar charts and time graphs"; "solve comparison, sum and difference problems using information presented in bar charts, pictograms, tables and other graphs").

---

## 3. English (8 Year 4 Skills)

All 8 skills map onto the **DfE Lower Key Stage 2 (Years 3 & 4) English Programme of Study** (Reading Comprehension, Appendix 1 Spelling, Appendix 2 Vocabulary, Grammar & Punctuation) and directly mirror **GL Assessment English** (Comprehension, Spelling/Punctuation/Grammar "Spot the Mistake" & cloze) and **ISEB Common Pre-Tests English** (Reading Comprehension, Sentence Completion, Spelling & Punctuation).

Anti-repeat session tracking (`exclude_item_keys` / `exclude_question_ids`) ensures 30-question single-skill sessions repeat zero items at every difficulty level.

### 3.1 `english.synonyms_antonyms` — Synonyms & Antonyms
- **Bank Size:** **60 curated items** (`backend/content/english/word_banks.yaml`) | **Interaction:** `mcq` (5 options)
- **Level Progression:** L1 everyday KS2 vocabulary → L2 richer Year 4 literary adjectives/verbs → L3 precise 11+ vocabulary (e.g., *reluctant, scarce, tranquil, timid, abolish*) with antonym-trap and near-sound distractors.
- **Diagnostic Tags:** `opposite_meaning_trap`, `near_sound_word`, `wrong_word_class`.
- **Curriculum & 11+ Link:** DfE LKS2 Reading ("discussing words and phrases that capture the reader's interest and imagination"; vocabulary breadth). Synonyms and antonyms are tested heavily in both GL English and GL/ISEB Verbal Reasoning.

### 3.2 `english.homophones` — Homophones in Context
- **Bank Size:** **33 curated items** (30 in-band Y3/4 + 3 tagged **`Year 5 Stretch`** at L3, e.g., `advice/advise`, `practise/practice`) | **Interaction:** `mcq` (4–5 options)
- **Level Progression:** L1 core Y3/4 homophones (`there/their/they're`, `here/hear`, `sea/see`, `peace/piece`) → L2 harder Y3/4 pairs (`accept/except`, `affect/effect`, `weather/whether`, `who's/whose`, `brakes/breaks`, `groan/grown`) → L3 tricky near-homophones and Y5/6 statutory stretch pairs.
- **Diagnostic Tags:** `homophone_confusion`.
- **Curriculum & 11+ Link:** DfE *English Appendix 1: Spelling (Years 3 and 4)* — explicitly mandates the statutory Year 3/4 homophones and near-homophones list (`accept/except`, `berry/bury`, `brake/break`, `fair/fare`, `grate/great`, `groan/grown`, `here/hear`, `heel/heal/he'll`, `knot/not`, `mail/male`, `main/mane`, `meat/meet`, `medal/meddle`, `missed/mist`, `peace/piece`, `plain/plane`, `rain/rein/reign`, `scene/seen`, `weather/whether`, `whose/who's`).

### 3.3 `english.word_classes` — Word Classes (Parts of Speech)
- **Bank Size:** **30 curated items** (`word_banks.yaml`) | **Interaction:** `mcq` (5 options)
- **Level Progression:** L1 nouns, verbs, adjectives, adverbs → L2 prepositions, conjunctions, pronouns, determiners → L3 **context-dependent dual-class words** (e.g., *"light"* as noun vs verb vs adjective; fronted adverbials; possessive pronouns vs determiners).
- **Diagnostic Tags:** `wrong_word_class`.
- **Curriculum & 11+ Link:** DfE *English Appendix 2 (Year 4 terminology)*: **determiner, pronoun, possessive pronoun, adverbial**, building on Year 3 **preposition, conjunction, word family, prefix, clause, subordinate clause**.

### 3.4 `english.apostrophes_punctuation` — Apostrophes & Punctuation
- **Bank Size:** **30 curated items** (`word_banks.yaml`) | **Interaction:** `mcq` (5 options)
- **Level Progression:** L1 contractions (`don't`, `won't`, `they've`) & singular possessive apostrophes (`the dog's bowl`) vs. plain plurals → L2 **plural possessive apostrophes** (`the girls' coats`, `the children's toys`), `its` vs `it's`, and **commas after fronted adverbials** → L3 **direct speech punctuation** (inverted commas, comma/question mark inside closing quotes, reporting clauses).
- **Diagnostic Tags:** `plural_apostrophe_error`, `contraction_vs_possession`, `missing_speech_punctuation`, `misplaced_comma`.
- **Curriculum & 11+ Link:** DfE *English Appendix 2 (Year 4)* ("Use of inverted commas and other punctuation to indicate direct speech"; "Apostrophes to mark plural possession"; "Use of commas after fronted adverbials"). Directly mirrors GL English Punctuation & ISEB SPaG questions.

### 3.5 `english.comprehension_retrieval` — Comprehension: Fact Retrieval
- **Bank Size:** **32 retrieval questions** across **8 original UK Year 4 passages** (`5 fiction, 2 non-fiction, 1 poetry` in `backend/content/english/passages.yaml`) | **Interaction:** `mcq` (5 options) with `PassageBlock` (numbered lines/paragraphs)
- **Level Progression:** L1 single-fact direct scan → L2 detail discrimination across paragraphs (e.g., distinguishing Saturday vs Sunday, lock number vs metres lifted) → L3 multi-detail retrieval (*"Which TWO things..."*) and **"Which of these is NOT true according to paragraph X?"** verification.
- **Diagnostic Tags:** `literal_misread`, `over_inference`.
- **Curriculum & 11+ Link:** DfE LKS2 Reading Comprehension ("retrieve and record information from non-fiction"; checking understanding across fiction, non-fiction, and poetry). Mirrors GL/ISEB literal comprehension questions with line/paragraph referencing.

### 3.6 `english.comprehension_inference` — Comprehension: Inference & Meaning
- **Bank Size:** **32 questions** (`16 inference`, `8 vocab_in_context`, `8 summary`) across the same 8 UK passages | **Interaction:** `mcq` (5 options) with `PassageBlock`
- **Level Progression:** L1 straightforward character motive/feeling inference → L2 **vocabulary in context** (e.g., *frayed, miniature, twilight, surged, grandest*) & paragraph main idea → L3 figurative language interpretation, nuanced motive inference, and **whole-passage summarising**.
- **Diagnostic Tags:** `over_inference`, `wrong_context_meaning`, `detail_not_main_idea`, `literal_misread`, `near_sound_word`.
- **Curriculum & 11+ Link:** DfE LKS2 Reading Comprehension ("drawing inferences such as inferring characters' feelings, thoughts and motives from their actions, and justifying inferences with evidence"; "identifying main ideas drawn from more than one paragraph and summarising these"; "explaining the meaning of words in context").

### 3.7 `english.spelling_patterns` — Spelling Rules & GL "Spot the Mistake"
- **Bank Size:** **36 curated items** (`backend/content/english/spelling_grammar.yaml`) | **Interaction:** `mcq` (5 options; **fixed A–D + E "No mistake" order** via `build_fixed_mcq` at L3)
- **Level Progression:**
  - **L1 (12 items):** **DfE Year 3/4 statutory word list** (e.g., *separate, calendar, library, bicycle, February, believe, disappear, knowledge, rhythm/occasion* patterns).
  - **L2 (12 items):** **Prefix & suffix rules** (`in-/il-/im-/ir-`, `sub-`, `inter-`, `auto-`, `-ation`, `-ous`, `-tion/-sion/-ssion/-cian`, doubling consonants).
  - **L3 (12 items):** Authentic **GL Assessment "Spot the Mistake"** format — a sentence split into four labelled segments `(A) ... | (B) ... | (C) ... | (D) ...` with fixed option buttons `A–D` matching the segments and `E = "No mistake"` (including genuine no-mistake items!).
- **Diagnostic Tags:** `statutory_spelling_error`, `spelling_prefix_suffix_error`, `missed_spelling_mistake`.
- **Curriculum & 11+ Link:** DfE *English Appendix 1 (Years 3 and 4)* (statutory word list + prefix/suffix morphology) + direct GL Assessment 11+ English "Spot the Spelling Mistake" A–E exam format.

### 3.8 `english.grammar_sentences` — Standard English & Sentence Grammar
- **Bank Size:** **30 curated items** (`spelling_grammar.yaml`) | **Interaction:** `mcq` (5 options)
- **Level Progression:**
  - **L1 (10 items):** **Standard English verb inflections** (`we were` vs `we was`, `I did` vs `I done`, `they have seen` vs `they seen`) and the **`a` vs `an` vowel-sound rule** (including silent `h` like *an hour* and `/juː/` consonant sound like *a university*).
  - **L2 (10 items):** **Conjunctions, adverbs, and prepositions for time and cause** (`before, after, while, because, although, during`) and **present perfect tense** (`has gone` vs `went`).
  - **L3 (10 items):** **Expanded noun phrases** with prepositional modifiers and **choosing nouns vs. pronouns for clarity** (avoiding ambiguous pronoun reference).
- **Diagnostic Tags:** `non_standard_verb_form`, `a_an_sound_rule`, `ambiguous_pronoun`, `tense_or_clause_mismatch`.
- **Curriculum & 11+ Link:** DfE *English Appendix 2 (Year 3 & Year 4)* — covers every statutory Year 4 grammar objective (Standard English verb inflections, expanded noun phrases, pronoun/noun choice to avoid ambiguity, `a`/`an`, present perfect, expressing time/place/cause).

---

## 4. Verbal Reasoning (6 Year 4 Skills)

Verbal Reasoning is **not part of the state National Curriculum**, but is a core paper in **GL Assessment 11+** (traditionally grouped into **21 GL VR question types**) and **ISEB Common Pre-Tests**. BrightSpark Phase 1 introduces the **6 foundational Year 4 VR types** (with the remaining 15 GL VR types scheduled for Phase 2 / Year 5).

### 4.1 `vr.odd_one_out` — Odd One Out (Words)
- **Bank Size:** 20 clean single-rule semantic category groups (`backend/content/vr/word_puzzles.yaml`) | **Interaction:** `mcq` (5 options)
- **Level Progression:**
  - **L1–L2:** Classic **one odd word out** (4 share one unambiguous semantic category; 1 breaks it).
  - **L3:** Authentic **GL "Two Odd Ones Out"** format — 5 words displayed where 3 share a clear link and the learner identifies the exact pair of 2 words that do not belong.
- **Diagnostic Tags:** `surface_link_distractor`, `partial_odd_pair`.
- **11+ Alignment:** Directly implements GL VR *"Two Odd Ones Out"* (and scaffolds up to it via single odd-one-out at L1–L2) + ISEB Verbal Reasoning word classification.

### 4.2 `vr.compound_words` — Compound Words
- **Bank Size:** 45 curated compound pairs + **151-word `known_compounds` allow-list** (`word_puzzles.yaml`) guaranteeing that across the displayed `List 1 (3 words) × List 2 (3 words)` grid, **only one** pairing forms a real English compound word | **Interaction:** `mcq` (5 options)
- **Level Progression:** L1 concrete everyday compounds (`sun+flower`, `foot+ball`) → L2 trickier semantic pairs (`ear+ring`, `horse+shoe`, `book+worm`) → L3 less obvious 11+ compounds (`ward+robe`, `out+law`, `hand+some`, `car+pet`).
- **Diagnostic Tags:** `invalid_compound_order` (reversed halves), `surface_link_distractor`.
- **11+ Alignment:** Directly implements the GL VR *"Compound Words"* question type and ISEB word-building questions.

### 4.3 `vr.hidden_words` — Hidden Four-Letter Words
- **Bank Size:** **48 curated sentences** (`backend/content/vr/hidden_words.yaml`), programmatically verified by `verify_hidden_word_spans_boundary()` so every answer spans the end of one word and the start of the adjacent word | **Interaction:** `mcq` (5 options)
- **Level Progression:** L1 short, clear sentences → L2 punctuation/longer phrases → L3 tempting 4-letter whole-word decoys inside the sentence (`partial_word_match` trap).
- **Diagnostic Tags:** `partial_word_match`.
- **11+ Alignment:** Directly implements the GL VR *"Hidden Word"* question type (finding a 4-letter word concealed across two consecutive words).

### 4.4 `vr.letter_codes` — Letter Shift Codes
- **Generation:** 100% procedural over 28 UK KS2 code words (`3–6` letters) | **Visual Aid:** Single-row 26-tile **Alphabet Reference Strip (`A/1 … Z/26`)** | **Interaction:** `mcq` (5 options)
- **Level Progression:**
  - **L1:** 3-letter words, uniform shift (`+1, +2, -1`).
  - **L2:** 4-letter words, wider uniform shift (`+2, +3, -2, -3`).
  - **L3:** 4–6-letter words, **alternating shift rules** (`+s1, -s2` along the word, with wrap-around across `Z ↔ A`).
- **Diagnostic Tags:** `wrong_shift_direction`, `off_by_one_shift`, `ignored_alternating_rule`.
- **11+ Alignment:** Directly implements GL VR *"Letter Codes"* (alphabet-shift ciphers) and ISEB Verbal Reasoning code-breaking.

### 4.5 `vr.number_sequences` — Number Sequences
- **Generation:** 100% procedural | **Interaction:** `mcq` (5 options)
- **Level Progression:**
  - **L1:** Constant addition/subtraction (`+2..+9`, `-3..-5`) — also reinforces DfE Y4 counting in multiples of `6, 7, 9`.
  - **L2:** **Growing differences** (e.g., `+2, +3, +4, +5`) and **double (+ constant)** rules (`×2`, `×2 + 1`, `×2 + 2`).
  - **L3:** **Alternating two-step rules** (e.g., `+5, -2, +5, -2`).
- **Diagnostic Tags:** `off_by_one_shift`, `constant_vs_doubling`, `ignored_alternating_rule`, `wrong_shift_direction`.
- **11+ Alignment:** Directly implements GL VR *"Number Series"* and ISEB numerical reasoning sequences.

### 4.6 `vr.alphabet_sequences` — Alphabet Sequences
- **Generation:** 100% procedural letter pairs (`AB, CD, EF, GH, ?`) | **Visual Aid:** Single-row 26-tile **Alphabet Reference Strip (`A/1 … Z/26`)** | **Interaction:** `mcq` (5 options)
- **Level Progression:**
  - **L1:** Both letters in each pair move forward by the same step (`+1` or `+2`).
  - **L2:** Independent steps per position (first letter `+2/+3`, second letter `+1/+2/-1`).
  - **L3:** Opposite-direction mixed steps (`+2/+3/-2` paired with `-1/-2/-3/+3`, crossing `A/Z` wrap-around).
- **Diagnostic Tags:** `tracked_only_one_letter`, `off_by_one_shift`.
- **11+ Alignment:** Directly implements GL VR *"Letter Series"* (paired letter sequences).

---

## 5. Non-Verbal & Spatial Reasoning (6 Year 4 Skills)

Non-Verbal Reasoning (NVR) and Spatial Reasoning are core components of **GL Assessment NVR/Spatial** and **ISEB Common Pre-Tests NVR**. Every figure is generated deterministically in Python (`backend/app/generators/nvr/`) and validated via `visual_canonical_key()` so rotational/reflectional symmetries never create duplicate options.

### 5.1 `nvr.series_single` — Shape Series (Pattern Rules)
- **Interaction:** `mcq` (5 SVG options) | **Prompt:** `1 × 4` `MatrixBlock` (3 shown boxes + `?`)
- **Level Progression:**
  - **L1:** Single rule — `90° CW rotation`, **alternating 2-state shading (`A → B → A → B`)**, shape count `1 → 2 → 3 → 4`, or clockwise corner-dot orbit.
  - **L2:** `90° CCW rotation` (with stationary dot), CCW corner-dot orbit, or **two simultaneous rules** (`90° CW rotation` + alternating 2-state shading).
  - **L3:** Dual simultaneous rules (`90° CW rotation` + CW dot orbit, or `count +1` + alternating 2-state shading).
- **Design Invariant:** Shading rules strictly alternate between 2 visible fills (`A → B → A → B`), never using an unseen hidden cycle, so every answer is uniquely deducible from the 3 shown boxes.
- **Diagnostic Tags:** `wrong_rotation_direction`, `wrong_rotation_angle`, `wrong_fill_pattern`, `wrong_shape_count`, `wrong_dot_corner`, `partial_rule_match`, `wrong_shape_kind`.
- **11+ Alignment:** GL NVR *"Complete the Series"* & ISEB NVR series.

### 5.2 `nvr.odd_one_out` — Odd One Out (Shapes)
- **Interaction:** `mcq` (5 SVG options)
- **Level Progression:**
  - **L1:** 4 shapes share identical shading (different base shapes); 1 has a different shading.
  - **L2:** 4 boxes share identical shape count (`2–4`) or identical inner-dot corner; 1 differs.
  - **L3:** **Chiral L-shape handedness** — 4 boxes are genuine `0°/90°/180°/270°` rotations of the same L-shape, while 1 is a **mirror-flipped reflection**!
- **Diagnostic Tags:** `wrong_fill_pattern`, `wrong_shape_count`, `wrong_dot_corner`, `mirror_flip_decoy`.
- **11+ Alignment:** GL NVR *"Odd One Out"* & ISEB NVR classification.

### 5.3 `nvr.matrix_2x2` — 2×2 Shape Matrices
- **Interaction:** `mcq` (5 SVG options) | **Prompt:** `2 × 2` `MatrixBlock` (bottom-right `?`)
- **Level Progression:**
  - **L1:** Single row rule (consistent `f1 → f2` shading change OR `90° CW rotation`) with shape changing down columns.
  - **L2:** Dual row rule (`90° CW rotation` + unambiguous `empty ↔ solid` inversion or identical `f1 → f2` fill change).
  - **L3:** Combined `90° CW rotation` + CW corner-dot orbit across rows, with `count +1` and new shape down columns.
- **Diagnostic Tags:** `partial_rule_match`, `wrong_rotation_direction`, `wrong_rotation_angle`, `wrong_fill_pattern`, `wrong_dot_corner`, `wrong_shape_count`, `wrong_shape_kind`.
- **11+ Alignment:** Foundation for GL NVR & ISEB *"Matrices"* (scaffolding toward 3×3 matrices in Phase 2 / Year 5).

### 5.4 `nvr.analogies` — Shape Analogies (`A → B :: C → ?`)
- **Interaction:** `mcq` (5 SVG options) | **Prompt:** `2 × 3` `MatrixBlock` (`A → B` over `C → ?`)
- **Level Progression:**
  - **L1:** Single unambiguous transform (`empty ↔ solid` inversion, identical `f1 → f2` shading change, or `90° CW` quarter-turn).
  - **L2:** Two simultaneous transforms (`count +1` + unambiguous shading inversion or `f1 → f2` change).
  - **L3:** Three simultaneous transforms (`90° CW rotation` + `empty ↔ solid` inversion + opposite-corner dot jump).
- **Diagnostic Tags:** `partial_rule_match`, `wrong_fill_pattern`, `wrong_rotation_angle`, `wrong_rotation_direction`, `wrong_shape_count`, `wrong_dot_corner`, `wrong_shape_kind`.
- **11+ Alignment:** Directly implements GL NVR *"Analogies"* (`is to ... as ... is to`) & ISEB NVR analogies.

### 5.5 `nvr.spatial_reflection` — Mirror Reflections
- **Interaction:** `mcq` (5 SVG options) | **Visuals:** 8 strictly chiral 4×4 tile motifs (zero rotational/reflectional symmetries — all 8 dihedral group $D_4$ transforms are visually distinct) with a high-contrast amber orientation dot and blue dashed mirror line.
- **Level Progression:**
  - **L1:** Vertical mirror line (left-right reflection) on upright motifs.
  - **L2–L3:** Pre-rotated motifs reflected across either **vertical** or **horizontal** mirror lines, with wrong-axis reflections and `90°/180°/270°` rotations as decoys.
- **Diagnostic Tags:** `wrong_mirror_axis`, `rotation_instead_of_reflection`.
- **11+ Alignment:** Directly implements GL Spatial Reasoning *"Reflections"* and ISEB Spatial/NVR reflection items.

### 5.6 `nvr.spatial_rotation_2d` — 2D Shape Rotation
- **Interaction:** `mcq` (5 SVG options) | **Visuals:** Same 8 chiral 4×4 tile motifs with amber orientation marker.
- **Level Progression:**
  - **L1:** `90° clockwise` or `180° (half turn)` rotations.
  - **L2:** `90° CW`, `180°`, or `90° anticlockwise`.
  - **L3:** `90° CW` or `90° CCW (270° CW)` on arbitrarily pre-rotated motifs, always featuring **mirror-flipped decoys** that match the amber dot's destination square while reversing handedness.
- **Diagnostic Tags:** `mirror_flip_decoy`, `wrong_rotation_direction`, `wrong_rotation_angle`.
- **11+ Alignment:** Directly implements GL Spatial Reasoning *"2D Rotations"* and ISEB NVR rotation-vs-reflection discrimination.

---

## 6. Diagnostic Distractor Taxonomy

Every wrong option across all 32 skills maps to one of **76 registered misconception tags** in `backend/content/distractors.yaml`. The Parent Dashboard aggregates the top 5 recurring tags over the past 14 days (primary attempts only) so parents see actionable learning gaps rather than raw percentages — for example:
- **Maths (36 tags):** `number_line_interval_error`, `reversed_equals_error`, `multiply_by_zero_error`, `relational_comparison_error`, `bar_model_part_whole_error`, `compensation_adjustment_error`, `analogue_clock_hand_error`, `decimal_bond_to_one_error`, `base_100_time_error`, `swapped_xy_coordinates`, `column_regrouping_error`, `decimal_place_value_error`, `angle_size_order_error`, `translated_not_reflected`, `mtc_time_out`, `perimeter_area_confusion`, `unit_fraction_only`, etc.
- **English (19 tags):** `opposite_meaning_trap`, `homophone_confusion`, `plural_apostrophe_error`, `contraction_vs_possession`, `missed_spelling_mistake`, `non_standard_verb_form`, `a_an_sound_rule`, `ambiguous_pronoun`, `over_inference`, `detail_not_main_idea`, etc.
- **Verbal Reasoning (9 tags):** `wrong_shift_direction`, `off_by_one_shift`, `ignored_alternating_rule`, `constant_vs_doubling`, `tracked_only_one_letter`, `partial_odd_pair`, `invalid_compound_order`, `partial_word_match`, `surface_link_distractor`.
- **Non-Verbal & Spatial (12 tags):** `mirror_flip_decoy`, `partial_rule_match`, `wrong_rotation_direction`, `wrong_mirror_axis`, `rotation_instead_of_reflection`, `wrong_fill_pattern`, `wrong_dot_corner`, etc.

---

## 7. External Curriculum & 11+ Exam References

### Statutory UK National Curriculum (Department for Education / GOV.UK)
1. **National Curriculum in England: Mathematics Programmes of Study (Key Stages 1 & 2)** — Year 4 statutory objectives for Number & Place Value, Four Operations, Fractions & Decimals, Measurement, Geometry (Properties of Shapes; Position & Direction), and Statistics:
   - https://www.gov.uk/government/publications/national-curriculum-in-england-mathematics-programmes-of-study
2. **National Curriculum in England: English Programmes of Study (Key Stages 1 & 2)** — Lower Key Stage 2 (Years 3 and 4) Reading Comprehension, Writing, **Appendix 1 (Spelling — Year 3/4 statutory word list, homophones, prefixes/suffixes)**, and **Appendix 2 (Vocabulary, Grammar & Punctuation — Standard English, expanded noun phrases, fronted adverbials, inverted commas, plural possession)**:
   - https://www.gov.uk/government/publications/national-curriculum-in-england-english-programmes-of-study
3. **Year 4 Multiplication Tables Check (MTC) Assessment Framework & Guidance (Standards and Testing Agency)** — Statutory 25-question on-screen check across the 2–12 times tables with 6 seconds per question and 3-second pauses:
   - https://www.gov.uk/government/publications/multiplication-tables-check-assessment-framework
   - https://www.gov.uk/government/collections/multiplication-tables-check

### UK 11+ Grammar & Independent School Exam Boards
4. **GL Assessment — Official 11+ Free Familiarisation Materials & Parent Guides** — Official specification and free downloadable familiarisation papers for Grammar School 11+ English (including "Spot the Mistake" A–E), Mathematics, Verbal Reasoning (21 question types), and Non-Verbal / Spatial Reasoning:
   - https://www.gl-assessment.co.uk/free-familiarisation-materials/
5. **ISEB (Independent Schools Examinations Board) — Common Pre-Tests Official Hub & Walkthrough** — Official test framework, subject timings, and online adaptive walkthrough for independent senior school admissions (English, Mathematics, Verbal Reasoning, Non-Verbal Reasoning tested to end of Year 5 KS2):
   - https://www.iseb.co.uk/assessments/common-pre-tests/
   - https://www.iseb.co.uk/families-hub/
