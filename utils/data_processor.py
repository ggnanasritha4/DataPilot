import pandas as pd


def text_columns(df):
    """Columns holding text (works for both object and pandas 3 'str' dtypes)."""
    return [c for c in df.columns
            if pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c])]


def profile_data(df):
    summary = pd.DataFrame({
        "Data type": df.dtypes.astype(str),
        "Missing": df.isna().sum(),
        "Missing %": (df.isna().mean() * 100).round(2),
        "Unique": df.nunique(dropna=True),
    })
    num = df.select_dtypes(include="number")
    numeric = num.describe().T if not num.empty else pd.DataFrame()
    return summary, numeric


def cleaning_suggestions(df):
    suggestions = []
    dup_rows = int(df.duplicated().sum())
    if dup_rows:
        suggestions.append({"column": "(all columns)", "issue": f"{dup_rows} fully duplicated rows",
                            "action": "Remove duplicate rows"})
    for col in df.columns:
        missing = int(df[col].isna().sum())
        if missing:
            how = "median" if pd.api.types.is_numeric_dtype(df[col]) else "most common value"
            suggestions.append({"column": col, "issue": f"{missing} missing values",
                                "action": f"Fill with {how}"})
    for col in text_columns(df):
        s = df[col].dropna().astype(str)
        if not s.empty and (s.str.strip() != s).any():
            suggestions.append({"column": col, "issue": "Leading/trailing spaces",
                                "action": "Trim whitespace"})
    return suggestions


def clean_dataframe(df, fill_missing=True, trim_text=True, drop_duplicate_rows=False):
    out = df.copy()
    if trim_text:
        for c in text_columns(out):
            out[c] = out[c].map(lambda x: x.strip() if isinstance(x, str) else x)
    if drop_duplicate_rows:
        out = out.drop_duplicates().reset_index(drop=True)
    if fill_missing:
        for c in out.columns:
            if out[c].isna().any():
                if pd.api.types.is_numeric_dtype(out[c]):
                    med = out[c].median()
                    if pd.notna(med):
                        out[c] = out[c].fillna(med)
                else:
                    mode = out[c].mode(dropna=True)
                    if not mode.empty:
                        out[c] = out[c].fillna(mode.iloc[0])
    return out
