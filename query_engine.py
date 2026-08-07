"""
query_engine.py

Small set of query functions over the cleaned project tables (students_clean.csv,
subjects_long.csv). Kept separate from the Streamlit app on purpose - these functions
don't know anything about Streamlit, a bot, or any other frontend, so the same module
can be reused if a Telegram bot gets built later.

Percentage denominators (checked against the actual data, not just assumed):
- a single subject maxes out around 150 marks
- Year 1's GrandTotal is that year alone, maxes out around 450 (3 subjects x 150)
- Year 2's GrandTotal is CUMULATIVE (Part1Total + Part2Total, i.e. both years), maxes out around 900
"""
import pandas as pd
import numpy as np

YEAR_ALIASES = {'1': 'Year 1', 'year1': 'Year 1', 'y1': 'Year 1', 'year 1': 'Year 1',
                '2': 'Year 2', 'year2': 'Year 2', 'y2': 'Year 2', 'year 2': 'Year 2'}
INSTITUTION_ALIASES = {'university': 'University', 'univ': 'University', 'u': 'University',
                        'college': 'College', 'c': 'College'}

SUBJECT_MAX = 150
YEAR_MAX = {'Year 1': 450, 'Year 2': 900}


def normalise_year(text):
    if text is None:
        return None
    key = text.strip().lower()
    if key not in YEAR_ALIASES:
        raise ValueError(f"Didn't recognise year '{text}'. Try 'year1' or 'year2'.")
    return YEAR_ALIASES[key]


def normalise_institution(text):
    if text is None:
        return None
    key = text.strip().lower()
    if key not in INSTITUTION_ALIASES:
        raise ValueError(f"Didn't recognise institution '{text}'. Try 'university' or 'college'.")
    return INSTITUTION_ALIASES[key]


def pct(value, denom):
    return round(100 * value / denom, 2)


class QueryEngine:
    def __init__(self, students_path='data/students_clean.csv', subjects_path='data/subjects_long.csv'):
        self.students = pd.read_csv(students_path)
        self.subjects_long = pd.read_csv(subjects_path)
        self._combo_cache = {}

    # ---------------------------------------------------------------
    def pass_fail_counts(self, year=None, institution=None):
        """Counts of each Result category, optionally filtered by year and/or institution."""
        df = self.students
        if year:
            df = df[df['Year'] == year]
        if institution:
            df = df[df['Institution'] == institution]
        if df.empty:
            raise ValueError("No students match that filter.")
        counts = df['Result'].value_counts()
        counts.index.name = 'Result'
        out = counts.rename('Count').reset_index()
        out['Percentage'] = (out['Count'] / out['Count'].sum() * 100).round(2)
        return out

    # ---------------------------------------------------------------
    def average_marks(self, year, group_by=None):
        """Average GrandTotal, optionally grouped by 'Subject', 'Combo', or 'Institution'.
        Always includes a Percentage column alongside the raw average."""
        df = self.students[self.students['Year'] == year].dropna(subset=['GrandTotal'])
        if df.empty:
            raise ValueError(f"No records found for {year}.")
        year_max = YEAR_MAX[year]

        if group_by is None:
            avg = round(df['GrandTotal'].mean(), 2)
            return pd.DataFrame({'Metric': ['Average GrandTotal'], 'Value': [avg],
                                  'Percentage': [pct(avg, year_max)]})

        if group_by == 'Institution':
            out = df.groupby('Institution')['GrandTotal'].mean().round(2).reset_index()
            out.columns = ['Institution', 'AverageMarks']
            out['Percentage'] = out['AverageMarks'].apply(lambda v: pct(v, year_max))
            return out.sort_values('AverageMarks', ascending=False)

        if group_by == 'Subject':
            sub = self.subjects_long[self.subjects_long['Year'] == year]
            out = sub.groupby('Subject')['SubjectTotal'].mean().round(2).reset_index()
            out.columns = ['Subject', 'AverageMarks']
            out['Percentage'] = out['AverageMarks'].apply(lambda v: pct(v, SUBJECT_MAX))
            return out.sort_values('AverageMarks', ascending=False)

        if group_by == 'Combo':
            combo = self._subject_combos(year)
            merged = combo.merge(df[['EnrolNo', 'GrandTotal']], on='EnrolNo', how='inner')
            out = merged.groupby('SubjectCombo')['GrandTotal'].agg(['mean', 'count']).round(2).reset_index()
            out.columns = ['SubjectCombo', 'AverageMarks', 'Count']
            out['Percentage'] = out['AverageMarks'].apply(lambda v: pct(v, year_max))
            out['SubjectCombo'] = out['SubjectCombo'].apply(lambda c: ' + '.join(c))
            return out.sort_values('AverageMarks', ascending=False)

        raise ValueError("group_by must be one of: Subject, Combo, Institution, or None")

    # ---------------------------------------------------------------
    def _subject_combos(self, year):
        if year in self._combo_cache:
            return self._combo_cache[year]
        sub = self.subjects_long[self.subjects_long['Year'] == year]
        combo = sub.groupby('EnrolNo')['Subject'].apply(lambda s: tuple(sorted(s)))
        combo = combo[combo.apply(len) == 3].reset_index()
        combo.columns = ['EnrolNo', 'SubjectCombo']
        self._combo_cache[year] = combo
        return combo

    # ---------------------------------------------------------------
    def student_summary(self, enrol_no):
        """Basic profile for one student, across whichever years they have a record in."""
        rows = self.students[self.students['EnrolNo'] == enrol_no]
        if rows.empty:
            raise ValueError(f"No student found with EnrolNo '{enrol_no}'.")

        out = []
        for _, row in rows.iterrows():
            combo = self._subject_combos(row['Year'])
            combo_row = combo[combo['EnrolNo'] == enrol_no]
            combo_text = ' + '.join(combo_row.iloc[0]['SubjectCombo']) if not combo_row.empty else 'n/a'
            grand_total = row['GrandTotal']
            percentage = pct(grand_total, YEAR_MAX[row['Year']]) if pd.notna(grand_total) else None
            out.append({
                'Year': row['Year'], 'Institution': row['Institution'], 'Result': row['Result'],
                'GrandTotal': grand_total, 'Percentage': percentage, 'SubjectCombo': combo_text,
            })
        return pd.DataFrame(out)

    # ---------------------------------------------------------------
    def student_rank(self, enrol_no, year):
        """Rank and percentile of a student's GrandTotal among peers in the same subject
        combination and year - answers 'is this student top 5 / top 15 in their combo'."""
        combo = self._subject_combos(year)
        combo_row = combo[combo['EnrolNo'] == enrol_no]
        if combo_row.empty:
            raise ValueError(f"No {year} 3-subject combination record found for '{enrol_no}'.")
        this_combo = combo_row.iloc[0]['SubjectCombo']

        peers = combo[combo['SubjectCombo'] == this_combo]
        stu = self.students[(self.students['Year'] == year)][['EnrolNo', 'GrandTotal']]
        merged = peers.merge(stu, on='EnrolNo', how='inner').dropna(subset=['GrandTotal'])
        merged = merged.sort_values('GrandTotal', ascending=False).reset_index(drop=True)

        if enrol_no not in merged['EnrolNo'].values:
            raise ValueError(f"'{enrol_no}' has no GrandTotal on record for {year} - can't rank.")

        rank = merged.index[merged['EnrolNo'] == enrol_no][0] + 1
        total = len(merged)
        percentile = round(100 * (1 - (rank - 1) / total), 1)
        grand_total = merged.loc[merged['EnrolNo'] == enrol_no, 'GrandTotal'].iloc[0]
        return {
            'EnrolNo': enrol_no, 'Year': year, 'SubjectCombo': ' + '.join(this_combo),
            'Rank': rank, 'OutOf': total, 'Percentile': percentile,
            'GrandTotal': grand_total, 'Percentage': pct(grand_total, YEAR_MAX[year]),
        }

    # ---------------------------------------------------------------
    def recommend_subject_to_drop(self, enrol_no):
        rec = self.subjects_long[self.subjects_long['EnrolNo'] == enrol_no]
        if rec.empty:
            raise ValueError(f"No records found for '{enrol_no}'.")
        piv = rec.pivot_table(index='Subject', columns='Year', values='SubjectTotal', aggfunc='sum')
        piv['Combined'] = piv.sum(axis=1, skipna=True)
        weakest = piv['Combined'].idxmin()

        years_present = [c for c in piv.columns if c in YEAR_MAX]
        combined_max = SUBJECT_MAX * len(years_present)
        piv['Combined %'] = piv['Combined'].apply(lambda v: pct(v, combined_max))
        for y in years_present:
            piv[f'{y} %'] = piv[y].apply(lambda v: pct(v, SUBJECT_MAX) if pd.notna(v) else None)
        return weakest, piv.reset_index()
