from io import BytesIO
from pathlib import Path
import unittest

import pandas as pd

from data_quality_checker import (
    check_non_numeric_in_numeric_cols,
    load_dataset,
    run_quality_checks_on_df,
)


SAMPLE = Path(__file__).parent / "fixtures" / "sales_rep.csv"


class SalesRepRegressionTests(unittest.TestCase):
    def assert_sample_report(self, file):
        report = run_quality_checks_on_df(load_dataset(file))
        findings = report[["source_row", "column", "value"]].to_records(index=False).tolist()
        self.assertEqual(findings, [(3, "quantity", "three")])
        self.assertTrue(report.iloc[0]["issue"].startswith("Non-numeric"))

    def test_csv_to_report(self):
        with SAMPLE.open("rb") as file:
            self.assert_sample_report(file)

    def test_excel_to_report(self):
        file = BytesIO()
        file.name = "sales_rep.xlsx"
        pd.read_csv(SAMPLE).to_excel(file, index=False)
        file.seek(0)
        self.assert_sample_report(file)

    def test_text_label_variations(self):
        for name in (" Sales Rep ", "sales-rep-name", "Sales Representative",
                     "sales_representative_name"):
            with self.subTest(name=name):
                frame = pd.DataFrame({name: ["Noor", "Ali", "Sara"]})
                self.assertEqual(check_non_numeric_in_numeric_cols(frame), [])

    def test_real_numeric_fields_still_checked(self):
        frame = pd.DataFrame({
            "net_sales": ["invalid", "invalid"],
            "unit_price": ["invalid", "invalid"],
            "discount_pct": ["invalid", "invalid"],
            "unfamiliar_numeric": ["1", "invalid"],
            "sales_rep_total_sales": ["invalid", "invalid"],
        })
        issues = check_non_numeric_in_numeric_cols(frame)
        self.assertEqual(
            sorted(i["column"] for i in issues),
            ["discount_pct", "discount_pct", "net_sales", "net_sales",
             "sales_rep_total_sales", "sales_rep_total_sales", "unfamiliar_numeric",
             "unit_price", "unit_price"],
        )

    def test_other_checks_still_run(self):
        frame = pd.DataFrame({
            "sales_rep": ["Noor", "Noor", None],
            "quantity": [2, 2, 0],
        })
        report = run_quality_checks_on_df(frame)
        self.assertEqual(set(report["issue"]), {
            "Exact duplicate row", "Missing value", "Zero quantity",
        })


if __name__ == "__main__":
    unittest.main()
