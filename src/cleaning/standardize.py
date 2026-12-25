"""City standardization and UTC-to-IST timestamp normalization."""

import pandas as pd

CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}

CITY_MAP = {
    "Bengaluru": "Bengaluru",
    "bengaluru ": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad ": "Hyderabad",
    "Hyd": "Hyderabad",
}

NIGHT_LAUNCH_IST = pd.Timestamp("2026-09-28 00:00:00")
NIGHT_HOURS_IST = {0, 1, 2, 3}


def standardize_cities(df: pd.DataFrame) -> pd.DataFrame:
    """Map all 13 raw city variants to the 4 canonical city names without dropping rows."""
    out = df.copy()
    unknown_cities = set(out["city"].dropna().unique()) - set(CITY_MAP.keys())
    if unknown_cities:
        raise ValueError(f"Unexpected raw city values found: {sorted(unknown_cities)}")

    out["city"] = out["city"].map(CITY_MAP)
    if out["city"].isna().any():
        raise ValueError("Null city values encountered after standardization.")
    return out


def normalize_timestamps_to_ist(df: pd.DataFrame) -> pd.DataFrame:
    """Convert legacy_pos UTC timestamps to IST and preserve app IST timestamps unchanged."""
    out = df.copy()
    unknown_sources = set(out["source_system"].dropna().unique()) - {"app", "legacy_pos"}
    if unknown_sources:
        raise ValueError(f"Unexpected source_system values found: {sorted(unknown_sources)}")

    ist_series = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns]")
    app_mask = out["source_system"].eq("app")
    pos_mask = out["source_system"].eq("legacy_pos")

    # app records are already in IST; parse directly without applying any offset
    ist_series.loc[app_mask] = pd.to_datetime(
        out.loc[app_mask, "created_at_raw"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise",
    )

    # legacy_pos records are in UTC ('Z'); convert explicitly to Asia/Kolkata (+05:30)
    utc_parsed = pd.to_datetime(
        out.loc[pos_mask, "created_at_raw"],
        format="%Y-%m-%dT%H:%M:%SZ",
        utc=True,
        errors="raise",
    )
    ist_series.loc[pos_mask] = utc_parsed.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)

    if ist_series.isna().any():
        raise ValueError(f"Invalid timestamps produced {int(ist_series.isna().sum())} NaT values.")

    out["created_at_ist"] = ist_series
    out["order_date_ist"] = ist_series.dt.strftime("%Y-%m-%d")
    out["order_hour_ist"] = ist_series.dt.hour.astype("int64")
    out["is_night"] = out["order_hour_ist"].isin(NIGHT_HOURS_IST)
    out["is_since_launch"] = ist_series >= NIGHT_LAUNCH_IST
    out = out.drop(columns=["created_at"])
    return out
