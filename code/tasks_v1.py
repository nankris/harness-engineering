"""Evaluation tasks and automatic answer checkers for agent benchmark."""

import re
from typing import Any, Dict, List, Optional, Tuple

TASKS = [
    # Group 1: Single-step tasks (4 tasks)
    {
        "id": "task_s1",
        "group": "single_step",
        "question": "What is the unit price of widget_pro in dollars?",
        "expected": 120,
        "type": "numeric"
    },
    {
        "id": "task_s2",
        "group": "single_step",
        "question": "What department does employee alice_chen work in?",
        "expected": "Robotics",
        "type": "string"
    },
    {
        "id": "task_s3",
        "group": "single_step",
        "question": "Calculate the exact product of 437 and 829.",
        "expected": 362273,
        "type": "numeric"
    },
    {
        "id": "task_s4",
        "group": "single_step",
        "question": "What is the office location of employee clara_novak?",
        "expected": "Building 1, Room 305",
        "type": "string"
    },

    # Group 2: Multi-step tasks (4 tasks)
    {
        "id": "task_m1",
        "group": "multi_step",
        "question": "What is the total base cost in dollars of buying 3 units of widget_pro and 2 units of sensor_core?",
        "expected": 780,
        "type": "numeric"
    },
    {
        "id": "task_m2",
        "group": "multi_step",
        "question": "What is the combined weight in kilograms of 4 units of widget_basic and 2 units of battery_pack?",
        "expected": 10.4,
        "type": "numeric"
    },
    {
        "id": "task_m3",
        "group": "multi_step",
        "question": "Look up the unit price of solar_panel and battery_pack. What is the total cost if solar_panel receives a 50 dollar instant discount?",
        "expected": 380,
        "type": "numeric"
    },
    {
        "id": "task_m4",
        "group": "multi_step",
        "question": "Find the hire years of bob_marcus and david_kim, and calculate the difference in years between when they were hired.",
        "expected": 1,
        "type": "numeric"
    },

    # Group 3: Complex / Non-obvious path tasks (4 tasks)
    {
        "id": "task_c1",
        "group": "complex",
        "question": "Look up the department of alice_chen, search the handbook for the annual equipment allowance for that department, and calculate how many dollars of allowance remain if she spent 640 dollars.",
        "expected": 860,
        "type": "numeric"
    },
    {
        "id": "task_c2",
        "group": "complex",
        "question": "Look up the discount tier of widget_pro from the database, check the handbook policy for that tier's discount percentage, and calculate the final discounted price in dollars for 5 units of widget_pro.",
        "expected": 540,
        "type": "numeric"
    },
    {
        "id": "task_c3",
        "group": "complex",
        "question": "Look up the hire year of bob_marcus, check the handbook policy for monthly remote work stipends based on hire year, and calculate his total stipend in dollars over 12 months.",
        "expected": 1800,
        "type": "numeric"
    },
    {
        "id": "task_c4",
        "group": "complex",
        "question": "Look up the weight of solar_panel, check the handbook policy for standard shipping rate per kilogram, and calculate the standard shipping cost in dollars for 3 solar panels.",
        "expected": 270,
        "type": "numeric"
    }
]

def _extract_final_answer(text: str) -> str:
    """Extracts answer if marked with 'Final Answer:' or returns whole text."""
    m = re.search(r"(?:final answer|answer)\s*:\s*(.*)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    # If there are multiple lines, look at the last non-empty line
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    if lines:
        return lines[-1]
    return text.strip()

def check_answer_lenient(task: Dict[str, Any], answer: str) -> bool:
    """Legacy lenient answer checker (kept for comparison)."""
    if not answer or not answer.strip():
        return False
    
    expected = task["expected"]
    target_type = task["type"]
    extracted = _extract_final_answer(answer)
    full_text = answer

    if target_type == "numeric":
        expected_num = float(expected)
        clean_extracted = extracted.replace("$", "").replace(",", "")
        numbers_extracted = re.findall(r"[-+]?\d*\.?\d+", clean_extracted)
        for num_str in reversed(numbers_extracted):
            try:
                val = float(num_str)
                if abs(val - expected_num) < 1e-3:
                    return True
            except ValueError:
                continue

        clean_full = full_text.replace("$", "").replace(",", "")
        numbers_full = re.findall(r"[-+]?\d*\.?\d+", clean_full)
        for num_str in reversed(numbers_full):
            try:
                val = float(num_str)
                if abs(val - expected_num) < 1e-3:
                    return True
            except ValueError:
                continue
        return False

    elif target_type == "string":
        expected_str = str(expected).strip().lower()
        norm_expected = re.sub(r"[^\w\s]", "", expected_str)
        norm_answer = re.sub(r"[^\w\s]", "", answer.lower())
        norm_extracted = re.sub(r"[^\w\s]", "", extracted.lower())
        if norm_expected in norm_extracted or norm_expected in norm_answer:
            return True
        return False

    return False

def check_answer(task: Dict[str, Any], answer: str) -> bool:
    """Strict answer checker:
    - Finds the LAST occurrence of 'final answer:' (case insensitive) and takes all text after it as the answer segment.
    - If there is no such marker, uses the last non-empty line.
    - Numeric tasks: correct if any number in that segment (after removing $ and commas) equals expected within 1e-3.
    - String tasks: correct if the normalized expected string is contained in the normalized segment.
    - Never looks at text before the marker.
    """
    if not answer or not answer.strip():
        return False

    expected = task["expected"]
    target_type = task["type"]

    matches = list(re.finditer(r"final answer\s*:", answer, re.IGNORECASE))
    if matches:
        segment = answer[matches[-1].end():]
    else:
        lines = [l.strip() for l in answer.strip().split("\n") if l.strip()]
        segment = lines[-1] if lines else ""

    if target_type == "numeric":
        expected_num = float(expected)
        clean_segment = segment.replace("$", "").replace(",", "")
        numbers = re.findall(r"[-+]?\d*\.?\d+", clean_segment)
        for num_str in numbers:
            try:
                val = float(num_str)
                if abs(val - expected_num) < 1e-3:
                    return True
            except ValueError:
                continue
        return False

    elif target_type == "string":
        expected_str = str(expected).strip().lower()
        norm_expected = re.sub(r"[^\w\s]", "", expected_str)
        norm_segment = re.sub(r"[^\w\s]", "", segment.lower())
        return norm_expected in norm_segment

    return False
