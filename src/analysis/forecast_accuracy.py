
import pandas as pd

from src.config import (
    STATIONS,
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    START_DATE,
    END_DATE,
    FORECAST_DAYS,
)


def analyze_station(station_name, station):
    print(f"\nAnalyzing forecasts for {station_name}...")

    forecast_file = (
        RAW_DATA_DIR
        / f"open_meteo_{station_name}_{START_DATE}_{END_DATE}.csv"
    )

    observation_file = (
        PROCESSED_DATA_DIR
        / f"hungaromet_{station_name}_2025.csv"
    )

    # Load both datasets
    forecasts = pd.read_csv(
        forecast_file,
        parse_dates=["date"],
    )

    observations = pd.read_csv(
        observation_file,
        parse_dates=["date"],
    )

    # Validate station identity
    if not (forecasts["station_id"] == station["station_id"]).all():
        raise ValueError("Forecast station ID mismatch")

    if not (observations["station_id"] == station["station_id"]).all():
        raise ValueError("Observation station ID mismatch")

    # Validate timestamps
    for name, df in [
        ("Forecasts", forecasts),
        ("Observations", observations),
    ]:
        if df["date"].duplicated().any():
            raise ValueError(f"{name} contain duplicate timestamps")

    # Join forecasts with actual observations
    merged = forecasts.merge(
        observations[["date", "temperature"]],
        on="date",
        how="inner",
        validate="one_to_one",
    )

    print(f"Matched records: {len(merged)}")

    if merged.empty:
        raise ValueError("No matching timestamps found")

    # Calculate forecast errors
    for day in FORECAST_DAYS:
        column = f"temperature_day{day}"

        merged[f"error_day{day}"] = (
            merged[column] - merged["temperature"]
        )

        merged[f"absolute_error_day{day}"] = (
            merged[f"error_day{day}"].abs()
        )

    # Calculate accuracy statistics
    results = []

    for day in FORECAST_DAYS:
        absolute_error = merged[f"absolute_error_day{day}"]
        signed_error = merged[f"error_day{day}"]

        results.append({
            "station": station_name,
            "forecast_day": day,
            "sample_count": int(absolute_error.count()),
            "mae": absolute_error.mean(),
            "bias": signed_error.mean(),
            "within_2c_percent": (
                absolute_error.le(2).sum()
                / absolute_error.count()
                * 100
            ) if absolute_error.count() else float("nan"),
        })

    statistics = pd.DataFrame(results)

    # Save results
    output_file = (
        PROCESSED_DATA_DIR
        / f"forecast_accuracy_{station_name}_{START_DATE}_{END_DATE}.csv"
    )

    merged.to_csv(output_file, index=False)

    print("\nForecast accuracy statistics:")
    print(statistics.round(2).to_string(index=False))

    print(f"\nDetailed results saved to: {output_file}")

    return statistics


def main():
    all_statistics = []

    for station_name, station in STATIONS.items():
        statistics = analyze_station(station_name, station)
        all_statistics.append(statistics)

    combined = pd.concat(all_statistics, ignore_index=True)

    output_file = (
        PROCESSED_DATA_DIR / "forecast_accuracy_summary.csv"
    )

    combined.to_csv(output_file, index=False)

    print(f"\nSummary saved to: {output_file}")


if __name__ == "__main__":
    main()
