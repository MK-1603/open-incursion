"""OpenClone Data Science Engine: exploration, cleaning, EDA, statistics, correlation, hypothesis testing & insights."""
from __future__ import annotations

import math
import statistics
from typing import Any, Dict, List


class DataScienceEngine:
    """Reproducible analytical workflow engine validated against source data."""

    def explore(self, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not rows:
            raise ValueError("Dataset is empty.")
        columns = list(rows[0].keys())
        nulls = {c: sum(1 for r in rows if r.get(c) is None) for c in columns}
        return {"row_count": len(rows), "column_count": len(columns), "columns": columns, "null_counts": nulls}

    def clean(self, rows: List[Dict[str, Any]], drop_nulls: bool = True, deduplicate: bool = True) -> List[Dict[str, Any]]:
        cleaned = [dict(r) for r in rows]
        if drop_nulls:
            cleaned = [r for r in cleaned if all(v is not None for v in r.values())]
        if deduplicate:
            seen = set()
            unique: List[Dict[str, Any]] = []
            for r in cleaned:
                key = tuple(sorted(r.items()))
                if key not in seen:
                    seen.add(key)
                    unique.append(r)
            cleaned = unique
        return cleaned

    def eda_summary(self, rows: List[Dict[str, Any]], numeric_columns: List[str]) -> Dict[str, Dict[str, float]]:
        summary: Dict[str, Dict[str, float]] = {}
        for col in numeric_columns:
            vals = [float(r[col]) for r in rows if r.get(col) is not None]
            if not vals:
                continue
            summary[col] = {
                "count": float(len(vals)),
                "mean": round(statistics.mean(vals), 6),
                "median": round(statistics.median(vals), 6),
                "std": round(statistics.pstdev(vals), 6),
                "min": min(vals),
                "max": max(vals),
            }
        return summary

    def pearson_correlation(self, x: List[float], y: List[float]) -> float:
        if len(x) != len(y) or len(x) < 2:
            raise ValueError("Equal-length series of length >= 2 required.")
        mx = statistics.mean(x)
        my = statistics.mean(y)
        num = sum((a - mx) * (b - my) for a, b in zip(x, y))
        den_x = math.sqrt(sum((a - mx) ** 2 for a in x))
        den_y = math.sqrt(sum((b - my) ** 2 for b in y))
        if den_x == 0 or den_y == 0:
            return 0.0
        return round(num / (den_x * den_y), 6)

    def welch_t_test(self, sample_a: List[float], sample_b: List[float]) -> Dict[str, Any]:
        if len(sample_a) < 2 or len(sample_b) < 2:
            raise ValueError("Both samples must have at least 2 observations.")
        ma, mb = statistics.mean(sample_a), statistics.mean(sample_b)
        va, vb = statistics.variance(sample_a), statistics.variance(sample_b)
        se = math.sqrt((va / len(sample_a)) + (vb / len(sample_b)))
        t_stat = (ma - mb) / se if se > 0 else 0.0
        return {
            "mean_a": round(ma, 6),
            "mean_b": round(mb, 6),
            "t_statistic": round(t_stat, 6),
            "significant_at_2sigma": abs(t_stat) >= 1.96,
        }

    def generate_insights(self, rows: List[Dict[str, Any]], numeric_columns: List[str]) -> Dict[str, Any]:
        profile = self.explore(rows)
        eda = self.eda_summary(rows, numeric_columns)
        insights: List[str] = []
        for col, st in eda.items():
            insights.append(f"{col}: mean={st['mean']}, median={st['median']}, range=[{st['min']}, {st['max']}]")
        return {"profile": profile, "eda": eda, "insights": insights}
