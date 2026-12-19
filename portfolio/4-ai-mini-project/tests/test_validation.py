import unittest
import pandas as pd
from app import REQUIRED_COLUMNS, validate_csv, word_count, extract_json

class ValidationTests(unittest.TestCase):
    def valid_data(self):
        return pd.DataFrame([{
            "paper_id": "P001", "title": "Sample", "year": 2024,
            "venue": "Test Journal", "abstract": "A sample abstract.", "keywords": "sample"
        }])

    def test_01_valid_csv(self):
        self.assertEqual(len(validate_csv(self.valid_data())), 1)

    def test_02_empty_csv_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            validate_csv(pd.DataFrame())

    def test_03_missing_column_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            validate_csv(self.valid_data().drop(columns=["abstract"]))

    def test_04_blank_id_rejected(self):
        data=self.valid_data(); data.loc[0,"paper_id"]=" "
        with self.assertRaisesRegex(ValueError, "paper_id"):
            validate_csv(data)

    def test_05_duplicate_id_rejected(self):
        data=pd.concat([self.valid_data(),self.valid_data()],ignore_index=True)
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_csv(data)

    def test_06_blank_abstract_rejected(self):
        data=self.valid_data(); data.loc[0,"abstract"]=""
        with self.assertRaisesRegex(ValueError, "abstract"):
            validate_csv(data)

    def test_07_non_numeric_year_rejected(self):
        data=self.valid_data(); data.loc[0,"year"]="unknown"
        with self.assertRaisesRegex(ValueError, "year"):
            validate_csv(data)

    def test_08_word_count(self):
        self.assertEqual(word_count("one two three"), 3)

    def test_09_json_extraction(self):
        self.assertEqual(extract_json('{"ok": true}')['ok'], True)

    def test_10_json_fence_extraction(self):
        self.assertEqual(extract_json('```json\n{"tags": []}\n```')['tags'], [])

if __name__ == "__main__":
    unittest.main()
