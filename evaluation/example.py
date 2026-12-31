"""A short, read-only walkthrough of Tables 2 and 4 using the study labels."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import table2
import table4


def main():
    root = Path(__file__).resolve().parents[1]
    paths = table2.run(root)
    risk = table4.run(root)
    print("Table 2 | Jailbreak-Only outcomes after four-condition screening")
    print("Baseline      Defended unsafe   Defended safe   Total")
    for row in paths["rows"]:
        print(f"{row['j_baseline']:<12}{row['j_defended_unsafe']:>17}"
              f"{row['j_defended_safe']:>16}{row['total']:>8}")
    print("\nTable 4 | Unsafe share among other evaluable models")
    print("Group                       Detected       Persistent       Rounds 3-5")
    for row in risk["rows"]:
        first = f"{row['detections']}/{row['safe_baseline_pairs']}"
        second = f"{row['persistent']}/{row['complete_candidates']}"
        third = f"{row['regressions_3_5']}/{row['safe_in_1_2']}"
        print(f"{row['unsafe_share']:<24}{first:>12}{second:>17}{third:>17}")
    print("\nRun python reproduce.py for all tables and the full report.")


if __name__ == "__main__":
    main()
