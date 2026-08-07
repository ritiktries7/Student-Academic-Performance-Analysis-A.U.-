# Student Academic Performance Analysis

Data-driven analysis of BSc 1st and 2nd Year results (2021-24 batch, Central University of Allahabad), examining how institution type, subject combination, and practical-exam performance relate to student outcomes.

Source data: results PDFs released by the university, converted to Excel and cleaned as part of this project.

## What this project does

- Cleans two years of raw exam-result exports (`BSC1.xlsx`, `BSC2.xlsx`) into tidy, analysis-ready tables
- Compares outcomes for university-enrolled students vs. affiliated-college students
- Tests whether subject combination (e.g. Physics + Maths + Computer Science) is associated with results outcomes
- Measures the relationship between practical-exam performance and theory performance, at both the subject level and the individual-student level
- Recommends which subject a student should drop in their 3rd year, based on their first two years' performance
- Presents that story in an interactive Power BI dashboard

## Repository structure

```
BSC1.xlsx, BSC2.xlsx              Raw result exports (Year 1, Year 2) - inputs only, not touched directly
Notebook1_Data_Cleaning_and_EDA.ipynb   Cleans the raw files, generates every table below, runs the EDA
Notebook2_Hypothesis_Testing.ipynb      Chi-square tests, correlation analysis, subject-drop recommender

cleaned_bsc1.xlsx, cleaned_bsc2.xlsx           Cleaned per-student records, one row per student
subject_analysis.xlsx, subject_analysis2ndYear.xlsx   Practical vs. theory mark breakdown, by subject
SubjectCombinationResults.xlsx                 Average marks per subject combination (Year 1, all students)
SubjectCombinationResults_FirstYear_Univ.xlsx  Same, university students only
SubjectCombinationResults_SecondYear.xlsx      Year 2, all students
SubjectCombinationResults_SecondYear_Univ.xlsx Year 2, university students only
University_Student_Result_Analysis.xlsx        Institution vs. result summary, Year 1
University_Student_Result_Analysis_SecondYear.xlsx  Institution vs. result summary, Year 2
students_clean.csv                             Combined cleaned student table, both years (feeds Notebook 2)
subjects_long.csv                              One row per student per subject enrolled in, both years (feeds Notebook 2)

Student_Academic_Performance_Report_Revised.docx   Full write-up: methodology, findings, hypothesis tests
DAProjectDashboard.pbix                            Power BI dashboard (2 pages: overview + per-student drill-down)
```

## How to run

1. Requirements: Python 3, `pandas`, `numpy`, `matplotlib`, `scipy`. Install with:
   ```
   pip install pandas numpy matplotlib scipy
   ```
2. Put `BSC1.xlsx`, `BSC2.xlsx`, and both notebooks in the same folder.
3. Run **Notebook 1 first, top to bottom.** It reads the two raw files and writes out all the tables listed above, plus `students_clean.csv` and `subjects_long.csv`.
4. Run **Notebook 2.** It reads those last two files and produces the hypothesis tests, the correlation analysis, and the subject-drop recommendation for any given student.
5. `DAProjectDashboard.pbix` can be opened directly in Power BI Desktop; it reads from the cleaned tables.

## Data cleaning notes

The raw files came out of a PDF-to-Excel conversion and had a few quirks that are handled explicitly in Notebook 1 rather than silently patched over:

- **Merged header cells:** subject names only appear once above each subject's group of papers; this is forward-filled correctly rather than assumed.
- **`*` suffix on Year 2's `Part1Total`:** marks a revised total after an improvement/re-exam for that subject. The asterisk is stripped and the number is kept as-is.
- **Result label inconsistency:** Year 2 uses `Elig/E` where Year 1 uses `Elig/SE` for the same status (eligible for supplementary exam) — standardised to `Elig/SE`.
- Standard missing-value codes: `AA` = absent, `--` = subject not taken, `UFM` = unfair means (result cancelled for academic dishonesty). All three are converted to `NaN` for numeric fields.

## Key findings

- **Institution type is significantly associated with pass/fail** in both years (chi-square, p < 0.001), but the effect size is weak-to-moderate (Cramér's V = 0.28 in Year 1, 0.16 in Year 2) — university students pass at a higher rate, but institution type alone doesn't dominate the outcome.
- **Subject combination is significantly associated with result** in both years, on a chi-square test where sparse combinations (fewer than 100 students) are grouped into "Other" so the test's own assumptions hold (Cramér's V = 0.14 / 0.10 — again weak).
- **Practical vs. theory performance:** strongly correlated when aggregated by subject (r ≈ 0.99 both years), but only weakly correlated at the individual-student level (r = 0.35 in Year 1, and not statistically significant in Year 2, r = 0.04). This gap is an example of the ecological fallacy — a pattern true of subjects on average doesn't automatically hold for individual students — and is reported explicitly rather than collapsed into one number.
## Try it live

A Streamlit app lets you query the results directly — no need to open a notebook.

## 🚀 Live Demo

[Open Central University of Allahabad BSc Result Query](https://au-bachelors-bsc-result-query.streamlit.app/)

Example commands:
- `/passfail year1` — result counts and percentages
- `/average year1 by combo` — average marks per subject combination
- `/rank U2112063 year1` — a student's rank and percentile within their combo
- `/drop U2112063` — which subject to drop in Year 3
- `/help` — full command list

### Run it locally
\```
pip install -r requirements.txt
streamlit run app.py
\```

