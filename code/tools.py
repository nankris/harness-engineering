"""Deterministic tools for the agent experiment: safe calculator, lookup table, and documentation search."""

import ast
import operator
import re
from typing import Any, Dict, List, Optional, Tuple

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return float(node.value)
        raise ValueError(f"Unsupported constant type: {type(node.value)}")
    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in OPS:
            raise ValueError(f"Unsupported operator: {op_type}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        return float(OPS[op_type](left, right))
    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in OPS:
            raise ValueError(f"Unsupported unary operator: {op_type}")
        return float(OPS[op_type](_eval_node(node.operand)))
    raise ValueError(f"Unsupported syntax element: {type(node)}")

def calc(expr: str) -> str:
    """Safe arithmetic evaluator using AST without eval()."""
    clean_expr = expr.strip()
    try:
        parsed = ast.parse(clean_expr, mode="eval")
        val = _eval_node(parsed)
        if val.is_integer():
            return str(int(val))
        return str(round(val, 6))
    except Exception as e:
        return f"Error evaluating expression '{clean_expr}': {str(e)}"

# Fixed dictionary of facts (products and employees)
LOOKUP_DATABASE: Dict[str, Dict[str, Any]] = {
    # Products
    "widget_pro": {
        "item": "widget_pro",
        "unit_price": 120,
        "weight_kg": 2.5,
        "discount_tier": "B"
    },
    "widget_basic": {
        "item": "widget_basic",
        "unit_price": 45,
        "weight_kg": 1.0,
        "discount_tier": "A"
    },
    "sensor_core": {
        "item": "sensor_core",
        "unit_price": 210,
        "weight_kg": 0.8,
        "discount_tier": "C"
    },
    "battery_pack": {
        "item": "battery_pack",
        "unit_price": 80,
        "weight_kg": 3.2,
        "discount_tier": "A"
    },
    "solar_panel": {
        "item": "solar_panel",
        "unit_price": 350,
        "weight_kg": 7.5,
        "discount_tier": "C"
    },
    # Employees
    "alice_chen": {
        "name": "alice_chen",
        "role": "Lead Engineer",
        "department": "Robotics",
        "office": "Building 4, Room 201",
        "hire_year": 2021
    },
    "bob_marcus": {
        "name": "bob_marcus",
        "role": "Procurement Specialist",
        "department": "Operations",
        "office": "Building 2, Room 104",
        "hire_year": 2019
    },
    "clara_novak": {
        "name": "clara_novak",
        "role": "Security Analyst",
        "department": "InfoSec",
        "office": "Building 1, Room 305",
        "hire_year": 2023
    },
    "david_kim": {
        "name": "david_kim",
        "role": "Product Manager",
        "department": "Robotics",
        "office": "Building 4, Room 210",
        "hire_year": 2020
    }
}

def lookup(key: str) -> str:
    """Returns fact record from the fixed database."""
    clean_key = key.strip().lower()
    if not clean_key:
        return "Error: empty lookup key."
    if clean_key in LOOKUP_DATABASE:
        return str(LOOKUP_DATABASE[clean_key])
    # Also check without underscores or partial match
    for k, v in LOOKUP_DATABASE.items():
        if k in clean_key or clean_key in k:
            return str(v)
    return f"Key '{key}' not found in database. Available keys: {list(LOOKUP_DATABASE.keys())}"

# Fixed company handbook paragraphs
DOCS = [
    {
        "id": "policy_discounts",
        "title": "Discount Tiers Policy",
        "content": "Discount tier A grants a 5% discount on orders. Tier B grants a 10% discount on orders. Tier C grants a 15% discount on orders. Discounts apply directly to the item unit price before tax."
    },
    {
        "id": "policy_shipping",
        "title": "Shipping Rates Policy",
        "content": "Standard shipping costs $12 per kilogram of total order weight. Expedited shipping costs $25 per kilogram of total order weight. Orders above $500 receive a $30 flat credit toward shipping."
    },
    {
        "id": "policy_tax",
        "title": "Sales Tax Policy",
        "content": "Standard sales tax is 8% applied to the subtotal after discounts are applied, excluding shipping fees."
    },
    {
        "id": "policy_equipment",
        "title": "Annual Equipment Allowance Policy",
        "content": "Employees in the Robotics department receive an annual equipment allowance of $1500. Employees in InfoSec receive $1200. Employees in Operations receive $800."
    },
    {
        "id": "policy_stipend",
        "title": "Remote Work Stipend Policy",
        "content": "Employees hired before 2021 receive a monthly remote work stipend of $150. Employees hired in 2021 or later receive a monthly stipend of $100."
    },
    {
        "id": "policy_overtime",
        "title": "Overtime Compensation Policy",
        "content": "Standard hourly overtime is paid at 1.5 times the base rate. Holiday overtime is paid at 2.0 times the base rate."
    },
    {
        "id": "policy_travel",
        "title": "Travel Per Diem Policy",
        "content": "Domestic travel per diem is $75 per day for meals and incidentals. International travel per diem is $125 per day."
    },
    {
        "id": "policy_maintenance",
        "title": "Maintenance Window Policy",
        "content": "All database and backend maintenance windows occur on Sundays between 02:00 UTC and 04:00 UTC."
    }
]

def search_docs(query: str) -> str:
    """Keyword search over fixed handbook documentation paragraphs."""
    words = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
    if not words:
        return "No search query provided."
    scored = []
    for doc in DOCS:
        doc_words = set(re.findall(r"[a-zA-Z0-9]+", (doc["title"] + " " + doc["content"]).lower()))
        score = len(words & doc_words)
        if score > 0:
            scored.append((score, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        return "No matching documentation found."
    # Return top 2 matching docs
    results = [f"[{d['title']}]: {d['content']}" for _, d in scored[:2]]
    return "\n".join(results)

# Tool Schemas for API
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "calc",
            "description": "Evaluates a safe mathematical expression using arithmetic operators (+, -, *, /, **, %).",
            "parameters": {
                "type": "object",
                "properties": {
                    "expr": {
                        "type": "string",
                        "description": "The arithmetic expression to compute, e.g. '120 * 3 + 210 * 2'."
                    }
                },
                "required": ["expr"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lookup",
            "description": "Looks up structured facts from the internal company database for a product or employee key (e.g., 'widget_pro', 'alice_chen').",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "description": "The exact product or employee identifier, e.g. 'widget_pro', 'sensor_core', 'alice_chen', 'bob_marcus'."
                    }
                },
                "required": ["key"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Searches the internal company policies and handbook documentation for guidelines on allowances, discounts, stipends, or shipping rates.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The keyword search query, e.g. 'equipment allowance Robotics' or 'discount tiers policy'."
                    }
                },
                "required": ["query"]
            }
        }
    }
]

class ToolRunner:
    """Executes tools and tracks execution counts, with optional flakiness support."""
    def __init__(self, flaky: bool = False):
        self.flaky = flaky
        self.failed_calls = set()
        self.call_count = 0

    def execute(self, name: str, args: Dict[str, Any]) -> str:
        self.call_count += 1
        # Normalize tool aliases if any
        norm_name = name.strip().lower()
        if norm_name in ("calculate", "calculator", "math"):
            norm_name = "calc"
        elif norm_name in ("search", "handbook", "search_handbook", "docs"):
            norm_name = "search_docs"
        elif norm_name in ("database_lookup", "get_info", "query"):
            norm_name = "lookup"

        # Flaky condition: lookup tool fails on first encounter of each key
        if self.flaky and norm_name == "lookup":
            key_raw = args.get("key") or args.get("param") or args.get("item") or (list(args.values())[0] if args else "")
            key = str(key_raw).strip().lower()
            call_sig = f"lookup:{key}"
            if call_sig not in self.failed_calls:
                self.failed_calls.add(call_sig)
                return "Error: temporary database timeout. Service unavailable, please retry."

        if norm_name == "calc":
            expr_raw = args.get("expr") or args.get("expression") or args.get("formula") or args.get("param") or (list(args.values())[0] if args else "")
            return calc(str(expr_raw))
        elif norm_name == "lookup":
            key_raw = args.get("key") or args.get("param") or args.get("item") or (list(args.values())[0] if args else "")
            return lookup(str(key_raw))
        elif norm_name == "search_docs":
            query_raw = args.get("query") or args.get("param") or (list(args.values())[0] if args else "")
            return search_docs(str(query_raw))
        else:
            return f"Error: unknown tool '{name}'."
