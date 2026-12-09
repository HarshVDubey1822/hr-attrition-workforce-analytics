"""Download the public dataset used by this project.

Dataset: IBM HR Analytics Employee Attrition & Performance (1,470 rows).
Source : https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset
Copy used: https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv
Licence: ODbL (database) + DbCL (content), as stated in the IBM repository README.
"""
import hashlib
import pathlib
import urllib.request

URL = "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv"
DEST = pathlib.Path(__file__).resolve().parent / "data" / "emp_attrition.csv"


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    if not DEST.exists():
        print("downloading", URL)
        urllib.request.urlretrieve(URL, DEST)
    raw = DEST.read_bytes()
    print("file  :", DEST)
    print("bytes :", len(raw))
    print("sha256:", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
