import csv
from collections import defaultdict
from pathlib import Path


EXPORT_DIR = Path("reports/powerbi_exports")

CURRENCY_LOCATIONS = {
    "CAD": ("Canada", 56.1304, -106.3468),
    "CHF": ("Switzerland", 46.8182, 8.2275),
    "CNH": ("China", 35.8617, 104.1954),
    "EUR": ("Euro Area / Frankfurt", 50.1109, 8.6821),
    "JPY": ("Japan", 36.2048, 138.2529),
    "SGD": ("Singapore", 1.3521, 103.8198),
    "USD": ("United States", 39.8283, -98.5795),
    "XAU": ("Gold / London", 51.5072, -0.1276),
}


def main() -> None:
    daily_rows = _read_csv(EXPORT_DIR / "daily_width_features_all.csv")
    chain_rows = _read_csv(EXPORT_DIR / "chain_day_features_all.csv")

    daily_rows = [row for row in daily_rows if _is_target_year(row["date"])]
    chain_rows = [row for row in chain_rows if _is_target_year(row["date"])]

    daily_route_rows = _build_daily_top_rmsd_route_rows(
        daily_rows=daily_rows,
        chain_rows=chain_rows,
    )
    chain_route_rows = _build_chain_route_rows(chain_rows)

    daily_output_path = EXPORT_DIR / "daily_top_rmsd_route_points_all.csv"
    chain_output_path = EXPORT_DIR / "chain_route_points_all.csv"

    _write_csv(
        daily_output_path,
        [
            "date",
            "chain",
            "currency",
            "country",
            "latitude",
            "longitude",
            "path_order",
            "rmsd",
            "mean_friction",
            "min_friction",
            "max_friction",
            "sum_rmsd",
            "gap",
        ],
        daily_route_rows,
    )
    _write_csv(
        chain_output_path,
        [
            "date",
            "chain",
            "currency",
            "country",
            "latitude",
            "longitude",
            "path_order",
            "rmsd",
            "mean_friction",
            "min_friction",
            "max_friction",
        ],
        chain_route_rows,
    )

    print(f"Daily top-RMSD route points written to: {daily_output_path}")
    print(f"Rows: {len(daily_route_rows)}")
    print(f"Chain route points written to: {chain_output_path}")
    print(f"Rows: {len(chain_route_rows)}")


def _build_daily_top_rmsd_route_rows(
    daily_rows: list[dict[str, str]],
    chain_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    daily_by_date = {row["date"]: row for row in daily_rows}
    chains_by_date: dict[str, list[dict[str, str]]] = defaultdict(list)

    for row in chain_rows:
        chains_by_date[row["date"]].append(row)

    route_rows = []
    for date in sorted(daily_by_date.keys()):
        chains = chains_by_date.get(date, [])
        if not chains:
            continue

        top_chain = max(chains, key=lambda row: _to_float(row["rmsd"]))
        daily_row = daily_by_date[date]
        route_rows.extend(
            _expand_chain_route(
                row=top_chain,
                extra_fields={
                    "sum_rmsd": daily_row["sum_rmsd"],
                    "gap": daily_row["gap"],
                },
            )
        )

    return route_rows


def _build_chain_route_rows(
    chain_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    route_rows = []
    for row in sorted(chain_rows, key=lambda item: (item["date"], item["chain"])):
        route_rows.extend(_expand_chain_route(row=row, extra_fields={}))
    return route_rows


def _expand_chain_route(
    row: dict[str, str],
    extra_fields: dict[str, str],
) -> list[dict[str, str]]:
    currencies = _parse_chain(row["chain"])
    route_rows = []

    for index, currency in enumerate(currencies, start=1):
        country, latitude, longitude = _location_for_currency(currency)
        route_row = {
            "date": row["date"],
            "chain": row["chain"],
            "currency": currency,
            "country": country,
            "latitude": f"{latitude:.6f}",
            "longitude": f"{longitude:.6f}",
            "path_order": str(index),
            "rmsd": row["rmsd"],
            "mean_friction": row["mean_friction"],
            "min_friction": row["min_friction"],
            "max_friction": row["max_friction"],
        }
        route_row.update(extra_fields)
        route_rows.append(route_row)

    return route_rows


def _parse_chain(chain: str) -> list[str]:
    currencies = [part.strip() for part in chain.split("->")]
    if len(currencies) == 3:
        currencies.append(currencies[0])
    return currencies


def _location_for_currency(currency: str) -> tuple[str, float, float]:
    if currency not in CURRENCY_LOCATIONS:
        raise ValueError(f"Missing map location for currency: {currency}")
    return CURRENCY_LOCATIONS[currency]


def _is_target_year(date_text: str) -> bool:
    return date_text.startswith("2024-") or date_text.startswith("2025-")


def _to_float(value: str) -> float:
    return float(value) if value else 0.0


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict[str, str]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
