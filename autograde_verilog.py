#!/usr/bin/env python3
"""
Autograder for hw02_ALU — based on Dov’s requirements.

Usage:
    python3 autograde_verilog.py submissions.zip tb_ALU.sv

Flow:
  - Unzip submissions.zip
  - For each .sv file in the unzip:
      • Parse student ID from filename
      • Extract Author: name from the file
      • Grade:
          - Compile fails → 25
          - Runs but crashes → 50
          - Runs and output matches correctoutput.txt → 100
          - Runs but output wrong → 50
      • If Author line missing/blank → grade = 0
      • Show student code, print grade, prompt user for override
  - Write CSV:
        name,netid,hw02(3966549)
"""

import os
import sys
import shutil
import subprocess
import tempfile
import csv
import re
import zipfile

ASSIGNMENT_NAME = "hw02"
ASSIGNMENT_ID   = "3966549"
CSV_FILENAME    = f"grades_{ASSIGNMENT_NAME}.csv"

AUTHOR_REGEX    = re.compile(r'Author:\s*(.*)')
 
def get_author_name(file_path):
    """
    Flexible author extractor:
    Accept ANY comment containing a plausible human name.
    (At least one capitalized word OR 2 alphabetic words)
    Reject only if no such pattern exists.
    """

    try:
        with open(file_path, 'r') as f:
            lines = f.readlines()
    except:
        return None

    # Patterns to detect any name-like string
    name_patterns = [
        re.compile(r'Author:\s*(.+)', re.IGNORECASE),
        re.compile(r'//\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)'),          # // John Doe
        re.compile(r'/\*\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)'),        # /* John Doe
        re.compile(r'--\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)'),         # VHDL style
        re.compile(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b'),          # Any capitalized full name
    ]

    for line in lines:
        for p in name_patterns:
            m = p.search(line)
            if m:
                name = m.group(1).strip()
                # basic sanity check — no symbols
                if all(c.isalpha() or c.isspace() for c in name):
                    return name

    return None


def run_cmd(cmd, cwd=None):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr

def show_student_code(path):
    print("\n----- Student code -----")
    try:
        with open(path, 'r') as f:
            print(f.read())
    except Exception as e:
        print(f"  [WARN] Could not open student code: {e}")
    print("----- End of code ------")

def ask_for_grade(default_grade):
    while True:
        user = input(f"  Default grade = {default_grade}. Press ENTER to accept or type a number to override: ")
        s = user.strip()
        if s == "":
            return default_grade
        try:
            g = int(s)
            print(f"  -> Overriding grade to {g}")
            return g
        except ValueError:
            print("  Invalid number; please type a number or just press ENTER.")

def parse_name_netid_from_filename(path):
    base = os.path.basename(path)
    name_no_ext, _ = os.path.splitext(base)
    parts = re.split(r'[_\s]+', name_no_ext)
    name = ""
    netid = ""
    # Find first part that is all digits or digits+letters (student ID)
    for part in parts:
        if any(ch.isdigit() for ch in part):
            netid = part
            break
        else:
            name += part + " "
    name = name.strip()
    return name, netid

def grade_one_student(student_sv_path, testbench_path, correct_output):
    student_abs = os.path.abspath(student_sv_path)
    tb_abs      = os.path.abspath(testbench_path)

    # parse filename
    name, netid = parse_name_netid_from_filename(student_sv_path)
    print(f"\n=== Grading file: {os.path.basename(student_sv_path)} ===")
    print(f"  Name parsed: {name}   NetID parsed: {netid}")

    with tempfile.TemporaryDirectory() as tmpdir:
        local_student = os.path.join(tmpdir, os.path.basename(student_sv_path))
        local_tb      = os.path.join(tmpdir, os.path.basename(testbench_path))

        shutil.copy(student_abs, local_student)
        shutil.copy(tb_abs,      local_tb)

        author = get_author_name(local_student)
        print(f"  Author found: {author}")
        if not author or author.strip() == "":
            print("  -> Missing or blank 'Author:' line. Grade = 0.")
            show_student_code(local_student)
            return name, netid, ask_for_grade(0)

        # Compile
        print("  Compiling (iverilog -g2012)...")
        sim_out = os.path.join(tmpdir, "sim.out")
        rc, out, err = run_cmd(
            ["iverilog","-g2012","-o",sim_out,
             os.path.basename(testbench_path),
             os.path.basename(student_sv_path)],
            cwd=tmpdir
        )
        if rc != 0:
            print("  [ERROR] Compilation failed.")
            print("  stderr:")
            print(err)
            show_student_code(local_student)
            return name, netid, ask_for_grade(25)

        # Run
        print("  Running simulation (vvp)...")
        rc, out, err = run_cmd(["vvp", sim_out], cwd=tmpdir)
        if rc != 0:
            print("  [ERROR] Simulation failed / non-zero exit.")
            print("  stderr:")
            print(err)
            show_student_code(local_student)
            return name, netid, ask_for_grade(50)

        student_output  = out.strip()
        expected_output = correct_output.strip()

        print("  --- Student output ---")
        print(student_output)
        print("  --- Expected output ---")
        print(expected_output)

        if student_output == expected_output:
            print("  -> Output matches. Default grade = 100.")
            default_grade = 100
        else:
            print("  -> Output does NOT match. Default grade = 50.")
            default_grade = 50

        show_student_code(local_student)
        return name, netid, ask_for_grade(default_grade)

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 autograde_verilog.py submissions.zip tb_ALU.sv")
        sys.exit(1)

    submissions_zip = sys.argv[1]
    tb_path         = sys.argv[2]

    if not os.path.isfile(submissions_zip):
        print(f"ERROR: submissions zip not found: {submissions_zip}")
        sys.exit(1)
    if not os.path.isfile(tb_path):
        print(f"ERROR: testbench file not found: {tb_path}")
        sys.exit(1)
    if not os.path.isfile("correctoutput.txt"):
        print("ERROR: correctoutput.txt not found. Generate it as: ")
        print("  iverilog -g2012 -o alu_test tb_ALU.sv hw02_ALU.sv")
        print("  vvp alu_test > correctoutput.txt")
        sys.exit(1)

    with open("correctoutput.txt","r") as f:
        correct_output = f.read()

    # unzip submissions
    work_dir = "unzipped_submissions"
    if os.path.isdir(work_dir):
        shutil.rmtree(work_dir)
    os.makedirs(work_dir, exist_ok=True)

    print(f"Unzipping {submissions_zip} into {work_dir}...")
    with zipfile.ZipFile(submissions_zip,"r") as zf:
        zf.extractall(work_dir)

    student_sv_paths = []
    for root, dirs, files in os.walk(work_dir):
        for fname in files:
            if fname.lower().endswith(".sv"):
                student_sv_paths.append(os.path.join(root, fname))

    if not student_sv_paths:
        print("No .sv files found in submissions folder.")
        sys.exit(1)

    print(f"Found {len(student_sv_paths)} .sv submission files.")

    results = []
    for sv in student_sv_paths:
        name, netid, grade = grade_one_student(sv, tb_path, correct_output)
        results.append((name, netid, grade))

    # write CSV
    header = f"{ASSIGNMENT_NAME}({ASSIGNMENT_ID})"
    print(f"\nWriting grades to {CSV_FILENAME} ...")
    with open(CSV_FILENAME,"w",newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["name","netid",header])
        for name, netid, grade in results:
            writer.writerow([name, netid, grade])

    print("Done. CSV file is:", CSV_FILENAME)

if __name__ == "__main__":
    main()

